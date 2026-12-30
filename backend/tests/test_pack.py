from pathlib import Path

import pytest

from app.analysis.clues import Clues
from app.analysis.pack import read_pack

PACK = ["Bass 90bpm Am", "Keys 90bpm Am", "Pad 90bpm Am", "Lead 90bpm Am"]


def make_pack(folder: Path, names: list[str]) -> Path:
    folder.mkdir()
    for name in names:
        (folder / f"{name}.wav").touch()
    return folder


@pytest.mark.parametrize(
    "others", [[], ["untitled"], ["Bells 120bpm Em"], [f"untitled {n}" for n in "abcd"]]
)
def test_the_names_in_a_folder_agree(tmp_path: Path, others: list[str]) -> None:
    folder = make_pack(tmp_path / "pack", PACK + others)
    assert read_pack(folder) == Clues(bpm=90, key=("A", "minor"))


@pytest.mark.parametrize(
    "names",
    [
        PACK[:3],
        [*PACK, "Bells 120bpm Em", "Flute 120bpm Em"],
        [*PACK, *(f"untitled {n}" for n in "abcde")],
    ],
    ids=["too few names", "different answers", "mostly other sounds"],
)
def test_a_folder_without_an_answer(tmp_path: Path, names: list[str]) -> None:
    assert read_pack(make_pack(tmp_path / "pack", names)) == Clues()


def test_notes_and_folder_names_and_other_files_do_not_count(tmp_path: Path) -> None:
    folder = make_pack(tmp_path / "Loops 90bpm Am", ["808 F#", "Bass F#", "Sub F#", "Low F#"])
    for name in PACK:
        (folder / f"{name}.txt").touch()
    assert read_pack(folder) == Clues()
