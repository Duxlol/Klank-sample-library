import json
import sqlite3
from hashlib import sha256
from pathlib import Path

from fastapi.testclient import TestClient

from tests.audio import write_tone
from tests.test_api import import_folder
from tests.test_local_folder_import import column
from tests.test_local_folder_import import import_folder as import_into


def record(sound: Path, **changes: str | list[str]) -> str:
    """One line as the collector writes it."""
    fields = {
        "key": "freesound:1234",
        "filepath": sound.name,
        "sha256": sha256(sound.read_bytes()).hexdigest(),
        "file_size": sound.stat().st_size,
        "title": "Big Kick",
        "author": "Zoë",
        "source_url": "https://freesound.org/s/1234",
        "license_id": "CC-BY-4.0",
        "license_url": "https://creativecommons.org/licenses/by/4.0/",
        "license_evidence": "dev_clips_info_FSD50K.json",
        "retrieved_at": "2026-12-24T12:00:00+00:00",
        "tags": ["kick", "drum"],
    }
    return json.dumps(fields | changes, ensure_ascii=False) + "\n"


def test_collected_sounds_show_their_author_and_license(client: TestClient, tmp_path: Path) -> None:
    folder = tmp_path / "Collected Sounds"
    kick = write_tone(folder / "a kick.wav", 100)
    write_tone(folder / "b mine.wav", 200)
    (folder / "sounds.jsonl").write_text(record(kick), encoding="utf-8")

    # Choosing the folder around the collection works too.
    assert import_folder(client, tmp_path)["files_failed"] == 0

    assert client.get("/api/samples/1/credits").json() == [
        {
            "title": "Big Kick",
            "author": "Zoë",
            "source_url": "https://freesound.org/s/1234",
            "license_id": "CC-BY-4.0",
        }
    ]
    assert client.get("/api/samples/2/credits").json() == []


def test_a_duplicate_keeps_every_credit_and_importing_again_adds_none(
    database: sqlite3.Connection, tmp_path: Path
) -> None:
    kick = write_tone(tmp_path / "pack" / "kick.wav")
    lines = record(kick) + record(kick, key="loops:9", author="Bo", tags=["Kick"])
    (kick.parent / "sounds.jsonl").write_text(lines, encoding="utf-8")

    for _ in range(2):
        import_into(database, kick.parent)

    assert column(database, "SELECT author FROM sources ORDER BY id") == ["Zoë", "Bo"]
    assert column(database, "SELECT kind FROM sources ORDER BY id") == ["freesound", "loops"]
    assert column(database, "SELECT count(*) FROM sample_sources") == [2]
    assert column(database, "SELECT name FROM tags ORDER BY name") == ["drum", "kick"]


def test_unreadable_lines_are_reported_and_the_rest_is_used(
    database: sqlite3.Connection, tmp_path: Path
) -> None:
    kick = write_tone(tmp_path / "pack" / "kick.wav")
    unknown = record(kick, sha256="0" * 64, author="Sound was deleted")
    (kick.parent / "sounds.jsonl").write_text(
        '{"key": "half a li\n' + unknown + record(kick), encoding="utf-8"
    )

    result = import_into(database, kick.parent)

    assert result["status"] == "finished"
    assert column(database, "SELECT author FROM sources") == ["Zoë"]
    assert column(database, "SELECT error FROM import_failures") == ["Unreadable lines: 1"]
