"""Reads the sounds, authors and licenses out of each source's own files."""

import csv
import io
import json
import zipfile
from collections.abc import Callable, Iterator, Mapping
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import Any

from archives import audio_entries, open_zip, read_tar_gz
from download import RemoteFile
from licenses import CC0, CC_BY_4, allowed_license

AUDIO_TYPES = {".wav", ".aif", ".aiff", ".flac", ".mp3", ".ogg"}


@dataclass(frozen=True)
class Sound:
    key: str
    folder: str
    title: str
    file_stem: str
    file_type: str
    author: str
    license_url: str | None
    license_evidence: str
    source_url: str
    tags: list[str]
    read: Callable[[], bytes]


# Each file a source needs, by name: a downloaded copy, or the original to read from the web.
Files = Mapping[str, Path | RemoteFile]


def _freesound(
    sound_id: str,
    info: dict[str, Any],
    folder: str,
    tags: list[str],
    evidence: str,
    read: Callable[[], bytes],
) -> Sound:
    title = _without_audio_type(info.get("title") or info.get("name") or f"Sound {sound_id}")
    return Sound(
        key=f"freesound:{sound_id}",
        folder=folder,
        title=title,
        file_stem=f"{title} [{sound_id}]",
        file_type=".wav",
        author=info.get("uploader") or info.get("username") or "",
        license_url=info.get("license"),
        license_evidence=evidence,
        source_url=f"https://freesound.org/s/{sound_id}/",
        tags=tags,
        read=read,
    )


def _without_audio_type(name: str) -> str:
    path = PurePosixPath(name)
    return name[: -len(path.suffix)] if path.suffix.lower() in AUDIO_TYPES else name


FSD50K_PARTS = {
    "dev": [f"FSD50K.dev_audio.z0{n}" for n in range(1, 6)] + ["FSD50K.dev_audio.zip"],
    "eval": ["FSD50K.eval_audio.z01", "FSD50K.eval_audio.zip"],
}


def fsd50k_sounds(paths: Files, limit: int | None = None) -> Iterator[Sound]:
    with (
        open_zip([paths["FSD50K.metadata.zip"]]) as metadata,
        open_zip([paths["FSD50K.ground_truth.zip"]]) as truth,
    ):
        for part, names in FSD50K_PARTS.items():
            if names[0] not in paths:
                continue
            clips = json.loads(metadata.read(f"FSD50K.metadata/{part}_clips_info_FSD50K.json"))
            table = truth.read(f"FSD50K.ground_truth/{part}.csv").decode("utf-8")
            labels = {row["fname"]: row["labels"] for row in csv.DictReader(io.StringIO(table))}
            with open_zip([paths[name] for name in names]) as audio:
                for entry in audio_entries(audio, limit):
                    sound_id = PurePosixPath(entry).stem
                    kinds = [k.replace("_", " ") for k in labels.get(sound_id, "").split(",") if k]
                    info = clips.get(sound_id, {})
                    yield _freesound(
                        sound_id,
                        info,
                        f"FSD50K/{kinds[0] if kinds else 'Other'}",
                        kinds + info.get("tags", []),
                        f"{part}_clips_info_FSD50K.json, https://zenodo.org/records/4060432",
                        lambda entry=entry, audio=audio: audio.read(entry),  # type: ignore[misc]
                    )


def loop_sounds(paths: Files, limit: int | None = None) -> Iterator[Sound]:
    with open_zip([paths["FSL10K.zip"]]) as archive:
        loops = json.loads(archive.read("metadata.json"))
        for entry in audio_entries(archive, limit):
            sound_id = PurePosixPath(entry).name.split("_")[0].removesuffix(".wav")
            info = loops.get(sound_id, {})
            bpm = (info.get("annotations") or {}).get("bpm")
            yield _freesound(
                sound_id,
                info,
                "Freesound Loops",
                info.get("tags", []) + ([f"{bpm} bpm"] if bpm else []),
                "metadata.json in FSL10K.zip, https://zenodo.org/records/3967852",
                lambda entry=entry: archive.read(entry),  # type: ignore[misc]
            )


def percussion_sounds(paths: Files) -> Iterator[Sound]:
    credits = json.loads(_on_disk(paths["licenses.txt"]).read_text(encoding="utf-8"))
    better_copies = _ids_in_better_collections(paths)
    with open_zip([paths["one_shot_percussive_sounds.zip"]]) as archive:
        for entry in audio_entries(archive, None):
            sound_id = PurePosixPath(entry).stem
            if sound_id in better_copies:
                continue
            yield _freesound(
                sound_id,
                credits.get(sound_id, {}),
                "Percussion One-Shots",
                ["percussion", "one-shot"],
                "licenses.txt, https://zenodo.org/records/3665275",
                lambda entry=entry: archive.read(entry),  # type: ignore[misc]
            )


