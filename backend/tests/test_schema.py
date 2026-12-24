import sqlite3
from typing import Any

import pytest

from app.db.samples import search_samples


def add_sample(database: sqlite3.Connection, digit: str = "a") -> int:
    cursor = database.execute(
        "INSERT INTO samples (sha256, filename, file_size) VALUES (?, 'kick.wav', 1000)",
        (digit * 64,),
    )
    assert cursor.lastrowid is not None
    return cursor.lastrowid


def add_source(database: sqlite3.Connection, author: str) -> int:
    cursor = database.execute(
        """
        INSERT INTO sources (kind, source_url, title, author, license_id, license_url)
        VALUES ('fsd50k', 'https://example.org/1', 'Kick', ?, 'CC-BY-4.0', 'https://example.org/by')
        """,
        (author,),
    )
    assert cursor.lastrowid is not None
    return cursor.lastrowid


def count(database: sqlite3.Connection, table: str) -> int:
    total: int = database.execute(f"SELECT count(*) FROM {table}").fetchone()[0]  # noqa: S608
    return total


def test_same_audio_is_stored_once(database: sqlite3.Connection) -> None:
    add_sample(database)

    with pytest.raises(sqlite3.IntegrityError):
        add_sample(database)


def test_duplicate_keeps_both_places_and_both_credits(database: sqlite3.Connection) -> None:
    sample = add_sample(database)
    for path, author in [("C:/one/kick.wav", "Ana"), ("C:/two/kick.wav", "Bo")]:
        database.execute(
            "INSERT INTO sample_locations (sample_id, filepath) VALUES (?, ?)", (sample, path)
        )
        database.execute(
            "INSERT INTO sample_sources VALUES (?, ?)", (sample, add_source(database, author))
        )

    authors = database.execute(
        """
        SELECT author FROM sources
        JOIN sample_sources ON source_id = sources.id
        WHERE sample_id = ? ORDER BY author
        """,
        (sample,),
    )

    assert [row["author"] for row in authors] == ["Ana", "Bo"]
    assert count(database, "sample_locations") == 2


def test_source_without_a_license_is_marked_unknown(database: sqlite3.Connection) -> None:
    database.execute("INSERT INTO sources (kind) VALUES ('local_folder')")

    assert database.execute("SELECT license_id FROM sources").fetchone()[0] == "unknown"


def test_a_credited_source_cannot_be_deleted(database: sqlite3.Connection) -> None:
    source = add_source(database, "Ana")
    database.execute("INSERT INTO sample_sources VALUES (?, ?)", (add_sample(database), source))

    with pytest.raises(sqlite3.IntegrityError):
        database.execute("DELETE FROM sources WHERE id = ?", (source,))


def test_new_analysis_does_not_touch_corrections(database: sqlite3.Connection) -> None:
    sample = add_sample(database)
    database.execute("INSERT INTO user_overrides VALUES (?, 'category', 'Snare')", (sample,))
    database.execute("INSERT INTO user_overrides VALUES (?, 'bpm', NULL)", (sample,))

    for version in ("1", "2"):
        database.execute(
            """
            INSERT OR REPLACE INTO analysis (sample_id, category, bpm, analysis_version)
            VALUES (?, 'Kick', 120, ?)
            """,
            (sample, version),
        )

    overrides = database.execute("SELECT field, value FROM user_overrides ORDER BY field")
    assert [tuple(row) for row in overrides] == [("bpm", None), ("category", "Snare")]


@pytest.mark.parametrize(
    ("root", "mode", "allowed"),
    [
        ("C#", "minor", True),
        (None, None, True),
        ("Db", "minor", False),
        ("C#", None, False),
        (None, "major", False),
    ],
)
def test_key_is_one_spelling_and_complete(
    database: sqlite3.Connection, root: str | None, mode: str | None, allowed: bool
) -> None:
    values: tuple[Any, ...] = (add_sample(database), root, mode)
    sql = """
        INSERT INTO analysis (sample_id, key_root, key_mode, analysis_version) VALUES (?, ?, ?, '1')
    """
    if allowed:
        database.execute(sql, values)
        assert count(database, "analysis") == 1
    else:
        with pytest.raises(sqlite3.IntegrityError):
            database.execute(sql, values)


def test_tag_ignores_case_and_remembers_every_origin(database: sqlite3.Connection) -> None:
    sample = add_sample(database)
    database.execute("INSERT INTO tags (id, name) VALUES (1, 'Lo-Fi')")
    for origin in ("source", "user"):
        database.execute("INSERT INTO sample_tags VALUES (?, 1, ?)", (sample, origin))

    assert count(database, "sample_tags") == 2
    with pytest.raises(sqlite3.IntegrityError):
        database.execute("INSERT INTO tags (name) VALUES ('lo-fi')")


def test_embeddings_from_two_models_stay_apart(database: sqlite3.Connection) -> None:
    sample = add_sample(database)
    for model, vector in [("clap-a", b"\x01"), ("clap-b", b"\x02")]:
        database.execute("INSERT INTO embeddings VALUES (?, ?, ?)", (sample, model, vector))

    row = database.execute("SELECT vector FROM embeddings WHERE model_id = 'clap-b'").fetchone()
    assert row["vector"] == b"\x02"


def test_removing_a_sample_removes_only_its_own_records(database: sqlite3.Connection) -> None:
    removed, kept = add_sample(database, "a"), add_sample(database, "b")
    source = add_source(database, "Ana")
    database.execute("INSERT INTO collections (id, name) VALUES (1, 'Drums')")
    for sample in (removed, kept):
        database.execute("INSERT INTO sample_sources VALUES (?, ?)", (sample, source))
        database.execute("INSERT INTO collection_samples VALUES (1, ?)", (sample,))

    database.execute("DELETE FROM samples WHERE id = ?", (removed,))

    for table in ("samples", "sample_sources", "collection_samples", "sources", "collections"):
        assert count(database, table) == 1


def test_listing_by_name_does_not_sort_the_whole_library(database: sqlite3.Connection) -> None:
    statements: list[str] = []
    database.set_trace_callback(statements.append)
    search_samples(database, "", limit=100, offset=0)
    database.set_trace_callback(None)

    [page] = [statement for statement in statements if "LIMIT" in statement]
    plan = [row["detail"] for row in database.execute(f"EXPLAIN QUERY PLAN {page}")]
    assert any("samples_filename" in step for step in plan)
