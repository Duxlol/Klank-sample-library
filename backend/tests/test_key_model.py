"""Checks both models behind a key. Downloads 0.5 MB into data/models the first time."""

import numpy as np
import pytest

from app.analysis.audio import Audio
from app.analysis.key import PITCHES, find_key
from app.analysis.model_files import KEY_FILE, download_model
from app.settings import model_dir

pytestmark = pytest.mark.local
RATE = 44_100
CHORDS = {
    "major": ((0, 4, 7), (5, 9, 12), (7, 11, 14)),
    "minor": ((0, 3, 7), (5, 8, 12), (7, 10, 14)),
}


def loop(root: int, mode: str, seconds: float) -> Audio:
    """Four chords with drum hits, ending on the first."""
    time = np.arange(round(RATE * seconds / 4)) / RATE
    waves = []
    for chord in (*CHORDS[mode], CHORDS[mode][0]):
        pitches = [130.81 * 2 ** ((root + step) / 12) for step in chord]
        tones = [np.sin(2 * np.pi * p * n * time) / n for p in pitches for n in range(1, 8)]
        waves.append(np.sum(tones, axis=0) * np.exp(-2 * time) * 0.1)
    wave = np.concatenate(waves)
    since_hit = np.arange(len(wave)) / RATE % 0.5
    wave += 0.1 * np.random.default_rng(0).normal(size=len(wave)) * np.exp(-25 * since_hit)
    return Audio(wave.astype(np.float32)[:, None], RATE, is_complete=True)


@pytest.mark.parametrize("seconds", [1.2, 4, 30])
@pytest.mark.parametrize(("root", "mode"), [(0, "major"), (6, "minor"), (9, "minor")])
def test_a_chord_progression(root: int, mode: str, seconds: float) -> None:
    # CI leaves the model packages out, so importing this at the top would fail there.
    from app.analysis.key_model import load_hearing

    download_model(model_dir(), (KEY_FILE,), lambda done, total: None)
    key = find_key(load_hearing(model_dir())(loop(root, mode, seconds)))
    assert key is not None
    assert (key.root, key.mode) == (PITCHES[root], mode)
    assert key.confidence > 0.5
