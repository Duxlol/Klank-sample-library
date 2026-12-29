"""Reads what a sound's names already say about it. Anything unclear stays empty."""

import re
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Literal

from app.analysis.taxonomy import CLEAR_WORDS, MISLEADING_WORDS, VAGUE_WORDS, Label
from app.analysis.wav_tempo import read_wav_tempo

SampleType = Literal["one_shot", "loop"]
# A lone note, such as that of an 808, is neither major nor minor.
Key = tuple[str, Literal["major", "minor"] | None]

MIN_BPM = 40
MAX_BPM = 300

# "HiHat_120bpm" becomes Hi, Hat, 120, bpm. "VOXLoop" becomes VOX, Loop.
WORD = re.compile(r"[A-Z]+(?![a-z])|[A-Z]?[a-z]+|\d+")
BPM = re.compile(
    r"(?<![\d.])(\d{2,3}(?:\.\d+)?)[ _-]?bpm(?![a-z])"
    r"|(?<![a-z])bpm[ _-]?(\d{2,3}(?:\.\d+)?)(?![\d.]*\d)",
    re.IGNORECASE,
)
# Many packs leave out the "bpm", as in "Loop_Am_120". Numbers such as 007, P101 and 80's are
# something else.
PLAIN_NUMBER = re.compile(r"(?<![A-Za-z\d.#])([1-9]\d{1,2})(?![\d.]*\d|'|th\b)")
# Loops are rarely slower or faster, and numbers outside this range usually mean something else.
MIN_PLAIN_BPM = 60
MAX_PLAIN_BPM = 200
KEY = re.compile(
    r"(?<![A-Za-z#])([A-G])(#|b|(?i:sharp|flat))?"
    r"(?:(m)|[ _-]?(?i:(maj|min)(?:or)?))(?![A-Za-z])"
)
# Small letters need the whole word, because "am" and "em" are words too.
SMALL_KEY = re.compile(
    r"(?<![A-Za-z#])([a-g])(#|b|sharp|flat)?()[ _-]?(maj|min)(?:or)?(?![A-Za-z])"
)
# The note of a sound, such as "808 F#" or "Pad Bb3". A lone "A" is often just a version.
NOTE = re.compile(r"(?<![A-Za-z#])([A-G])(#|b)\d?(?![A-Za-z0-9#])")
# "Pad C3" is a note too, but not the numbering in "B3 Dubstep Loop" and "Kick A1".
NATURAL_NOTE = re.compile(r"(?<=[ _-])([A-G])()[0-7](?![A-Za-z0-9#])")
WITHOUT_NATURAL_NOTES = {"Drums", "Vocals", "FX"}
PITCHES = ("C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B")


@dataclass(frozen=True)
class Clues:
    category: str | None = None
    sub_category: str | None = None
    sample_type: SampleType | None = None
    bpm: float | None = None
    key: Key | None = None


@dataclass(frozen=True)
class Meaning:
    label: Label | None
    is_clear: bool


def _phrases(text: str) -> list[tuple[str, ...]]:
    return [tuple(phrase.split()) for phrase in text.split(", ")]


MEANINGS: dict[tuple[str, ...], Meaning] = {
    **{p: Meaning(None, False) for p in _phrases(MISLEADING_WORDS)},
    **{p: Meaning(label, False) for label, text in VAGUE_WORDS.items() for p in _phrases(text)},
    **{p: Meaning(label, True) for label, text in CLEAR_WORDS.items() for p in _phrases(text)},
}
VOCABULARY = {word for phrase in MEANINGS for word in phrase}
LONGEST_PHRASE = max(len(phrase) for phrase in MEANINGS)


def read_clues(path: Path, imported_folder: Path, tags: Iterable[str] = ()) -> Clues:
    """Read the names, and the tempo that some programs save inside WAV files."""
    clues = read_names(path, imported_folder, tags)
    if path.suffix.lower() == ".wav" and _read_bpm([path.stem]) is None:
        bpm = read_wav_tempo(path)
        if bpm is not None and MIN_BPM <= bpm <= MAX_BPM:
            return replace(clues, bpm=bpm)
    return clues


