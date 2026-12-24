import sqlite3
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from tests.audio import write_tone
from tests.library import add_sound


@pytest.fixture
def folder(tmp_path: Path) -> Path:
    return tmp_path / "Documents" / "Sample Library for FL Studio"


@pytest.fixture
def pack(tmp_path: Path) -> Path:
    return tmp_path / "pack"


def collect(client: TestClient, name: str, *sample_ids: int) -> int:
    collection_id: int = client.post("/api/collections", json={"name": name}).json()["id"]
    for sample_id in sample_ids:
        client.put(f"/api/collections/{collection_id}/samples/{sample_id}")
    return collection_id


def copy(client: TestClient, collection_id: int, folder: Path) -> dict[str, Any]:
    response = client.post(
        "/api/fl-studio/copies", json={"collection_id": collection_id, "folder": str(folder)}
    )
    assert response.status_code == 200, response.text
    report: dict[str, Any] = response.json()
    return report


def add_file(library: sqlite3.Connection, path: Path, **analysis: Any) -> int:  # noqa: ANN401
    write_tone(path, 200 + len(str(path)))
    sample_id = add_sound(library, path.name, **analysis)
    with library:
        library.execute(
            "UPDATE sample_locations SET filepath = ? WHERE sample_id = ?", (str(path), sample_id)
        )
    return sample_id


def files(folder: Path) -> set[str]:
    return {
        str(path.relative_to(folder).as_posix()) for path in folder.rglob("*") if path.is_file()
    }


def test_copies_have_readable_names(
    client: TestClient, library: sqlite3.Connection, folder: Path, pack: Path
) -> None:
    sounds = [
        add_file(library, pack / "Dusty Loop.wav", bpm=90, key_root="A", key_mode="minor"),
        add_file(library, pack / "Beat 120bpm.wav", bpm=120, key_root="C", key_mode="major"),
        add_file(
            library,
            pack / "Slow.flac",
            bpm=87.5,
            key_root="D",
            key_mode="minor",
            key_confidence=0.7,
        ),
        add_file(library, pack / "kick.wav"),
    ]
    rainy = collect(client, "Rainy: EP?", *sounds)
    originals = {path: path.read_bytes() for path in pack.iterdir()}

    report = copy(client, rainy, folder)

    assert report == {
        "path": str(folder / "Rainy_ EP_"),
        "copied": 4,
        "already_there": 0,
        "failed": [],
    }
    assert files(folder / "Rainy_ EP_") == {
        "Dusty Loop - 90 BPM - Am.wav",
        "Beat 120bpm - Cmaj.wav",
        "Slow - 87.5 BPM.flac",
        "kick.wav",
    }
    assert {path: path.read_bytes() for path in pack.iterdir()} == originals
    copied = folder / "Rainy_ EP_" / "kick.wav"
    assert copied.read_bytes() == originals[pack / "kick.wav"]
    assert client.get("/api/fl-studio/folder").json() == {"folder": str(folder)}


def test_copying_again_adds_only_new_sounds_and_changes_nothing_else(
    client: TestClient, library: sqlite3.Connection, folder: Path, pack: Path
) -> None:
    loop = add_file(library, pack / "loop.wav", bpm=90)
    rainy = collect(client, "Rainy", loop)
    copy(client, rainy, folder)
    (folder / "Rainy" / "loop - 90 BPM.wav").write_bytes(b"edited by the user")

    client.patch(f"/api/samples/{loop}", json={"bpm": 180})
    client.patch(f"/api/collections/{rainy}", json={"name": "Sunny"})
    kick = add_file(library, pack / "kick.wav")
    client.put(f"/api/collections/{rainy}/samples/{kick}")
    report = copy(client, rainy, folder)

    assert (report["copied"], report["already_there"]) == (1, 1)
    assert files(folder) == {"Rainy/loop - 90 BPM.wav", "Rainy/kick.wav"}
    assert (folder / "Rainy" / "loop - 90 BPM.wav").read_bytes() == b"edited by the user"

    client.delete(f"/api/collections/{rainy}")
    assert files(folder) == {"Rainy/loop - 90 BPM.wav", "Rainy/kick.wav"}


