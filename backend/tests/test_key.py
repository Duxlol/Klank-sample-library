import numpy as np
import pytest

from app.analysis.classify import Vectors
from app.analysis.key import PITCHES, find_key

CHORDS = {
    "major": [(0, 4, 7), (5, 9, 12), (7, 11, 14), (0, 4, 7)],
    "minor": [(0, 3, 7), (5, 8, 12), (7, 10, 14), (0, 3, 7)],
}
MIDDLE_C = 39  # Counted from the lowest piano key.


def heard(*moments: tuple[int, ...], sureness: float = 0.8) -> Vectors:
    """Each moment has the notes given in semitones above middle C."""
    notes = np.full((len(moments), 88), 0.05, dtype=np.float32)
    for moment, semitones in zip(notes, moments, strict=True):
        moment[[MIDDLE_C + semitone for semitone in semitones]] = sureness
    return notes


@pytest.mark.parametrize("mode", ["major", "minor"])
@pytest.mark.parametrize("root", range(12))
def test_key_of_a_chord_progression(root: int, mode: str) -> None:
    chords = [tuple(root + step for step in chord) for chord in CHORDS[mode]]
    key = find_key(heard(*chords))
    assert key is not None
    assert (key.root, key.mode) == (PITCHES[root], mode)
    assert 0.5 <= key.confidence <= 1


def test_a_repeated_bass_note_does_not_hide_the_key() -> None:
    chords = [(-24, *(9 + step for step in chord)) for chord in CHORDS["minor"]]
    key = find_key(heard(*chords))
    assert key is not None
    assert (key.root, key.mode) == ("A", "minor")


@pytest.mark.parametrize("note", [-39, -27, 0, 6, 48])
def test_a_lone_note_has_no_mode(note: int) -> None:
    key = find_key(heard((note,), (note,), ()))
    assert key is not None
    assert (key.root, key.mode) == (PITCHES[note % 12], None)
    assert key.confidence == 1


def test_two_equal_notes_are_not_a_lone_note() -> None:
    key = find_key(heard((0, 7), (0, 7)))
    assert key is None or key.mode is not None


@pytest.mark.parametrize(
    "notes",
    [
        heard((0, 4, 7), sureness=0.2),
        heard((0,), *[()] * 99),
        heard(tuple(range(12))),
        np.zeros((5, 88), dtype=np.float32),
    ],
    ids=["nothing sure", "a click in a long noise", "every pitch", "silence"],
)
def test_no_key(notes: Vectors) -> None:
    assert find_key(notes) is None
