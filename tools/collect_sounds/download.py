"""Downloads large files, continuing partial ones after an interruption."""

import hashlib
import time
import urllib.error
import urllib.request
import zipfile
from collections.abc import Callable
from dataclasses import dataclass
from http.client import HTTPException
from pathlib import Path

CHUNK = 1 << 20
RETRY_WAITS = (5, 15, 60, 120, 300)


class DownloadError(Exception):
    pass


@dataclass(frozen=True)
class RemoteFile:
    name: str
    url: str
    size: int
    # GitHub publishes no checksum for its zips. Those are only checked for being whole.
    md5: str | None = None


def fetch(remote: RemoteFile, folder: Path, report: Callable[[str, int, int], None]) -> Path:
    """Return the finished file in `folder`, downloading whatever is still missing."""
    target = folder / remote.name
    if target.exists():
        return target
    folder.mkdir(parents=True, exist_ok=True)
    partial = target.with_name(target.name + ".part")

    # The waits start over whenever data arrives, so only a lasting outage gives up.
    failures = 0
    while True:
        before = _size(partial)
        try:
            _continue(remote, partial, report)
            break
        except (OSError, HTTPException) as error:
            if isinstance(error, urllib.error.HTTPError) and error.code in (401, 403, 404, 410):
                raise DownloadError(f"{remote.name}: the site answered {error.code}") from error
            if _is_disk_error(error):
                raise
            failures = 0 if _size(partial) > before else failures + 1
            if failures >= len(RETRY_WAITS):
                raise DownloadError(f"{remote.name}: {error}") from error
            time.sleep(RETRY_WAITS[failures])

    if remote.md5 and _md5(partial) != remote.md5:
        partial.unlink()
        raise DownloadError(f"{remote.name}: the download was damaged and has been removed")
    if remote.md5 is None and not zipfile.is_zipfile(partial):
        partial.unlink()
        raise DownloadError(f"{remote.name}: the download was incomplete and has been removed")
    partial.replace(target)
    return target


def _continue(remote: RemoteFile, partial: Path, report: Callable[[str, int, int], None]) -> None:
    done = _size(partial)
    if remote.md5 and done >= remote.size:
        return
    headers = {"User-Agent": "sound-collector"}
    if done:
        headers["Range"] = f"bytes={done}-"
    # The addresses are fixed in sources.py, so no other kind of link can get here.
    request = urllib.request.Request(remote.url, headers=headers)  # noqa: S310
    with urllib.request.urlopen(request, timeout=60) as response:  # noqa: S310
        if response.status != 206:
            done = 0
        length = response.headers.get("Content-Length")
        expected = done + int(length) if length else None
        with partial.open("ab" if done else "wb") as output:
            while chunk := response.read(CHUNK):
                output.write(chunk)
                done += len(chunk)
                report(remote.name, done, expected or remote.size)
    if expected is not None and done != expected:
        raise ConnectionError("the connection closed early")


def _is_disk_error(error: BaseException) -> bool:
    return isinstance(error, PermissionError) or getattr(error, "errno", None) == 28


def _size(path: Path) -> int:
    return path.stat().st_size if path.exists() else 0


def _md5(path: Path) -> str:
    with path.open("rb") as file:
        return hashlib.file_digest(file, "md5").hexdigest()
