"""Reads the tempo that ACID, FL Studio and other programs save inside WAV loops."""

import struct
from pathlib import Path

ONE_SHOT_FLAG = 1


def read_wav_tempo(path: Path) -> float | None:
    with path.open("rb") as file:
        header = file.read(12)
        if header[:4] != b"RIFF" or header[8:] != b"WAVE":
            return None
        while len(chunk := file.read(8)) == 8:
            name, size = struct.unpack("<4sI", chunk)
            if name == b"acid":
                return _parse_acid(file.read(24))
            # Chunks are padded to an even length.
            file.seek(size + size % 2, 1)
    return None


def _parse_acid(data: bytes) -> float | None:
    if len(data) < 24:
        return None
    flags, beats, tempo = struct.unpack("<I8xI4xf", data)
    # Programs fill in a default tempo for one-shots, which means nothing.
    if flags & ONE_SHOT_FLAG or beats == 0:
        return None
    return float(tempo)
