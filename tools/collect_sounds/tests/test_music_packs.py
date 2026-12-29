import hashlib
import json
from pathlib import Path
from typing import Any
from zipfile import ZipFile

import pytest

import collect
import download
import music_packs
from catalog import Catalog
from download import DownloadError
from licenses import CC0
from music_packs import PRODUCER_SPACE, SIGNATURE_PACKS, signature_sources

FOLDER = "Producer Space/Packs"


class FakeArchive:
    """Has the Internet Archive's list of files, and the files themselves."""

    def __init__(self, monkeypatch: pytest.MonkeyPatch) -> None:
        self.license: str | None = CC0.url
        self.files: list[dict[str, Any]] = []
        self.contents: dict[str, bytes] = {}
        monkeypatch.setattr(music_packs, "fetch_page", self._page)
        monkeypatch.setattr(download, "read_range", self._read)
        for pack in music_packs.PRODUCER_SPACE_PACKS:
            self.add(f"{FOLDER}/{pack}/{pack} 1.wav")

    def add(self, name: str, source: str = "original") -> None:
        data = name.encode()
        self.contents[name.rpartition("/")[2]] = data
        md5 = hashlib.md5(data, usedforsecurity=False).hexdigest()
        self.files.append({"name": name, "source": source, "size": str(len(data)), "md5": md5})

    def _page(self, url: str) -> bytes:
        return json.dumps({"metadata": {"licenseurl": self.license}, "files": self.files}).encode()

    def _read(self, remote: download.RemoteFile, start: int, size: int) -> bytes:
        return self.contents[remote.name]


@pytest.fixture
def archive(monkeypatch: pytest.MonkeyPatch) -> FakeArchive:
    return FakeArchive(monkeypatch)


def make_zip(path: Path, *names: str) -> None:
    with ZipFile(path, "w") as file:
        for name in names:
            file.writestr(name, name)


def test_producer_space_leaves_out_spoken_words_and_extra_copies(archive: FakeArchive) -> None:
    archive.add(f"{FOLDER}/Dance Vocal Shouts 2/Hey #1.wav")
    archive.add(f"{FOLDER}/Cybersecurity Words/Botnet.wav")
    archive.add(f"{FOLDER}/Soulful House Vocals/Love.mp3", source="derivative")
    sounds = list(PRODUCER_SPACE.sounds({}))
    assert len(sounds) == 7
    shout = sounds[-1]
    assert (shout.title, shout.folder) == ("Hey #1", "Producer Space/Dance Vocal Shouts 2")
    assert shout.read() == f"{FOLDER}/Dance Vocal Shouts 2/Hey #1.wav".encode()


def test_a_damaged_download_is_tried_again_next_time(archive: FakeArchive, tmp_path: Path) -> None:
    name = "Soulful House Vocals 1.wav"
    good = archive.contents[name]
    archive.contents[name] = b"half"
    assert not collect.run(tmp_path, [PRODUCER_SPACE])
    archive.contents[name] = good
    assert collect.run(tmp_path, [PRODUCER_SPACE])
    assert len(Catalog(tmp_path).records) == 6


@pytest.mark.parametrize("license", [None, "https://creativecommons.org/licenses/by-nc/4.0/"])
def test_producer_space_stops_when_its_license_changes(
    archive: FakeArchive, license: str | None
) -> None:
    archive.license = license
    with pytest.raises(DownloadError, match="CC0"):
        list(PRODUCER_SPACE.sounds({}))


def test_producer_space_stops_when_a_pack_is_gone(archive: FakeArchive) -> None:
    archive.files.pop()
    with pytest.raises(DownloadError, match="Vocal Percussion FX"):
        list(PRODUCER_SPACE.sounds({}))


@pytest.mark.parametrize(
    ("file", "pack"),
    [
        ("Trap_Vault_808s_Signaturesounds.org", "Trap Vault 808s"),
        ("Trap Vault (Drum Loops)", "Trap Vault Drum Loops"),
        ("Multi-Genre Kick Drums", "Multi-Genre Kick Drums"),
        ("Multi-Genre+Kick+Drums+Vol.+2 (1)", "Multi-Genre Kick Drums 2"),
        ("Spanish Guitar Loops", None),
    ],
)
def test_zips_are_recognized_by_name(tmp_path: Path, file: str, pack: str | None) -> None:
    make_zip(tmp_path / f"{file}.zip", "a.wav")
    names = [source.name for source in signature_sources(tmp_path)]
    assert names == ([f"Signature Sounds/{pack}"] if pack else [])


def test_every_pack_is_recognized_by_its_own_name(tmp_path: Path) -> None:
    for pack in SIGNATURE_PACKS:
        make_zip(tmp_path / f"{pack.name}.zip", "a.wav")
    # "Multi-Genre Kick Drums 2" is called "Vol. 2" on the site.
    (tmp_path / "Multi-Genre Kick Drums 2.zip").rename(tmp_path / "Multi-Genre Kick Vol. 2.zip")
    assert len(signature_sources(tmp_path)) == len(SIGNATURE_PACKS)


def test_zips_give_their_sounds_with_credits(tmp_path: Path) -> None:
    make_zip(
        tmp_path / "Folk Guitar Loops.zip",
        "Folk/Loops/01.wav",
        "Folk/Loops/Campfire 90bpm.wav",
        "Folk/Midi/Campfire.mid",
        "__MACOSX/Folk/Loops/._01.wav",
    )
    (source,) = signature_sources(tmp_path)
    assert collect.run(tmp_path / "out", [source])
    records = Catalog(tmp_path / "out").records
    assert [record.title for record in records] == ["Folk Guitar Loops 01", "Campfire 90bpm"]
    assert {record.license_id for record in records} == {"CC0-1.0"}
    assert records[0].source_url.endswith("/folk-guitar-loops-and-midi")


def test_a_broken_or_empty_zip_does_not_stop_the_others(tmp_path: Path) -> None:
    (tmp_path / "Folk Guitar.zip").write_bytes(b"not a zip")
    make_zip(tmp_path / "Futura.zip", "read me.txt")
    make_zip(tmp_path / "Zither.zip", "a.wav")
    assert not collect.run(tmp_path / "out", signature_sources(tmp_path))
    assert len(Catalog(tmp_path / "out").records) == 1
    # A later run gets the ones that were replaced, and any that were added.
    make_zip(tmp_path / "Folk Guitar.zip", "b.wav")
    make_zip(tmp_path / "Futura.zip", "c.wav")
    make_zip(tmp_path / "Warm House.zip", "d.wav")
    assert collect.run(tmp_path / "out", signature_sources(tmp_path))
    assert len(Catalog(tmp_path / "out").records) == 4
