"""Puts the sounds that producers look for first, and random everyday noises last."""

import re
import sqlite3
import threading
import time
from functools import lru_cache
from typing import NamedTuple

import numpy as np
import numpy.typing as npt

from app.search.filters import (
    BPM,
    CATEGORY,
    CATEGORY_UNSURE,
    SAMPLE_TYPE,
    SOUNDS,
    SUB_CATEGORY,
    Condition,
)

# How useful a sound is. Hits, notes and loops all count as good, however short they are.
GOOD, FAIR, UNTAGGED, NOISE = range(4)

# Sounds recorded at less than this miss their high notes, which makes them dull.
LEAST_SAMPLE_RATE = 32_000
# In LUFS. The softest orchestra notes are below this, and are mostly room noise once turned up.
LEAST_LOUDNESS = -45
# Fair sounds join in after this many turns. If they waited for the last good one, thousands of
# orchestra notes in a row would come before the first dull drum hit.
GOOD_TURNS = 100

# How many notes of one instrument stand together when all kinds of sounds are listed.
SERIES_PART = 4

# With more sounds than this, changes only count after some seconds. Reading everything again for
# each sound that gets its tags would make the list slow all that time.
ALWAYS_CHECKED = 5_000
CHECK_SECONDS = 10

# Freesound's number for the sound, which Klank's own library adds to the name.
SOUND_NUMBER = re.compile(r"\s*\[\d+\](?=\.\w+$)")
# Orchestra notes that were tuned afterwards say so, such as "-T14d". The others have "-N" there.
TUNED = re.compile(r"-[tr]\d+[ud](?=\.\w+$)")
NOTE = re.compile(r"(?<![a-z])([a-g])(#|sharp|b|flat)?(\d)(?!\d)", re.IGNORECASE)
SEMITONES = {"c": 0, "d": 2, "e": 4, "f": 5, "g": 7, "a": 9, "b": 11}
NUMBER = re.compile(r"\d+")

# The names that FSD50K, a large set of Freesound sounds, gives to noises. It also adds the wider
# kind to each sound, so "Animal" covers every dog and bird.
NOISE_TAGS = (
    "Aircraft",
    "Alarm",
    "Animal",
    "Applause",
    "Breathing",
    "Burping and eructation",
    "Camera",
    "Chewing and mastication",
    "Clock",
    "Coin (dropping)",
    "Crack",
    "Crackle",
    "Crumpling and crinkling",
    "Crushing",
    "Domestic sounds and home sounds",
    "Door",
    "Engine",
    "Explosion",
    "Fart",
    "Fire",
    "Glass",
    "Hiss",
    "Human group actions",
    "Human voice",
    "Knock",
    "Liquid",
    "Mechanisms",
    "Rail transport",
    "Rain",
    "Respiratory sounds",
    "Run",
    "Screech",
    "Squeak",
    "Tearing",
    "Thump and thud",
    "Thunder",
    "Tools",
    "Vehicle",
    "Walk and footsteps",
    "Water",
    "Wind",
    "Wood",
    "Writing",
    "Zipper (clothing)",
)
# Someone who sings also has the tag "Human voice".
MUSIC_TAGS = ("Music", "Musical instrument", "Singing")

type Ids = npt.NDArray[np.int64]


class Traits(NamedTuple):
    """What decides the order of the sounds. Those of one series are next to each other, by note."""

    ids: Ids
    series: Ids
    kinds: Ids
    usefulness: Ids
    mixed: npt.NDArray[np.uint64]
    """A random number for each series."""


