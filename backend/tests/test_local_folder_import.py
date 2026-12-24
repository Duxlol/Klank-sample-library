import os
import sqlite3
from pathlib import Path

import pytest

from app.ingest import local_folder
from app.ingest.audio_file import AudioFile, read_audio_file
from app.ingest.local_folder import run_import, start_import
from tests.audio import write_tone


def import_folder(database: sqlite3.Connection, folder: Path) -> sqlite3.Row:
    import_id = start_import(database, folder)
    run_import(database, import_id, should_stop=lambda: False)
    return import_row(database, import_id)


def import_row(database: sqlite3.Connection, import_id: int) -> sqlite3.Row:
    row: sqlite3.Row = database.execute(
        "SELECT * FROM imports WHERE id = ?", (import_id,)
    ).fetchone()
    return row


def column(database: sqlite3.Connection, sql: str) -> list[object]:
    return [row[0] for row in database.execute(sql)]


def test_reads_every_supported_format(database: sqlite3.Connection, tmp_path: Path) -> None:
    names = ["a.wav", "b.aif", "c.aiff", "d.flac", "e.mp3", "f.ogg", "Trummor/Å é 音.WAV"]
    for number, name in enumerate(names):
        write_tone(tmp_path / "pack" / name, 200 + 50 * number, seconds=0.5)
    (tmp_path / "pack" / "readme.txt").write_text("not audio")

    result = import_folder(database, tmp_path / "pack")

    assert (result["status"], result["files_total"], result["files_added"]) == ("finished", 7, 7)
    rows = database.execute("SELECT * FROM samples").fetchall()
    assert {row["filename"] for row in rows} == {Path(name).name for name in names}
    for row in rows:
        assert (row["sample_rate"], row["channels"]) == (44100, 1)
        assert row["duration_ms"] == pytest.approx(500, abs=60)


def test_identical_files_become_one_sound_with_two_places(
    database: sqlite3.Connection, tmp_path: Path
) -> None:
    write_tone(tmp_path / "pack" / "kick.wav")
    write_tone(tmp_path / "pack" / "copy" / "kick 2.wav")

    result = import_folder(database, tmp_path / "pack")

    assert (result["files_done"], result["files_added"]) == (2, 1)
    assert len(column(database, "SELECT id FROM samples")) == 1
    assert len(column(database, "SELECT id FROM sample_locations")) == 2


def test_damaged_files_are_listed_and_the_rest_is_imported(
    database: sqlite3.Connection, tmp_path: Path
) -> None:
    pack = tmp_path / "pack"
    write_tone(pack / "good.wav")
    write_tone(pack / "silent.wav", seconds=0)
    (pack / "broken.wav").write_bytes(b"this is not audio")
    (pack / "empty.mp3").touch()
    (pack / "._good.wav").write_bytes(b"Mac companion file")

    result = import_folder(database, pack)

    assert (result["status"], result["files_done"], result["files_added"]) == ("finished", 4, 1)
    failed = column(database, "SELECT filepath FROM import_failures ORDER BY filepath")
    assert failed == [str(pack / name) for name in ("broken.wav", "empty.mp3", "silent.wav")]
    assert all(column(database, "SELECT error FROM import_failures"))


