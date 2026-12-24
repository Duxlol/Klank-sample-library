import sqlite3
from collections.abc import Iterator
from contextlib import closing
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.db.database import connect
from app.db.samples import search_samples
from app.search.filters import Filters
from app.settings import database_path


@pytest.fixture
def library(client: TestClient) -> Iterator[sqlite3.Connection]:
    """The database that the client's API reads."""
    with closing(connect(database_path())) as connection:
        yield connection


def add_sound(
    library: sqlite3.Connection,
    name: str,
    *,
    tags: tuple[str, ...] = (),
    licenses: tuple[str, ...] = (),
    corrections: dict[str, str | None] | None = None,
    **analysis: str | float,
) -> None:
    with library:
        sample_id = library.execute(
            "INSERT INTO samples (sha256, filename, duration_ms, file_size) VALUES (?, ?, 500, 1)",
            (name.ljust(64, "0"), name),
        ).lastrowid
        library.execute(
            "INSERT INTO sample_locations (sample_id, filepath) VALUES (?, ?)", (sample_id, name)
        )
        if analysis:
            columns = ", ".join(analysis)
            marks = ", ".join("?" * len(analysis))
            library.execute(
                f"INSERT INTO analysis (sample_id, analysis_version, {columns})"  # noqa: S608
                f" VALUES (?, '1', {marks})",
                (sample_id, *analysis.values()),
            )
        for field, value in (corrections or {}).items():
            library.execute(
                "INSERT INTO user_overrides VALUES (?, ?, ?)", (sample_id, field, value)
            )
        for tag in tags:
            library.execute("INSERT OR IGNORE INTO tags (name) VALUES (?)", (tag,))
            for origin in ("source", "filename"):
                library.execute(
                    "INSERT INTO sample_tags SELECT ?, id, ? FROM tags WHERE name = ?",
                    (sample_id, origin, tag),
                )
        for license_id in licenses:
            source_id = library.execute(
                "INSERT INTO sources (kind, license_id) VALUES ('test', ?)", (license_id,)
            ).lastrowid
            library.execute("INSERT INTO sample_sources VALUES (?, ?)", (sample_id, source_id))


@pytest.fixture
def sounds(library: sqlite3.Connection) -> None:
    add_sound(
        library,
        "kick",
        category="Drums",
        sub_category="Kick",
        sample_type="one_shot",
        tags=("dusty", "short"),
        licenses=("CC0-1.0",),
    )
    add_sound(
        library,
        "beat",
        category="Drums",
        sub_category="Full Loop",
        sample_type="loop",
        bpm=92,
        tags=("dusty",),
        licenses=("CC0-1.0", "CC-BY-4.0"),
    )
    add_sound(
        library,
        "bassline",
        category="Bass",
        sub_category="Synth Bass",
        sample_type="loop",
        bpm=140,
        key_root="A",
        key_mode="minor",
    )
    add_sound(library, "plain")


def found(client: TestClient, query: str) -> list[str]:
    page = client.get(f"/api/samples?{query}").json()
    names = [item["filename"] for item in page["items"]]
    assert page["total"] == len(names)
    return names


@pytest.mark.usefixtures("sounds")
@pytest.mark.parametrize(
    ("query", "names"),
    [
        ("", ["bassline", "beat", "kick", "plain"]),
        ("category=Drums", ["beat", "kick"]),
        ("category=Drums&category=Bass", ["bassline", "beat", "kick"]),
        ("category=Drums&sample_type=loop", ["beat"]),
        ("sub_category=Kick&sub_category=Synth Bass", ["bassline", "kick"]),
        ("sample_type=unknown", ["plain"]),
        ("bpm_min=92", ["bassline", "beat"]),
        ("bpm_min=90&bpm_max=100", ["beat"]),
        ("bpm_max=500", ["bassline", "beat"]),
        ("key=A minor", ["bassline"]),
        ("key=A major", []),
        ("tags=dusty", ["beat", "kick"]),
        ("tags=DUSTY&tags=short", ["beat", "kick"]),
        ("license=CC-BY-4.0", ["beat"]),
        ("license=unknown", ["bassline", "plain"]),
        ("license=unknown&license=CC-BY-4.0", ["bassline", "beat", "plain"]),
        ("q=b&sample_type=loop&category=Bass", ["bassline"]),
    ],
)
def test_filters(client: TestClient, query: str, names: list[str]) -> None:
    assert found(client, query) == names


