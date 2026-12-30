"""Checks the real model, which is part of the code."""

from typing import TYPE_CHECKING

import numpy as np
import pytest

from app.analysis.audio import Audio
from app.analysis.key import PITCHES, Heard, find_key

if TYPE_CHECKING:
    from app.analysis.notes import NoteModel

pytestmark = pytest.mark.local
RATE = 44_100
NO_OPINION = np.zeros(24, dtype=np.float32)


# CI leaves the model packages out, so importing this at the top would fail there.
@pytest.fixture(scope="module")
def model() -> "NoteModel":
    from app.analysis.notes import NoteModel

    return NoteModel()


def audio(samples: np.ndarray) -> Audio:
    return Audio(samples.astype(np.float32)[:, None], RATE, is_complete=True)


def noise_hits(seconds: float) -> np.ndarray:
    time = np.arange(round(RATE * seconds)) / RATE
    noise = np.random.default_rng(0).normal(size=time.size)
    hits: np.ndarray = noise * np.exp(-(time % 0.5) * 25)
    return hits


@pytest.mark.parametrize("semitones", range(-21, 24, 4))
def test_the_note_of_an_808(model: "NoteModel", semitones: int) -> None:
    time = np.arange(round(RATE * 1.5)) / RATE
    # The pitch falls quickly at the start, like the hit of a kick drum.
    turns = 110 * 2 ** (semitones / 12) * time - np.exp(-30 * time)
    wave = np.tanh(3 * np.sin(2 * np.pi * turns) * np.exp(-1.5 * time))
    key = find_key(Heard(model.hear(audio(wave)), NO_OPINION))
    assert key is not None
    assert (key.root, key.mode) == (PITCHES[(9 + semitones) % 12], None)


@pytest.mark.parametrize(
    "samples",
    [noise_hits(4), np.random.default_rng(0).normal(size=RATE * 2) * 0.1, np.zeros(10)],
    ids=["noise hits", "noise", "a few empty samples"],
)
def test_noise_has_no_key(model: "NoteModel", samples: np.ndarray) -> None:
    assert find_key(Heard(model.hear(audio(samples)), NO_OPINION)) is None
