import numpy as np
import pytest

from app.analysis.audio import Audio
from app.analysis.rhythm import Rhythm, measure_rhythm

RATE = 44_100


def audio(samples: np.ndarray, is_complete: bool = True) -> Audio:
    return Audio(samples.astype(np.float32)[:, None], RATE, is_complete)


def fading_tone(frequency: float, seconds: float, speed: float) -> np.ndarray:
    time = np.arange(round(RATE * seconds)) / RATE
    return np.sin(2 * np.pi * frequency * time) * np.exp(-time * speed)


def hat() -> np.ndarray:
    noise = np.random.default_rng(0).normal(size=RATE // 10)
    return 0.2 * noise * np.exp(-np.arange(noise.size) / RATE * 60)


def place(hits: list[tuple[float, np.ndarray]], seconds: float) -> np.ndarray:
    samples = np.zeros(round(RATE * seconds) + RATE)
    for start, hit in hits:
        first = round(start * RATE)
        samples[first : first + hit.size] += hit
    return samples[: round(RATE * seconds)]


def house_beat(bpm: float, beats: float) -> np.ndarray:
    beat = 60 / bpm
    kicks = [(n * beat, fading_tone(60, 0.25, 15)) for n in range(int(np.ceil(beats)))]
    hats = [((n + 0.5) * beat, hat()) for n in range(int(beats))]
    return place(kicks + hats, beats * beat)


# A single bar at 92.5 is left out, because it could as well be two bars at 185.
@pytest.mark.parametrize(
    ("bpm", "bars"),
    [
        (100, 1),
        (124, 1),
        (140, 1),
        *((bpm, bars) for bpm in (92.5, 100, 124, 140) for bars in (2, 8)),
    ],
)
def test_loop_tempo_comes_from_its_length(bpm: float, bars: int) -> None:
    rhythm = measure_rhythm(audio(house_beat(bpm, bars * 4)))
    assert rhythm.sample_type == "loop"
    assert rhythm.bpm == pytest.approx(bpm, abs=0.05)
    assert rhythm.bpm_confidence is not None
    assert 0.4 <= rhythm.bpm_confidence <= 1


def test_evenly_spaced_notes_are_not_counted_double() -> None:
    notes = [(n * 0.3, fading_tone(220 + 40 * (n % 3), 0.28, 6)) for n in range(16)]
    rhythm = measure_rhythm(audio(place(notes, 16 * 0.3)))
    assert rhythm.sample_type == "loop"
    assert rhythm.bpm == pytest.approx(100, abs=0.05)


@pytest.mark.parametrize("beats", [8.4, 9.3, 10.5])
def test_a_beat_that_does_not_fill_whole_bars_has_a_tempo(beats: float) -> None:
    assert measure_rhythm(audio(house_beat(120, beats))).bpm == pytest.approx(120, abs=0.05)


def test_an_echo_after_the_last_beat_does_not_hide_the_tempo() -> None:
    echo = fading_tone(220, 1.3, 4)
    samples = np.concatenate([house_beat(124, 16), 0.3 * echo])
    assert measure_rhythm(audio(samples)).bpm == pytest.approx(124, abs=0.05)


def test_uneven_hits_have_no_tempo() -> None:
    # Not a length that whole beats of a common tempo fill, which counts as a clue of its own.
    seconds = 5.1
    starts = np.random.default_rng(3).uniform(0, seconds, 12)
    hits = [(float(start), hat()) for start in starts]
    assert measure_rhythm(audio(place(hits, seconds))) == Rhythm("unknown")


def test_a_sound_called_a_loop_gets_a_tempo_that_producers_choose() -> None:
    # A swung hi-hat at 150 BPM is also a rhythm at 75, but 150 is the rounder number.
    steps = (0, 0.67, 1, 1.67, 2, 2.67, 3, 3.67)
    hits = [((bar * 4 + step) * 60 / 150, hat()) for bar in range(4) for step in steps]
    samples = audio(place(hits, 16 * 60 / 150))
    assert measure_rhythm(samples).bpm == 75
    assert measure_rhythm(samples, is_named_loop=True).bpm == 150


def test_a_sound_called_a_loop_needs_less_proof() -> None:
    starts = np.random.default_rng(1).uniform(0, 5.1, 12)
    samples = audio(place([(float(start), hat()) for start in starts], 5.1))
    assert measure_rhythm(samples).bpm is None
    named = measure_rhythm(samples, is_named_loop=True)
    assert named.bpm is not None
    assert named.bpm_confidence is not None
    assert named.bpm_confidence < 0.6  # Shown with a question mark.


def test_one_shots() -> None:
    assert measure_rhythm(audio(fading_tone(60, 0.3, 15))) == Rhythm("one_shot")
    assert measure_rhythm(audio(fading_tone(220, 3, 3))) == Rhythm("one_shot")
    kick_then_silence = place([(0, fading_tone(60, 0.3, 15))], 3)
    assert measure_rhythm(audio(kick_then_silence)) == Rhythm("one_shot")


def test_unclear_sounds_stay_unknown() -> None:
    assert measure_rhythm(audio(fading_tone(220, 3, 0))) == Rhythm("unknown")
    assert measure_rhythm(audio(np.zeros(RATE * 3))) == Rhythm("unknown")
    assert measure_rhythm(audio(house_beat(120, 8), is_complete=False)) == Rhythm("unknown")
