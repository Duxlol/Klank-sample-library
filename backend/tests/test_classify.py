from collections.abc import Sequence

import numpy as np
import pytest

from app.analysis.classify import PHRASINGS, Classifier, Vectors, choose
from app.analysis.taxonomy import DESCRIPTIONS, TAXONOMY, Label

LABELS = list(DESCRIPTIONS)
OWNERS = [index for index, texts in enumerate(DESCRIPTIONS.values()) for _ in texts]


def one_direction_per_label(texts: Sequence[str]) -> Vectors:
    """Stands in for the model: every type points its own way."""
    return np.repeat(np.eye(len(LABELS), dtype=np.float32)[OWNERS], len(PHRASINGS), axis=0)


def sound_like(*labels: Label) -> Vectors:
    vector = np.zeros(len(LABELS), dtype=np.float32)
    for label in labels:
        vector[LABELS.index(label)] = 1
    normalized: Vectors = vector / np.linalg.norm(vector)
    return normalized


@pytest.fixture
def classifier() -> Classifier:
    return Classifier(one_direction_per_label)


def test_a_clear_sound_gets_category_and_type(classifier: Classifier) -> None:
    guess = classifier.classify(sound_like(("Drums", "Kick")))
    assert (guess.category, guess.sub_category) == ("Drums", "Kick")
    assert guess.confidence > 0.99


def test_a_category_without_types(classifier: Classifier) -> None:
    guess = classifier.classify(sound_like(("Guitar", None)))
    assert (guess.category, guess.sub_category) == ("Guitar", None)


def test_a_sound_between_types_keeps_its_category(classifier: Classifier) -> None:
    drums = [("Drums", "Kick"), ("Drums", "Snare"), ("Drums", "Tom")]
    guess = classifier.classify(sound_like(*drums))
    assert (guess.category, guess.sub_category) == ("Drums", None)


def test_several_similar_types_outweigh_one_close_match(classifier: Classifier) -> None:
    sound = sound_like(("Guitar", None))
    sound[LABELS.index(("Synth", "Lead"))] = 0.98
    sound[LABELS.index(("Synth", "Pad"))] = 0.98
    sound /= np.linalg.norm(sound)
    guess = classifier.classify(sound)
    assert guess.category == "Synth"


def test_a_sound_like_everything_is_unknown(classifier: Classifier) -> None:
    guess = classifier.classify(sound_like(*LABELS))
    assert (guess.category, guess.sub_category) == (None, None)
    assert guess.confidence < 0.4


def test_the_closest_description_of_a_type_counts(monkeypatch: pytest.MonkeyPatch) -> None:
    texts = {("Vocals", "Spoken"): ("speech", "a whisper"), ("Keys", None): ("a piano",)}
    monkeypatch.setattr("app.analysis.classify.DESCRIPTIONS", texts)
    classifier = Classifier(lambda _: np.repeat(np.eye(3, dtype=np.float32), 3, axis=0))
    guess = classifier.classify(np.array([0, 1, 0], dtype=np.float32))
    assert (guess.category, guess.sub_category) == ("Vocals", "Spoken")
    assert guess.confidence > 0.99


def test_vocals_need_less_confidence() -> None:
    assert choose({"Vocals": {"Chop": 0.4}, "Keys": {None: 0.3}}).category == "Vocals"
    assert choose({"Vocals": {"Chop": 0.3}, "Keys": {None: 0.2}}).category is None
    assert choose({"Vocals": {"Chop": 0.3}, "Keys": {None: 0.4}}).category is None


def test_every_type_has_a_description() -> None:
    expected = {
        (category, sub_category)
        for category, sub_categories in TAXONOMY.items()
        for sub_category in sub_categories or (None,)
    }
    assert set(DESCRIPTIONS) == expected
