from pathlib import Path

import pytest

from app.analysis.checked_labels import CHECKED_LABELS, agree_on, read_checked_folder
from app.analysis.taxonomy import TAXONOMY, Label


@pytest.mark.parametrize(
    ("labels", "expected"),
    [
        (["Snare drum", "Drum", "Percussion", "Music", "loud"], ("Drums", "Snare")),
        (["Bass guitar", "Guitar", "Musical instrument"], ("Bass", "Bass Guitar")),
        (["Laughter", "Human voice"], ("Vocals", "Chop")),
        (["Crash cymbal", "Hi-hat", "Cymbal"], ("Drums", None)),
        (["Speech", "Dog", "Animal"], None),
        (["Music"], None),
        ([], None),
    ],
)
def test_the_labels_of_one_sound(labels: list[str], expected: Label | None) -> None:
    assert agree_on(labels) == expected


@pytest.mark.parametrize(
    ("path", "expected"),
    [
        ("Collected Sounds/FSD50K/Snare drum/Loud [12].wav", ("Drums", "Snare")),
        ("Collected Sounds/FSD50K/Music/Loud [12].wav", None),
        ("My sounds/Snare drum/Loud.wav", None),
        ("Loud.wav", None),
    ],
)
def test_only_the_folders_of_the_collection_count(path: str, expected: Label | None) -> None:
    assert read_checked_folder(Path(path)) == expected


def test_every_label_points_to_one_real_kind() -> None:
    names = [name for names in CHECKED_LABELS.values() for name in names]
    assert len(names) == len(set(names))
    for category, sub_category in CHECKED_LABELS:
        assert sub_category is None or sub_category in TAXONOMY[category]
