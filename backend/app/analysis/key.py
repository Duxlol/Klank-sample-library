"""Finds the musical key from the notes that a sound plays."""

import numpy as np

from app.analysis.classify import Vectors
from app.analysis.results import Key, Mode

PITCHES = ("C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B")
# How well each pitch fits a key, from its root upwards. Krumhansl's ratings by listeners, adjusted
# by Sha'ath (2011) for modern music.
PROFILES: dict[Mode, tuple[float, ...]] = {
    "major": (6.6, 2.0, 3.5, 2.3, 4.6, 4.0, 2.5, 5.2, 2.4, 3.7, 2.3, 3.4),
    "minor": (6.5, 2.7, 3.5, 5.4, 2.6, 3.5, 2.5, 5.2, 4.0, 2.7, 4.3, 3.2),
}

# All of these numbers were chosen on labeled sounds, see "Finding the key" in docs/decisions.md.
# The model is about this sure of a note that is really there.
HEARD = 0.3
# Notes at an average moment. Noise and most effects stay below this.
MIN_NOTES = 0.1
# When this much of what is heard is one pitch, the sound is a lone note and has no key.
LONE_NOTE = 0.7
# How fast the chance of a key grows with its fit.
CERTAINTY = 6.5
MIN_CONFIDENCE = 0.3


def find_key(notes: Vectors) -> Key | None:
    """`notes` is what `NoteModel.hear` returns. The result has no mode for a lone note."""
    heard = np.where(notes > HEARD, notes, 0).sum(axis=0)
    if heard.sum() < MIN_NOTES * len(notes):
        return None
    # The lowest piano key is an A.
    pitches = np.bincount((np.arange(heard.size) + PITCHES.index("A")) % 12, heard, minlength=12)
    share = float(pitches.max() / pitches.sum())
    if share >= LONE_NOTE:
        return Key(PITCHES[pitches.argmax()], None, share)

    # The root keeps an advantage, but a bass that repeats it does not drown out the chords.
    pitches = np.sqrt(pitches)
    keys = [(root, mode) for mode in PROFILES for root in PITCHES]
    fits = np.array(
        [
            np.corrcoef(pitches, np.roll(PROFILES[mode], PITCHES.index(root)))[0, 1]
            for root, mode in keys
        ]
    )
    chances = np.exp(CERTAINTY * fits)
    chances /= chances.sum()
    best = int(chances.argmax())
    confidence = float(chances[best])
    return Key(*keys[best], confidence) if confidence >= MIN_CONFIDENCE else None
