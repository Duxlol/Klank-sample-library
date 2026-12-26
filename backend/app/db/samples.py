import sqlite3
from pathlib import Path
from typing import Literal

import numpy as np

from app.search.filters import (
    BPM,
    BPM_UNSURE,
    CATEGORY,
    CATEGORY_UNSURE,
    IS_HERE,
    IS_SHARED,
    KEY,
    KEY_UNSURE,
    SAMPLE_TYPE,
    SOUNDS,
    SUB_CATEGORY,
    Filters,
    matching,
)
from app.search.usefulness import SoundOrder, mix

Sort = Literal["newest", "bpm", "random"]


def search_samples(
    connection: sqlite3.Connection,
    sound_order: SoundOrder,
    filters: Filters,
    limit: int,
    offset: int,
    sort: Sort | None = None,
    seed: int = 0,
) -> tuple[int, list[sqlite3.Row]]:
    """Return how many sounds match and one page of them.

    Without a sort, the most useful ones come first. A folder is in order of name instead, because
    files that belong together stay together, and recently used sounds are in order of when they
    were last dragged. Each seed gives another random order.
    """
    condition, values = matching(filters)
    best_first = sort is None and not filters.recently_used and filters.folder is None
    order = "filename COLLATE NOCASE, samples.id"
    if sort == "newest":
        order = "samples.id DESC"
    elif sort == "bpm":
        # Sorting equal tempos by name would take twice as long.
        order = f"{BPM} NULLS LAST, samples.id"
    elif sort == "random" or best_first:
        order = "samples.id"
    elif filters.recently_used:
        order = "(SELECT max(id) FROM drags WHERE sample_id = samples.id) DESC"
    # Reading every matching id gives the total and any page in one go, however far down it is.
    cursor = connection.cursor()
    cursor.row_factory = None  # Plain tuples, because named rows add up over a whole library.
    rows = cursor.execute(
        f"SELECT samples.id FROM {SOUNDS} WHERE {condition} ORDER BY {order}",  # noqa: S608
        values,
    )
    matches = np.fromiter((sample_id for (sample_id,) in rows), dtype=np.int64)
    if sort == "random":
        matches = matches[np.argsort(mix(matches, seed))]
    elif best_first:
        # Someone who asks for a guitar wants to see one guitar's notes in a row.
        is_narrow = bool(filters.category or filters.sub_category or filters.q.strip())
        matches = sound_order.sort(connection, matches, whole_series=is_narrow)
    return len(matches), read_samples(connection, matches[offset : offset + limit].tolist())


def read_samples(connection: sqlite3.Connection, sample_ids: list[int]) -> list[sqlite3.Row]:
    """Return what the list shows about these sounds, in this order. Skips unknown ones."""
    rows = connection.execute(
        f"""
        SELECT samples.id, filename, duration_ms, status AS analysis_status, analysis.loudness,
            {CATEGORY} AS category, {SUB_CATEGORY} AS sub_category, {SAMPLE_TYPE} AS sample_type,
            {BPM} AS bpm, {KEY} AS key, {CATEGORY_UNSURE} AS category_unsure,
            {BPM_UNSURE} AS bpm_unsure, {KEY_UNSURE} AS key_unsure,
            (SELECT filepath FROM sample_locations WHERE sample_id = samples.id
             ORDER BY is_missing, id LIMIT 1) AS filepath,
            NOT {IS_HERE} AND NOT {IS_SHARED} AS is_missing,
            NOT {IS_HERE} AND {IS_SHARED} AS is_online,
            EXISTS (SELECT 1 FROM favorites WHERE sample_id = samples.id) AS is_favorite
        FROM {SOUNDS} WHERE samples.id IN ({", ".join("?" * len(sample_ids))})
        """,  # noqa: S608
        sample_ids,
    )
    found = {row["id"]: row for row in rows}
    return [found[sample_id] for sample_id in sample_ids if sample_id in found]


def find_file(connection: sqlite3.Connection, sample_id: int) -> tuple[Path, str] | None:
    """Return a copy of the sound that is on disk right now, and its hash."""
    rows = connection.execute(
        """
        SELECT filepath, sha256 FROM sample_locations JOIN samples ON samples.id = sample_id
        WHERE sample_id = ? ORDER BY is_missing, sample_locations.id
        """,
        (sample_id,),
    )
    for row in rows:
        path = Path(row["filepath"])
        if path.is_file():
            return path, row["sha256"]
    return None