class SoundOrder:
    """Puts the most useful sounds first.

    What it needs to know about every sound is kept in memory, because reading that again for each
    page takes a third of a second with 80,000 sounds.
    """

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._traits: Traits | None = None
        self._version: tuple[float, ...] = ()
        self._checked_at = 0.0

    def sort(self, connection: sqlite3.Connection, ids: Ids, *, whole_series: bool) -> Ids:
        """Return these sounds, best first, with different kinds mixed.

        Equally useful sounds take turns by kind: a kick, a bass loop, a few piano notes and so on.
        The notes of one instrument go up from low to high. They stand together as a whole series,
        or in small parts so that a list of everything does not start with hundreds of them. Which
        series or sound of a kind comes first is random, but it stays the same.
        """
        known = self._current(connection)
        is_wanted = np.isin(known.ids, ids, assume_unique=True)
        if not is_wanted.any():
            return ids
        found, series, kinds = known.ids[is_wanted], known.series[is_wanted], known.kinds[is_wanted]
        usefulness, mixed = known.usefulness[is_wanted], known.mixed[is_wanted]

        _, lengths = _runs(series)
        places = _count_up(lengths)
        parts = np.zeros_like(places) if whole_series else places // SERIES_PART
        starts = np.flatnonzero(places == 0 if whole_series else places % SERIES_PART == 0)

        # Let the parts take turns within their kind.
        mixed, parts, usefulness = mixed[starts], parts[starts], usefulness[starts]
        groups = usefulness * (kinds.max() + 1) + kinds[starts]
        order = np.lexsort((mixed, groups * (parts.max() + 1) + parts))
        turns = np.empty_like(starts)
        turns[order] = _count_up(_runs(groups[order])[1])
        turns[usefulness == FAIR] += GOOD_TURNS
        # Good and fair ones share one row of turns.
        section = np.maximum(usefulness, FAIR)
        order = np.lexsort((mixed, section * (turns.max() + 1) + turns))

        lengths = np.diff(starts, append=len(found))[order]
        ranked: Ids = found[np.repeat(starts[order], lengths) + _count_up(lengths)]
        if len(found) == len(ids):
            return ranked
        # The newest sounds are not known yet.
        return np.concatenate([ranked, ids[~np.isin(ids, found, assume_unique=True)]])

    def _current(self, connection: sqlite3.Connection) -> Traits:
        with self._lock:
            now = time.monotonic()
            is_large = self._traits is not None and len(self._traits.ids) > ALWAYS_CHECKED
            if self._traits is None or not is_large or now - self._checked_at > CHECK_SECONDS:
                version = _version(connection)
                if self._traits is None or version != self._version:
                    self._traits = _read_traits(connection)
                    self._version = version
                self._checked_at = time.monotonic()
            return self._traits


def _version(connection: sqlite3.Connection) -> tuple[float, ...]:
    """Return numbers that change when sounds are added, removed, tagged or corrected."""
    row = connection.execute(
        """
        SELECT * FROM (SELECT count(*), total(id) FROM samples),
            (SELECT count(*), total(category_confidence), total(loudness) FROM analysis),
            (SELECT count(*), total(length(value)), total(unicode(value)) FROM user_overrides)
        """
    ).fetchone()
    return tuple(row)


