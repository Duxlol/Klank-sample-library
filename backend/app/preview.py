"""Makes WAV copies of the sounds the app's window cannot play, such as AIFF."""

import threading
from pathlib import Path

import soundfile

from app.ingest.audio_file import UnreadableAudioError

CACHE_LIMIT_BYTES = 1_000_000_000
BLOCK_FRAMES = 65536

MEDIA_TYPES = {
    "WAV": "audio/wav",
    "WAVEX": "audio/wav",
    "FLAC": "audio/flac",
    "MP3": "audio/mpeg",
    "OGG": "audio/ogg",
}
PLAYABLE_WAV_ENCODINGS = {"PCM_U8", "PCM_16", "PCM_24", "PCM_32", "FLOAT"}

# Two requests for the same sound must not write the same copy at once.
_cache_lock = threading.Lock()


def playable_file(path: Path, sha256: str, cache_dir: Path) -> tuple[Path, str]:
    """Return a file the window can play and its media type: the original wherever possible."""
    try:
        # The contents decide, because the file extension can be wrong.
        info = soundfile.info(path)
        media_type = MEDIA_TYPES.get(info.format)
        if media_type and (media_type != "audio/wav" or info.subtype in PLAYABLE_WAV_ENCODINGS):
            return path, media_type
        return _cached_wav(path, cache_dir / f"{sha256}.wav"), "audio/wav"
    except soundfile.LibsndfileError as error:
        raise UnreadableAudioError(error.error_string) from error


def _cached_wav(path: Path, copy: Path) -> Path:
    with _cache_lock:
        if copy.exists():
            copy.touch()
            return copy
        copy.parent.mkdir(parents=True, exist_ok=True)
        partial = copy.with_suffix(".part")
        with (
            soundfile.SoundFile(path) as source,
            soundfile.SoundFile(
                partial, "w", source.samplerate, source.channels, "PCM_16", format="WAV"
            ) as target,
        ):
            for block in source.blocks(BLOCK_FRAMES, dtype="float32"):
                target.write(block)
        partial.replace(copy)
        _remove_oldest(copy)
        return copy


def _remove_oldest(newest: Path) -> None:
    copies = [(path, path.stat()) for path in newest.parent.glob("*.wav")]
    total = sum(stat.st_size for _, stat in copies)
    for path, stat in sorted(copies, key=lambda copy: copy[1].st_mtime_ns):
        if total <= CACHE_LIMIT_BYTES:
            return
        if path == newest:
            continue
        try:
            path.unlink()
        except PermissionError:
            # Windows does not delete a file that is playing. A later cleanup takes it.
            continue
        total -= stat.st_size
