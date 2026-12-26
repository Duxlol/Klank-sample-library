"""Downloads the labeled sounds in eval/sounds.csv, without the large archives they are part of."""

import csv
import io
import time
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from email.message import Message
from http.client import HTTPException
from pathlib import Path
from typing import Any, Literal

SOUND_LIST = Path(__file__).parents[1] / "eval" / "sounds.csv"
FSD50K_URL = (
    "https://huggingface.co/datasets/Fhrozen/FSD50k/resolve/"
    "ccf1acaff12f3f4a4c10052dddafbb6d22152c9b"
)
LOOPS_URL = "https://zenodo.org/api/records/3967852/files/FSL10K.zip/content"
TIMEOUT_SECONDS = 60
RETRY_WAITS = (5, 20, 60)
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
    author: str

    def path_in(self, folder: Path) -> Path:
        return folder / self.collection / Path(self.file).name


class WebFile(io.RawIOBase):
    """Reads any part of a file on the web."""

    def __init__(self, url: str) -> None:
        self._url = url
        self._position = 0
        _, headers = download(url, "bytes=0-0")
        self._size = int(headers["Content-Range"].rpartition("/")[2])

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
        data, _ = download(self._url, f"bytes={self._position}-{end - 1}")
        buffer[: len(data)] = data
        self._position += len(data)
        return len(data)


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
                author=row["author"],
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
    data, _ = download(f"{FSD50K_URL}/{sound.file}")
    _save(sound.path_in(folder), data)


def _fetch_loops(sounds: list[LabeledSound], folder: Path) -> None:
    if not sounds:
        return
    with zipfile.ZipFile(io.BufferedReader(WebFile(LOOPS_URL), READ_AHEAD_BYTES)) as archive:
        for sound in sounds:
            _save(sound.path_in(folder), archive.read(sound.file))


def download(url: str, part: str | None = None) -> tuple[bytes, Message]:
    """Fetch a file, or the part of it named by a Range header."""
    request = urllib.request.Request(url, headers={"Range": part} if part else {})  # noqa: S310
    for wait in (*RETRY_WAITS, None):
        try:
            with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:  # noqa: S310
                if part and response.status != 206:
                    raise ValueError("The site did not send just a part of the file.")
                return response.read(), response.headers
        except (OSError, HTTPException):
            # Both sites are sometimes slow or briefly refuse.
            if wait is None:
                raise
        time.sleep(wait)
    raise AssertionError("the last attempt always returns or raises")


def _save(path: Path, data: bytes) -> None:
    # A name of its own until it is complete, so a stopped download is not taken for a sound.
    partial = path.with_name(path.name + ".part")
    partial.write_bytes(data)
    partial.replace(path)
