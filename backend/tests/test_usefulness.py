"""The order of the list: useful sounds first, series of notes together, noises last."""

import os
import sqlite3

import pytest
from fastapi.testclient import TestClient

from app.search import usefulness
from app.search.usefulness import place_in_series
from tests.library import add_sound


def found(client: TestClient, query: str = "") -> list[str]:
    items = client.get(f"/api/samples?limit=500&{query}").json()["items"]
    return [item["filename"] for item in items]


def add_hit(
    library: sqlite3.Connection,
    name: str,
    kind: str = "Kick",
    category_confidence: float = 0.96,
    loudness: float = -20,
) -> int:
    return add_sound(
        library,
        name,
        category="Drums",
        sub_category=kind,
        sample_type="one_shot",
        category_confidence=category_confidence,
        loudness=loudness,
    )


def add_notes(library: sqlite3.Connection, instrument: str, notes: str) -> list[str]:
    names = [f"{instrument} {note}.wav" for note in notes.split()]
    for name in reversed(names):
        add_sound(library, name, category="Guitar", sample_type="one_shot")
    return names


def test_noises_come_last_and_stay_easy_to_find(
    client: TestClient, library: sqlite3.Connection
) -> None:
    dog = add_sound(library, "a dog", category="Vocals", sample_type="one_shot", tags=("Animal",))
    add_sound(library, "a door", category="FX", sub_category="Foley")
    add_sound(library, "b untagged")
    add_sound(library, "c impact", category="FX", sub_category="Impact")
    add_hit(library, "d kick")

    order = found(client)
    assert order[:3] == ["d kick", "c impact", "b untagged"]
    assert sorted(order[3:]) == ["a dog", "a door"]
    assert found(client, "q=dog") == ["a dog"]
    assert found(client, "category=FX") == ["c impact", "a door"]
    # Someone who says that it is a drum knows better than its source.
    client.patch(f"/api/samples/{dog}", json={"category": "Drums"})
    assert found(client).index("a dog") < 2


@pytest.mark.parametrize(
    "values",
    [
        {"category": "Vocals", "tags": ("Human voice", "Singing")},
        {"category": "Drums", "sample_type": "loop", "bpm": 120, "tags": ("Glass",)},
    ],
)
def test_music_with_a_noise_tag_is_not_a_noise(
    client: TestClient, library: sqlite3.Connection, values: dict[str, object]
) -> None:
    add_sound(library, "music", **values)  # type: ignore[arg-type]
    add_sound(library, "untagged")

    assert found(client) == ["music", "untagged"]


def test_short_hits_and_loops_come_before_doubtful_sounds(
    client: TestClient, library: sqlite3.Connection
) -> None:
    add_hit(library, "unsure kick", category_confidence=0.4)
    add_hit(library, "nearly silent kick", loudness=-60)
    dull = add_hit(library, "dull kick")
    add_sound(library, "loop without bpm", category="Bass", sample_type="loop")
    add_sound(library, "talking", category="Vocals", sub_category="Spoken")
    add_sound(library, "loop", category="Bass", sample_type="loop", bpm=92)
    short = add_hit(library, "short kick")
    with library:
        library.execute("UPDATE samples SET sample_rate = 16000 WHERE id = ?", (dull,))
        library.execute("UPDATE samples SET duration_ms = 60 WHERE id = ?", (short,))

    assert set(found(client)[:2]) == {"short kick", "loop"}


def test_kinds_take_turns(client: TestClient, library: sqlite3.Connection) -> None:
    for letter in "abcdefghijkl":
        add_hit(library, f"kick {letter * 3}")
    add_hit(library, "snare", "Snare")
    add_sound(library, "bass loop", category="Bass", sample_type="loop", bpm=92)

    order = found(client)
    assert {"snare", "bass loop"} < set(order[:3])
    # Not in order of name, because that would favor names that start with a number.
    assert order[3:] != sorted(order[3:])
    assert found(client) == order
    pages = [found(client, f"limit=5&offset={start}")[:5] for start in (0, 5, 10)]
    assert sum(pages, []) == order


def test_notes_of_one_instrument_stand_together_and_go_up(
    client: TestClient, library: sqlite3.Connection
) -> None:
    clean = add_notes(library, "Clean", "E2 A2 A#2 B2 C3 Dsharp3 E3 A3 C4")
    fuzz = add_notes(library, "Fuzz", "E2 G2 Bb2 B2 C3")

    assert found(client, "category=Guitar") in (clean + fuzz, fuzz + clean)
    assert found(client, "q=clean") == clean
    # In the list of everything, they take turns a few notes at a time.
    parts = (clean[:4] + fuzz[:4], fuzz[:4] + clean[:4])
    assert found(client)[:8] in parts
    assert found(client)[8:] in (clean[4:8] + fuzz[4:] + clean[8:], fuzz[4:] + clean[4:])


def test_one_doubtful_note_leaves_no_hole(client: TestClient, library: sqlite3.Connection) -> None:
    notes = add_notes(library, "Clean", "E2 F2 G2")
    with library:
        library.execute(
            "UPDATE analysis SET category_confidence = 0.4 WHERE sample_id ="
            " (SELECT id FROM samples WHERE filename = 'Clean F2.wav')"
        )

    assert found(client, "category=Guitar") == notes


@pytest.mark.parametrize(
    ("low", "high"),
    [
        ("Vc-ord-A#2-mf-2c-N.wav", "Vc-ord-C3-mf-1c-T14d.wav"),
        ("Guitar string 5 fret 9.wav", "Guitar string 5 fret 10.wav"),
        ("Bass_A1 [383549].wav", "Bass_B1 [1].wav"),
    ],
)
def test_names_of_one_series(low: str, high: str) -> None:
    (series, place), (other_series, other_place) = place_in_series(low), place_in_series(high)
    assert series == other_series != 0
    assert place < other_place


def test_names_that_say_nothing_are_in_no_series() -> None:
    assert place_in_series("12 [81474].wav")[0] == 0
    assert place_in_series("001.wav")[0] == 0


def test_a_large_library_is_not_read_again_for_every_change(
    client: TestClient, library: sqlite3.Connection, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(usefulness, "ALWAYS_CHECKED", 1)
    add_sound(library, "untagged a")
    add_sound(library, "untagged b")
    assert len(found(client)) == 2

    add_hit(library, "new kick")
    assert found(client)[2] == "new kick"
    monkeypatch.setattr(usefulness, "CHECK_SECONDS", 0)
    assert found(client)[0] == "new kick"


def test_a_folder_stays_in_order_of_name(client: TestClient, library: sqlite3.Connection) -> None:
    door, kick = (os.path.join("pack", name) for name in ("a door", "b kick"))  # noqa: PTH118
    add_sound(library, door, category="FX", sub_category="Foley")
    add_hit(library, kick)

    assert found(client, "folder=pack") == [door, kick]
    assert found(client) == [kick, door]
