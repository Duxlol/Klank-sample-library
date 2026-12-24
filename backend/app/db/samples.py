import sqlite3
from pathlib import Path


def search_samples(
    connection: sqlite3.Connection, query: str, limit: int, offset: int
) -> tuple[int, list[sqlite3.Row]]:
    """Return how many sounds match and one page of them. Every word must be in the file name."""
    words = [f"%{_escape_like(word)}%" for word in query.split()]
    # A sound without a location was replaced by an edited version of its file.
    # EXISTS lets SQLite walk the name index in order. With IN, it sorts every match instead.
    matches = " AND ".join(
        ["EXISTS (SELECT 1 FROM sample_locations WHERE sample_id = samples.id)"]
        + [r"filename LIKE ? ESCAPE '\'"] * len(words)
    )
    total: int = connection.execute(
        f"SELECT count(*) FROM samples WHERE {matches}",  # noqa: S608
        words,
    ).fetchone()[0]
    rows = connection.execute(
        f"""
        SELECT id, filename, duration_ms,
            (SELECT filepath FROM sample_locations WHERE sample_id = samples.id
             ORDER BY is_missing, id LIMIT 1) AS filepath,
            (SELECT min(is_missing) FROM sample_locations WHERE sample_id = samples.id)
             AS is_missing
        FROM (
            SELECT * FROM samples WHERE {matches}
            ORDER BY filename COLLATE NOCASE, id LIMIT ? OFFSET ?
        ) AS samples
        ORDER BY filename COLLATE NOCASE, id
        """,  # noqa: S608
        [*words, limit, offset],
    ).fetchall()
    return total, rows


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


def _escape_like(word: str) -> str:
    return word.replace("\\", r"\\").replace("%", r"\%").replace("_", r"\_")
