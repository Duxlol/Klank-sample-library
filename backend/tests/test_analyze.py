from pathlib import Path

import numpy as np
import pytest

from app.analysis.analyze import analyze_sound
from app.analysis.audio import Audio
from app.analysis.classify import Guess, Vectors
from app.analysis.key import Heard
from app.analysis.results import Analysis
from tests.audio import write_tone

VECTOR = np.ones(512, dtype=np.float32)


def hear_an_a(audio: Audio) -> Heard:
    notes = np.zeros((10, 88), dtype=np.float32)
    notes[:, 0] = 0.8
    return Heard(notes, np.zeros(24, dtype=np.float32))


def analyze(path: Path, guess: Guess, tags: tuple[str, ...] = ()) -> Analysis:
    def tag(audio: Audio) -> tuple[Vectors, Guess]:
        return VECTOR, guess

    return analyze_sound(path, path.parent, tags, tag, hear_an_a)


@pytest.mark.parametrize(
    ("name", "guess", "tags", "expected"),
    [
        ("Kick.wav", Guess("Synth", "Lead", 0.9), (), ("Drums", "Kick")),
        ("Drum 1.wav", Guess("Drums", "Snare", 0.9), (), ("Drums", "Snare")),
        ("Drum 1.wav", Guess("Synth", "Lead", 0.9), (), ("Drums", None)),
        ("untitled.wav", Guess("Synth", "Lead", 0.9), ("guitar",), ("Synth", "Lead")),
        ("untitled.wav", Guess(None, None, 0.2), ("guitar",), ("Guitar", None)),
        ("untitled.wav", Guess(None, None, 0.2), (), (None, None)),
    ],
)
def test_names_beat_the_model_and_the_model_beats_tags(
    tmp_path: Path,
    name: str,
    guess: Guess,
    tags: tuple[str, ...],
    expected: tuple[str | None, str | None],
) -> None:
    result = analyze(write_tone(tmp_path / name), guess, tags)
    assert (result.category, result.sub_category) == expected


@pytest.mark.parametrize(
    ("name", "guess", "expected"),
    [
        ("Snare drum/Kick.wav", Guess("Synth", "Lead", 0.9), ("Drums", "Snare")),
        ("Drum/Tom 1.wav", Guess("Synth", "Lead", 0.9), ("Drums", "Tom")),
        ("Drum/untitled.wav", Guess("Drums", "Tom", 0.9), ("Drums", "Tom")),
        ("Drum/untitled.wav", Guess("Synth", "Lead", 0.9), ("Drums", None)),
        ("Music/Kick.wav", Guess("Synth", "Lead", 0.9), ("Drums", "Kick")),
    ],
)
def test_what_people_heard_beats_everything(
    tmp_path: Path, name: str, guess: Guess, expected: tuple[str | None, str | None]
) -> None:
    result = analyze(write_tone(tmp_path / "FSD50K" / name), guess)
    assert (result.category, result.sub_category) == expected


def test_only_loops_and_unclear_sounds_have_a_tempo(tmp_path: Path) -> None:
    guess = Guess("Synth", "Pad", 0.9)
    loop = analyze(write_tone(tmp_path / "Loop 90bpm.wav", seconds=2), guess)
    assert (loop.sample_type, loop.bpm) == ("loop", 90)
    one_shot = analyze(write_tone(tmp_path / "Stab 90bpm.wav", seconds=0.2), guess)
    assert (one_shot.sample_type, one_shot.bpm) == ("one_shot", None)


def test_a_loop_gets_the_tempo_and_key_of_its_pack(tmp_path: Path) -> None:
    for name in ("Bass", "Keys", "Pad", "Lead"):
        (tmp_path / f"{name} 90bpm Em.wav").touch()
    guess = Guess("Synth", "Pad", 0.9)

    loop = analyze(write_tone(tmp_path / "Loop.wav", seconds=2), guess)
    assert loop.bpm == 90
    assert loop.key is not None
    assert (loop.key.root, loop.key.mode) == ("E", "minor")

    own = analyze(write_tone(tmp_path / "Loop 120bpm Cm.wav", seconds=2), guess)
    assert own.bpm == 120
    assert own.key is not None
    assert own.key.root == "C"

    one_shot = analyze(write_tone(tmp_path / "Stab.wav", seconds=0.2), guess)
    assert one_shot.bpm is None
    assert one_shot.key is not None
    assert one_shot.key.root == "A"

    drums = analyze(write_tone(tmp_path / "Drum loop.wav", seconds=2), guess)
    assert (drums.bpm, drums.key) == (90, None)


def test_a_key_in_the_name_is_used_as_it_is(tmp_path: Path) -> None:
    result = analyze(write_tone(tmp_path / "Bass F#m.wav"), Guess("Bass", None, 0.9))
    assert result.key is not None
    assert (result.key.root, result.key.mode) == ("F#", "minor")


@pytest.mark.parametrize(
    ("guess", "root"),
    [
        (Guess("Bass", "808/Sub", 0.9), "A"),
        (Guess("Drums", "Tom", 0.9), None),
        (Guess("FX", "Riser", 0.9), None),
    ],
)
def test_drums_and_effects_have_no_key(tmp_path: Path, guess: Guess, root: str | None) -> None:
    result = analyze(write_tone(tmp_path / "untitled.wav"), guess)
    assert (result.key and result.key.root) == root
