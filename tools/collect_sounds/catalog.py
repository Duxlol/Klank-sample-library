"""Keeps the collected sounds on disk, with one record per sound in sounds.jsonl."""

import hashlib
import json
import re
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path, PurePosixPath

from licenses import License
from readers import Sound

_FORBIDDEN = re.compile(r'[<>:"/\\|?*\x00-\x1f]')
_RESERVED = re.compile(r"(con|prn|aux|nul|com\d|lpt\d)(\..*)?", re.IGNORECASE)


@dataclass(frozen=True)
class Record:
    """Field names follow the `samples` and `sources` tables in the master plan."""

    key: str
    filepath: str
    sha256: str
    file_size: int
    title: str
    author: str
    source_url: str
    license_id: str
    license_url: str
    license_evidence: str
    retrieved_at: str
    tags: list[str]


class Catalog:
    def __init__(self, root: Path) -> None:
        self.root = root
        self._path = root / "sounds.jsonl"
        self.records = self._load()
        self._keys = {record.key for record in self.records}
        self._path_by_hash = {record.sha256: record.filepath for record in self.records}
        self._used_paths = {record.filepath.casefold() for record in self.records}

    def __contains__(self, key: str) -> bool:
        return key in self._keys

    def bytes_in(self, folder: str) -> int:
        """Return the size of the sounds saved under one top folder."""
        sizes = {r.filepath: r.file_size for r in self.records}
        return sum(size for path, size in sizes.items() if path.startswith(f"{folder}/"))

    def add(self, sound: Sound, license: License) -> bool:
        """Save a sound. Return False when an identical file was already here."""
        data = sound.read()
        sha256 = hashlib.sha256(data).hexdigest()
        # An identical file is stored once, but still gets a record so its credit is kept.
        existing = self._path_by_hash.get(sha256)
        filepath = existing or self._write(sound, data)
        self._append(
            Record(
                key=sound.key,
                filepath=filepath,
                sha256=sha256,
                file_size=len(data),
                title=sound.title,
                author=sound.author,
                source_url=sound.source_url,
                license_id=license.id,
                license_url=license.url,
                license_evidence=sound.license_evidence,
                retrieved_at=datetime.now(UTC).isoformat(timespec="seconds"),
                tags=sound.tags,
            )
        )
        return existing is None

    def _load(self) -> list[Record]:
        if not self._path.exists():
            return []
        content = self._path.read_bytes()
        # Being stopped mid-write leaves half a line. Drop it; that sound is added again.
        complete = content[: content.rfind(b"\n") + 1]
        if len(complete) != len(content):
            self._path.write_bytes(complete)
        return [Record(**json.loads(line)) for line in complete.decode("utf-8").split("\n") if line]

    def _write(self, sound: Sound, data: bytes) -> str:
        folder = PurePosixPath(*(safe_name(part) for part in PurePosixPath(sound.folder).parts))
        stem = safe_name(sound.file_stem)
        filepath = str(folder / f"{stem}{sound.file_type}")
        number = 2
        while filepath.casefold() in self._used_paths:
            filepath = str(folder / f"{stem} ({number}){sound.file_type}")
            number += 1
        target = self.root / filepath
        target.parent.mkdir(parents=True, exist_ok=True)
        partial = target.with_name(target.name + ".part")
        partial.write_bytes(data)
        partial.replace(target)
        return filepath

    def _append(self, record: Record) -> None:
        with self._path.open("ab") as file:
            file.write(json.dumps(asdict(record), ensure_ascii=False).encode("utf-8") + b"\n")
        self.records.append(record)
        self._keys.add(record.key)
        self._path_by_hash.setdefault(record.sha256, record.filepath)
        self._used_paths.add(record.filepath.casefold())


def safe_name(name: str) -> str:
    """Make a name Windows accepts, keeping a trailing [id] when shortening."""
    name = " ".join(_FORBIDDEN.sub(" ", name).split())
    if len(name) > 100:
        ending = match.group() if (match := re.search(r" \[\w+\]$", name)) else ""
        name = name[: 100 - len(ending)].rstrip() + ending
    name = name.strip(" .")
    if not name:
        return "untitled"
    return f"_{name}" if _RESERVED.fullmatch(name) else name
