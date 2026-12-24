import sqlite3
import zipfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from tests.library import add_sound

CC_BY = "https://creativecommons.org/licenses/by/4.0/"


@pytest.fixture
def folder(tmp_path: Path) -> Path:
    folder = tmp_path / "Mina låtar"
    folder.mkdir()
    return folder


def add_credited(
    library: sqlite3.Connection, name: str, title: str, license_id: str, license_url: str = ""
) -> int:
    sample_id = add_sound(library, name, licenses=(license_id,))
    with library:
        library.execute(
            """
            UPDATE sources SET title = ?, author = 'Åsa', source_url = 'https://example.org/1',
                license_url = ?
            WHERE id = (SELECT source_id FROM sample_sources WHERE sample_id = ?)
            """,
            (title, license_url, sample_id),
        )
    return sample_id


def collect(client: TestClient, name: str, *sample_ids: int) -> str:
    collection_id = client.post("/api/collections", json={"name": name}).json()["id"]
    for sample_id in sample_ids:
        client.put(f"/api/collections/{collection_id}/samples/{sample_id}")
    return f"/api/collections/{collection_id}/credits"


def excel_text(path: Path) -> str:
    with zipfile.ZipFile(path) as book:
        return book.read("xl/sharedStrings.xml").decode()


def test_saves_what_to_credit_and_what_to_check(
    client: TestClient, library: sqlite3.Connection, folder: Path
) -> None:
    address = collect(
        client,
        "Rainy EP",
        add_credited(library, "a.wav", "Kick", "CC-BY-4.0", CC_BY),
        add_credited(library, "b.wav", "Rain", "CC0-1.0"),
        add_credited(library, "c.wav", "Choir", "CC-BY-NC-4.0"),
        add_sound(library, "mine.wav"),
    )
    add_credited(library, "other.wav", "Not in the collection", "CC-BY-4.0")

    saved = client.post(address, json={"folder": str(folder)})

    assert saved.status_code == 201, saved.text
    assert saved.json() == {
        "text_file": str(folder / "Rainy EP credits.txt"),
        "excel_file": str(folder / "Rainy EP credits.xlsx"),
        "sounds_to_check": 2,
    }
    assert (
        (folder / "Rainy EP credits.txt").read_text(encoding="utf-8")
        == f"""\
Credits for Rainy EP


Credit these. The sounds may have been edited.

"Kick" by Åsa, https://example.org/1, license CC-BY-4.0, {CC_BY}


No credit needed

"Rain" by Åsa, https://example.org/1, license CC0-1.0


Check these before you release anything. Their license is unknown or has limits.

c.wav: "Choir" by Åsa, https://example.org/1, license CC-BY-NC-4.0
mine.wav, license unknown
"""
    )
    cells = excel_text(folder / "Rainy EP credits.xlsx")
    assert all(name in cells for name in ("a.wav", "b.wav", "c.wav", "mine.wav", "Åsa"))
    assert "Not in the collection" not in cells
    assert len(list(folder.iterdir())) == 2


def test_a_sound_from_two_places_credits_both(
    client: TestClient, library: sqlite3.Connection, folder: Path
) -> None:
    address = collect(
        client, "Two", add_sound(library, "kick.wav", licenses=("CC-BY-3.0", "CC-BY-4.0"))
    )

    client.post(address, json={"folder": str(folder)})

    text = (folder / "Two credits.txt").read_text(encoding="utf-8")
    assert "CC-BY-3.0" in text
    assert "CC-BY-4.0" in text


def test_keeps_the_credit_of_a_sound_whose_file_was_edited_later(
    client: TestClient, library: sqlite3.Connection, folder: Path
) -> None:
    kick = add_credited(library, "kick.wav", "Kick", "CC-BY-4.0")
    address = collect(client, "Old song", kick)
    with library:
        library.execute("DELETE FROM sample_locations WHERE sample_id = ?", (kick,))

    client.post(address, json={"folder": str(folder)})

    assert '"Kick" by Åsa' in (folder / "Old song credits.txt").read_text(encoding="utf-8")


def test_replaces_older_files_only_when_asked(
    client: TestClient, library: sqlite3.Connection, folder: Path
) -> None:
    address = collect(client, "Song", add_sound(library, "kick.wav"))
    text_file = folder / "Song credits.txt"
    text_file.write_text("my own notes")

    assert client.post(address, json={"folder": str(folder)}).status_code == 409
    assert text_file.read_text() == "my own notes"

    replaced = client.post(address, json={"folder": str(folder), "replace": True})
    assert replaced.status_code == 201
    assert "kick.wav" in text_file.read_text()


def test_a_file_that_cannot_be_replaced_leaves_both_as_they_were(
    client: TestClient, library: sqlite3.Connection, folder: Path
) -> None:
    address = collect(client, "Song", add_sound(library, "kick.wav"))
    (folder / "Song credits.txt").write_text("last week")
    # Stands in for a file that Excel has open.
    (folder / "Song credits.xlsx").mkdir()

    response = client.post(address, json={"folder": str(folder), "replace": True})

    assert response.status_code == 400
    assert (folder / "Song credits.txt").read_text() == "last week"
    assert len(list(folder.iterdir())) == 2


def test_a_name_cannot_lead_out_of_the_folder(client: TestClient, folder: Path) -> None:
    saved = client.post(collect(client, "../AC/DC: *live*"), json={"folder": str(folder)})

    assert saved.status_code == 201, saved.text
    assert {file.name for file in folder.iterdir()} == {
        ".._AC_DC_ _live_ credits.txt",
        ".._AC_DC_ _live_ credits.xlsx",
    }


def test_refuses_unknown_collections_and_folders(client: TestClient, folder: Path) -> None:
    address = collect(client, "Song")

    assert client.post(address, json={"folder": "relative"}).status_code == 422
    assert client.post(address, json={"folder": str(folder / "gone")}).status_code == 422
    unknown = client.post("/api/collections/99/credits", json={"folder": str(folder)})
    assert unknown.status_code == 404
