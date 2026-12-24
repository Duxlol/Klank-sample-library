import json
import zipfile
from collections.abc import Iterator
from pathlib import Path

import pytest

import collect
from catalog import Catalog, safe_name
from licenses import CC0, CC_BY_4
from readers import Files, Sound
from sources import SMALL_SOURCES, SOURCES, Source


def sound(key: str, data: bytes, stem: str = "Kick", license_url: str | None = CC0.url) -> Sound:
    return Sound(
        key=key,
        folder="Drums",
        title=stem,
        file_stem=stem,
        file_type=".wav",
        author=f"author of {key}",
        license_url=license_url,
        license_evidence="test",
        source_url=f"https://example.org/{key}",
        tags=["kick"],
        read=lambda: data,
    )


def source(sounds: list[Sound], id: str = "test") -> Source:
    def yield_sounds(paths: Files) -> Iterator[Sound]:
        yield from sounds

    return Source(id, id, [], 0, yield_sounds)


def test_only_allowed_licenses_are_saved(tmp_path: Path) -> None:
    by_nc = "http://creativecommons.org/licenses/by-nc/3.0/"
    sounds = [sound("a", b"1"), sound("b", b"2", license_url=by_nc), sound("c", b"3", "Hat", None)]
    assert collect.run(tmp_path, [source(sounds)])
    assert [record.key for record in Catalog(tmp_path).records] == ["a"]
    assert [path.name for path in tmp_path.rglob("*.wav")] == ["Kick.wav"]


def test_identical_sounds_share_a_file_and_keep_both_credits(tmp_path: Path) -> None:
    collect.run(tmp_path, [source([sound("a", b"same"), sound("b", b"same", "Other")])])
    records = Catalog(tmp_path).records
    assert {record.author for record in records} == {"author of a", "author of b"}
    assert {record.filepath for record in records} == {"Drums/Kick.wav"}


def test_different_sounds_with_one_name_do_not_overwrite_each_other(tmp_path: Path) -> None:
    collect.run(tmp_path, [source([sound("a", b"1", "Kick"), sound("b", b"2", "KICK")])])
    assert {path.read_bytes() for path in tmp_path.rglob("*.wav")} == {b"1", b"2"}


def test_a_stopped_run_continues_without_repeating_sounds(tmp_path: Path) -> None:
    def fail() -> bytes:
        raise OSError("disk unplugged")

    broken = Sound(**{**vars(sound("b", b"2", "Hat")), "read": fail})
    assert not collect.run(tmp_path, [source([sound("a", b"1"), broken])])
    with (tmp_path / "sounds.jsonl").open("a") as file:
        file.write('{"key": "half a li')

    assert collect.run(tmp_path, [source([sound("a", b"1"), sound("b", b"2", "Hat")])])
    assert [record.key for record in Catalog(tmp_path).records] == ["a", "b"]


def test_finished_run_leaves_no_downloads_and_does_not_start_over(tmp_path: Path) -> None:
    assert collect.run(tmp_path, [source([sound("a", b"1")])])
    assert {path.name for path in tmp_path.iterdir()} == {
        "Credits.xlsx",
        "Drums",
        "finished.txt",
        "sounds.jsonl",
    }
    assert collect.run(tmp_path, [source([sound("b", b"2")])])
    assert [record.key for record in Catalog(tmp_path).records] == ["a"]


def test_one_damaged_sound_does_not_stop_the_rest(tmp_path: Path) -> None:
    def damaged() -> bytes:
        raise zipfile.BadZipFile("bad checksum")

    bad = Sound(**{**vars(sound("a", b"")), "read": damaged})
    assert collect.run(tmp_path, [source([bad, sound("b", b"2")])])
    assert [record.key for record in Catalog(tmp_path).records] == ["b"]
    assert "a: bad checksum" in (tmp_path / "problems.txt").read_text()


def test_spreadsheet_links_file_to_author_without_running_formulas(tmp_path: Path) -> None:
    trap = '=HYPERLINK("http://bad")'
    collect.run(tmp_path, [source([sound("a", b"1", trap, CC_BY_4.url)])])
    with zipfile.ZipFile(tmp_path / "Credits.xlsx") as book:
        sheet = book.read("xl/worksheets/sheet1.xml").decode()
    assert "author of a" in sheet
    assert "CC-BY-4.0" in sheet
    assert "<f>" not in sheet
    assert "hyperlink" not in sheet.split("</sheetData>")[1]


def test_too_little_space_stops_before_downloading(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    usage = type("Usage", (), {"free": 10 * collect.GB})
    monkeypatch.setattr("shutil.disk_usage", lambda path: usage)
    assert not collect.run(tmp_path, SOURCES)
    assert not (tmp_path / "sounds.jsonl").exists()


def test_all_sources_fit_in_the_promised_space(tmp_path: Path) -> None:
    assert collect.bytes_needed(SOURCES, tmp_path, Catalog(tmp_path)) <= 80 * collect.GB
    assert collect.bytes_needed(SMALL_SOURCES, tmp_path, Catalog(tmp_path)) <= 12 * collect.GB


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ('a/b:c*?"<>|', "a b c"),
        ("con", "_con"),
        ("Loop. . ", "Loop"),
        ("???", "untitled"),
        ("x" * 300 + " [123]", "x" * 94 + " [123]"),
    ],
)
def test_names_work_on_windows(name: str, expected: str) -> None:
    assert safe_name(name) == expected


def test_records_are_plain_json_lines(tmp_path: Path) -> None:
    collect.run(tmp_path, [source([sound("a", b"1", "Caisse\u2028claire é")])])
    lines = (tmp_path / "sounds.jsonl").read_bytes().split(b"\n")
    assert json.loads(lines[0])["title"] == "Caisse\u2028claire é"


def test_full_set_continues_from_the_small_one(tmp_path: Path) -> None:
    first, second = sound("a", b"1"), sound("b", b"2", "Hat")
    assert collect.run(tmp_path, [source([first], "test-small")])
    assert collect.run(tmp_path, [source([first, second], "test")])
    assert [record.key for record in Catalog(tmp_path).records] == ["a", "b"]


def test_partial_sources_do_not_mark_the_full_ones_finished() -> None:
    full = {source.id: source for source in SOURCES}
    for small in SMALL_SOURCES:
        assert small.id not in full or full[small.id] is small
