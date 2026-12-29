import sqlite3
from typing import Any

import pytest
from fastapi.testclient import TestClient

from tests.library import add_sound


@pytest.fixture
def organ(library: sqlite3.Connection) -> int:
    return add_sound(
        library,
        "organ.wav",
        category="Vocals",
        sub_category="Chop",
        sample_type="loop",
        bpm=120,
        key_root="A",
        key_mode="minor",
        tags=("church", "warm"),
    )


def correct(client: TestClient, sample_id: int, **changes: object) -> dict[str, Any]:
    response = client.patch(f"/api/samples/{sample_id}", json=changes)
    assert response.status_code == 200, response.text
    details: dict[str, Any] = response.json()
    assert client.get(f"/api/samples/{sample_id}").json() == details
    return details


def test_saves_only_what_was_sent(client: TestClient, organ: int) -> None:
    before = client.get(f"/api/samples/{organ}").json()

    after = correct(client, organ, bpm=92.5, key="C# major")

    assert before["corrected"] == []
    assert after == {**before, "bpm": 92.5, "key": "C# major", "corrected": ["bpm", "key"]}


def test_a_key_can_be_corrected_to_a_note(client: TestClient, organ: int) -> None:
    assert correct(client, organ, key="C#")["key"] == "C#"


def test_a_value_can_be_none_and_automatic_again(client: TestClient, organ: int) -> None:
    nothing = correct(client, organ, bpm=None, key=None)
    assert (nothing["bpm"], nothing["key"], nothing["corrected"]) == (None, None, ["bpm", "key"])

    automatic = correct(client, organ, automatic=["bpm"])
    assert (automatic["bpm"], automatic["key"], automatic["corrected"]) == (120, None, ["key"])


def test_a_new_category_clears_a_type_that_no_longer_fits(client: TestClient, organ: int) -> None:
    keys = correct(client, organ, category="Keys")
    assert (keys["category"], keys["sub_category"]) == ("Keys", None)

    back = correct(client, organ, automatic=["category"])
    assert (back["category"], back["sub_category"]) == ("Vocals", "Chop")

    same = correct(client, organ, category="Vocals")
    assert (same["category"], same["sub_category"]) == ("Vocals", "Chop")


def test_a_corrected_type_keeps_its_category_when_the_analysis_changes(
    client: TestClient, library: sqlite3.Connection, organ: int
) -> None:
    correct(client, organ, sub_category="Phrase", sample_type="one_shot")

    with library:
        library.execute(
            """
            INSERT OR REPLACE INTO analysis
                (sample_id, category, sub_category, sample_type, bpm, analysis_version)
            VALUES (?, 'Drums', 'Kick', 'loop', 99, '2')
            """,
            (organ,),
        )

    after = client.get(f"/api/samples/{organ}").json()
    assert (after["category"], after["sub_category"]) == ("Vocals", "Phrase")
    assert (after["sample_type"], after["bpm"]) == ("one_shot", 99)


@pytest.mark.parametrize(
    "changes",
    [
        {"category": "Trombones"},
        {"sub_category": "Kick"},
        {"category": "Keys", "sub_category": "Chop"},
        {"category": None, "sub_category": "Chop"},
        {"bpm": 0},
        {"bpm": "fast"},
        {"key": "H"},
        {"sample_type": None},
        {"add_tags": ["  "]},
        {"add_tags": ["Dusty"], "remove_tags": ["dusty"]},
        {"bpm": 90, "automatic": ["bpm"]},
        {"sub_category": "Phrase", "automatic": ["category"]},
        {"filename": "new.wav"},
    ],
)
def test_wrong_corrections_change_nothing(
    client: TestClient, organ: int, changes: dict[str, Any]
) -> None:
    before = client.get(f"/api/samples/{organ}").json()

    response = client.patch(f"/api/samples/{organ}", json={"sample_type": "one_shot", **changes})

    assert response.status_code == 422
    assert client.get(f"/api/samples/{organ}").json() == before


def test_unknown_sound(client: TestClient) -> None:
    assert client.get("/api/samples/99").status_code == 404
    assert client.patch("/api/samples/99", json={"bpm": 90}).status_code == 404


def test_tags_can_be_added_and_removed(client: TestClient, organ: int) -> None:
    changed = correct(client, organ, add_tags=[" dusty ", "WARM"], remove_tags=["Church", "nope"])

    assert changed["tags"] == ["dusty", "warm"]
    assert client.get("/api/samples?tags=church").json()["total"] == 0
    assert client.get("/api/samples?q=church").json()["total"] == 0
    assert client.get("/api/samples?q=dusty&tags=dusty").json()["total"] == 1


def test_a_removed_tag_stays_removed_until_the_user_adds_it(
    client: TestClient, library: sqlite3.Connection, organ: int
) -> None:
    correct(client, organ, remove_tags=["church"])

    with library:
        library.execute(
            """
            INSERT OR IGNORE INTO sample_tags (sample_id, tag_id, origin)
            SELECT ?, id, 'model' FROM tags ORDER BY name
            """,
            (organ,),
        )
    origins = library.execute(
        "SELECT name, origin FROM sample_tags JOIN tags ON tags.id = tag_id WHERE origin = 'model'"
    )
    assert [tuple(row) for row in origins] == [("warm", "model")]

    assert correct(client, organ, add_tags=["church"])["tags"] == ["church", "warm"]


def test_the_desktop_window_may_send_corrections(client: TestClient) -> None:
    response = client.options(
        "/api/samples/1",
        headers={"Origin": "http://tauri.localhost", "Access-Control-Request-Method": "PATCH"},
    )

    assert response.status_code == 200


def test_weak_guesses_are_unsure_until_the_user_decides(
    client: TestClient, library: sqlite3.Connection
) -> None:
    weak = add_sound(
        library,
        "weak.wav",
        category="Guitar",
        category_confidence=0.5,
        bpm=120,
        bpm_confidence=0.5,
        key_root="A",
        key_mode="minor",
        key_confidence=0.72,
    )
    strong = add_sound(library, "strong.wav", category="Guitar", category_confidence=0.9)
    unknown = add_sound(library, "unknown.wav", category_confidence=0.2)

    def unsure(sample_id: int) -> list[bool]:
        details = client.get(f"/api/samples/{sample_id}").json()
        return [details[f"{field}_unsure"] for field in ("category", "bpm", "key")]

    assert unsure(weak) == [True, True, True]
    assert unsure(strong) == unsure(unknown) == [False, False, False]

    correct(client, weak, category="Guitar", key=None)
    assert unsure(weak) == [False, True, False]
