"""Make synth and riser sounds, which the public collection barely has."""

from pathlib import Path

import numpy as np
import soundfile

RATE = 48_000
MINOR_CHORD = [1.0, 1.189, 1.498]


def saw(pitch: np.ndarray, brightness: np.ndarray) -> np.ndarray:
    """A sawtooth whose harmonics fade out above the brightness frequency."""
    phase = 2 * np.pi * np.cumsum(pitch) / RATE
    wave = np.zeros_like(pitch)
    for harmonic in range(1, 60):
        frequency = harmonic * pitch
        level = np.exp(-frequency / brightness) * (frequency < RATE / 2) / harmonic
        wave += level * np.sin(harmonic * phase)
    return wave


def detuned_saw(pitch: np.ndarray, brightness: np.ndarray) -> np.ndarray:
    return sum(saw(pitch * detune, brightness) for detune in (0.994, 1.0, 1.006))


def clock(seconds: float) -> np.ndarray:
    return np.arange(int(seconds * RATE)) / RATE


def lead(root: float) -> np.ndarray:
    notes = [1.0, 1.189, 1.498, 1.335, 1.189, 1.782, 1.498, 1.0]
    t = clock(0.25)
    pitch = np.concatenate([np.full(t.size, root * 2 * note) for note in notes])
    volume = np.tile(np.minimum(1, t * 200) * np.exp(-t * 2), len(notes))
    return detuned_saw(pitch, np.full(pitch.size, 5000.0)) * volume


def pad(root: float) -> np.ndarray:
    t = clock(6)
    brightness = 700 + 300 * np.sin(t)
    chord = sum(detuned_saw(np.full(t.size, root * note), brightness) for note in MINOR_CHORD)
    return chord * np.minimum(1, t / 1.5) * np.minimum(1, (6 - t) / 1.5)


def pluck(root: float) -> np.ndarray:
    t = clock(1)
    brightness = 200 + 6000 * np.exp(-t * 18)
    return detuned_saw(np.full(t.size, root * 2), brightness) * np.exp(-t * 7)


def stab(root: float) -> np.ndarray:
    t = clock(0.6)
    brightness = 800 + 5000 * np.exp(-t * 8)
    chord = sum(detuned_saw(np.full(t.size, root * note), brightness) for note in MINOR_CHORD)
    return chord * np.minimum(1, (0.6 - t) / 0.3)


def riser(root: float) -> np.ndarray:
    t = clock(5)
    progress = t / 5
    tone = detuned_saw(root * 8**progress, 500 + 7000 * progress)
    noise = np.random.default_rng(int(root)).normal(size=t.size)
    return (tone + noise * progress) * progress**1.5


MAKERS = {
    ("Synth", "Lead"): lead,
    ("Synth", "Pad"): pad,
    ("Synth", "Pluck"): pluck,
    ("Synth", "Stab-Chord"): stab,
    ("FX", "Riser"): riser,
}


def generate_sounds(folder: Path) -> list[tuple[Path, tuple[str, str]]]:
    folder.mkdir(exist_ok=True)
    made = []
    for label, make in MAKERS.items():
        for root in (131, 165, 196, 247):
            path = folder / f"{label[1]} {root} Hz.wav"
            wave = make(root)
            soundfile.write(path, 0.8 * wave / np.abs(wave).max(), RATE)
            made.append((path, label))
    return made
