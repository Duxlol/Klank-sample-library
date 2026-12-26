import numpy as np
import pytest

from app.analysis.classify import WEIGHTS, Classifier, Vectors, choose
from app.analysis.taxonomy import TAXONOMY, Label

LABELS: list[Label] = [
    *((category, None) for category in TAXONOMY),
    *((category, name) for category, types in TAXONOMY.items() for name in types),
]


def sound_like(*labels: Label) -> Vectors:
    vector = np.zeros(len(LABELS), dtype=np.float32)
    for label in labels:
        vector[LABELS.index(label)] = 1
    return vector


@pytest.fixture
def classifier() -> Classifier:
    """Every category and type listens to its own part of the vector."""
    weights = np.zeros((len(LABELS), len(LABELS) + 1), dtype=np.float32)
    np.fill_diagonal(weights, 10)
    return Classifier(weights)


def test_a_clear_sound_gets_category_and_type(classifier: Classifier) -> None:
    guess = classifier.classify(sound_like(("Drums", None), ("Drums", "Kick")))
    assert (guess.category, guess.sub_category) == ("Drums", "Kick")
    assert guess.confidence > 0.99


def test_a_category_without_types(classifier: Classifier) -> None:
    guess = classifier.classify(sound_like(("Guitar", None)))
    assert (guess.category, guess.sub_category) == ("Guitar", None)


def test_a_sound_between_types_keeps_its_category(classifier: Classifier) -> None:
    types = [("Drums", "Kick"), ("Drums", "Snare"), ("Drums", "Tom")]
    guess = classifier.classify(sound_like(("Drums", None), *types))
    assert (guess.category, guess.sub_category) == ("Drums", None)


def test_a_sound_like_everything_is_unknown(classifier: Classifier) -> None:
    guess = classifier.classify(sound_like(*LABELS))
    assert (guess.category, guess.sub_category) == (None, None)
    assert guess.confidence < 0.4


def test_the_starting_value_of_a_category_counts() -> None:
    weights = np.zeros((len(LABELS), 2), dtype=np.float32)
    weights[LABELS.index(("Keys", None)), -1] = 10
    assert Classifier(weights).classify(np.zeros(1, dtype=np.float32)).category == "Keys"


def test_weights_for_other_categories_are_refused() -> None:
    with pytest.raises(ValueError, match="do not belong"):
        Classifier(np.zeros((3, 513), dtype=np.float32))


def test_the_limits_decide_what_is_unsure() -> None:
    assert choose({"Vocals": {"Chop": 0.5}, "Keys": {None: 0.3}}).category == "Vocals"
    assert choose({"Vocals": {"Chop": 0.3}, "Keys": {None: 0.2}}).category is None


def test_the_weights_that_klank_comes_with_fit() -> None:
    weights = np.load(WEIGHTS)
    assert weights.shape == (len(LABELS), 513)
    assert np.isfinite(weights).all()
    shares = Classifier(weights).shares(np.zeros(512, dtype=np.float32))
    assert sum(sum(types.values()) for types in shares.values()) == pytest.approx(1)
