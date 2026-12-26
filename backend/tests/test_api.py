import sqlite3
import threading
import time
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.ingest import local_folder
from app.ingest.audio_file import AudioFile, read_audio_file
from app.main import app
from tests.audio import write_tone
from tests.library import add_sound


def import_folder(client: TestClient, folder: Path) -> dict[str, Any]:
    response = client.post("/api/imports", json={"folder": str(folder)})
    assert response.status_code == 202
    return wait_until_done(client)


def wait_until_done(client: TestClient) -> dict[str, Any]:
    deadline = time.monotonic() + 10
    while time.monotonic() < deadline:
        latest: dict[str, Any] = client.get("/api/imports").json()[-1]
        if latest["status"] != "running":
            return latest
        time.sleep(0.01)
    raise AssertionError("The import did not end.")


class PausedImport:
    def __init__(self) -> None:
        self.reading = threading.Event()
        self.go_on = threading.Event()

    def read(self, path: Path) -> AudioFile:
        self.reading.set()
        self.go_on.wait(10)
        return read_audio_file(path)


@pytest.fixture
def paused_import(monkeypatch: pytest.MonkeyPatch) -> Iterator[PausedImport]:
    """Holds the import at its first file until `go_on` is set."""
    paused = PausedImport()
    monkeypatch.setattr(local_folder, "read_audio_file", paused.read)
    yield paused
    paused.go_on.set()


def test_import_then_browse_in_pages(client: TestClient, tmp_path: Path) -> None:
    for number, name in enumerate(["Snare.wav", "kick b.wav", "Kick A.wav"]):
        write_tone(tmp_path / "pack" / name, 200 + 50 * number)
    (tmp_path / "pack" / "broken.wav").write_bytes(b"not audio")

    result = import_folder(client, tmp_path / "pack")

    assert (result["status"], result["files_added"], result["files_failed"]) == ("finished", 3, 1)
    failures = client.get(f"/api/imports/{result['id']}/failures").json()
    assert [Path(failure["filepath"]).name for failure in failures] == ["broken.wav"]
    first = client.get("/api/samples", params={"limit": 2}).json()
    second = client.get("/api/samples", params={"limit": 2, "offset": 2}).json()
    assert first["total"] == second["total"] == 3
    names = [item["filename"] for item in first["items"] + second["items"]]
    assert sorted(names) == ["Kick A.wav", "Snare.wav", "kick b.wav"]
    assert first["items"][0]["filepath"] == str(tmp_path / "pack" / names[0])


@pytest.mark.parametrize(
    ("query", "expected"),
    [
        ("KICK", ["100%_kick.wav", "kick loop.wav"]),
        ("loop kick", ["kick loop.wav"]),
        ("%", []),
        ("100% kick", ["100%_kick.wav"]),
        ("k_c", []),
        ("' OR 1=1 --", []),
    ],
)
def test_search_by_file_name(
    client: TestClient, tmp_path: Path, query: str, expected: list[str]
) -> None:
    for number, name in enumerate(["100%_kick.wav", "kick loop.wav", "snare.wav"]):
        write_tone(tmp_path / "pack" / name, 200 + 50 * number)
    import_folder(client, tmp_path / "pack")

    found = client.get("/api/samples", params={"q": query}).json()

    assert [item["filename"] for item in found["items"]] == expected
    assert found["total"] == len(expected)


def test_audio_can_be_read_in_parts(client: TestClient, tmp_path: Path) -> None:
    kick = write_tone(tmp_path / "pack" / "kick.wav")
    import_folder(client, kick.parent)

    whole = client.get("/api/samples/1/audio")
    part = client.get("/api/samples/1/audio", headers={"Range": "bytes=10-19"})

    assert (whole.headers["content-type"], whole.content) == ("audio/wav", kick.read_bytes())
    assert (part.status_code, part.content) == (206, kick.read_bytes()[10:20])


def test_the_loudness_is_known_once_a_sound_is_analyzed(
    client: TestClient, library: sqlite3.Connection
) -> None:
    add_sound(library, "a.wav", loudness=-9.5)
    add_sound(library, "b.wav")

    items = client.get("/api/samples").json()["items"]

    assert [item["loudness"] for item in items] == [-9.5, None]


def test_aiff_is_sent_as_wav_and_has_a_waveform(client: TestClient, tmp_path: Path) -> None:
    write_tone(tmp_path / "pack" / "loop.aif")
    import_folder(client, tmp_path / "pack")

    audio = client.get("/api/samples/1/audio")
    waveform = client.get("/api/samples/1/waveform")

    assert audio.headers["content-type"] == "audio/wav"
    assert audio.content.startswith(b"RIFF")
    assert len(waveform.content) == 200


