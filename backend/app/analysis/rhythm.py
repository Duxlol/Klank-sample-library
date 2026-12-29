"""Tells loops from one-shots and finds a loop's tempo."""

from dataclasses import dataclass
from typing import Literal

import librosa
import numpy as np

from app.analysis.audio import Audio

RATE = 22050
HOP = 256
PADDING_SECONDS = 0.1
# Anything longer is a song or a recording session.
MAX_LOOP_SECONDS = 60

MIN_LOOP_SECONDS = 1.0
MIN_LOOP_HITS = 4
MIN_BPM = 60
MAX_BPM = 200
COMMON_BPM = 120
BEATS_PER_BAR = 4
# How much each clue in _clues() says about a tempo, learned from about 800 loops with a known BPM.
CLUE_WEIGHTS = (3.623, 5.776, 1.935, 1.601, 2.478, 2.785, -0.172, -2.947)
# The same for sounds that are called a loop, learned from about 1,900 loops whose BPM experts
# confirmed. The second row is for _choice_clues().
NAMED_LOOP_WEIGHTS = (
    *(3.638, 5.805, 2.133, 2.524, 2.001, 1.653, -0.32, -3.296),
    *(0.901, 1.647, 0.682, 0.943, 0.955, 0.675),
)
# Two tempos this close are the same answer.
SAME_BPM = 1
# A likely tempo makes a sound a loop. A less likely one is still better than none.
MIN_LOOP_CONFIDENCE = 0.6
MIN_CONFIDENCE = 0.4
# Noises and voices rarely have a tempo, but a sound that is called a loop always does.
MIN_NAMED_LOOP_CONFIDENCE = 0.2

Curve = np.ndarray[tuple[int, ...], np.dtype[np.float64]]


@dataclass(frozen=True)
class Rhythm:
    sample_type: Literal["one_shot", "loop", "unknown"]
    bpm: float | None = None
    bpm_confidence: float | None = None


def measure_rhythm(audio: Audio, is_named_loop: bool = False) -> Rhythm:
    if not audio.is_complete or audio.seconds > MAX_LOOP_SECONDS or not audio.channels.any():
        return Rhythm("unknown")
    if audio.seconds < MIN_LOOP_SECONDS:
        return Rhythm("one_shot")

    mono = librosa.resample(audio.mono, orig_sr=audio.rate, target_sr=RATE)
    times, strength = _hit_strength(mono)
    hits = librosa.onset.onset_detect(onset_envelope=strength, sr=RATE, hop_length=HOP)
    if len(hits) <= 1:
        return Rhythm("one_shot" if _fades_out(mono) else "unknown")

    if is_named_loop or (len(hits) >= MIN_LOOP_HITS and times[hits[-1]] > audio.seconds / 2):
        bpm, confidence = _find_tempo(strength, times, audio.seconds, is_named_loop)
        if confidence >= (MIN_NAMED_LOOP_CONFIDENCE if is_named_loop else MIN_CONFIDENCE):
            is_loop = confidence >= MIN_LOOP_CONFIDENCE
            return Rhythm("loop" if is_loop else "unknown", bpm, confidence)
    return Rhythm("unknown")


def _hit_strength(mono: np.ndarray) -> tuple[Curve, Curve]:
    """How suddenly the sound gets louder at each moment."""
    # Silence in front makes a hit at the very start count.
    padding = round(PADDING_SECONDS * RATE)
    padded = np.pad(mono, (padding, 0))
    strength = librosa.onset.onset_strength(y=padded, sr=RATE, hop_length=HOP)
    times = np.arange(len(strength)) * HOP / RATE - PADDING_SECONDS
    return times, np.asarray(strength, dtype=np.float64)


def _fades_out(mono: np.ndarray) -> bool:
    slices = np.array_split(np.abs(mono), 10)
    volumes = [float(part.mean()) for part in slices]
    return volumes[-1] < max(volumes) / 10


