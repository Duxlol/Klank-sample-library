import struct
from pathlib import Path

import pytest

from app.analysis.clues import Clues, read_clues
from app.analysis.taxonomy import CLEAR_WORDS, TAXONOMY, VAGUE_WORDS

LIBRARY = Path("/Users/Tom/Kicks and Guitars/Library")


def clues(name: str, tags: tuple[str, ...] = ()) -> Clues:
    return read_clues(LIBRARY / name, LIBRARY, tags)


@pytest.mark.parametrize(
    ("name", "category", "sub_category"),
    [
        ("Kick_Punchy.flac", "Drums", "Kick"),
        ("KICK01.flac", "Drums", "Kick"),
        ("DeepKickDrum.flac", "Drums", "Kick"),
        ("Bass Drum 3.flac", "Drums", "Kick"),
        ("VEC1 BD 012.flac", "Drums", "Kick"),
        ("OpenHiHat-2.flac", "Drums", "Hi-Hat"),
        ("Closed Hats.flac", "Drums", "Hi-Hat"),
        ("808 Snare.flac", "Drums", "Snare"),
        ("TR-808 Cowbell.flac", "Drums", "Percussion"),
        ("Snare FX.flac", "Drums", "Snare"),
        ("Drum_Loop_01.flac", "Drums", "Full Loop"),
        ("Kick Snare Loop.flac", "Drums", "Full Loop"),
        ("Kick Loop.flac", "Drums", "Kick"),
        ("Kick Snare Layer.flac", "Drums", None),
        ("808 Long.flac", "Bass", "808/Sub"),
        ("Synth Bass C.flac", "Bass", "Synth Bass"),
        ("Bass Guitar Slide.flac", "Bass", "Bass Guitar"),
        ("Drum & Bass Reese.flac", "Bass", "Synth Bass"),
        ("Synth_Lead_Wide.flac", "Synth", "Lead"),
        ("Dreamy Pads.flac", "Synth", "Pad"),
        ("Chord Stab.flac", "Synth", "Stab/Chord"),
        ("Rhodes Chord.flac", "Keys", None),
        ("Guitar Pluck.flac", "Guitar", None),
        ("Lead Guitar.flac", "Guitar", None),
        ("Bass Clarinet.flac", "Brass/Wind", None),
        ("Double Bass Pizzicato.flac", "Strings", None),
        ("VOXLoop.flac", "Vocals", None),
        ("Vocal Chops 4.flac", "Vocals", "Chop"),
        ("Spoken Word.flac", "Vocals", "Spoken"),
        ("vocalchop_03.flac", "Vocals", "Chop"),
        ("femalevocal 01.flac", "Vocals", None),
        ("Adlibs 2.flac", "Vocals", None),
        ("Ooh Ahh.flac", "Vocals", None),
        ("Hey Shout.flac", "Vocals", None),
        ("Whispering.flac", "Vocals", "Spoken"),
        ("Speech synthesizer.flac", "Vocals", "Spoken"),
        ("Hey Clap.flac", "Drums", "Clap"),
        ("Talkbox Guitar.flac", "Guitar", None),
        ("White Noise Riser.flac", "FX", "Riser"),
        ("Big Impact.flac", "FX", "Impact"),
        ("SD13x03 v01.flac", "Drums", "Snare"),
        ("SD Card Insert.flac", None, None),
        ("Dusty_kik.flac", "Drums", "Kick"),
        ("Timpani E3.flac", "Drums", "Percussion"),
        ("Accordion Csharp.flac", "Keys", None),
        ("Harp Gliss.flac", "Strings", None),
        ("Footsteps Gravel.flac", "FX", "Foley"),
        ("Footstep Snare.flac", "Drums", "Snare"),
        ("Rain Pad.flac", "Synth", "Pad"),
    ],
)
def test_category_from_the_file_name(name: str, category: str, sub_category: str | None) -> None:
    found = clues(name)
    assert (found.category, found.sub_category) == (category, sub_category)


@pytest.mark.parametrize(
    "name",
    [
        "Kickstart Pack 01.flac",
        "Tomorrow.flac",
        "Hatred.flac",
        "Leader.flac",
        "Drum and Bass 04.flac",
        "Key of Life.flac",
        "Rattling Keys.flac",
        "Car Horns in a Village.flac",
        "Piano and Violin.flac",
        "Impact Pad.flac",
        "Scream Lead.flac",
        "Verse 2.flac",
        "Hook 01.flac",
        "Rap 90.flac",
        "untitled.flac",
        "Барабан.flac",
    ],
)
def test_unclear_names_get_no_category(name: str) -> None:
    assert clues(name).category is None


@pytest.mark.parametrize(
    ("name", "category", "sub_category"),
    [
        ("Drums/Kicks/Punchy 01.flac", "Drums", "Kick"),
        ("Kicks/Drum 01.flac", "Drums", "Kick"),
        ("Drums/Bass/Deep.flac", "Bass", None),
        ("Kicks/Snare 01.flac", "Drums", "Snare"),
        ("Guitar/Kick 01.flac", "Drums", "Kick"),
        ("Drum Loops/Dusty.flac", "Drums", "Full Loop"),
        ("Loops/Synth/Pluck 02.flac", "Synth", "Pluck"),
    ],
)
def test_the_closest_name_wins(name: str, category: str, sub_category: str | None) -> None:
    found = clues(name)
    assert (found.category, found.sub_category) == (category, sub_category)


def test_folders_above_the_imported_one_are_ignored() -> None:
    assert clues("Sound 1.flac") == Clues()


