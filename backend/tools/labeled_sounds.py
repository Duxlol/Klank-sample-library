"""Downloads the labeled sounds in eval/sounds.csv, without the large archives they are part of."""

import csv
import io
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal

SOUND_LIST = Path(__file__).parents[1] / "eval" / "sounds.csv"
FSD50K_URL = (
    "https://huggingface.co/datasets/Fhrozen/FSD50k/resolve/"
    "ccf1acaff12f3f4a4c10052dddafbb6d22152c9b"
)
LOOPS_URL = "https://zenodo.org/api/records/3967852/files/FSL10K.zip/content"
TIMEOUT_SECONDS = 60
# Enough for one loop, so that most of them take a single request.
READ_AHEAD_BYTES = 2_000_000
CONNECTIONS = 4


@dataclass(frozen=True)
class LabeledSound:
    split: Literal["tune", "test"]
    collection: Literal["fsd50k", "loops"]
    file: str
    title: str
    # Whatever is None has no trustworthy label, and is not scored.
    category: str | None
    sub_category: str | None
    bpm: float | None
    key: str | None

    def path_in(self, folder: Path) -> Path:
        return folder / self.collection / Path(self.file).name


class WebFile(io.RawIOBase):
    """Reads any part of a file on the web."""

    def __init__(self, url: str) -> None:
        self._url = url
        self._position = 0
        with self._request("bytes=0-0") as response:
            self._size = int(response.headers["Content-Range"].rpartition("/")[2])

    def readable(self) -> bool:
        return True

    def seekable(self) -> bool:
        return True

    def tell(self) -> int:
        return self._position

    def seek(self, offset: int, whence: int = io.SEEK_SET) -> int:
        base = {io.SEEK_SET: 0, io.SEEK_CUR: self._position, io.SEEK_END: self._size}[whence]
        self._position = base + offset
        return self._position

    def readinto(self, buffer: Any) -> int:  # noqa: ANN401
        end = min(self._position + len(buffer), self._size)
        if self._position >= end:
            return 0
        with self._request(f"bytes={self._position}-{end - 1}") as response:
            data = response.read()
        buffer[: len(data)] = data
        self._position += len(data)
        return len(data)

    def _request(self, part: str) -> Any:  # noqa: ANN401
        request = urllib.request.Request(self._url, headers={"Range": part})  # noqa: S310
        response = urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS)  # noqa: S310
        if response.status != 206:
            raise OSError("The site did not send just a part of the file.")
        return response


def read_list(path: Path = SOUND_LIST) -> list[LabeledSound]:
    with path.open(encoding="utf-8", newline="") as file:
        return [
            LabeledSound(
                split="tune" if row["split"] == "tune" else "test",
                collection="loops" if row["collection"] == "loops" else "fsd50k",
                file=row["file"],
                title=row["title"],
                category=row["category"] or None,
                sub_category=row["sub_category"] or None,
                bpm=float(row["bpm"]) if row["bpm"] else None,
                key=row["key"] or None,
            )
            for row in csv.DictReader(file)
        ]


def fetch_sounds(sounds: list[LabeledSound], folder: Path) -> None:
    missing = [sound for sound in sounds if not sound.path_in(folder).exists()]
    clips = [sound for sound in missing if sound.collection == "fsd50k"]
    loops = [sound for sound in missing if sound.collection == "loops"]
    for name in ("fsd50k", "loops"):
        (folder / name).mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(CONNECTIONS) as pool:
        jobs = [pool.submit(_fetch_clip, sound, folder) for sound in clips]
        # Each part opens the archive for itself, because one reader has only one position.
        jobs += [
            pool.submit(_fetch_loops, loops[part::CONNECTIONS], folder)
            for part in range(CONNECTIONS)
        ]
        for job in jobs:
            job.result()


def _fetch_clip(sound: LabeledSound, folder: Path) -> None:
    url = f"{FSD50K_URL}/{sound.file}"
    with urllib.request.urlopen(url, timeout=TIMEOUT_SECONDS) as response:  # noqa: S310
        _save(sound.path_in(folder), response.read())


def _fetch_loops(sounds: list[LabeledSound], folder: Path) -> None:
    if not sounds:
        return
    with zipfile.ZipFile(io.BufferedReader(WebFile(LOOPS_URL), READ_AHEAD_BYTES)) as archive:
        for sound in sounds:
            _save(sound.path_in(folder), archive.read(sound.file))


def _save(path: Path, data: bytes) -> None:
    # A name of its own until it is complete, so a stopped download is not taken for a sound.
    partial = path.with_name(path.name + ".part")
    partial.write_bytes(data)
    partial.replace(path)
