"""Checks the real model. Downloads 620 MB into data/models the first time."""

from typing import TYPE_CHECKING

import numpy as np
import pytest

from app.analysis.audio import Audio
from app.analysis.model_files import CLAP_FILES, download_model
from app.settings import database_path

if TYPE_CHECKING:
    from app.analysis.clap import ClapModel

pytestmark = pytest.mark.local
RATE = 44_100


@pytest.fixture(scope="module")
def model() -> "ClapModel":
    # CI leaves these packages out, so importing them at the top would fail there.
    from app.analysis.clap import ClapModel

    folder = database_path().parent / "models"
    download_model(folder, CLAP_FILES, lambda done, total: None)
    return ClapModel(folder)


def tone(frequency: float, seconds: float) -> Audio:
    time = np.arange(round(RATE * seconds)) / RATE
    samples = np.sin(2 * np.pi * frequency * time).astype(np.float32)
    return Audio(samples[:, None], RATE, is_complete=True)


@pytest.mark.parametrize("seconds", [0.01, 1, 10, 12])
def test_sounds_of_any_length_get_a_vector(model: "ClapModel", seconds: float) -> None:
    vector = model.embed_audio(tone(440, seconds))
    assert vector.shape == (512,)
    assert vector.dtype == np.float32
    assert np.linalg.norm(vector) == pytest.approx(1, abs=1e-5)


def test_a_sound_is_closest_to_its_own_description(model: "ClapModel") -> None:
    texts = model.embed_texts(["a deep sub bass", "a person speaking", "a hi-hat"])
    closeness = texts @ model.embed_audio(tone(50, 2))
    assert closeness.argmax() == 0


def test_a_text_gets_the_same_vector_in_any_company(model: "ClapModel") -> None:
    alone = model.embed_texts(["a kick drum"])[0]
    together = model.embed_texts(["a much longer description of a sound", "a kick drum"])[1]
    assert np.allclose(alone, together)