def test_tags_are_the_last_resort() -> None:
    assert clues("Sound.flac", ("loop", "synth", "pad", "90 bpm", "A minor")) == Clues(
        "Synth", "Pad", "loop", 90, ("A", "minor")
    )
    assert clues("Kick 120bpm.flac", ("guitar", "90bpm")).category == "Drums"
    assert clues("Kick 120bpm.flac", ("guitar", "90bpm")).bpm == 120
    assert clues("Sound.flac", ("drums", "guitar", "piano")).category is None


def test_a_percussion_collection_does_not_name_the_exact_drum() -> None:
    found = clues("Percussion One-Shots/Thud.flac", ("percussion", "one-shot"))
    assert found == Clues("Drums", None, "one_shot")


@pytest.mark.parametrize(
    ("name", "bpm"),
    [
        ("Loop_120bpm_Am.flac", 120),
        ("Loop 92.5 BPM.flac", 92.5),
        ("bpm174 loop.flac", 174),
        ("Loops 140 BPM/Dusty.flac", 140),
        ("Loop 120.flac", 120),
        ("SO_120_bass_loop_Gm.flac", 120),
        ("Loops/Synth_03_128.flac", 128),
        ("Synth 128 Fmin.flac", 128),
        ("Loop 120 or 140.flac", None),
        ("Loop 007.flac", None),
        ("Loop 45.flac", None),
        ("Loop 20140316.flac", None),
        ("Kick 120.flac", None),
        ("Loop 999bpm.flac", None),
        ("Loop 20bpm.flac", None),
        ("1120bpm.flac", None),
        ("90bpm to 120bpm.flac", None),
    ],
)
def test_bpm(name: str, bpm: float | None) -> None:
    assert clues(name).bpm == bpm


@pytest.mark.parametrize(
    ("name", "key"),
    [
        ("Loop_120bpm_Am.flac", ("A", "minor")),
        ("Pad F#m.flac", ("F#", "minor")),
        ("Pad_Bbmaj.flac", ("A#", "major")),
        ("Pad Cb min.flac", ("B", "minor")),
        ("Pad Dsharp Minor.flac", ("D#", "minor")),
        ("Pad G Major.flac", ("G", "major")),
        ("Pad C-min.flac", ("C", "minor")),
        ("piano_c_minor_80.flac", ("C", "minor")),
        ("vox bb maj.flac", ("A#", "major")),
        ("i am here.flac", None),
        ("Kick A.flac", None),
        ("Bass F#.flac", ("F#", None)),
        ("Pad_Bb3.flac", ("A#", None)),
        ("Loop F# to G#.flac", None),
        ("Synthline A3 100.flac", ("A", None)),
        ("B3 Dubstep Bass.flac", None),
        ("Kick A1.flac", None),
        ("Kick F#1.flac", ("F#", None)),
        ("Bb/Pad Am.flac", ("A", "minor")),
        ("FM Bell.flac", None),
        ("I am here.flac", None),
        ("Amber.flac", None),
        ("Am to Dm.flac", None),
    ],
)
def test_key(name: str, key: tuple[str, str | None] | None) -> None:
    assert clues(name).key == key


@pytest.mark.parametrize(
    ("name", "sample_type"),
    [
        ("Drum Loop.flac", "loop"),
        ("Kick OneShot.flac", "one_shot"),
        ("One-Shots/Kick.flac", "one_shot"),
        ("Loops and One Shots/Kick.flac", None),
        ("Kick.flac", None),
    ],
)
def test_sample_type(name: str, sample_type: str | None) -> None:
    assert clues(name).sample_type == sample_type


def wav_with_tempo(path: Path, tempo: float, flags: int = 0, beats: int = 8) -> Path:
    # The odd-sized chunk in front checks that padding is skipped.
    chunks = b"LIST" + struct.pack("<I", 3) + b"abc\0"
    chunks += b"acid" + struct.pack("<IIHHfIHHf", 24, flags, 60, 0, 0.0, beats, 4, 4, tempo)
    path.write_bytes(b"RIFF" + struct.pack("<I", 4 + len(chunks)) + b"WAVE" + chunks)
    return path


def test_tempo_saved_inside_a_wav(tmp_path: Path) -> None:
    folder = tmp_path / "90bpm"
    folder.mkdir()
    assert read_clues(wav_with_tempo(folder / "a.wav", 128), tmp_path).bpm == 128
    assert read_clues(wav_with_tempo(folder / "a 100bpm.wav", 128), tmp_path).bpm == 100


@pytest.mark.parametrize(
    "settings",
    [
        {"tempo": 120, "flags": 1},
        {"tempo": 120, "beats": 0},
        {"tempo": 0},
        {"tempo": float("nan")},
    ],
)
def test_meaningless_wav_tempo_is_ignored(tmp_path: Path, settings: dict[str, float]) -> None:
    path = wav_with_tempo(tmp_path / "a.wav", **settings)  # type: ignore[arg-type]
    assert read_clues(path, tmp_path).bpm is None


@pytest.mark.parametrize("length", [0, 4, 12, 18, 30, 50])
def test_a_cut_off_wav_has_no_tempo(tmp_path: Path, length: int) -> None:
    path = wav_with_tempo(tmp_path / "a.wav", 128)
    path.write_bytes(path.read_bytes()[:length])
    assert read_clues(path, tmp_path).bpm is None


def test_every_word_points_to_a_real_category() -> None:
    for category, sub_category in [*CLEAR_WORDS, *VAGUE_WORDS]:
        assert sub_category is None or sub_category in TAXONOMY[category]
