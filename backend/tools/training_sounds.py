"""Collects the labeled sounds that the tagger learns from, as vectors of the AI model.

Only CC0, public domain and CC BY sounds are used, from collections that Klank's own library has
too: FSD50K, the Freesound Loop Dataset, and the first part of the library itself.
"""

import csv
import gzip
import hashlib
import io
import json
import logging
import re
import sqlite3
import tempfile
import zipfile
from collections import Counter
from collections.abc import Callable, Iterator
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from dataclasses import dataclass, field
from itertools import batched
from pathlib import Path
from typing import Any

import numpy as np

from app.analysis.checked_labels import MEANINGS, agree_on
from app.analysis.classify import Vectors
from app.analysis.clues import read_names
from app.analysis.taxonomy import Label
from app.ingest.audio_file import UnreadableAudioError
from tools.labeled_sounds import FSD50K_URL, LOOPS_URL, READ_AHEAD_BYTES, WebFile, download

FSD50K_LISTS = "https://zenodo.org/api/records/4060432/files/{}/content"
LIBRARY_LIST = "https://github.com/klank-sounds/sounds/releases/download/library-1/list.db.gz"
FREE_LICENSE = re.compile(r"creativecommons\.org/(publicdomain/(zero|mark)/1\.0|licenses/by/\d)")
# One person's drum kit can have thousands of nearly equal sounds.
MAX_PER_PERSON = 60
# There are far more everyday noises than anything else.
MAX_PER_KIND = 3000
SOUNDS_AT_ONCE = 8
SAVE_EVERY = 500

Embed = Callable[[Path], Vectors]


@dataclass(frozen=True)
class Source:
    collection: str
    file: str
    title: str
    author: str
    tags: list[str]
    checked: list[str] = field(default_factory=list)
    vector: Vectors | None = None


def collect_vectors(
    folder: Path, embed: Embed, left_out_authors: set[str], left_out_files: set[str]
) -> tuple[list[Vectors], list[Label]]:
    """The vectors and labels to learn from."""
    folder.mkdir(parents=True, exist_ok=True)
    per_person: Counter[tuple[str, Label]] = Counter()
    per_kind: Counter[Label] = Counter()
    chosen: list[tuple[Source, Label]] = []
    # Sorted by a hash, which is a random order that is the same every time.
    for source in sorted([*_fsd50k(), *_loops(), *_library()], key=_mixed):
        label = label_of(source)
        if label is None or source.author in left_out_authors or source.file in left_out_files:
            continue
        per_person[source.author, label] += 1
        if per_person[source.author, label] > MAX_PER_PERSON or per_kind[label] >= MAX_PER_KIND:
            continue
        per_kind[label] += 1
        chosen.append((source, label))
    vectors = _listen(folder / "vectors.npz", [source for source, _ in chosen], embed)
    found = [(vectors[source.file], label) for source, label in chosen if source.file in vectors]
    return [vector for vector, _ in found], [label for _, label in found]


def label_of(source: Source) -> Label | None:
    """What people heard in it, or else what its name says. Contradictions teach nothing."""
    path = Path("sounds", re.sub(r"\.\w{3,4}$", "", source.title.replace("/", " ")) + ".title")
    clues = read_names(path, Path("sounds"), source.tags)
    named = (clues.category, clues.sub_category) if clues.category else None
    if heard := agree_on(source.checked):
        return named if named and named[0] == heard[0] and not heard[1] else heard
    return None if any(label in MEANINGS for label in source.checked) else named


def _mixed(source: Source) -> str:
    return hashlib.sha256(source.file.encode()).hexdigest()


def _fsd50k() -> Iterator[Source]:
    lists = {}
    for name in ("metadata", "ground_truth"):
        data, _ = download(FSD50K_LISTS.format(f"FSD50K.{name}.zip"))
        lists[name] = zipfile.ZipFile(io.BytesIO(data))
    for part in ("dev", "eval"):
        clips = json.loads(lists["metadata"].read(f"FSD50K.metadata/{part}_clips_info_FSD50K.json"))
        table = lists["ground_truth"].read(f"FSD50K.ground_truth/{part}.csv").decode()
        for row in csv.DictReader(io.StringIO(table)):
            clip = clips.get(row["fname"], {})
            if FREE_LICENSE.search(clip.get("license") or ""):
                labels = row["labels"].replace("_", " ").split(",")
                file = f"clips/{part}/{row['fname']}.wav"
                yield Source("fsd50k", file, clip["title"], clip["uploader"], [], labels)


