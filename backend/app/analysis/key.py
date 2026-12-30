"""Finds the musical key from the notes in a sound and the opinion of an AI model."""

from dataclasses import dataclass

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
# How much the model's opinion and the fit of the notes count, learned from about 1,000 loops whose
# key was given by experts or their uploader. The model is too sure of itself, so it counts less
# than fully.
OPINION_WEIGHT = 0.706
FIT_WEIGHT = 2.838
MIN_CONFIDENCE = 0.3


@dataclass(frozen=True)
class Heard:
    """What `NoteModel.hear` and `KeyModel.judge` return."""

    notes: Vectors
    opinion: Vectors


def find_key(sound: Heard) -> Key | None:
    """The result has no mode for a lone note."""
    notes = sound.notes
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
    keys = [(root, mode) for root in PITCHES for mode in PROFILES]
    fits = np.array(
        [
            np.corrcoef(pitches, np.roll(PROFILES[mode], PITCHES.index(root)))[0, 1]
            for root, mode in keys
        ]
    )
    scores = OPINION_WEIGHT * sound.opinion + FIT_WEIGHT * fits
    chances = np.exp(scores - scores.max())
    chances /= chances.sum()
    best = int(chances.argmax())
    confidence = float(chances[best])
    return Key(*keys[best], confidence) if confidence >= MIN_CONFIDENCE else None