def read_names(path: Path, imported_folder: Path, tags: Iterable[str] = ()) -> Clues:
    """Read the file name first, then its folders from the inside out, then the tags."""
    # Folders above the imported one say nothing about the sound, such as "C:/Users/Tom".
    folders = [folder.name for folder in path.relative_to(imported_folder).parents if folder.name]
    names = [[path.stem], *([folder] for folder in folders)]
    levels = [*names, list(tags)]

    sample_type = _first(_read_sample_type(texts) for texts in levels)
    category, sub_category = _read_category(names, sample_type) or (
        _read_category([list(tags)], sample_type) or (None, None)
    )
    bpm = _first(_read_bpm(texts) for texts in levels)
    if bpm is None and (sample_type == "loop" or _read_key([path.stem])):
        bpm = _read_plain_bpm(path.stem)
    return Clues(
        category=category,
        sub_category=sub_category,
        sample_type=sample_type,
        bpm=bpm,
        key=_first(_read_key(texts) for texts in levels)
        or _first(_read_note(texts, category not in WITHOUT_NATURAL_NOTES) for texts in levels),
    )


def _first[T](values: Iterable[T | None]) -> T | None:
    return next((value for value in values if value is not None), None)


def _only[T](values: set[T]) -> T | None:
    """Two different answers in one place mean that neither can be trusted."""
    return next(iter(values)) if len(values) == 1 else None


def _read_bpm(texts: Iterable[str]) -> float | None:
    found = {
        float(before or after)
        for text in texts
        for before, after in BPM.findall(text)
        if MIN_BPM <= float(before or after) <= MAX_BPM
    }
    return _only(found)


def _read_plain_bpm(name: str) -> float | None:
    numbers = {float(number) for number in PLAIN_NUMBER.findall(name)}
    return _only({number for number in numbers if MIN_PLAIN_BPM <= number <= MAX_PLAIN_BPM})


def _read_key(texts: Iterable[str]) -> Key | None:
    found: set[Key] = set()
    for text in texts:
        for letter, accidental, short_minor, mode in (
            *KEY.findall(text),
            *SMALL_KEY.findall(text),
        ):
            shift = {"": 0, "#": 1, "sharp": 1, "b": -1, "flat": -1}[accidental.lower()]
            root = PITCHES[(PITCHES.index(letter.upper()) + shift) % 12]
            is_minor = short_minor or mode.lower() == "min"
            found.add((root, "minor" if is_minor else "major"))
    return _only(found)


def _read_note(texts: Iterable[str], with_naturals: bool) -> Key | None:
    notes = {
        PITCHES[(PITCHES.index(letter) + {"#": 1, "b": -1, "": 0}[accidental]) % 12]
        for text in texts
        for pattern in ((NOTE, NATURAL_NOTE) if with_naturals else (NOTE,))
        for letter, accidental in pattern.findall(text)
    }
    note = _only(notes)
    return (note, None) if note else None


def _read_sample_type(texts: Iterable[str]) -> SampleType | None:
    found: set[SampleType] = set()
    for text in texts:
        words = _words(text)
        if "loop" in words or "loops" in words:
            found.add("loop")
        if re.search(r"\bone ?shots?\b", " ".join(words)):
            found.add("one_shot")
    return _only(found)


def _read_category(levels: Sequence[Sequence[str]], sample_type: SampleType | None) -> Label | None:
    category = None
    for texts in levels:
        meanings = [meaning for text in texts for meaning in _find_meanings(text)]
        clear = {m.label[0] for m in meanings if m.label and m.is_clear}
        vague = {m.label[0] for m in meanings if m.label}
        level_category = _only(clear or vague)
        if level_category is None or category not in (None, level_category):
            continue
        category = level_category
        subs = {m.label[1] for m in meanings if m.label and m.label[0] == category and m.label[1]}
        # "Kick Snare Loop" is a beat. "Kick Loop" is still a kick.
        if category == "Drums" and sample_type == "loop" and len(subs) > 1:
            return category, "Full Loop"
        # "Drums 01" in a "Kicks" folder is a kick, so keep looking for the exact type.
        if sub := _only(subs):
            return category, sub
    if category == "Drums" and sample_type == "loop":
        return category, "Full Loop"
    return (category, None) if category else None


def _find_meanings(text: str) -> list[Meaning]:
    words = [_singular(word) for word in _words(text)]
    found = []
    position = 0
    while position < len(words):
        for length in range(LONGEST_PHRASE, 0, -1):
            meaning = MEANINGS.get(tuple(words[position : position + length]))
            if meaning:
                found.append(meaning)
                position += length
                break
        else:
            position += 1
    return found


def _words(text: str) -> list[str]:
    return [word.lower() for word in WORD.findall(text)]


def _singular(word: str) -> str:
    singular = word.removesuffix("s")
    return singular if word not in VOCABULARY and singular in VOCABULARY else word
