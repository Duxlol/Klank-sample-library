import hashlib
from dataclasses import dataclass
from pathlib import Path

import soundfile

AUDIO_SUFFIXES = {".wav", ".aif", ".aiff", ".flac", ".mp3", ".ogg"}


class UnreadableAudioError(Exception):
    """The file could be opened, but it holds no audio we can read."""


@dataclass(frozen=True)
class AudioFile:
    path: Path
    sha256: str
    file_size: int
    modified_ns: int
    duration_ms: int
    sample_rate: int
    channels: int


def read_audio_file(path: Path) -> AudioFile:
    stat = path.stat()
    with path.open("rb") as file:
        sha256 = hashlib.file_digest(file, "sha256").hexdigest()
    try:
        info = soundfile.info(path)
    except soundfile.LibsndfileError as error:
        raise UnreadableAudioError(error.error_string) from error
    if info.frames == 0:
        raise UnreadableAudioError("The file contains no audio.")
    return AudioFile(
        path=path,
        sha256=sha256,
        file_size=stat.st_size,
        modified_ns=stat.st_mtime_ns,
        duration_ms=round(info.frames * 1000 / info.samplerate),
        sample_rate=info.samplerate,
        channels=info.channels,
    )
