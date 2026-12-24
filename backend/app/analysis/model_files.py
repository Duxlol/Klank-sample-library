"""Downloads the AI model once and checks that it arrived intact."""

import hashlib
import urllib.request
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from pathlib import Path

# One exact version, so the results never change by themselves.
REVISION = "c28f2883575e590e04d3146ff0713c2448d691ba"
BASE_URL = f"https://huggingface.co/Xenova/clap-htsat-unfused/resolve/{REVISION}"
CHUNK_BYTES = 1 << 20
TIMEOUT_SECONDS = 60


class DamagedDownloadError(Exception):
    """The downloaded file is not the one we expect."""


@dataclass(frozen=True)
class ModelFile:
    name: str
    url: str
    size: int
    sha256: str


def download_model(
    folder: Path, files: tuple[ModelFile, ...], report: Callable[[int, int], None]
) -> None:
    """Fetch what is missing. `report` gets the bytes done so far and the total."""
    folder.mkdir(parents=True, exist_ok=True)
    total = sum(file.size for file in files)
    done = 0
    for file in files:
        # Files only get their final name once they are checked, so an existing one is complete.
        if not (folder / file.name).exists():
            for received in _download(file, folder):
                report(done + received, total)
        done += file.size
        report(done, total)


def _download(file: ModelFile, folder: Path) -> Iterator[int]:
    partial = folder / f"{file.name}.part"
    digest = hashlib.sha256()
    received = 0
    # The addresses are fixed in this file, so no other kind of link can get here.
    with (
        urllib.request.urlopen(file.url, timeout=TIMEOUT_SECONDS) as response,  # noqa: S310
        partial.open("wb") as output,
    ):
        while chunk := response.read(CHUNK_BYTES):
            output.write(chunk)
            digest.update(chunk)
            received += len(chunk)
            yield received
    if digest.hexdigest() != file.sha256:
        partial.unlink()
        raise DamagedDownloadError(f"{file.name} did not arrive intact. Try again.")
    partial.replace(folder / file.name)