def _read_traits(connection: sqlite3.Connection) -> Traits:
    cursor = connection.cursor()
    cursor.row_factory = None  # Plain tuples, because named rows add up over a whole library.
    rows = cursor.execute(
        f"""
        SELECT samples.id, filename, {SAMPLE_TYPE} = 'loop',
            {SAMPLE_TYPE} || {CATEGORY} || coalesce({SUB_CATEGORY}, ''),
            CASE
                WHEN {CATEGORY} IS NULL THEN {UNTAGGED}
                WHEN {SUB_CATEGORY} = 'Foley' THEN {NOISE}
                WHEN {CATEGORY} = 'FX' OR {SUB_CATEGORY} = 'Spoken' OR {CATEGORY_UNSURE}
                    OR sample_rate < {LEAST_SAMPLE_RATE} OR loudness < {LEAST_LOUDNESS}
                    OR ({SAMPLE_TYPE} = 'loop' AND {BPM} IS NULL) THEN {FAIR}
                ELSE {GOOD} END
        FROM {SOUNDS}
        """  # noqa: S608
    ).fetchall()
    numbers = {kind: number for number, kind in enumerate(dict.fromkeys(row[3] for row in rows))}
    table = np.array(
        [
            (sample_id, *place_in_series(name), is_loop, numbers[kind], usefulness)
            for sample_id, name, is_loop, kind, usefulness in rows
        ],
        dtype=np.int64,
    ).reshape(-1, 6)
    ids, series, places, is_loop, kinds, usefulness = table.T
    usefulness[np.isin(ids, _noises(connection))] = NOISE
    # Loops with numbers in their names are not notes. Below zero, every number is unique.
    series = np.where((series == 0) | (is_loop == 1), -ids, series)

    # A few notes that were tagged differently must not leave holes in their series, so the middle
    # one speaks for all.
    order = np.lexsort((ids, kinds, usefulness, series))
    starts, lengths = _runs(series[order])
    middles = np.repeat(order[starts + lengths // 2], lengths)
    usefulness[order], kinds[order] = usefulness[middles], kinds[middles]
    lowest_ids = np.minimum.reduceat(ids[order], starts) if len(ids) else ids
    mixed = np.empty(len(ids), dtype=np.uint64)
    mixed[order] = np.repeat(mix(lowest_ids), lengths)

    order = np.lexsort((ids, places, series))
    return Traits(ids[order], series[order], kinds[order], usefulness[order], mixed[order])


@lru_cache(maxsize=200_000)
def place_in_series(filename: str) -> tuple[int, int]:
    """Return a number for the series a sound belongs to, and its place in there by note.

    The names in a series only differ in their notes and numbers, such as "Cello A2" and
    "Cello C3". The series is 0 for a name that says too little.
    """
    name = TUNED.sub("-n", SOUND_NUMBER.sub("", filename).lower())
    notes = NOTE.findall(name)
    name = NOTE.sub("*", name)
    if sum(map(str.isalpha, name.rpartition(".")[0])) < 3:
        return 0, 0
    place = 0
    if notes:
        letter, change, octave = notes[0]
        sharp = {"": 0, "#": 1, "sharp": 1, "b": -1, "flat": -1}[change]
        place = int(octave) * 12 + SEMITONES[letter] + sharp + 1
    counted = [int(number[-4:]) for number in NUMBER.findall(name)[:3]]
    for number in (*counted, 0, 0, 0)[:3]:
        place = place * 10_000 + number
    return abs(hash(NUMBER.sub("*", name))), place


def _runs(values: npt.NDArray[np.int64]) -> tuple[Ids, Ids]:
    """Return where each run of equal values starts, and how long it is."""
    is_start = np.ones(len(values), dtype=bool)
    is_start[1:] = values[1:] != values[:-1]
    starts = np.flatnonzero(is_start)
    return starts, np.diff(starts, append=len(values))


def _count_up(lengths: Ids) -> Ids:
    """Return 0, 1, 2 and so on for each run."""
    return np.arange(lengths.sum()) - np.repeat(np.cumsum(lengths) - lengths, lengths)


def _noises(connection: sqlite3.Connection) -> Ids:
    """Return the ids of sounds whose source calls them a noise, unless there is music in them."""

    def tagged(names: tuple[str, ...]) -> Condition:
        marks = ", ".join("?" * len(names))
        # The user's own tags say nothing about where a sound came from.
        return (
            f"""SELECT sample_id FROM sample_tags INDEXED BY sample_tags_tag_id
            WHERE tag_id IN (SELECT id FROM tags WHERE name IN ({marks})) AND origin = 'source'""",  # noqa: S608
            list(names),
        )

    noise, noise_names = tagged(NOISE_TAGS)
    music, music_names = tagged(MUSIC_TAGS)
    # Uploaders of loops use words such as "glass" and "wind" for how a loop sounds.
    rows = connection.execute(
        f"""
        {noise} EXCEPT {music}
        EXCEPT SELECT sample_id FROM analysis WHERE sample_type = 'loop' AND bpm IS NOT NULL
        EXCEPT SELECT sample_id FROM user_overrides WHERE field = 'category' AND value IS NOT NULL
        """,  # noqa: S608
        noise_names + music_names,
    )
    return np.fromiter((row[0] for row in rows), dtype=np.int64)


def mix(ids: Ids, seed: int = 0) -> npt.NDArray[np.uint64]:
    """Give each sound a random number that only depends on its id and the seed."""
    # The steps of SplitMix64, a random number generator that works from a counter.
    mixed = ids.astype(np.uint64) + np.uint64(seed << 32)
    mixed = (mixed ^ (mixed >> np.uint64(30))) * np.uint64(0xBF58476D1CE4E5B9)
    mixed = (mixed ^ (mixed >> np.uint64(27))) * np.uint64(0x94D049BB133111EB)
    last: npt.NDArray[np.uint64] = mixed ^ (mixed >> np.uint64(31))
    return last
