import numpy as np
import pytest

from app.analysis.audio import Audio
from app.analysis.key import PITCHES, find_key

RATE = 44_100
CHORDS = {
    "major": [(0, 4, 7), (5, 9, 12), (7, 11, 14), (0, 4, 7)],
    "minor": [(0, 3, 7), (5, 8, 12), (7, 10, 14), (0, 3, 7)],
}


def audio(samples: np.ndarray) -> Audio:
    return Audio(samples.astype(np.float32)[:, None], RATE, is_complete=True)


def note(semitones_above_c: int, seconds: float = 1.0) -> np.ndarray:
    time = np.arange(round(RATE * seconds)) / RATE
    frequency = 130.81 * 2 ** (semitones_above_c / 12)
    harmonics = [np.sin(2 * np.pi * frequency * n * time) / n for n in range(1, 8)]
    wave: np.ndarray = np.sum(harmonics, axis=0) * np.exp(-3 * time) * 0.2
    return wave


def chord(root: int, steps: tuple[int, ...], seconds: float = 1.0) -> np.ndarray:
    wave: np.ndarray = np.sum([note(root + step, seconds) for step in steps], axis=0)
    return wave


def drums(seconds: float) -> np.ndarray:
    time = np.arange(round(RATE * seconds)) / RATE
    since_hit = time % 0.5
    noise = np.random.default_rng(0).normal(size=time.size)
    hits: np.ndarray = (np.sin(2 * np.pi * 55 * time) + 0.5 * noise) * np.exp(-since_hit * 25)
    return hits


@pytest.mark.parametrize("mode", ["major", "minor"])
@pytest.mark.parametrize("root", [0, 3, 6, 9])
def test_key_of_a_chord_progression(root: int, mode: str) -> None:
    progression = np.concatenate([chord(root, steps) for steps in CHORDS[mode]])
    key = find_key(audio(progression))
    assert key is not None
    assert (key.root, key.mode) == (PITCHES[root], mode)
    assert 0.7 <= key.confidence <= 1


def test_key_under_drums() -> None:
    progression = np.concatenate([chord(9, steps) for steps in CHORDS["minor"]])
    key = find_key(audio(progression + 0.3 * drums(4)))
    assert key is not None
    assert (key.root, key.mode) == ("A", "minor")


def test_short_chord_stab() -> None:
    key = find_key(audio(chord(9, (0, 3, 7), seconds=0.6)))
    assert key is not None
    assert (key.root, key.mode) == ("A", "minor")


@pytest.mark.parametrize(
    "samples",
    [
        drums(4),
        np.random.default_rng(0).normal(size=RATE * 2),
        note(9, 2),
        chord(9, (0, 3, 7), seconds=0.2),
        np.zeros(RATE * 2),
    ],
    ids=["drums", "noise", "single note", "too short", "silence"],
)
def test_no_key(samples: np.ndarray) -> None:
    assert find_key(audio(samples)) is None
