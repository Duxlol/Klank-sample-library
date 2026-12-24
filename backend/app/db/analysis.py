import sqlite3
from dataclasses import dataclass
from pathlib import Path

from app.analysis.analyze import ANALYSIS_VERSION, Analysis
from app.analysis.model_files import MODEL_ID

# A sound whose files are all missing waits until one of them returns.
IS_WAITING = """
    (status = 'pending' OR status = 'analyzed' AND NOT EXISTS (
        SELECT 1 FROM analysis WHERE sample_id = samples.id AND analysis_version = :version
    )) AND EXISTS (
        SELECT 1 FROM sample_locations WHERE sample_id = samples.id AND NOT is_missing
    )
"""


@dataclass(frozen=True)
class Progress:
    waiting: int
    analyzed: int
    failed: int


def read_progress(connection: sqlite3.Connection) -> Progress:
    row = connection.execute(
        f"""
        SELECT count(*) AS total, coalesce(sum({IS_WAITING}), 0) AS waiting,
            coalesce(sum(status = 'analyzed'), 0) AS analyzed,
            coalesce(sum(status = 'analyzed' AND {IS_WAITING}), 0) AS outdated,
            coalesce(sum(status = 'failed'), 0) AS failed
        FROM samples
        """,  # noqa: S608
        {"version": ANALYSIS_VERSION},
    ).fetchone()
    return Progress(row["waiting"], row["analyzed"] - row["outdated"], row["failed"])


def next_waiting(connection: sqlite3.Connection, after_id: int, limit: int) -> list[int]:
    rows = connection.execute(
        f"SELECT id FROM samples WHERE id > :after AND {IS_WAITING} ORDER BY id LIMIT :limit",  # noqa: S608
        {"after": after_id, "limit": limit, "version": ANALYSIS_VERSION},
    )
    return [row["id"] for row in rows]


def imported_folder(connection: sqlite3.Connection, path: Path) -> Path:
    """The folder the user chose, because names above it say nothing about the sound."""
    folders = [Path(row["folder"]) for row in connection.execute("SELECT folder FROM imports")]
    containing = [folder for folder in folders if path.is_relative_to(folder)]
    return min(containing, key=lambda folder: len(folder.parts), default=path.parent)


def source_tags(connection: sqlite3.Connection, sample_id: int) -> list[str]:
    rows = connection.execute(
        """
        SELECT name FROM tags JOIN sample_tags ON tag_id = tags.id
        WHERE sample_id = ? AND origin = 'source'
        """,
        (sample_id,),
    )
    return [row["name"] for row in rows]


def save_analysis(connection: sqlite3.Connection, sample_id: int, result: Analysis) -> None:
    key, levels = result.key, result.levels
    connection.execute(
        """
        INSERT OR REPLACE INTO analysis (sample_id, sample_type, bpm, bpm_confidence,
            key_root, key_mode, key_confidence, category, sub_category, category_confidence,
            peak_db, loudness, leading_silence_ms, trailing_silence_ms, analysis_version)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            sample_id,
            result.sample_type,
            result.bpm,
            result.bpm_confidence,
            key and key.root,
            key and key.mode,
            key and key.confidence,
            result.category,
            result.sub_category,
            result.category_confidence,
            levels.peak_db,
            levels.loudness,
            levels.leading_silence_ms,
            levels.trailing_silence_ms,
            ANALYSIS_VERSION,
        ),
    )
    connection.execute(
        "INSERT OR REPLACE INTO embeddings VALUES (?, ?, ?)",
        (sample_id, MODEL_ID, result.vector.astype("<f4").tobytes()),
    )
    connection.execute(
        "UPDATE samples SET status = 'analyzed', error = NULL WHERE id = ?", (sample_id,)
    )


def save_failure(connection: sqlite3.Connection, sample_id: int, error: str) -> None:
    connection.execute(
        "UPDATE samples SET status = 'failed', error = ? WHERE id = ?", (error, sample_id)
    )
