"""Makes small sound files for the tests."""

from pathlib import Path

import numpy as np
import soundfile


def write_tone(path: Path, frequency: float = 440, seconds: float = 0.1) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    time = np.arange(int(44100 * seconds)) / 44100
    audio_format = "AIFF" if path.suffix.lower() in {".aif", ".aiff"} else None
    samples = 0.5 * np.sin(2 * np.pi * frequency * time)
    soundfile.write(path, samples, 44100, format=audio_format)
    return path
