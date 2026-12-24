"""Combines a sound's names, measurements and the AI model's opinion into one result."""

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path

from app.analysis.audio import Audio, load_audio
from app.analysis.classify import Guess, Vectors
from app.analysis.clues import Clues, read_clues
from app.analysis.key import Key, find_key
from app.analysis.levels import Levels, measure_levels
from app.analysis.rhythm import Rhythm, measure_rhythm
from app.analysis.taxonomy import Label

# Change this when results would change. Every sound is then analyzed again in the background.
ANALYSIS_VERSION = "2"

# Names were right about 96% of the time on real Freesound uploads (Task 3.2).
NAME_CONFIDENCE = 0.96
# Drums and effects can have a pitch, but rarely a useful key.
CATEGORIES_WITHOUT_KEY = {"Drums", "FX"}

Tagger = Callable[[Audio], tuple[Vectors, Guess]]


@dataclass(frozen=True)
class Analysis:
    category: str | None
    sub_category: str | None
    category_confidence: float
    sample_type: str
    bpm: float | None
    bpm_confidence: float | None
    key: Key | None
    levels: Levels
    vector: Vectors


def analyze_sound(path: Path, folder: Path, tags: Sequence[str], tag: Tagger) -> Analysis:
    audio = load_audio(path)
    vector, guess = tag(audio)
    names = read_clues(path, folder)
    return combine(names, read_clues(path, folder, tags), guess, audio, vector)


def combine(
    names: Clues, names_and_tags: Clues, guess: Guess, audio: Audio, vector: Vectors
) -> Analysis:
    (category, sub_category), confidence = _choose_category(names, names_and_tags, guess)
    rhythm = measure_rhythm(audio)
    sample_type = names_and_tags.sample_type or rhythm.sample_type
    bpm, bpm_confidence = _choose_bpm(names_and_tags, rhythm, sample_type)
    return Analysis(
        category=category,
        sub_category=sub_category,
        category_confidence=confidence,
        sample_type=sample_type,
        bpm=bpm,
        bpm_confidence=bpm_confidence,
        key=_choose_key(names_and_tags, audio, category),
        levels=measure_levels(audio),
        vector=vector,
    )


def _choose_category(
    names: Clues, names_and_tags: Clues, guess: Guess
) -> tuple[Label | tuple[None, None], float]:
    if names.category:
        # The model may still know the exact type when the name only says "Drums".
        agrees = guess.category == names.category
        sub_category = names.sub_category or (guess.sub_category if agrees else None)
        return (names.category, sub_category), NAME_CONFIDENCE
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


def _choose_key(clues: Clues, audio: Audio, category: str | None) -> Key | None:
    if clues.key:
        return Key(*clues.key, NAME_CONFIDENCE)
    return None if category in CATEGORIES_WITHOUT_KEY else find_key(audio)
