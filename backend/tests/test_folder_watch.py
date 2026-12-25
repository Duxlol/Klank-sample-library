import sqlite3
from pathlib import Path

import pytest

from app.ingest import folder_watch, local_folder
from app.ingest.audio_file import AudioFile, read_audio_file
from app.ingest.folder_watch import FolderWatch
from app.ingest.runner import ImportRunner
from tests.audio import write_tone
from tests.test_local_folder_import import column, import_folder

SOUNDS = """
    SELECT filename FROM samples JOIN sample_locations ON sample_id = samples.id
    WHERE NOT is_missing ORDER BY filename
"""


@pytest.fixture
def pack(database: sqlite3.Connection, tmp_path: Path) -> Path:
    folder = tmp_path / "pack"
    write_tone(folder / "kick.wav", 100)
    import_folder(database, folder)
    return folder


@pytest.fixture
def analyses() -> list[str]:
    return []


@pytest.fixture
def importer(tmp_path: Path) -> ImportRunner:
    return ImportRunner(tmp_path / "library.db", on_end=lambda: None)


@pytest.fixture
def watch(
    tmp_path: Path, importer: ImportRunner, analyses: list[str], monkeypatch: pytest.MonkeyPatch
) -> FolderWatch:
    monkeypatch.setattr(folder_watch, "SETTLE_SECONDS", 0)
    return FolderWatch(tmp_path / "library.db", importer, lambda: analyses.append("started"))


@pytest.fixture
def files_read(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    names: list[str] = []

    def read(path: Path) -> AudioFile:
        names.append(path.name)
        return read_audio_file(path)

    monkeypatch.setattr(local_folder, "read_audio_file", read)
    return names


def test_new_files_are_added_and_analyzed(
    database: sqlite3.Connection,
    pack: Path,
    watch: FolderWatch,
    analyses: list[str],
    files_read: list[str],
) -> None:
    watch.look()
    assert (files_read, analyses) == ([], [])

    write_tone(pack / "new" / "snare.wav", 200)
    watch.look()
    watch.look()

    assert column(database, SOUNDS) == ["kick.wav", "snare.wav"]
    assert (files_read, analyses) == (["snare.wav"], ["started"])
    row = database.execute("SELECT * FROM imports").fetchone()
    assert (row["status"], row["files_total"], row["files_done"]) == ("finished", 2, 2)
    assert row["files_added"] == 2


def test_deleted_files_become_missing_but_an_empty_or_absent_folder_changes_nothing(
    database: sqlite3.Connection, pack: Path, watch: FolderWatch, tmp_path: Path
) -> None:
    write_tone(pack / "snare.wav", 200)
    watch.look()
    (pack / "snare.wav").unlink()
    watch.look()
    assert column(database, SOUNDS) == ["kick.wav"]

    pack.rename(tmp_path / "unplugged")
    watch.look()
    pack.mkdir()
    watch.look()

    assert column(database, SOUNDS) == ["kick.wav"]
    assert column(database, "SELECT status FROM imports") == ["finished"]


def test_an_edited_file_gets_its_new_sound(
    database: sqlite3.Connection, pack: Path, watch: FolderWatch
) -> None:
    write_tone(pack / "kick.wav", 300, seconds=0.9)
    watch.look()

    assert column(
        database,
        "SELECT duration_ms FROM samples JOIN sample_locations ON sample_id = samples.id",
    ) == [900]


def test_a_file_that_is_still_being_copied_waits_for_the_next_look(
    database: sqlite3.Connection,
    pack: Path,
    watch: FolderWatch,
    files_read: list[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    copied = write_tone(pack / "copied.wav", 200)
    whole = copied.read_bytes()
    copied.write_bytes(whole[:5000])

    def copy_more(_: float) -> bool:
        copied.write_bytes(whole)
        return False

    monkeypatch.setattr(watch._closed, "wait", copy_more)
    watch.look()
    assert files_read == []

    monkeypatch.undo()
    monkeypatch.setattr(folder_watch, "SETTLE_SECONDS", 0)
    watch.look()
    assert column(database, SOUNDS) == ["copied.wav", "kick.wav"]


def test_a_file_that_another_program_holds_is_tried_again(
    database: sqlite3.Connection, pack: Path, watch: FolderWatch, monkeypatch: pytest.MonkeyPatch
) -> None:
    write_tone(pack / "held.wav", 200)

    def refuse(path: Path) -> AudioFile:
        raise PermissionError(13, "Permission denied", str(path))

    with monkeypatch.context() as patch:
        patch.setattr(local_folder, "read_audio_file", refuse)
        watch.look()
    assert column(database, "SELECT filepath FROM import_failures") == []

    watch.look()
    assert column(database, SOUNDS) == ["held.wav", "kick.wav"]


def test_a_damaged_file_is_listed_and_only_read_again_after_a_change(
    database: sqlite3.Connection, pack: Path, watch: FolderWatch, files_read: list[str]
) -> None:
    damaged = pack / "damaged.wav"
    damaged.write_bytes(b"not audio")
    watch.look()
    watch.look()
    assert files_read == ["damaged.wav"]
    assert column(database, "SELECT filepath FROM import_failures") == [str(damaged)]

    write_tone(damaged, 200)
    watch.look()
    assert column(database, "SELECT filepath FROM import_failures") == []
    assert column(database, SOUNDS) == ["damaged.wav", "kick.wav"]


@pytest.mark.parametrize("status", ["stopped", "failed", "running"])
def test_only_finished_folders_are_looked_through(
    database: sqlite3.Connection, pack: Path, watch: FolderWatch, status: str
) -> None:
    with database:
        database.execute("UPDATE imports SET status = ?", (status,))
    write_tone(pack / "snare.wav", 200)
    watch.look()

    assert column(database, SOUNDS) == ["kick.wav"]


def test_it_gives_way_to_an_import(
    database: sqlite3.Connection,
    pack: Path,
    watch: FolderWatch,
    importer: ImportRunner,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    for number in range(3):
        write_tone(pack / f"new {number}.wav", 200 + number * 100)
    read: list[str] = []

    def read_and_import(path: Path) -> AudioFile:
        read.append(path.name)
        # From here on, the user's own import runs.
        monkeypatch.setattr(importer, "is_running", lambda: True)
        return read_audio_file(path)

    monkeypatch.setattr(local_folder, "read_audio_file", read_and_import)
    watch.look()

    assert read == ["new 0.wav"]
    assert column(database, SOUNDS) == ["kick.wav", "new 0.wav"]


def test_looking_never_changes_the_files(pack: Path, watch: FolderWatch) -> None:
    write_tone(pack / "snare.wav", 200)
    before = {path: (path.read_bytes(), path.stat().st_mtime_ns) for path in pack.iterdir()}
    watch.look()

    assert {path: (path.read_bytes(), path.stat().st_mtime_ns) for path in pack.iterdir()} == before


def test_it_looks_by_itself_and_goes_on_after_an_error(
    pack: Path, watch: FolderWatch, monkeypatch: pytest.MonkeyPatch
) -> None:
    looks = 0

    def look() -> None:
        nonlocal looks
        looks += 1
        if looks == 1:
            raise sqlite3.OperationalError("database or disk is full")
        watch._closed.set()

    monkeypatch.setattr(folder_watch, "FIRST_LOOK_SECONDS", 0)
    monkeypatch.setattr(folder_watch, "PAUSE_SECONDS", 0)
    monkeypatch.setattr(watch, "look", look)
    watch.start()
    watch._thread.join(timeout=5)

    assert looks == 2
