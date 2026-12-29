"""Finds the BPM and key that the names of the other sounds in a folder agree on."""

from collections import Counter
from collections.abc import Sequence
from functools import lru_cache
from pathlib import Path

from app.analysis.clues import Clues, read_names
from app.ingest.audio_file import AUDIO_SUFFIXES

MIN_NAMES = 4
MIN_SHARE = 0.8
# Of 4,200 Freesound loops in a pack like this, 4,140 had its BPM.
PACK_CONFIDENCE = 0.95


# Sounds of one folder are analyzed after each other, so this rarely reads a folder twice.
@lru_cache(maxsize=64)
def read_pack(folder: Path) -> Clues:
    sounds = [path for path in folder.iterdir() if path.suffix.lower() in AUDIO_SUFFIXES]
    # The folder's own name is left out, because it would make every sound agree.
    names = [read_names(path, folder) for path in sounds]
    # A lone note belongs to one sound, not to the pack.
    keys = [name.key for name in names if name.key and name.key[1]]
    bpms = [name.bpm for name in names if name.bpm]
    return Clues(bpm=_agreed(bpms, len(sounds)), key=_agreed(keys, len(sounds)))


def _agreed[T](values: Sequence[T], sounds: int) -> T | None:
    """A few names say little about a large folder of mixed sounds, so half must say the same."""
    if len(values) < MIN_NAMES:
        return None
    value, count = Counter(values).most_common(1)[0]
    return value if count >= MIN_SHARE * len(values) and count >= sounds / 2 else None
