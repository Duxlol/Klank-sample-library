import sqlite3
from pathlib import Path
from typing import Any

import numpy as np
import pytest
from fastapi.testclient import TestClient

from app.analysis.classify import Vectors
from app.analysis.model_files import MODEL_ID
from app.search import descriptions
from app.search.descriptions import DescriptionReader, ModelMissingError
from app.search.similar import VECTOR_LENGTH
from tests.library import add_sound


def vector(angle: float) -> Vectors:
    """Vectors with close angles are alike."""
    result = np.zeros(VECTOR_LENGTH, dtype=np.float32)
    result[:2] = np.cos(np.radians(angle)), np.sin(np.radians(angle))
    return result


def save_vector(
    library: sqlite3.Connection, sample_id: int, angle: float, model: str = MODEL_ID
) -> None:
    with library:
        library.execute(
            "INSERT OR REPLACE INTO embeddings VALUES (?, ?, ?)",
            (sample_id, model, vector(angle).astype("<f4").tobytes()),
        )


@pytest.fixture
def snare(library: sqlite3.Connection) -> int:
    snare = add_sound(library, "snare", category="Drums")
    for name, category, angle in (
        ("far", "Drums", 170),
        ("near", "FX", 5),
        ("middle", "Drums", 60),
    ):
        save_vector(library, add_sound(library, name, category=category), angle)
    save_vector(library, snare, 0)
    add_sound(library, "new", category="Drums")
    return snare


def names(page: dict[str, Any]) -> list[str]:
    return [item["filename"] for item in page["items"]]


def test_the_most_alike_come_first(client: TestClient, snare: int) -> None:
    page = client.get(f"/api/samples/{snare}/similar").json()

    assert names(page) == ["near", "middle", "far"]
    assert (page["total"], page["not_analyzed"]) == (3, 1)


def test_filters_apply_before_the_page_is_cut(client: TestClient, snare: int) -> None:
    url = f"/api/samples/{snare}/similar?category=Drums&limit=1"

    assert names(client.get(url).json()) == ["middle"]
    assert names(client.get(f"{url}&offset=1").json()) == ["far"]
    assert names(client.get(f"/api/samples/{snare}/similar?q=far").json()) == ["far"]


def test_new_and_changed_vectors_are_used(
    client: TestClient, library: sqlite3.Connection, snare: int
) -> None:
    client.get(f"/api/samples/{snare}/similar")
    ids = {row["filename"]: row["id"] for row in library.execute("SELECT * FROM samples")}

    save_vector(library, ids["new"], 1)
    save_vector(library, ids["near"], 100)
    assert names(client.get(f"/api/samples/{snare}/similar").json()) == [
        "new",
        "middle",
        "near",
        "far",
    ]


def test_vectors_of_another_model_are_not_compared(
    client: TestClient, library: sqlite3.Connection, snare: int
) -> None:
    save_vector(library, add_sound(library, "other model"), 1, model="another/model")

    page = client.get(f"/api/samples/{snare}/similar").json()

    assert "other model" not in names(page)
    assert page["not_analyzed"] == 2


def test_a_sound_without_a_vector(client: TestClient, library: sqlite3.Connection) -> None:
    sound = add_sound(library, "new")

    assert client.get(f"/api/samples/{sound}/similar").status_code == 409
    assert client.get("/api/samples/99/similar").status_code == 404


class StandInModel:
    def __init__(self) -> None:
        self.texts: list[str] = []

    def embed_texts(self, texts: list[str]) -> Vectors:
        self.texts += texts
        return np.stack([vector({"dusty": 170, "bright": 5}[text]) for text in texts])


@pytest.mark.usefixtures("snare")
def test_search_by_description(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    model = StandInModel()
    monkeypatch.setattr(DescriptionReader, "_load", lambda _: model)
    url = "/api/samples/by-description"

    dusty = client.get(url, params={"description": " dusty "}).json()
    bright_drums = client.get(url, params={"description": "bright", "category": "Drums"}).json()
    client.get(url, params={"description": "dusty", "offset": 1})

    assert names(dusty) == ["far", "middle", "near", "snare"]
    assert names(bright_drums) == ["snare", "middle", "far"]
    assert bright_drums["not_analyzed"] == 1
    assert model.texts == ["dusty", "bright"]


def test_description_without_the_model(client: TestClient) -> None:
    response = client.get("/api/samples/by-description?description=dusty")

    assert response.status_code == 503
    assert client.get("/api/samples/by-description?description=%20").status_code == 422


def test_only_the_latest_descriptions_are_remembered(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    model = StandInModel()
    monkeypatch.setattr(DescriptionReader, "_load", lambda _: model)
    monkeypatch.setattr(descriptions, "REMEMBERED_DESCRIPTIONS", 1)
    reader = DescriptionReader(tmp_path)

    for text in ("dusty", "bright", "bright", "dusty"):
        reader.read(text)

    assert model.texts == ["dusty", "bright", "dusty"]


def test_a_half_downloaded_model_counts_as_missing(tmp_path: Path) -> None:
    (tmp_path / "tokenizer.json").write_text("{}")

    with pytest.raises(ModelMissingError):
        DescriptionReader(tmp_path).read("dusty")
