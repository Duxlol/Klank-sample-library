"""Combines a sound's names, measurements and the AI model's opinion into one result."""

from collections.abc import Callable, Sequence
from pathlib import Path

from app.analysis.audio import Audio, load_audio
from app.analysis.checked_labels import read_checked_folder
from app.analysis.classify import Guess, Vectors
from app.analysis.clues import Clues, read_clues, read_names
from app.analysis.key import find_key
from app.analysis.levels import measure_levels
from app.analysis.results import CHECKED_CONFIDENCE, NAME_CONFIDENCE, Analysis, Key, Tags
from app.analysis.rhythm import Rhythm, measure_rhythm
from app.analysis.taxonomy import Label

# Drums and effects can have a pitch, but rarely a useful key.
CATEGORIES_WITHOUT_KEY = {"Drums", "FX"}

Tagger = Callable[[Audio], tuple[Vectors, Guess]]
# The notes in a sound, as `NoteModel.hear` describes them.
Hear = Callable[[Audio], Vectors]


def analyze_sound(
    path: Path, folder: Path, tags: Sequence[str], tag: Tagger, hear: Hear
) -> Analysis:
    audio = load_audio(path)
    vector, guess = tag(audio)
    names, names_and_tags = read_clues(path, folder), read_clues(path, folder, tags)
    return combine(read_checked_folder(path), names, names_and_tags, guess, audio, vector, hear)


def tag_again(
    path: Path, folder: Path, tags: Sequence[str], guess: Guess, old: Tags
) -> Tags | None:
    """New tags from an earlier analysis. None if the audio is needed to find a key."""
    names, names_and_tags = read_names(path, folder), read_names(path, folder, tags)
    (category, sub_category), confidence = _choose_category(
        read_checked_folder(path), names, names_and_tags, guess
    )
    key = Key(*names_and_tags.key, NAME_CONFIDENCE) if names_and_tags.key else None
    if key is None and category not in CATEGORIES_WITHOUT_KEY:
        if old.category in CATEGORIES_WITHOUT_KEY:
            return None
        key = old.key
    return Tags(category, sub_category, confidence, key)


def combine(
    checked: Label | None,
    names: Clues,
    names_and_tags: Clues,
    guess: Guess,
    audio: Audio,
    vector: Vectors,
    hear: Hear,
) -> Analysis:
    (category, sub_category), confidence = _choose_category(checked, names, names_and_tags, guess)
    rhythm = measure_rhythm(audio, names_and_tags.sample_type == "loop")
    sample_type = names_and_tags.sample_type or rhythm.sample_type
    bpm, bpm_confidence = _choose_bpm(names_and_tags, rhythm, sample_type)
    return Analysis(
        category=category,
        sub_category=sub_category,
        category_confidence=confidence,
        sample_type=sample_type,
        bpm=bpm,
        bpm_confidence=bpm_confidence,
        key=_choose_key(names_and_tags, audio, category, hear),
        levels=measure_levels(audio),
        vector=vector,
    )


def _choose_category(
    checked: Label | None, names: Clues, names_and_tags: Clues, guess: Guess
) -> tuple[Label | tuple[None, None], float]:
    category, sub_category = checked or (names.category, names.sub_category)
    if category:
        # The name or the model may still know the exact type when the rest only says "Drums".
        for other in (names, guess):
            if sub_category is None and other.category == category:
                sub_category = other.sub_category
        return (category, sub_category), CHECKED_CONFIDENCE if checked else NAME_CONFIDENCE
    if guess.category:
        return (guess.category, guess.sub_category), guess.confidence
    # Uploaders often tag sounds with instruments that are not in them, so tags come last.
    if names_and_tags.category:
        return (names_and_tags.category, names_and_tags.sub_category), guess.confidence
    return (None, None), guess.confidence


def _choose_bpm(
    clues: Clues, rhythm: Rhythm, sample_type: str
) -> tuple[float | None, float | None]:
    if sample_type == "one_shot":
        return None, None
    if clues.bpm:
        return clues.bpm, NAME_CONFIDENCE
    return rhythm.bpm, rhythm.bpm_confidence


def _choose_key(clues: Clues, audio: Audio, category: str | None, hear: Hear) -> Key | None:
    if clues.key:
        return Key(*clues.key, NAME_CONFIDENCE)
    return None if category in CATEGORIES_WITHOUT_KEY else find_key(hear(audio))
