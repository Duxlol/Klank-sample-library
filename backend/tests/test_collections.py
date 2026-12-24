import sqlite3

import pytest
from fastapi.testclient import TestClient

from tests.library import add_sound


@pytest.fixture
def sounds(library: sqlite3.Connection) -> tuple[int, int]:
    return add_sound(library, "kick.wav", category="Drums"), add_sound(library, "organ.wav")


def create(client: TestClient, name: str) -> int:
    response = client.post("/api/collections", json={"name": name})
    assert response.status_code == 201, response.text
    collection_id: int = response.json()["id"]
    return collection_id


def names(client: TestClient, query: str) -> list[str]:
    return [item["filename"] for item in client.get(f"/api/samples?{query}").json()["items"]]


def test_favorites_can_be_added_listed_and_removed(
    client: TestClient, sounds: tuple[int, int]
) -> None:
    kick, _ = sounds
    for _ in range(2):
        assert client.put(f"/api/samples/{kick}/favorite").status_code == 204

    assert names(client, "favorite=true") == ["kick.wav"]
    assert [item["is_favorite"] for item in client.get("/api/samples").json()["items"]] == [
        True,
        False,
    ]

    for _ in range(2):
        assert client.delete(f"/api/samples/{kick}/favorite").status_code == 204
    assert names(client, "favorite=true") == []


def test_an_unknown_sound_cannot_be_a_favorite(client: TestClient) -> None:
    assert client.put("/api/samples/99/favorite").status_code == 404


def test_a_collection_holds_sounds(client: TestClient, sounds: tuple[int, int]) -> None:
    kick, organ = sounds
    rainy = create(client, " Rainy EP ")
    for sample_id in (kick, kick, organ):
        assert client.put(f"/api/collections/{rainy}/samples/{sample_id}").status_code == 204

    assert client.get("/api/collections").json() == [{"id": rainy, "name": "Rainy EP", "count": 2}]
    assert client.get(f"/api/samples/{kick}").json()["collections"] == [rainy]
    assert names(client, f"collection={rainy}&category=Drums") == ["kick.wav"]

    client.delete(f"/api/collections/{rainy}/samples/{kick}")
    assert names(client, f"collection={rainy}") == ["organ.wav"]


def test_unknown_collections_and_sounds_are_refused(
    client: TestClient, sounds: tuple[int, int]
) -> None:
    rainy = create(client, "Rainy EP")

    assert client.put(f"/api/collections/{rainy}/samples/99").status_code == 404
    assert client.put(f"/api/collections/99/samples/{sounds[0]}").status_code == 404
    assert client.patch("/api/collections/99", json={"name": "New"}).status_code == 404
    assert client.delete("/api/collections/99").status_code == 404


def test_names_are_unique_whatever_their_capitals(client: TestClient) -> None:
    drums = create(client, "Drums")
    create(client, "Pads")

    assert client.post("/api/collections", json={"name": "drums"}).status_code == 409
    assert client.patch(f"/api/collections/{drums}", json={"name": "PADS"}).status_code == 409
    assert client.post("/api/collections", json={"name": "  "}).status_code == 422
    renamed = client.patch(f"/api/collections/{drums}", json={"name": "DRUMS"})
    assert renamed.json()["name"] == "DRUMS"


def test_deleting_a_collection_keeps_its_sounds(
    client: TestClient, sounds: tuple[int, int]
) -> None:
    rainy = create(client, "Rainy EP")
    client.put(f"/api/collections/{rainy}/samples/{sounds[0]}")

    assert client.delete(f"/api/collections/{rainy}").status_code == 204

    assert client.get("/api/collections").json() == []
    assert client.get("/api/samples").json()["total"] == 2


def test_the_desktop_window_may_send_these_requests(client: TestClient) -> None:
    for method in ("PUT", "DELETE"):
        response = client.options(
            "/api/samples/1/favorite",
            headers={
                "Origin": "http://tauri.localhost",
                "Access-Control-Request-Method": method,
            },
        )
        assert response.status_code == 200
