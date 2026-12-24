import sqlite3
from pathlib import Path
from urllib.error import URLError

import numpy as np
import pytest

from app.analysis import worker
from app.analysis.audio import Audio
from app.analysis.classify import Guess, Vectors
from app.analysis.model_files import MODEL_ID
from app.db.analysis import Progress, read_progress
from app.ingest.local_folder import run_import, start_import
from tests.audio import write_tone

VECTOR = np.arange(512, dtype=np.float32)


def tag(audio: Audio) -> tuple[Vectors, Guess]:
    return VECTOR, Guess("Synth", "Pad", 0.8)


def import_sounds(database: sqlite3.Connection, folder: Path, names: list[str]) -> None:
    for number, name in enumerate(names):
        write_tone(folder / name, 200 + 10 * number)
    run_import(database, start_import(database, folder), lambda: False)


def test_every_waiting_sound_is_analyzed_and_saved(
    database: sqlite3.Connection, tmp_path: Path
) -> None:
    import_sounds(database, tmp_path / "pack", ["Kicks/one.wav", "two.wav"])
    worker.analyze_waiting(database, tag)

    rows = database.execute(
        """
        SELECT filename, status, category, sub_category, sample_type, peak_db, loudness,
            leading_silence_ms, trailing_silence_ms
        FROM samples JOIN analysis ON sample_id = id ORDER BY filename
        """
    ).fetchall()
    assert [tuple(row)[:5] for row in rows] == [
        ("one.wav", "analyzed", "Drums", "Kick", "one_shot"),
        ("two.wav", "analyzed", "Synth", "Pad", "one_shot"),
    ]
    assert rows[0]["peak_db"] == pytest.approx(-6.02, abs=0.01)
    assert (rows[0]["leading_silence_ms"], rows[0]["trailing_silence_ms"]) == (0, 0)
    for model_id, vector in database.execute("SELECT model_id, vector FROM embeddings"):
        assert model_id == MODEL_ID
        assert np.array_equal(np.frombuffer(vector, "<f4"), VECTOR)
    assert read_progress(database) == Progress(waiting=0, analyzed=2, failed=0)


def test_a_damaged_file_does_not_stop_the_others(
    database: sqlite3.Connection, tmp_path: Path
) -> None:
    import_sounds(database, tmp_path / "pack", ["a.wav", "b.wav", "c.wav"])
    (tmp_path / "pack" / "b.wav").write_bytes(b"damaged after the import")
    worker.analyze_waiting(database, tag)
    assert read_progress(database) == Progress(waiting=0, analyzed=2, failed=1)
    failed = database.execute("SELECT filename, error FROM samples WHERE status = 'failed'")
    [(name, error)] = failed.fetchall()
    assert name == "b.wav"
    assert error


def test_stopping_loses_at_most_one_batch(
    database: sqlite3.Connection, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(worker, "BATCH_SIZE", 2)
    import_sounds(database, tmp_path / "pack", [f"{n}.wav" for n in range(5)])
    analyzed = 0

    def stop_at_the_fourth(audio: Audio) -> tuple[Vectors, Guess]:
        nonlocal analyzed
        analyzed += 1
        if analyzed == 4:
            raise KeyboardInterrupt
        return tag(audio)

    with pytest.raises(KeyboardInterrupt):
        worker.analyze_waiting(database, stop_at_the_fourth)
    assert read_progress(database) == Progress(waiting=3, analyzed=2, failed=0)
    worker.analyze_waiting(database, tag)
    assert read_progress(database) == Progress(waiting=0, analyzed=5, failed=0)


def test_a_sound_without_its_file_waits(database: sqlite3.Connection, tmp_path: Path) -> None:
    folder = tmp_path / "pack"
    import_sounds(database, folder, ["a.wav", "b.wav"])
    (folder / "a.wav").rename(tmp_path / "a.wav")
    worker.analyze_waiting(database, tag)
    assert read_progress(database) == Progress(waiting=1, analyzed=1, failed=0)
    (tmp_path / "a.wav").rename(folder / "a.wav")
    worker.analyze_waiting(database, tag)
    assert read_progress(database) == Progress(waiting=0, analyzed=2, failed=0)


def test_a_new_version_analyzes_again_and_keeps_corrections(
    database: sqlite3.Connection, tmp_path: Path
) -> None:
    import_sounds(database, tmp_path / "pack", ["a.wav"])
    worker.analyze_waiting(database, tag)
    with database:
        database.execute("INSERT INTO user_overrides VALUES (1, 'category', 'Keys')")
        database.execute("UPDATE analysis SET analysis_version = 'old', category = 'FX'")
    assert read_progress(database) == Progress(waiting=1, analyzed=0, failed=0)
    worker.analyze_waiting(database, tag)
    assert database.execute("SELECT category FROM analysis").fetchone()[0] == "Synth"
    assert database.execute("SELECT value FROM user_overrides").fetchone()[0] == "Keys"


def test_says_so_when_the_model_cannot_be_downloaded(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def no_internet(*_: object) -> None:
        raise URLError("getaddrinfo failed")

    monkeypatch.setattr(worker, "download_model", no_internet)
    with pytest.raises(worker.NoConnectionError, match="Check your internet connection"):
        worker.main(tmp_path / "library.db", tmp_path / "models")
