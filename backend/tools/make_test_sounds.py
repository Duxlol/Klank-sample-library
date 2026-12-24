"""Makes a few sounds for trying the app. They are generated, so nobody has to be credited."""

import sys
from pathlib import Path

import numpy as np
import soundfile
from numpy.typing import NDArray

RATE = 44100
BEAT = RATE // 2  # 120 BPM

Audio = NDArray[np.float64]


def fade(seconds: float, speed: float) -> Audio:
    curve: Audio = np.exp(-speed * np.arange(int(RATE * seconds)) / RATE)
    return curve


def tone(frequency: float, seconds: float) -> Audio:
    wave: Audio = np.sin(2 * np.pi * frequency * np.arange(int(RATE * seconds)) / RATE)
    return wave


def kick() -> Audio:
    time: Audio = np.arange(int(RATE * 0.4)) / RATE
    # The pitch falls quickly from high to low.
    phase = 2 * np.pi * (50 * time + 6 * (1 - np.exp(-30 * time)))
    wave: Audio = np.sin(phase)
    return wave * fade(0.4, 9)


def noise(seconds: float, speed: float) -> Audio:
    random = np.random.default_rng(1).uniform(-1, 1, int(RATE * seconds))
    return random * fade(seconds, speed)


def hat() -> Audio:
    # Differences between neighboring samples keep only the bright part of the noise.
    return np.diff(noise(0.1, 50), prepend=0) / 2


def snare() -> Audio:
    return 0.6 * noise(0.25, 18) + 0.4 * tone(190, 0.25) * fade(0.25, 25)


def chord(frequencies: list[float], seconds: float) -> Audio:
    notes = np.sum([tone(frequency, seconds) for frequency in frequencies], axis=0)
    return notes / len(frequencies) * np.hanning(int(RATE * seconds))


def bass_note(frequency: float, seconds: float) -> Audio:
    return np.tanh(3 * tone(frequency, seconds)) * fade(seconds, 5)


def sequence(length: int, hits: list[tuple[float, Audio]]) -> Audio:
    """Place sounds on their beats. The result is exactly `length` beats long, so it loops."""
    loop = np.zeros(length * BEAT)
    for beat, sound in hits:
        start = int(beat * BEAT)
        part = sound[: len(loop) - start]
        loop[start : start + len(part)] += part
    return loop


def make_sounds() -> dict[str, Audio]:
    drums = [(beat, kick()) for beat in (0, 2, 2.5)] + [(beat, snare()) for beat in (1, 3)]
    drums += [(beat / 2, 0.4 * hat()) for beat in range(8)]
    notes = [(0, 55.0), (1, 55.0), (1.5, 65.4), (2, 49.0), (3, 58.3)]
    bass = [(beat, bass_note(frequency, 0.45)) for beat, frequency in notes]
    return {
        "Bass Loop 120bpm Am.mp3": sequence(4, bass),
        "Drum Loop 120bpm.aiff": sequence(4, drums),
        "Café Kick.wav": np.tanh(2 * kick()),
        "HiHat Closed.wav": hat(),
        "Kick Deep.wav": kick(),
        "Pad Warm Cm.ogg": chord([130.8, 155.6, 196.0], 3),
        "Snare Dusty.flac": snare(),
        "Stab Am.wav": chord([220.0, 261.6, 329.6], 1) * fade(1, 4),
        "Том 太鼓.wav": tone(110, 0.5) * fade(0.5, 8),
    }


def main(folder: Path) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    for filename, audio in make_sounds().items():
        file_format = "AIFF" if filename.endswith(".aiff") else None
        soundfile.write(
            folder / filename, 0.8 * audio / np.abs(audio).max(), RATE, format=file_format
        )


if __name__ == "__main__":
    main(Path(sys.argv[1]))
