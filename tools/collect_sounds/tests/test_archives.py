import os
import shutil
import struct
import subprocess
import zipfile
from pathlib import Path

import pytest

from archives import audio_entries, open_zip


def add_zip64_end_records(last_part: Path) -> None:
    """Add the extra records the real FSD50K parts have before their normal end record."""
    data = last_part.read_bytes()
    body, end = data[:-22], data[-22:]
    _, disk, list_disk, on_disk, total, size, offset, _ = struct.unpack("<4s4H2IH", end)
    record = struct.pack(
        "<4sQ2H2I4Q", b"PK\x06\x06", 44, 45, 45, disk, list_disk, on_disk, total, size, offset
    )
    locator = struct.pack("<4sIQI", b"PK\x06\x07", disk, len(body), disk + 1)
    last_part.write_bytes(body + record + locator + end)


@pytest.mark.skipif(shutil.which("zip") is None, reason="needs the zip command")
@pytest.mark.parametrize("zip64", [False, True])
def test_split_zip_gives_back_every_file(tmp_path: Path, zip64: bool) -> None:
    contents = {f"{n}.wav": os.urandom(30_000) for n in range(12)}
    for name, data in contents.items():
        (tmp_path / name).write_bytes(data)
    subprocess.run(["zip", "-q", "-s", "100k", "s.zip", *contents], cwd=tmp_path, check=True)
    parts = [*sorted(tmp_path.glob("s.z0*")), tmp_path / "s.zip"]
    assert len(parts) > 2
    if zip64:
        add_zip64_end_records(parts[-1])

    with open_zip(parts) as archive:
        assert {name: archive.read(name) for name in archive.namelist()} == contents


def test_a_limited_pick_is_spread_over_the_archive(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("archives.BLOCK_SIZE", 200)
    with zipfile.ZipFile(tmp_path / "a.zip", "w") as archive:
        archive.writestr("info.json", "{}")
        for number in range(100):
            archive.writestr(f"{number:02}.wav", bytes(100))
    with open_zip([tmp_path / "a.zip"]) as archive:
        assert audio_entries(archive, 800) == [
            f"{number:02}.wav" for number in (0, 1, 25, 26, 50, 51, 75, 76)
        ]
        assert len(audio_entries(archive, 10**9)) == 100
        assert len(audio_entries(archive, None)) == 100
