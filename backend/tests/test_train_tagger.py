import numpy as np
import pytest

from app.analysis.classify import Classifier, Vectors
from app.analysis.taxonomy import TAXONOMY, Label
from tools.train_tagger import DESCRIPTIONS, describe, train
from tools.training_sounds import Source, label_of


def test_every_type_has_a_description() -> None:
    expected = {
        (category, sub_category)
        for category, sub_categories in TAXONOMY.items()
        for sub_category in sub_categories or (None,)
    }
    assert set(DESCRIPTIONS) == expected


def test_sounds_teach_it_and_descriptions_fill_the_gaps() -> None:
    size = len(DESCRIPTIONS) + 1
    places = {label: np.eye(size, dtype=np.float32)[n] for n, label in enumerate(DESCRIPTIONS)}
    # Nobody could guess from the descriptions that this last direction means a guitar.
    odd = np.eye(size, dtype=np.float32)[-1]
    # Risers have no sounds at all.
    labels: list[Label] = [label for label in DESCRIPTIONS if label != ("FX", "Riser")]
    vectors: list[Vectors] = [places[label] for label in labels]
    weights = train(np.array([*vectors, odd]), [*labels, ("Guitar", None)], places)

    classifier = Classifier(weights)
    assert classifier.classify(odd).category == "Guitar"
    for label, vector in places.items():
        guess = classifier.classify(vector)
        assert (guess.category, guess.sub_category) == label


def test_several_descriptions_of_a_type_count_together() -> None:
    described = describe(lambda texts: np.full((len(texts), 4), len(texts[0]), dtype=np.float32))
    assert set(described) == set(DESCRIPTIONS)
    assert described["Vocals", "Phrase"] == pytest.approx(np.full(4, 0.5))


@pytest.mark.parametrize(
    ("title", "checked", "expected"),
    [
        ("Kick 1.wav", ["Snare drum", "Drum"], ("Drums", "Snare")),
        ("Low Tom.wav", ["Drum", "Percussion"], ("Drums", "Tom")),
        ("Kick 1.wav", ["Speech", "Animal"], None),
        ("Deep Pad.wav", ["Music"], ("Synth", "Pad")),
        ("Deep Pad.wav", [], ("Synth", "Pad")),
        ("Untitled.wav", [], None),
    ],
)
def test_which_label_a_sound_teaches(
    title: str, checked: list[str], expected: Label | None
) -> None:
    assert label_of(Source("fsd50k", "1.wav", title, "someone", [], checked)) == expected
