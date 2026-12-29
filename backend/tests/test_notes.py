"""Checks the real model, which is part of the code."""

from typing import TYPE_CHECKING

import numpy as np
import pytest

from app.analysis.audio import Audio
from app.analysis.key import PITCHES, find_key

if TYPE_CHECKING:
    from app.analysis.notes import NoteModel

pytestmark = pytest.mark.local
RATE = 44_100


# CI leaves the model packages out, so importing this at the top would fail there.
@pytest.fixture(scope="module")
def model() -> "NoteModel":
    from app.analysis.notes import NoteModel

    return NoteModel()


def audio(samples: np.ndarray) -> Audio:
    return Audio(samples.astype(np.float32)[:, None], RATE, is_complete=True)


def tone(semitones_above_a: float, seconds: float = 1.0) -> np.ndarray:
    time = np.arange(round(RATE * seconds)) / RATE
    frequency = 110 * 2 ** (semitones_above_a / 12)
    harmonics = [np.sin(2 * np.pi * frequency * n * time) / n for n in range(1, 8)]
    wave: np.ndarray = np.sum(harmonics, axis=0) * np.exp(-3 * time) * 0.2
    return wave


def noise_hits(seconds: float) -> np.ndarray:
    time = np.arange(round(RATE * seconds)) / RATE
    noise = np.random.default_rng(0).normal(size=time.size)
    hits: np.ndarray = noise * np.exp(-(time % 0.5) * 25)
    return hits


def chords(seconds: float = 1.0) -> np.ndarray:
    minor = [(0, 3, 7), (5, 8, 12), (7, 10, 14), (0, 3, 7)]
    waves: np.ndarray = np.concatenate(
        [np.sum([tone(step, seconds) for step in chord], axis=0) for chord in minor]
    )
    return waves


@pytest.mark.parametrize("semitones", range(-21, 24, 4))
def test_the_note_of_an_808(model: "NoteModel", semitones: int) -> None:
    time = np.arange(round(RATE * 1.5)) / RATE
    # The pitch falls quickly at the start, like the hit of a kick drum.
    turns = 110 * 2 ** (semitones / 12) * time - np.exp(-30 * time)
    wave = np.tanh(3 * np.sin(2 * np.pi * turns) * np.exp(-1.5 * time))
    key = find_key(model.hear(audio(wave)))
    assert key is not None
    assert (key.root, key.mode) == (PITCHES[(9 + semitones) % 12], None)


@pytest.mark.parametrize("seconds", [0.3, 1, 3])
def test_a_chord_progression_with_drums(model: "NoteModel", seconds: float) -> None:
    wave = chords(seconds)
    key = find_key(model.hear(audio(wave + 0.1 * noise_hits(4 * seconds)[: len(wave)])))
    assert key is not None
    assert (key.root, key.mode) == ("A", "minor")


@pytest.mark.parametrize(
    "samples",
    [noise_hits(4), np.random.default_rng(0).normal(size=RATE * 2) * 0.1, np.zeros(10)],
    ids=["noise hits", "noise", "a few empty samples"],
)
def test_noise_has_no_key(model: "NoteModel", samples: np.ndarray) -> None:
    assert find_key(model.hear(audio(samples))) is None
