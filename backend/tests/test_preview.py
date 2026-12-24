import os
from pathlib import Path

import pytest
import soundfile

from app import preview
from app.ingest.audio_file import UnreadableAudioError
from app.preview import playable_file
from tests.audio import write_tone


@pytest.mark.parametrize(
    ("name", "media_type"),
    [
        ("a.wav", "audio/wav"),
        ("a.flac", "audio/flac"),
        ("a.mp3", "audio/mpeg"),
        ("a.ogg", "audio/ogg"),
    ],
)
def test_playable_formats_use_the_original(tmp_path: Path, name: str, media_type: str) -> None:
    original = write_tone(tmp_path / name)

    assert playable_file(original, "a", tmp_path / "cache") == (original, media_type)
    assert not (tmp_path / "cache").exists()


def test_aiff_gets_a_wav_copy_of_the_same_length(tmp_path: Path) -> None:
    original = write_tone(tmp_path / "loop.aif", seconds=2)

    copy, media_type = playable_file(original, "a", tmp_path / "cache")

    assert (copy, media_type) == (tmp_path / "cache" / "a.wav", "audio/wav")
    assert soundfile.info(copy).format == "WAV"
    assert soundfile.info(copy).frames == soundfile.info(original).frames


def test_a_wav_with_an_unusual_encoding_is_copied(tmp_path: Path) -> None:
    samples, rate = soundfile.read(write_tone(tmp_path / "tone.wav"))
    soundfile.write(tmp_path / "old.wav", samples, rate, "IMA_ADPCM")

    copy, _ = playable_file(tmp_path / "old.wav", "a", tmp_path / "cache")

    assert soundfile.info(copy).subtype == "PCM_16"


def test_the_contents_decide_and_not_the_extension(tmp_path: Path) -> None:
    write_tone(tmp_path / "really.mp3").rename(tmp_path / "named.wav")

    assert playable_file(tmp_path / "named.wav", "a", tmp_path)[1] == "audio/mpeg"


def test_the_least_recently_played_copies_are_removed_first(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    original, cache = write_tone(tmp_path / "loop.aif"), tmp_path / "cache"
    for age, name in enumerate(["new", "older", "oldest"]):
        copy, _ = playable_file(original, name, cache)
        os.utime(copy, (1000 - age, 1000 - age))
    playable_file(original, "oldest", cache)
    monkeypatch.setattr(preview, "CACHE_LIMIT_BYTES", 3 * copy.stat().st_size)

    playable_file(original, "added", cache)

    assert {path.stem for path in cache.iterdir()} == {"added", "oldest", "new"}


def test_unreadable_audio_is_reported(tmp_path: Path) -> None:
    (tmp_path / "broken.aif").write_bytes(b"not audio")

    with pytest.raises(UnreadableAudioError):
        playable_file(tmp_path / "broken.aif", "a", tmp_path / "cache")
