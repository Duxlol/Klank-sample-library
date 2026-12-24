"""Tells loops from one-shots and finds a loop's tempo."""

import math
from dataclasses import dataclass
from typing import Literal

import librosa
import numpy as np

from app.analysis.audio import Audio

RATE = 22050
HOP = 128
PADDING_SECONDS = 0.1
# Past this length, a loop has more beats than the search below can tell apart.
MAX_LOOP_SECONDS = 60

MIN_LOOP_SECONDS = 1.0
MIN_LOOP_HITS = 4
MIN_BPM = 60
MAX_BPM = 200
COMMON_BPM = 120
BEATS_PER_BAR = 4
# How far, in steps, the rhythm may be from filling the file exactly.
MAX_STEP_ERROR = 0.1
BINS_PER_STEP = 20
# Hits usually fall on beats, half beats or quarter beats.
BEAT_DIVISIONS = (1, 2, 4)
MIN_PULSE = 0.4
# A few hits line up by chance far more easily than many do (Rayleigh's test).
MIN_PULSE_EVIDENCE = 4.5

Curve = np.ndarray[tuple[int, ...], np.dtype[np.float64]]


@dataclass(frozen=True)
class Rhythm:
    sample_type: Literal["one_shot", "loop", "unknown"]
    bpm: float | None = None
    bpm_confidence: float | None = None


def measure_rhythm(audio: Audio) -> Rhythm:
    if not audio.is_complete or audio.seconds > MAX_LOOP_SECONDS or not audio.channels.any():
        return Rhythm("unknown")
    if audio.seconds < MIN_LOOP_SECONDS:
        return Rhythm("one_shot")

    mono = librosa.resample(audio.mono, orig_sr=audio.rate, target_sr=RATE)
    times, strength = _hit_strength(mono)
    hits = librosa.onset.onset_detect(onset_envelope=strength, sr=RATE, hop_length=HOP)
    if len(hits) <= 1:
        return Rhythm("one_shot" if _fades_out(mono) else "unknown")

    hits_until_the_end = times[hits[-1]] > audio.seconds / 2
    if len(hits) >= MIN_LOOP_HITS and hits_until_the_end:
        beats, pulse = _find_beats(strength, audio.seconds)
        if beats and len(hits) * pulse**2 >= MIN_PULSE_EVIDENCE:
            return Rhythm("loop", 60 * beats / audio.seconds, pulse)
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


def _find_beats(strength: Curve, seconds: float) -> tuple[int | None, float]:
    """Find how many beats fill the file, if its rhythm fits a whole number of bars.

    The length then gives the exact tempo, which is more precise than measuring between hits.
    """
    # Each bin is a twentieth of a step, so a rhythm that misses the end lands between steps.
    length = round(seconds * RATE / HOP * BINS_PER_STEP)
    pulses = np.abs(np.fft.rfft(strength, length)) / strength.sum()
    slowest = max(1, int(seconds * MIN_BPM / 60)) * BINS_PER_STEP - BINS_PER_STEP // 2
    fastest = int(seconds * MAX_BPM / 60) * max(BEAT_DIVISIONS) * BINS_PER_STEP
    best = slowest + int(pulses[slowest : fastest + 1].argmax())
    steps = round(best / BINS_PER_STEP)
    if abs(best / BINS_PER_STEP - steps) > MAX_STEP_ERROR:
        return None, 0.0
    # Evenly spaced hits also line up with two or three times as many steps.
    for divisor in (3, 2):
        fewer = steps // divisor
        if steps % divisor == 0 and pulses[fewer * BINS_PER_STEP] > pulses[best] / 2:
            steps = fewer

    fitting = [
        beats
        for beats in (steps / division for division in BEAT_DIVISIONS)
        if beats % BEATS_PER_BAR == 0 and MIN_BPM <= 60 * beats / seconds <= MAX_BPM
    ]
    if not fitting:
        return None, 0.0
    # Half and double the tempo fit just as well, so take the one closest to a common tempo.
    beats = min(fitting, key=lambda beats: abs(math.log2(60 * beats / seconds / COMMON_BPM)))
    return int(beats), float(pulses[best])
