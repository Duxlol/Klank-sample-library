import sqlite3
from collections.abc import Iterator
from contextlib import closing

import pytest
from fastapi.testclient import TestClient

from app.db.database import connect
from app.search.words import index_outdated
from app.settings import database_path


@pytest.fixture
def library(client: TestClient) -> Iterator[sqlite3.Connection]:
    """The database that the client's API reads."""
    with closing(connect(database_path())) as connection:
        yield connection


def add_sound(library: sqlite3.Connection, filename: str) -> int:
    with library:
        sample_id = library.execute(
            "INSERT INTO samples (sha256, filename, duration_ms, file_size) VALUES (?, ?, 500, 1)",
            (filename.encode().hex().ljust(64, "0")[:64], filename),
        ).lastrowid
        library.execute(
            "INSERT INTO sample_locations (sample_id, filepath) VALUES (?, ?)",
            (sample_id, filename),
        )
    assert sample_id is not None
    return sample_id


def add_tag(library: sqlite3.Connection, sample_id: int, name: str) -> None:
    with library:
        library.execute("INSERT OR IGNORE INTO tags (name) VALUES (?)", (name,))
        library.execute(
            "INSERT INTO sample_tags SELECT ?, id, 'user' FROM tags WHERE name = ?",
            (sample_id, name),
        )


def add_author(library: sqlite3.Connection, sample_id: int, author: str) -> None:
    with library:
        source_id = library.execute(
            "INSERT INTO sources (kind, author) VALUES ('test', ?)", (author,)
        ).lastrowid
        library.execute("INSERT INTO sample_sources VALUES (?, ?)", (sample_id, source_id))


def search(client: TestClient, query: str) -> list[str]:
    response = client.get("/api/samples", params={"q": query})
    assert response.status_code == 200
    return [item["filename"] for item in response.json()["items"]]


@pytest.mark.parametrize(
    ("filename", "query"),
    [
        ("Kick_Punchy.wav", "kic"),
        ("Kick_Punchy.wav", "PUNCHY kick"),
        ("HardKick808.wav", "kick"),
        ("HardKick808.wav", "808"),
        ("HardKick808.wav", "hardkick"),
        ("HardKick808.wav", "kick808"),
        ("loop120bpm.wav", "120"),
        ("Hi-Hat open.wav", "hi-hat"),
        ("Café noise.wav", "cafe"),
        ("Cafe\u0301 noise.wav", "café"),
        ("Пианино.wav", "пиан"),
        ("This OR that.wav", "or"),
        ("Snare 01.wav", "snare 01.WAV"),
    ],
)
def test_finds_names(
    client: TestClient, library: sqlite3.Connection, filename: str, query: str
) -> None:
    add_sound(library, filename)
    add_sound(library, "zzz.wav")

    assert search(client, query) == [filename]


@pytest.mark.parametrize(
    "query", ["ick", "kick snare", "!!", '"', "kick NOT", "*", "words:kick", "wav"]
)
def test_does_not_find(client: TestClient, library: sqlite3.Connection, query: str) -> None:
    add_sound(library, "Kick.wav")

    assert search(client, query) == []


def test_finds_words_spread_over_name_tags_and_author(
    client: TestClient, library: sqlite3.Connection
) -> None:
    sound = add_sound(library, "Kick.wav")
    add_sound(library, "Kick dry.wav")
    add_tag(library, sound, "dusty vinyl")
    add_author(library, sound, "Zoë Ray")

    assert search(client, "kick vinyl zoe") == ["Kick.wav"]


def test_changes_show_up_in_the_next_search(
    client: TestClient, library: sqlite3.Connection
) -> None:
    sound = add_sound(library, "Kick.wav")
    assert search(client, "warm") == []

    add_tag(library, sound, "warm")
    assert search(client, "warm") == ["Kick.wav"]

    with library:
        library.execute("DELETE FROM sample_tags")
    assert search(client, "warm") == []

    with library:
        library.execute("DELETE FROM samples")
    index_outdated(library)
    assert library.execute("SELECT count(*) FROM search_words").fetchone()[0] == 0


def test_words_narrow_the_counts_too(client: TestClient, library: sqlite3.Connection) -> None:
    add_tag(library, add_sound(library, "Kick.wav"), "warm")
    add_tag(library, add_sound(library, "Snare.wav"), "warm")

    counts = client.get("/api/samples/counts?q=kick").json()
    tags = client.get("/api/samples/tag-counts?q=kick").json()

    assert counts["sample_type"] == [{"value": "unknown", "count": 1}]
    assert tags == [{"value": "warm", "count": 1}]


def test_search_still_answers_while_an_import_is_writing(
    client: TestClient, library: sqlite3.Connection
) -> None:
    add_sound(library, "Kick.wav")
    assert search(client, "kick") == ["Kick.wav"]
    add_sound(library, "Kick new.wav")

    library.execute("BEGIN IMMEDIATE")
    with closing(sqlite3.connect(database_path(), timeout=0)) as impatient:
        impatient.row_factory = sqlite3.Row
        index_outdated(impatient)
    library.rollback()

    assert search(client, "kick") == ["Kick new.wav", "Kick.wav"]