def test_a_second_copy_plays_when_the_first_is_gone(client: TestClient, tmp_path: Path) -> None:
    first = write_tone(tmp_path / "pack" / "a.wav")
    second = write_tone(tmp_path / "pack" / "b.wav")
    import_folder(client, tmp_path / "pack")

    first.unlink()
    assert client.get("/api/samples/1/audio").status_code == 200
    import_folder(client, tmp_path / "pack")
    assert client.get("/api/samples").json()["items"][0]["filepath"] == str(second)

    second.unlink()
    assert client.get("/api/samples/1/audio").status_code == 404
    import_folder(client, tmp_path / "pack")
    assert client.get("/api/samples").json()["items"][0]["is_missing"] is True


def test_a_file_damaged_after_import_is_reported(client: TestClient, tmp_path: Path) -> None:
    kick = write_tone(tmp_path / "pack" / "kick.wav")
    import_folder(client, kick.parent)
    kick.write_bytes(b"not audio")

    assert client.get("/api/samples/1/audio").status_code == 422
    assert client.get("/api/samples/1/waveform").status_code == 422


@pytest.mark.parametrize("folder", ["", "relative/folder", "/does/not/exist"])
def test_import_needs_a_real_folder(client: TestClient, folder: str) -> None:
    assert client.post("/api/imports", json={"folder": folder}).status_code == 422
    assert client.get("/api/imports").json() == []


def test_only_one_import_runs_and_it_can_be_stopped(
    client: TestClient, tmp_path: Path, paused_import: PausedImport
) -> None:
    write_tone(tmp_path / "pack" / "a.wav", 200)
    write_tone(tmp_path / "pack" / "b.wav", 300)
    folder = {"folder": str(tmp_path / "pack")}
    import_id = client.post("/api/imports", json=folder).json()["id"]

    assert paused_import.reading.wait(10)
    assert client.post("/api/imports", json=folder).status_code == 409
    assert client.post(f"/api/imports/{import_id}/stop").status_code == 202
    paused_import.go_on.set()

    stopped = wait_until_done(client)
    assert (stopped["status"], stopped["files_done"]) == ("stopped", 1)
    assert import_folder(client, tmp_path / "pack")["files_done"] == 2


def test_closing_the_app_pauses_the_import_until_the_next_start(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, paused_import: PausedImport
) -> None:
    monkeypatch.setenv("SAMPLE_LIBRARY_DATA_DIR", str(tmp_path / "data"))
    write_tone(tmp_path / "pack" / "a.wav", 200)
    write_tone(tmp_path / "pack" / "b.wav", 300)
    with TestClient(app, base_url="http://127.0.0.1") as client:
        client.post("/api/imports", json={"folder": str(tmp_path / "pack")})
        assert paused_import.reading.wait(10)
        threading.Timer(0.2, paused_import.go_on.set).start()

    with TestClient(app, base_url="http://127.0.0.1") as client:
        result = wait_until_done(client)
        assert (result["status"], result["files_done"]) == ("finished", 2)
        assert client.get("/api/samples").json()["total"] == 2


def test_other_websites_cannot_reach_the_library(client: TestClient) -> None:
    response = client.get("/api/samples", headers={"Host": "evil.example"})

    assert response.status_code == 400


@pytest.mark.parametrize(
    "path", ["samples/9/audio", "samples/9/waveform", "imports/9/failures", "imports/9/stop"]
)
def test_unknown_ids_are_not_found(client: TestClient, path: str) -> None:
    method = "POST" if path.endswith("stop") else "GET"

    assert client.request(method, f"/api/{path}").status_code == 404


def test_only_the_apps_own_window_may_read_answers(client: TestClient) -> None:
    def allowed_origin(origin: str) -> str | None:
        response = client.get("/api/samples", headers={"Origin": origin})
        return response.headers.get("access-control-allow-origin")

    assert allowed_origin("http://tauri.localhost") == "http://tauri.localhost"
    assert allowed_origin("https://evil.example") is None


def test_only_a_missing_sound_can_be_removed(client: TestClient, tmp_path: Path) -> None:
    pack = tmp_path / "pack"
    kick = write_tone(pack / "kick.wav", 100)
    write_tone(pack / "snare.wav", 200)
    import_folder(client, pack)
    client.put("/api/samples/1/favorite")
    client.patch("/api/samples/1", json={"add_tags": ["dusty"]})
    assert client.get("/api/samples?missing=true").json()["total"] == 0
    assert client.delete("/api/samples/1").status_code == 409

    kick.unlink()
    import_folder(client, pack)
    missing = client.get("/api/samples?missing=true").json()
    assert [item["filename"] for item in missing["items"]] == ["kick.wav"]

    # Back again since the last import.
    write_tone(kick, 100)
    assert client.delete("/api/samples/1").status_code == 409
    kick.unlink()

    assert client.delete("/api/samples/1").status_code == 204
    assert client.delete("/api/samples/1").status_code == 404
    left = client.get("/api/samples").json()["items"]
    assert [item["filename"] for item in left] == ["snare.wav"]
    assert client.get("/api/samples?q=dusty").json()["total"] == 0
    assert [file.name for file in pack.iterdir()] == ["snare.wav"]