def test_a_path_that_windows_cannot_open_is_explained(
    database: sqlite3.Connection, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    folder = tmp_path / "pack"
    folder.mkdir()
    long_path = folder / ("x" * 150) / f"{'y' * 150}.wav"

    def fail(path: Path) -> AudioFile:
        raise FileNotFoundError(2, "No such file or directory", str(path))

    monkeypatch.setattr(local_folder, "find_audio_files", lambda _: ([long_path], []))
    monkeypatch.setattr(local_folder, "read_audio_file", fail)

    import_folder(database, folder)

    [error] = column(database, "SELECT error FROM import_failures")
    assert str(error).startswith("The path is longer than 259 characters.")


def test_a_repaired_file_leaves_the_failure_list(
    database: sqlite3.Connection, tmp_path: Path
) -> None:
    kick = tmp_path / "pack" / "kick.wav"
    kick.parent.mkdir()
    kick.write_bytes(b"half a download")
    import_folder(database, kick.parent)

    write_tone(kick)
    result = import_folder(database, kick.parent)

    assert result["files_added"] == 1
    assert column(database, "SELECT error FROM import_failures") == []


def test_a_stopped_import_continues_without_reading_finished_files_again(
    database: sqlite3.Connection, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    pack = tmp_path / "pack"
    for number in range(6):
        write_tone(pack / f"{number}.wav", 200 + 50 * number)
    read: list[str] = []

    def remember(path: Path) -> AudioFile:
        read.append(path.name)
        return read_audio_file(path)

    monkeypatch.setattr(local_folder, "read_audio_file", remember)
    monkeypatch.setattr(local_folder, "BATCH_SIZE", 2)

    import_id = start_import(database, pack)
    run_import(database, import_id, should_stop=lambda: len(read) == 3)
    stopped = import_row(database, import_id)
    assert (stopped["status"], stopped["files_done"]) == ("stopped", 3)

    finished = import_folder(database, pack)

    assert finished["id"] == import_id
    assert (finished["status"], finished["files_done"]) == ("finished", 6)
    assert sorted(read) == [f"{number}.wav" for number in range(6)]


def test_an_edited_file_points_to_its_new_audio(
    database: sqlite3.Connection, tmp_path: Path
) -> None:
    kick = write_tone(tmp_path / "pack" / "kick.wav", 100)
    import_folder(database, kick.parent)

    write_tone(kick, 200)
    os.utime(kick, ns=(0, 0))
    import_folder(database, kick.parent)

    assert column(database, "SELECT sample_id FROM sample_locations") == [2]


def test_a_removed_file_is_marked_missing_until_it_returns(
    database: sqlite3.Connection, tmp_path: Path
) -> None:
    pack, moved = tmp_path / "pack", tmp_path / "moved.wav"
    write_tone(pack / "stays.wav", 100)
    write_tone(tmp_path / "pack two" / "other folder.wav", 300)
    kick = write_tone(pack / "kick.wav", 200)
    import_folder(database, pack)
    import_folder(database, tmp_path / "pack two")
    missing = "SELECT filepath FROM sample_locations WHERE is_missing"

    kick.rename(moved)
    import_folder(database, pack)
    assert column(database, missing) == [str(kick)]

    moved.rename(kick)
    import_folder(database, pack)
    assert column(database, missing) == []


def test_a_folder_that_is_gone_fails_without_marking_its_sounds_missing(
    database: sqlite3.Connection, tmp_path: Path
) -> None:
    pack = tmp_path / "pack"
    write_tone(pack / "kick.wav")
    import_folder(database, pack)

    pack.rename(tmp_path / "unplugged")
    result = import_folder(database, pack)

    assert (result["status"], bool(result["error"])) == ("failed", True)
    assert column(database, "SELECT is_missing FROM sample_locations") == [0]


def test_a_moved_folder_is_found_again_at_its_new_place(
    database: sqlite3.Connection, tmp_path: Path
) -> None:
    pack, moved = tmp_path / "pack", tmp_path / "moved"
    write_tone(pack / "kick.wav")
    import_folder(database, pack)

    pack.rename(moved)
    result = import_folder(database, moved)

    assert result["files_added"] == 0
    assert column(database, "SELECT filepath FROM sample_locations WHERE NOT is_missing") == [
        str(moved / "kick.wav")
    ]


def test_import_never_changes_the_original_files(
    database: sqlite3.Connection, tmp_path: Path
) -> None:
    kick = write_tone(tmp_path / "pack" / "kick.wav")
    before = (kick.read_bytes(), kick.stat().st_mtime_ns)

    import_folder(database, kick.parent)

    assert (kick.read_bytes(), kick.stat().st_mtime_ns) == before
    assert os.listdir(kick.parent) == ["kick.wav"]  # noqa: PTH208
