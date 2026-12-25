"""Counts how many sounds each filter option would show."""

import sqlite3
from collections import Counter
from collections.abc import Iterable

from pydantic import BaseModel

from app.search.filters import (
    CATEGORY,
    KEY,
    SAMPLE_TYPE,
    SOUNDS,
    SUB_CATEGORY,
    Filters,
    matching,
)

MOST_COMMON_TAGS = 50


class OptionCount(BaseModel):
    value: str
    count: int


class CategoryCount(OptionCount):
    sub_categories: list[OptionCount]


class FilterCounts(BaseModel):
    category: list[CategoryCount]
    untagged: int
    """Sounds without a category."""
    sample_type: list[OptionCount]
    key: list[OptionCount]
    license: list[OptionCount]


def count_options(connection: sqlite3.Connection, filters: Filters) -> FilterCounts:
    """Count each filter's options as if that filter were off, so its other options stay usable."""
    any_category = filters.model_copy(
        update={"category": [], "sub_category": [], "untagged": False}
    )
    any_type = filters.model_copy(update={"sample_type": []})
    any_key = filters.model_copy(update={"key": []})

    # Filters that are not in use share one query.
    rows: dict[str, list[sqlite3.Row]] = {}
    for variant in (any_category, any_type, any_key):
        name = variant.model_dump_json()
        if name not in rows:
            rows[name] = _count_combinations(connection, variant)

    categories = rows[any_category.model_dump_json()]
    return FilterCounts(
        category=_category_counts(categories),
        untagged=sum(row["count"] for row in categories if row["category"] is None),
        sample_type=_sum_by("sample_type", rows[any_type.model_dump_json()]),
        key=_sum_by("musical_key", rows[any_key.model_dump_json()]),
        license=_license_counts(connection, filters.model_copy(update={"license": []})),
    )


def count_tags(connection: sqlite3.Connection, filters: Filters) -> list[OptionCount]:
    """Count the most common tags, as if no tag were picked."""
    condition, values = matching(filters.model_copy(update={"tags": []}))
    rows = connection.execute(
        f"""
        SELECT name AS value, count FROM (
            -- One sound can have the same tag from several origins.
            SELECT tag_id, count(DISTINCT sample_id) AS count
            FROM sample_tags INDEXED BY sample_tags_tag_id
            WHERE sample_id IN (SELECT samples.id FROM {SOUNDS} WHERE {condition})
            GROUP BY tag_id ORDER BY count DESC, tag_id LIMIT {MOST_COMMON_TAGS}
        ) JOIN tags ON tags.id = tag_id
        ORDER BY count DESC, name
        """,  # noqa: S608
        values,
    )
    return [OptionCount(**row) for row in rows]


def _count_combinations(connection: sqlite3.Connection, filters: Filters) -> list[sqlite3.Row]:
    condition, values = matching(filters)
    return connection.execute(
        f"""
        SELECT {CATEGORY} AS category, {SUB_CATEGORY} AS sub_category,
            {SAMPLE_TYPE} AS sample_type, {KEY} AS musical_key, count(*) AS count
        FROM {SOUNDS} WHERE {condition} GROUP BY 1, 2, 3, 4
        """,  # noqa: S608
        values,
    ).fetchall()


def _sum_by(column: str, rows: Iterable[sqlite3.Row]) -> list[OptionCount]:
    """Add up the counts for each value. Sounds without a value have no option to pick."""
    totals: Counter[str] = Counter()
    for row in rows:
        if row[column] is not None:
            totals[row[column]] += row["count"]
    return [OptionCount(value=value, count=totals[value]) for value in sorted(totals)]


def _category_counts(rows: list[sqlite3.Row]) -> list[CategoryCount]:
    return [
        CategoryCount(
            value=category.value,
            count=category.count,
            sub_categories=_sum_by(
                "sub_category", (row for row in rows if row["category"] == category.value)
            ),
        )
        for category in _sum_by("category", rows)
    ]


def _license_counts(connection: sqlite3.Connection, filters: Filters) -> list[OptionCount]:
    condition, values = matching(filters)
    rows = connection.execute(
        f"""
        SELECT coalesce(license_id, 'unknown') AS value, count(DISTINCT samples.id) AS count
        FROM {SOUNDS}
            LEFT JOIN sample_sources ON sample_sources.sample_id = samples.id
            LEFT JOIN sources ON sources.id = source_id
        WHERE {condition} GROUP BY 1 ORDER BY 1
        """,  # noqa: S608
        values,
    )
    return [OptionCount(**row) for row in rows]
