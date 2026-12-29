from itertools import groupby

import numpy as np
import pytest

from app.analysis.audio import Audio
from app.analysis.taxonomy import TAXONOMY
from tools import made_sounds
from tools.made_sounds import MAX_SECONDS, RATE


@pytest.fixture(scope="module")
def sounds() -> dict[str, list[Audio]]:
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(made_sounds, "PER_KIND", 4)
        made = list(made_sounds.made_sounds())
    for (category, kind), _ in made:
        assert kind in TAXONOMY[category]
    return {
        str(kind): [audio for _, audio in group]
        for (_, kind), group in groupby(made, key=lambda sound: sound[0])
    }


def brightness(samples: np.ndarray) -> float:
    power = np.abs(np.fft.rfft(samples)) ** 2
    return float(np.average(np.fft.rfftfreq(len(samples), 1 / RATE), weights=power))


def test_every_sound_is_usable_and_different(sounds: dict[str, list[Audio]]) -> None:
    for made in sounds.values():
        assert len({audio.channels.tobytes() for audio in made}) == 4
        for audio in made:
            assert np.isfinite(audio.channels).all()
            assert 0.2 < np.abs(audio.channels).max() < 1
            assert 0.1 < audio.seconds < MAX_SECONDS + 2


def test_sounds_are_like_their_kind(sounds: dict[str, list[Audio]]) -> None:
    assert all(brightness(audio.mono) < 300 for audio in sounds["808/Sub"])
    for kind, rises in (("Riser", True), ("Sweep", False)):
        for audio in sounds[kind]:
            first, *_, last = np.array_split(audio.mono, 3)
            assert (brightness(last) > brightness(first)) == rises


def test_the_same_sounds_are_made_every_time(
    sounds: dict[str, list[Audio]], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(made_sounds, "PER_KIND", 1)
    _, first = next(made_sounds.made_sounds())
    assert np.array_equal(first.channels, sounds["808/Sub"][0].channels)