def test_a_deleted_copy_comes_back_under_its_old_name(
    client: TestClient, library: sqlite3.Connection, folder: Path, pack: Path
) -> None:
    loop = add_file(library, pack / "loop.wav", bpm=90)
    rainy = collect(client, "Rainy", loop)
    copy(client, rainy, folder)
    (folder / "Rainy" / "loop - 90 BPM.wav").unlink()
    client.patch(f"/api/samples/{loop}", json={"bpm": 180})

    assert copy(client, rainy, folder)["copied"] == 1
    assert files(folder) == {"Rainy/loop - 90 BPM.wav"}


def test_other_files_and_collections_are_never_overwritten(
    client: TestClient, library: sqlite3.Connection, folder: Path, pack: Path
) -> None:
    first = add_file(library, pack / "a" / "kick.wav")
    # The test library derives a sound's hash from its name, so this one needs another name first.
    second = add_file(library, pack / "bb" / "Kick .wav")
    with library:
        library.execute("UPDATE samples SET filename = 'kick.wav' WHERE id = ?", (second,))
    (folder / "Drums").mkdir(parents=True)
    (folder / "Drums" / "kick.wav").write_bytes(b"the user's own file")
    drums = collect(client, "Drums", first, second)
    copy(client, drums, folder)

    assert files(folder) == {"Drums/kick.wav", "Drums/kick (2).wav", "Drums/kick (3).wav"}
    assert (folder / "Drums" / "kick.wav").read_bytes() == b"the user's own file"

    client.patch(f"/api/collections/{drums}", json={"name": "Old drums"})
    copy(client, collect(client, "Drums", first), folder)
    assert (folder / "Drums (2)" / "kick.wav").exists()


def test_a_missing_sound_does_not_stop_the_others(
    client: TestClient, library: sqlite3.Connection, folder: Path, pack: Path
) -> None:
    gone = add_file(library, pack / "gone.wav")
    kick = add_file(library, pack / "kick.wav")
    (pack / "gone.wav").unlink()

    report = copy(client, collect(client, "Drums", gone, kick), folder)

    assert report["copied"] == 1
    assert report["failed"] == [
        {"filename": "gone.wav", "error": "The sound's file could not be found."}
    ]


def test_long_names_are_shortened_to_what_windows_can_open(
    client: TestClient, library: sqlite3.Connection, folder: Path, pack: Path
) -> None:
    long_name = add_file(library, pack / f"{'x' * 240}.wav", bpm=90)

    copy(client, collect(client, "Drums", long_name), folder)

    [name] = files(folder)
    assert len(str(folder / name)) == 259
    assert name.endswith("x - 90 BPM.wav")


@pytest.mark.parametrize("name", ["..", "con", "..\\..\\Windows", "../up"])
def test_a_collection_name_cannot_leave_the_folder(
    client: TestClient, library: sqlite3.Connection, folder: Path, pack: Path, name: str
) -> None:
    kick = add_file(library, pack / "kick.wav")

    report = copy(client, collect(client, name, kick), folder)

    assert Path(report["path"]).resolve().parent == folder.resolve()
    assert Path(report["path"]).name.lower() != "con"


def test_wrong_requests_are_refused(client: TestClient, folder: Path) -> None:
    drums = collect(client, "Drums")
    assert client.get("/api/fl-studio/folder").json() == {"folder": None}
    for collection_id, target, status in ((99, str(folder), 404), (drums, "relative", 422)):
        response = client.post(
            "/api/fl-studio/copies", json={"collection_id": collection_id, "folder": target}
        )
        assert response.status_code == status
    folder.parent.mkdir()
    folder.write_text("a file, not a folder")
    response = client.post(
        "/api/fl-studio/copies", json={"collection_id": drums, "folder": str(folder)}
    )
    assert response.status_code == 422