def _ids_in_better_collections(paths: Files) -> set[str]:
    """Find sounds the small set must leave for the full one to add in better quality.

    The full set needs no such list, because it adds the better collections first.
    """
    ids: set[str] = set()
    if "FSD50K.metadata.zip" in paths:
        with open_zip([paths["FSD50K.metadata.zip"]]) as archive:
            for part in FSD50K_PARTS:
                ids |= _allowed_ids(archive, f"FSD50K.metadata/{part}_clips_info_FSD50K.json")
    if "FSL10K.zip" in paths:
        with open_zip([paths["FSL10K.zip"]]) as archive:
            ids |= _allowed_ids(archive, "metadata.json")
    return ids


def _allowed_ids(archive: zipfile.ZipFile, name: str) -> set[str]:
    sounds = json.loads(archive.read(name))
    return {id for id, info in sounds.items() if allowed_license(info.get("license"))}


def _on_disk(file: Path | RemoteFile) -> Path:
    if isinstance(file, RemoteFile):
        raise TypeError(f"{file.name} must be downloaded before it is read")
    return file


def guitar_sounds(paths: Files, limit: int | None = None) -> Iterator[Sound]:
    for path in paths.values():
        with open_zip([path]) as archive:
            for entry in audio_entries(archive, limit):
                effect, pickup, note = PurePosixPath(entry).with_suffix("").parts[-3:]
                # Files are named string-fret, or string.fret in one Flanger folder.
                string, fret = note.replace(".", "-").split("-")
                title = f"Electric Guitar {effect} {pickup} string {string} fret {fret}"
                yield Sound(
                    key=f"egfxset:{entry}",
                    folder=f"Electric Guitar/{effect}",
                    title=title,
                    file_stem=title,
                    file_type=".wav",
                    author="Hegel Pedroza, Gerardo Meza, Iran R. Roman (EGFxSet)",
                    license_url=CC_BY_4.url,
                    license_evidence="Record license, https://zenodo.org/records/7044411",
                    source_url="https://zenodo.org/records/7044411",
                    tags=["electric guitar", "one-shot", effect],
                    read=lambda entry=entry, archive=archive: archive.read(entry),  # type: ignore[misc]
                )


def tinysol_sounds(paths: Files) -> Iterator[Sound]:
    table = _on_disk(paths["TinySOL_metadata.csv"]).read_text(encoding="utf-8")
    notes = {row["Path"]: row for row in csv.DictReader(io.StringIO(table))}
    for name, data in read_tar_gz(_on_disk(paths["TinySOL.tar.gz"])):
        # The archive may wrap everything in a top folder that the table leaves out.
        path = "/".join(PurePosixPath(name).parts[-4:])
        note = notes.get(path)
        if note is None:
            continue
        stem = PurePosixPath(name).stem
        yield Sound(
            key=f"tinysol:{path}",
            folder=f"TinySOL/{note['Instrument (in full)']}",
            title=f"{note['Instrument (in full)']} {note['Pitch']} {note['Dynamics']}",
            file_stem=stem,
            file_type=".wav",
            author="Cella, Ghisi, Lostanlen, Lévy, Fineberg, Maresz (TinySOL)",
            license_url=CC_BY_4.url,
            license_evidence="Record license, https://zenodo.org/records/3685367",
            source_url="https://zenodo.org/records/3685367",
            tags=[note["Family"], note["Instrument (in full)"], note["Pitch"], "one-shot"],
            read=lambda data=data: data,  # type: ignore[misc]
        )


def versilian_sounds(paths: Files, name: str, page: str, commit: str) -> Iterator[Sound]:
    with open_zip(list(paths.values())) as archive:
        for entry in archive.namelist():
            # GitHub wraps everything in a folder named after the commit.
            path = PurePosixPath(*PurePosixPath(entry).parts[1:])
            if entry.endswith("/") or path.suffix.lower() not in AUDIO_TYPES:
                continue
            yield Sound(
                key=f"{page}/{path}",
                folder=f"{name}/{path.parent}",
                title=path.stem,
                file_stem=path.stem,
                file_type=path.suffix.lower(),
                author="Versilian Studios LLC",
                license_url=CC0.url,
                license_evidence=f"{page}/blob/{commit}/LICENSE",
                source_url=page,
                tags=list(path.parent.parts),
                read=lambda entry=entry: archive.read(entry),  # type: ignore[misc]
            )
