import sqlite3

from fastapi.testclient import TestClient

from tests.library import add_sound


def drag(client: TestClient, sample_id: int) -> None:
    assert client.post(f"/api/samples/{sample_id}/drags").status_code == 204


def recent(client: TestClient, query: str = "") -> tuple[int, list[str]]:
    page = client.get(f"/api/samples?recently_used=true&{query}").json()
    return page["total"], [item["filename"] for item in page["items"]]


def test_the_sound_dragged_last_comes_first(
    client: TestClient, library: sqlite3.Connection
) -> None:
    kick = add_sound(library, "kick.wav", category="Drums")
    organ = add_sound(library, "organ.wav")
    add_sound(library, "never used.wav")
    assert recent(client) == (0, [])

    for sample_id in (kick, organ, kick):
        drag(client, sample_id)

    assert recent(client) == (2, ["kick.wav", "organ.wav"])
    drag(client, organ)
    assert recent(client) == (2, ["organ.wav", "kick.wav"])
    assert recent(client, "limit=1&offset=1") == (2, ["kick.wav"])
    assert recent(client, "category=Drums") == (1, ["kick.wav"])


def test_a_sound_that_is_not_in_the_library_is_refused(client: TestClient) -> None:
    assert client.post("/api/samples/99/drags").status_code == 404
