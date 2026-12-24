"""Downloads large files, continuing partial ones after an interruption."""

import hashlib
import io
import time
import urllib.error
import urllib.request
import zipfile
from collections.abc import Callable
from dataclasses import dataclass
from http.client import HTTPException
from pathlib import Path
from typing import Any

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


class RemoteReader(io.RawIOBase):
    """Reads any part of a file on the web, so a few sounds don't need the whole archive."""

    def __init__(self, remote: RemoteFile) -> None:
        self._remote = remote
        self._position = 0

    def readable(self) -> bool:
        return True

    def seekable(self) -> bool:
        return True

    def tell(self) -> int:
        return self._position

    def seek(self, offset: int, whence: int = io.SEEK_SET) -> int:
        base = {io.SEEK_SET: 0, io.SEEK_CUR: self._position, io.SEEK_END: self._remote.size}
        self._position = base[whence] + offset
        return self._position

    def readinto(self, buffer: Any) -> int:  # noqa: ANN401
        size = min(len(buffer), self._remote.size - self._position)
        if size <= 0:
            return 0
        buffer[:size] = self._fetch(self._position, size)
        self._position += size
        return size

    def _fetch(self, start: int, size: int) -> bytes:
        for wait in (*RETRY_WAITS, None):
            try:
                with _open(self._remote.url, f"bytes={start}-{start + size - 1}") as response:
                    if response.status != 206:
                        raise DownloadError(f"{self._remote.name}: the site sent the wrong part")
                    data: bytes = response.read()
                if len(data) == size:
                    return data
                problem = "the connection closed early"
            except (OSError, HTTPException) as error:
                problem = str(error)
            if wait is not None:
                time.sleep(wait)
        raise DownloadError(f"{self._remote.name}: {problem}")


def _open(url: str, part: str | None) -> Any:  # noqa: ANN401
    headers = {"User-Agent": "sound-collector"}
    if part:
        headers["Range"] = part
    # The addresses are fixed in sources.py, so no other kind of link can get here.
    request = urllib.request.Request(url, headers=headers)  # noqa: S310
    return urllib.request.urlopen(request, timeout=60)  # noqa: S310


def _continue(remote: RemoteFile, partial: Path, report: Callable[[str, int, int], None]) -> None:
    done = _size(partial)
    if remote.md5 and done >= remote.size:
        return
    with _open(remote.url, f"bytes={done}-" if done else None) as response:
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