@pytest.mark.parametrize(
    "query",
    ["key=H minor", "key=A", "bpm_min=0", "bpm_max=fast", "sample_type=riff", "limit=0"],
)
def test_wrong_values_are_refused(client: TestClient, query: str) -> None:
    for address in ("", "/counts", "/tag-counts"):
        if query != "limit=0" or not address:
            assert client.get(f"/api/samples{address}?{query}").status_code == 422


def test_corrections_win_over_the_analysis(client: TestClient, library: sqlite3.Connection) -> None:
    add_sound(
        library,
        "organ",
        category="Brass/Wind",
        sample_type="loop",
        bpm=120,
        corrections={"category": "Keys", "bpm": None},
    )
    add_sound(library, "not analyzed", corrections={"category": "Keys", "bpm": "87.5"})

    assert found(client, "category=Keys") == ["not analyzed", "organ"]
    assert found(client, "category=Brass/Wind") == []
    assert found(client, "bpm_min=1") == ["not analyzed"]
    loose, organ = client.get("/api/samples").json()["items"]
    assert (organ["category"], organ["bpm"], organ["sample_type"]) == ("Keys", None, "loop")
    assert (loose["category"], loose["bpm"], loose["sample_type"]) == ("Keys", 87.5, "unknown")


def counted(options: list[dict[str, Any]]) -> dict[str, int]:
    return {option["value"]: option["count"] for option in options}


@pytest.mark.usefixtures("sounds")
def test_counts_ignore_their_own_filter(client: TestClient) -> None:
    counts = client.get("/api/samples/counts?category=Drums&sample_type=loop").json()

    assert counted(counts["category"]) == {"Bass": 1, "Drums": 1}
    assert counted(counts["category"][1]["sub_categories"]) == {"Full Loop": 1}
    assert counted(counts["sample_type"]) == {"loop": 1, "one_shot": 1}
    assert counts["key"] == []
    assert counted(counts["license"]) == {"CC-BY-4.0": 1, "CC0-1.0": 1}


@pytest.mark.usefixtures("sounds")
def test_counts_without_filters(client: TestClient) -> None:
    counts = client.get("/api/samples/counts").json()

    assert counted(counts["category"]) == {"Bass": 1, "Drums": 2}
    assert counted(counts["sample_type"]) == {"loop": 2, "one_shot": 1, "unknown": 1}
    assert counted(counts["key"]) == {"A minor": 1}
    assert counted(counts["license"]) == {"CC-BY-4.0": 1, "CC0-1.0": 2, "unknown": 2}


@pytest.mark.usefixtures("sounds")
def test_tag_counts_count_each_sound_once(client: TestClient) -> None:
    everything = client.get("/api/samples/tag-counts").json()
    loops = client.get("/api/samples/tag-counts?sample_type=loop&tags=short").json()

    assert everything == [{"value": "dusty", "count": 2}, {"value": "short", "count": 1}]
    assert loops == [{"value": "dusty", "count": 1}]


def test_the_unfiltered_list_is_not_sorted_each_time(library: sqlite3.Connection) -> None:
    statements: list[str] = []
    library.set_trace_callback(statements.append)
    search_samples(library, Filters(), limit=100, offset=0)
    library.set_trace_callback(None)

    plan = [row["detail"] for row in library.execute(f"EXPLAIN QUERY PLAN {statements[0]}")]
    assert not any("TEMP B-TREE" in step for step in plan)
