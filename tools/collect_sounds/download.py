"""Downloads large files, continuing partial ones after an interruption."""

import hashlib
import io
import time
import urllib.error
import urllib.request
import zipfile
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from http.client import HTTPException
from pathlib import Path
from typing import Any

# Zenodo sends about 1 MB/s per connection. Four at once is faster, and eight
# were slower again.
CONNECTIONS = 4
PART_SIZE = 4 << 20
STEP = CONNECTIONS * PART_SIZE
RETRY_WAITS = (5, 15, 60, 120, 300)

Report = Callable[[str, int, int], None]


class DownloadError(Exception):
    pass


@dataclass(frozen=True)
class RemoteFile:
    name: str
    url: str
    size: int
    # GitHub publishes no checksum for its zips. Those are only checked for being whole.
    md5: str | None = None


def fetch(remote: RemoteFile, folder: Path, report: Report) -> Path:
    """Return the finished file in `folder`, downloading whatever is still missing."""
    target = folder / remote.name
    if target.exists():
        return target
    folder.mkdir(parents=True, exist_ok=True)
    partial = target.with_name(target.name + ".part")
    if remote.md5:
        _add_missing_parts(remote, partial, report)
        whole = _md5(partial) == remote.md5
    else:
        _with_retries(remote, lambda: _download_in_one_go(remote, partial, report))
        whole = zipfile.is_zipfile(partial)
    if not whole:
        partial.unlink()
        raise DownloadError(f"{remote.name}: the download was damaged and has been removed")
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
        data = read_range(self._remote, self._position, len(buffer))
        buffer[: len(data)] = data
        self._position += len(data)
        return len(data)


def read_range(remote: RemoteFile, start: int, size: int) -> bytes:
    end = min(start + size, remote.size)
    with ThreadPoolExecutor(CONNECTIONS) as pool:
        parts = pool.map(
            lambda first: _read_part(remote, first, min(first + PART_SIZE, end)),
            range(start, end, PART_SIZE),
        )
        return b"".join(parts)


def _read_part(remote: RemoteFile, start: int, end: int) -> bytes:
    def read() -> bytes:
        with _open(remote.url, f"bytes={start}-{end - 1}") as response:
            if response.status != 206:
                raise DownloadError(f"{remote.name}: the site sent the wrong part")
            data: bytes = response.read()
        if len(data) != end - start:
            raise ConnectionError("the connection closed early")
        return data

    return _with_retries(remote, read)


def fetch_small(remote: RemoteFile) -> bytes:
    """Return a file that fits in memory, once it has arrived intact."""
    data = read_range(remote, 0, remote.size)
    if hashlib.md5(data, usedforsecurity=False).hexdigest() != remote.md5:
        raise DownloadError(f"{remote.name}: the download was damaged")
    return data


def fetch_page(url: str) -> bytes:
    """Return a page whose size is not known beforehand."""

    def read() -> bytes:
        with _open(url, None) as response:
            data: bytes = response.read()
        return data

    return _with_retries(RemoteFile(url, url, 0), read)


def _add_missing_parts(remote: RemoteFile, partial: Path, report: Report) -> None:
    done = partial.stat().st_size if partial.exists() else 0
    with partial.open("ab") as output:
        while done < remote.size:
            data = read_range(remote, done, STEP)
            output.write(data)
            done += len(data)
            report(remote.name, done, remote.size)


def _download_in_one_go(remote: RemoteFile, partial: Path, report: Report) -> None:
    """GitHub makes its zips on request and can't send just a part of one."""
    done = 0
    with _open(remote.url, None) as response, partial.open("wb") as output:
        while chunk := response.read(1 << 20):
            output.write(chunk)
            done += len(chunk)
            report(remote.name, done, max(done, remote.size))


def _with_retries[T](remote: RemoteFile, action: Callable[[], T]) -> T:
    for wait in (*RETRY_WAITS, None):
        try:
            return action()
        except (OSError, HTTPException) as error:
            if wait is None or _is_permanent(error):
                raise DownloadError(f"{remote.name}: {error}") from error
        time.sleep(wait)
    raise AssertionError("the last attempt always returns or raises")


def _is_permanent(error: Exception) -> bool:
    if isinstance(error, urllib.error.HTTPError):
        return error.code in (401, 403, 404, 410)
    disk_is_full = getattr(error, "errno", None) == 28
    return disk_is_full or isinstance(error, PermissionError)


def _open(url: str, part: str | None) -> Any:  # noqa: ANN401
    headers = {"User-Agent": "sound-collector"}
    if part:
        headers["Range"] = part
    # The addresses are fixed in sources.py, so no other kind of link can get here.
    request = urllib.request.Request(url, headers=headers)  # noqa: S310
    return urllib.request.urlopen(request, timeout=60)  # noqa: S310


def _md5(path: Path) -> str:
    with path.open("rb") as file:
        return hashlib.file_digest(file, "md5").hexdigest()