def _find_tempo(
    strength: Curve, times: Curve, seconds: float, is_named_loop: bool
) -> tuple[float, float]:
    """Compare every possible tempo, and return the best one with how likely it is."""
    # Most tempos are whole numbers. Others still fill the file with whole bars, and its length
    # then gives the exact tempo.
    beats = np.arange(BEATS_PER_BAR, seconds * MAX_BPM / 60 + 1, BEATS_PER_BAR)
    filling = 60 * beats / seconds
    filling = filling[(filling >= MIN_BPM) & (filling <= MAX_BPM)]
    tempos = np.concatenate([np.arange(MIN_BPM, MAX_BPM + 1, dtype=np.float64), filling])

    clues = _clues(tempos, strength, times, seconds)
    if is_named_loop:
        clues = np.hstack([clues, _choice_clues(tempos, seconds)])
    scores = clues @ np.array(NAMED_LOOP_WEIGHTS if is_named_loop else CLUE_WEIGHTS)
    likely = np.exp(scores - scores.max())
    likely /= likely.sum()
    is_same = np.abs(tempos[:, np.newaxis] - tempos) <= SAME_BPM
    together = is_same @ likely
    group = is_same[together.argmax()]
    best = np.where(group, likely, 0).argmax()
    return round(float(tempos[best]), 2), min(1.0, float(together.max()))


def _clues(tempos: Curve, strength: Curve, times: Curve, seconds: float) -> Curve:
    """One row for each tempo, with a column for each clue."""
    frames = len(strength)
    waves = np.exp(-2j * np.pi * np.outer(tempos / 60, times))
    share = strength / strength.sum()
    centered = strength - strength.mean()
    spectrum = np.abs(np.fft.rfft(centered, 2 * frames)) ** 2
    likeness = np.fft.irfft(spectrum)[:frames]
    # Long shifts compare less of the sound, so they count more, up to four times.
    likeness *= frames / np.maximum(frames - np.arange(frames), frames / 4) / likeness[0]

    def repeats(beats: float) -> Curve:
        """How alike the rhythm is to itself this many beats later."""
        shifts = beats * 60 / tempos * RATE / HOP
        nearby = np.floor(shifts).astype(int)[:, np.newaxis] + np.arange(-1, 3)
        alike = likeness[np.clip(nearby, 0, frames - 1)].max(axis=1)
        return np.where(shifts < 0.75 * frames, np.maximum(alike, 0), 0)

    bars = seconds * tempos / 60 / BEATS_PER_BAR
    beats_off = BEATS_PER_BAR * np.abs(bars - np.round(bars))
    octaves = np.log2(tempos / COMMON_BPM)
    return np.stack(
        [
            np.abs(waves @ share),  # Hits on the beats
            np.abs(waves**4 @ share),  # Hits on quarter beats
            repeats(0.5),
            repeats(1),
            repeats(4),
            np.where(np.round(bars) >= 1, np.exp(-20 * beats_off), 0),  # Whole bars fill the file
            octaves,
            octaves**2,
        ],
        axis=1,
    )


def _choice_clues(tempos: Curve, seconds: float) -> Curve:
    """What a producer would choose. Other sounds would only get a wrong tempo from this."""
    # When whole beats at exactly 140 BPM fill a file, it was probably made at 140.
    beats = np.round(seconds * tempos / 60)
    filling = 60 * beats / seconds
    is_filled = (beats >= BEATS_PER_BAR) & (np.abs(seconds * tempos / 60 - beats) < 0.05)
    exactness = np.where(is_filled, np.exp(-np.abs(filling - np.round(filling)) / 0.03), 0)
    whole = np.round(tempos)
    is_whole = np.abs(tempos - whole) < 0.2
    return np.stack(
        [
            exactness,
            np.where(beats % BEATS_PER_BAR == 0, exactness, 0),
            is_whole & (whole % 10 == 0),
            is_whole & (whole % 5 == 0),
            is_whole & (whole == COMMON_BPM),
            is_whole & (whole % 2 == 0),
        ],
        axis=1,
    )
