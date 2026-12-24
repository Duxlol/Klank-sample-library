"""Turns the filters a user picked into SQL conditions on the samples table."""

from typing import Annotated, Literal, get_args

from pydantic import BaseModel, Field

from app.search.words import search_expression

KeyRoot = Literal["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
KeyMode = Literal["major", "minor"]
SampleType = Literal["one_shot", "loop", "unknown"]

KEY_PATTERN = f"^({'|'.join(get_args(KeyRoot))}) ({'|'.join(get_args(KeyMode))})$"

Condition = tuple[str, list[str | float]]


# Left alone, SQLite may pick the name index even when nothing is sorted by name. Reading the sounds
# as they are stored is then three times faster.
SOUNDS = "samples NOT INDEXED LEFT JOIN analysis ON analysis.sample_id = samples.id"
SOUNDS_BY_NAME = (
    "samples INDEXED BY samples_filename LEFT JOIN analysis ON analysis.sample_id = samples.id"
)


def effective(field: str) -> str:
    """SQL for a sound's value: the user's correction if there is one, else the analysis."""
    # A correction can be NULL ("this sound has no BPM"), so coalesce() would lose it.
    return f"""CASE
        WHEN samples.id IN (SELECT sample_id FROM user_overrides WHERE field = '{field}')
        THEN (SELECT value FROM user_overrides
              WHERE sample_id = samples.id AND field = '{field}')
        ELSE analysis.{field} END"""  # noqa: S608


def unsure(field: str, confidence: str, minimum: float) -> str:
    """SQL for whether a sound's value is a guess of the analysis that may well be wrong."""
    return f"""(analysis.{field} IS NOT NULL AND coalesce(analysis.{confidence} < {minimum}, 0)
        AND NOT EXISTS (SELECT 1 FROM user_overrides
                        WHERE sample_id = samples.id AND field = '{field}'))"""  # noqa: S608


CATEGORY = effective("category")
SUB_CATEGORY = effective("sub_category")
SAMPLE_TYPE = f"coalesce({effective('sample_type')}, 'unknown')"
# Corrections are stored as text.
BPM = f"CAST({effective('bpm')} AS REAL)"
KEY_ROOT = effective("key_root")
KEY_MODE = effective("key_mode")
CATEGORY_UNSURE = unsure("category", "category_confidence", 0.6)
BPM_UNSURE = unsure("bpm", "bpm_confidence", 0.6)
# This one says how well the notes fit the key. Below 0.7, no key is stored at all.
KEY_UNSURE = unsure("key_root", "key_confidence", 0.8)
KEY = f"({KEY_ROOT}) || ' ' || ({KEY_MODE})"


class Filters(BaseModel):
    """Different filters narrow the results. Several values in one filter widen them."""

    q: str = Field(
        default="", description="Words from file names, tags and authors, matched from their start."
    )
    category: list[str] = []
    sub_category: list[str] = []
    sample_type: list[SampleType] = []
    bpm_min: float | None = Field(default=None, gt=0)
    bpm_max: float | None = Field(default=None, gt=0)
    key: list[Annotated[str, Field(pattern=KEY_PATTERN)]] = Field(
        default=[], description='Such as "C# minor".'
    )
    tags: list[str] = []
    license: list[str] = Field(default=[], description='A license id, or "unknown".')
    favorite: bool = Field(default=False, description="Only show favorites.")
    missing: bool = Field(
        default=False, description="Only show sounds whose file was gone at the last import."
    )
    collection: int | None = Field(default=None, description="The id of a collection.")
    recently_used: bool = Field(
        default=False, description="Only show sounds that were dragged out of the app."
    )


def matching(filters: Filters) -> Condition:
    """Return a condition on SOUNDS for those that pass every filter, and its values."""
    # A sound without a location was replaced by an edited version of its file.
    # EXISTS lets SQLite walk the name index in order. With IN, it sorts every match instead.
    conditions: list[Condition] = [
        ("EXISTS (SELECT 1 FROM sample_locations WHERE sample_id = samples.id)", [])
    ]
    if filters.q.strip():
        expression = search_expression(filters.q)
        if expression is None:
            conditions.append(("FALSE", []))
        else:
            conditions.append(
                (
                    "samples.id IN (SELECT rowid FROM search_words WHERE search_words MATCH ?)",
                    [expression],
                )
            )
    if filters.category:
        conditions.append(_one_of(CATEGORY, filters.category))
    if filters.sub_category:
        conditions.append(_one_of(SUB_CATEGORY, filters.sub_category))
    if filters.sample_type:
        conditions.append(_one_of(SAMPLE_TYPE, filters.sample_type))
    if filters.bpm_min is not None:
        conditions.append((f"{BPM} >= ?", [filters.bpm_min]))
    if filters.bpm_max is not None:
        conditions.append((f"{BPM} <= ?", [filters.bpm_max]))
    if filters.key:
        conditions.append(_one_of(KEY, filters.key))
    if filters.tags:
        tagged, values = _one_of("name", filters.tags)
        conditions.append(
            (
                f"""samples.id IN (SELECT sample_id FROM sample_tags JOIN tags ON tags.id = tag_id
                    WHERE {tagged})""",  # noqa: S608
                values,
            )
        )
    if filters.license:
        conditions.append(_licensed(filters.license))
    if filters.favorite:
        conditions.append(("samples.id IN (SELECT sample_id FROM favorites)", []))
    if filters.missing:
        conditions.append(
            (
                """NOT EXISTS (SELECT 1 FROM sample_locations
                    WHERE sample_id = samples.id AND NOT is_missing)""",
                [],
            )
        )
    if filters.collection is not None:
        conditions.append(
            (
                "samples.id IN (SELECT sample_id FROM collection_samples WHERE collection_id = ?)",
                [filters.collection],
            )
        )
    if filters.recently_used:
        conditions.append(("samples.id IN (SELECT sample_id FROM drags)", []))
    return (
        " AND ".join(f"({sql})" for sql, _ in conditions),
        [value for _, values in conditions for value in values],
    )


def needs_analysis(filters: Filters) -> bool:
    return bool(
        filters.category
        or filters.sub_category
        or filters.sample_type
        or filters.key
        or filters.bpm_min is not None
        or filters.bpm_max is not None
    )


def _one_of(expression: str, values: list[str] | list[SampleType]) -> Condition:
    return f"{expression} IN ({', '.join('?' * len(values))})", list(values)


def _licensed(licenses: list[str]) -> Condition:
    sql, values = _one_of("license_id", licenses)
    sources = "FROM sample_sources JOIN sources ON sources.id = source_id"
    condition = f"samples.id IN (SELECT sample_id {sources} WHERE {sql})"  # noqa: S608
    if "unknown" in licenses:
        # The user's own files have no source record.
        condition += " OR NOT EXISTS (SELECT 1 FROM sample_sources WHERE sample_id = samples.id)"
    return condition, values
