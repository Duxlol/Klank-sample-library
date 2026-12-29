"""Makes sounds to learn from, of kinds that open collections have few of.

A synthesizer with random settings plays them, so they need no license, and they are the same every
time. They only teach the tagger. Nobody gets to hear them.
"""

from collections.abc import Callable, Iterator

import numpy as np
from scipy.signal import fftconvolve

from app.analysis.audio import Audio
from app.analysis.taxonomy import Label

RATE = 44_100
PER_KIND = 250
MAX_SECONDS = 10
CHORDS = ((0, 4, 7), (0, 3, 7), (0, 3, 7, 10), (0, 4, 7, 11), (0, 5, 7), (0, 7, 12), (0, 3, 7, 14))

Wave = np.ndarray[tuple[int, ...], np.dtype[np.float64]]
Random = np.random.Generator


def made_sounds() -> Iterator[tuple[str, Label, Audio]]:
    """A name, what it is, and the sound."""
    for (category, kind), make in KINDS.items():
        for number in range(PER_KIND):
            name = f"made/{kind}/{number}"
            random = np.random.default_rng([number, *kind.encode()])
            wave = _finish(make(random), random)
            samples = wave.astype(np.float32)[:, np.newaxis]
            yield name, (category, kind), Audio(samples, RATE, is_complete=True)


def _808(random: Random) -> Wave:
    drive = random.choice([0, random.uniform(1, 12)])
    drop, click = random.uniform(0, 3), random.uniform(0, 0.3)

    def play(note: float, seconds: float) -> Wave:
        time = _time(seconds)
        pitch = _hertz(note) * (1 + drop * np.exp(-time * random.uniform(25, 80)))
        wave = np.sin(_turns(pitch)) * _fade(time, 0.002, seconds * random.uniform(0.2, 0.5))
        if drive:
            wave = np.tanh(drive * wave)
        return wave + click * _noise(time, random) * np.exp(-time * 300)

    return _notes(random, play, low=22, high=37, seconds=(0.5, 3))


def _synth_bass(random: Random) -> Wave:
    return _notes(random, _synth(random, bright=(3, 25)), low=26, high=48, seconds=(0.15, 1.5))


def _pluck(random: Random) -> Wave:
    play = _synth(random, bright=(3, 20), decay=(0.04, 0.2))
    return _notes(random, play, low=55, high=88, seconds=(0.2, 0.8))


def _stab(random: Random) -> Wave:
    synth = _synth(random, bright=(3, 30), decay=(0.08, 0.6), voices=3)
    chord = CHORDS[random.integers(len(CHORDS))]

    def play(note: float, seconds: float) -> Wave:
        waves: Wave = np.sum([synth(note + step, seconds) for step in chord], axis=0)
        return waves

    return _notes(random, play, low=45, high=66, seconds=(0.15, 1))


def _tom(random: Random) -> Wave:
    drop, noise = random.uniform(0.2, 1.2), random.uniform(0.02, 0.3)
    fade = random.uniform(0.06, 0.25)

    def play(note: float, seconds: float) -> Wave:
        time = _time(seconds)
        pitch = _hertz(note) * (1 + drop * np.exp(-time * 25))
        wave = np.sin(_turns(pitch)) + 0.3 * np.sin(_turns(pitch * 1.59)) * np.exp(-time * 20)
        hit = noise * _noise(time, random) * np.exp(-time * 60)
        return wave * _fade(time, 0.001, fade) + hit

    return _notes(random, play, low=36, high=57, seconds=(0.3, 1))


def _riser(random: Random) -> Wave:
    time = _time(random.uniform(1, 9))
    along = time / time[-1]
    wave = np.zeros_like(time)
    kind = random.integers(3)
    if kind != 0:
        wave += _swept_noise(time, random, 200 * 60 ** along ** random.uniform(0.7, 2))
    if kind != 1:
        pitch = _hertz(random.uniform(40, 64)) * 2 ** (random.uniform(1, 3) * along)
        wave += _harmonics(pitch, 500 + 12_000 * along, odd=False) * random.uniform(0.3, 1)
    if random.random() < 0.4:
        # A tremble or drum roll that gets faster.
        wave *= 0.5 + 0.5 * np.sin(_turns(2 + random.uniform(4, 20) * along))
    louder: Wave = wave * along ** random.uniform(0.5, 2)
    return louder


def _sweep(random: Random) -> Wave:
    time = _time(random.uniform(0.4, 5))
    along = time / time[-1]
    wave = _swept_noise(time, random, 200 * 60 ** (1 - along) ** random.uniform(0.7, 2))
    fading: Wave = wave * np.minimum(along * 20, 1) * (1 - along) ** random.uniform(0.5, 2)
    return fading