def _loops() -> Iterator[Source]:
    with _open_loops() as archive:
        loops: dict[str, dict[str, Any]] = json.loads(archive.read("metadata.json"))
        for file in archive.namelist():
            loop = loops.get(Path(file).name.split("_")[0], {})
            if FREE_LICENSE.search(loop.get("license") or "") and file.endswith(".wav"):
                yield Source("loops", file, loop["name"], loop["username"], loop["tags"])


def _open_loops() -> zipfile.ZipFile:
    return zipfile.ZipFile(io.BufferedReader(WebFile(LOOPS_URL), READ_AHEAD_BYTES))


def _library() -> Iterator[Source]:
    """Its list has the vectors already. The other sources have the sounds that are left out."""
    with tempfile.TemporaryDirectory() as folder:
        plain = Path(folder, "list.db")
        plain.write_bytes(gzip.decompress(download(LIBRARY_LIST)[0]))
        with closing(sqlite3.connect(plain)) as connection:
            rows = connection.execute(
                """
                SELECT sha256, filename, author, vector, (
                    SELECT group_concat(name, '|') FROM sound_tags WHERE sound_id = sounds.id
                ) AS tags
                FROM sounds JOIN sound_sources ON sound_id = sounds.id
                JOIN sources ON sources.id = source_id
                WHERE sounds.id IN (SELECT sound_id FROM sound_tags WHERE name = 'one-shot')
                """
            ).fetchall()
    for sha256, filename, author, small, tags in rows:
        vector = np.frombuffer(small, np.int8).astype(np.float32)
        # Every sound of the percussion collection has this tag, so it says nothing.
        words = [tag for tag in tags.split("|") if tag.lower() != "percussion"]
        title = re.sub(r" \[\d+\]", "", filename)
        yield Source(
            "library", sha256, title, author, words, vector=vector / np.linalg.norm(vector)
        )


def _listen(saved: Path, sources: list[Source], embed: Embed) -> dict[str, Vectors]:
    """Each file's vector. Saves them now and then, so an interruption loses little."""
    vectors: dict[str, Vectors] = {}
    if saved.exists():
        with np.load(saved) as earlier:
            vectors = dict(zip(earlier["files"], earlier["vectors"], strict=True))
    vectors |= {source.file: source.vector for source in sources if source.vector is not None}
    missing = [source for source in sources if source.file not in vectors]
    logging.info("Listening to %d sounds", len(missing))
    with ThreadPoolExecutor(SOUNDS_AT_ONCE) as pool:
        for batch in batched(missing, SAVE_EVERY, strict=False):
            # Each part opens the archive of loops for itself, as one reader has one position.
            parts = [batch[start::SOUNDS_AT_ONCE] for start in range(SOUNDS_AT_ONCE)]
            for found in pool.map(lambda part: _listen_to_part(part, embed), parts):
                vectors |= found
            np.savez(saved, files=np.array(list(vectors)), vectors=np.array(list(vectors.values())))
            logging.info("%d vectors saved", len(vectors))
    return vectors


def _listen_to_part(sources: tuple[Source, ...], embed: Embed) -> dict[str, Vectors]:
    vectors = {}
    archive = None
    with tempfile.TemporaryDirectory() as folder:
        for source in sources:
            path = Path(folder, "sound.wav")
            if source.collection == "loops":
                archive = archive or _open_loops()
                path.write_bytes(archive.read(source.file))
            else:
                path.write_bytes(download(f"{FSD50K_URL}/{source.file}")[0])
            try:
                vectors[source.file] = embed(path)
            except UnreadableAudioError as error:
                logging.info("Left out %s: %s", source.file, error)
    return vectors
