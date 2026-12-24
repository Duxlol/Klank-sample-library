"""Reads audio out of .zip, split .zip and .tar.gz archives, one file at a time."""

import io
import tarfile
import zipfile
from bisect import bisect_right
from collections.abc import Iterator
from pathlib import Path
from typing import BinaryIO


class JoinedFiles(io.RawIOBase):
    """Presents several files as one, so a split archive needs no second copy on disk."""

    def __init__(self, files: list[BinaryIO], sizes: list[int]) -> None:
        self._files = files
        self.starts = [sum(sizes[:index]) for index in range(len(sizes))]
        self._size = sum(sizes)
        self._position = 0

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

    def read(self, size: int = -1) -> bytes:
        remaining = max(self._size - self._position, 0)
        if size < 0 or size > remaining:
            size = remaining
        parts = []
        while size:
            index = bisect_right(self.starts, self._position) - 1
            end = self.starts[index + 1] if index + 1 < len(self.starts) else self._size
            file = self._files[index]
            file.seek(self._position - self.starts[index])
            part = file.read(min(size, end - self._position))
            if not part:
                raise EOFError("a part of the archive is shorter than expected")
            parts.append(part)
            self._position += len(part)
            size -= len(part)
        return b"".join(parts)

    def close(self) -> None:
        for file in self._files:
            file.close()
        super().close()


def open_zip(parts: list[Path]) -> zipfile.ZipFile:
    """Open a zip. For a split one, pass every part in order, ending with the .zip."""
    if len(parts) == 1:
        return zipfile.ZipFile(parts[0])
    return open_split_zip(
        [path.open("rb") for path in parts], [path.stat().st_size for path in parts]
    )


def open_split_zip(files: list[BinaryIO], sizes: list[int]) -> zipfile.ZipFile:
    # Python refuses archives split into parts, so present this one as a single plain zip:
    # drop the zip64 end records, which only repeat values that also fit the plain one.
    files[-1].seek(sizes[-1] - 98)
    tail = files[-1].read(98)
    end_record = tail[-22:]
    if not end_record.startswith(b"PK\x05\x06"):
        raise zipfile.BadZipFile("the last part does not end like a zip file")
    has_zip64 = tail.startswith(b"PK\x06\x06") and tail[56:60] == b"PK\x06\x07"
    list_end = sizes[-1] - (98 if has_zip64 else 22)
    joined = JoinedFiles([*files, io.BytesIO(end_record)], [*sizes[:-1], list_end, 22])
    archive = zipfile.ZipFile(joined)

    # Split archives count each offset from the start of its own part. zipfile assumes one
    # file and shifts every offset by the start of the part that holds the file list.
    shift = joined.starts[len(files) - 1]
    for entry in archive.infolist():
        entry.header_offset += joined.starts[entry.volume] - shift
        entry._end_offset = None  # type: ignore[attr-defined]
    return archive


def read_tar_gz(path: Path) -> Iterator[tuple[str, bytes]]:
    with tarfile.open(path, "r|gz") as archive:
        for member in archive:
            if member.isfile() and (file := archive.extractfile(member)):
                yield member.name, file.read()