KINDS: dict[tuple[str, str], Callable[[Random], Wave]] = {
    ("Bass", "808/Sub"): _808,
    ("Bass", "Synth Bass"): _synth_bass,
    ("Synth", "Pluck"): _pluck,
    ("Synth", "Stab/Chord"): _stab,
    ("Drums", "Tom"): _tom,
    ("FX", "Riser"): _riser,
    ("FX", "Sweep"): _sweep,
}


def _synth(
    random: Random,
    bright: tuple[float, float],
    decay: tuple[float, float] = (0.15, 2),
    voices: int = 1,
) -> Callable[[float, float], Wave]:
    """A synthesizer whose filter closes during the note. `bright` is in times the pitch."""
    odd = bool(random.random() < 0.35)
    voices = max(voices, int(random.choice([1, 1, 2, 3])))
    detune = random.uniform(0.03, 0.25)
    opened, closed = random.uniform(*bright), random.uniform(1, bright[0])
    fade, closing = random.uniform(*decay), random.uniform(*decay)
    drive = random.choice([0, 0, random.uniform(1, 5)])

    def play(note: float, seconds: float) -> Wave:
        time = _time(seconds)
        cutoff = _hertz(note) * (closed + opened * np.exp(-time / closing))
        waves = [
            _harmonics(np.full_like(time, _hertz(note + offset)), cutoff, odd, random.random())
            for offset in np.linspace(-detune, detune, voices)
        ]
        wave: Wave = np.sum(waves, axis=0) * _fade(time, 0.003, fade)
        return np.tanh(drive * wave) if drive else wave

    return play


def _notes(
    random: Random,
    play: Callable[[float, float], Wave],
    low: float,
    high: float,
    seconds: tuple[float, float],
) -> Wave:
    """One note, or a short pattern of notes on a beat."""
    root = random.uniform(low, high)
    if random.random() < 0.5:
        return play(root, random.uniform(*seconds))
    step = 15 / random.uniform(80, 170) * random.choice([1, 2])
    scale = random.choice([0, 0, 0, 3, 5, 7, 10, 12], size=4)
    wave = np.zeros(round(16 * step * RATE) + RATE // 20)
    for place in range(16):
        if place == 0 or random.random() < 0.5:
            sound = play(root + float(scale[place % 4]), step * random.choice([0.7, 0.95]))
            start = round(place * step * RATE)
            wave[start : start + len(sound)] += sound
    return wave


def _finish(wave: Wave, random: Random) -> Wave:
    wave = wave[: MAX_SECONDS * RATE]
    if random.random() < 0.4:
        time = _time(random.uniform(0.2, 1.5))
        room = _noise(time, random) * np.exp(-time * 5 / time[-1])
        echo = fftconvolve(wave, room / np.linalg.norm(room))
        wave = np.pad(wave, (0, len(echo) - len(wave))) + random.uniform(0.1, 0.5) * echo
    finished: Wave = wave / (np.abs(wave).max() + 1e-9) * random.uniform(0.3, 0.98)
    return finished


def _harmonics(pitch: Wave, cutoff: Wave, odd: bool, start: float = 0) -> Wave:
    """A sawtooth or square wave through a filter, without anything above what can be heard."""
    wave = np.zeros_like(pitch)
    turns = _turns(pitch) + 2 * np.pi * start
    for number in range(1, 80, 2 if odd else 1):
        height = pitch * number
        if height.min() > 16_000 or height.min() > 8 * cutoff.max():
            break
        wave += np.sin(number * turns) / number / (1 + (height / cutoff) ** 4) * (height < 18_000)
    return wave


def _swept_noise(time: Wave, random: Random, center: Wave) -> Wave:
    """Noise around a pitch that moves: a slow random wave that turns at that pitch."""
    width = random.integers(8, 60)
    smooth = np.hanning(width * 2)
    slow = [np.convolve(_noise(time, random), smooth, "same") for _ in range(2)]
    turns = _turns(np.minimum(center, 16_000))
    wave: Wave = slow[0] * np.sin(turns) + slow[1] * np.cos(turns)
    return wave / np.abs(wave).max()


def _time(seconds: float) -> Wave:
    return np.arange(round(seconds * RATE)) / RATE


def _hertz(note: float) -> float:
    """From a MIDI note, where 69 is the A of 440 Hz."""
    return float(440 * 2 ** ((note - 69) / 12))


def _turns(pitch: Wave) -> Wave:
    turns: Wave = 2 * np.pi * np.cumsum(pitch) / RATE
    return turns


def _fade(time: Wave, attack: float, decay: float) -> Wave:
    # The last moment always reaches zero, so that no note ends with a click.
    end = np.clip((time[-1] - time) / 0.01, 0, 1)
    level: Wave = np.minimum(time / attack, 1) * np.exp(-time / decay) * end
    return level


def _noise(time: Wave, random: Random) -> Wave:
    noise: Wave = random.normal(size=len(time))
    return noise
