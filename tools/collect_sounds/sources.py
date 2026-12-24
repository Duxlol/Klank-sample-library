"""The approved sources, and how to read each one's sounds, authors and licenses.

docs/sources.md explains why each source is allowed. Order matters: where the Freesound
collections overlap, the first one wins, so the lower-quality percussion set comes last.
"""

import csv
import io
import json
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import Any

from archives import open_zip, read_tar_gz
from download import RemoteFile
from licenses import CC0, CC_BY_4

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


@dataclass(frozen=True)
class Source:
    id: str
    name: str
    files: list[RemoteFile]
    unpacked_bytes: int
    sounds: Callable[[dict[str, Path]], Iterator[Sound]]

    @property
    def download_bytes(self) -> int:
        return sum(file.size for file in self.files)


def _zenodo(record: int, name: str, size: int, md5: str) -> RemoteFile:
    url = f"https://zenodo.org/api/records/{record}/files/{name}/content"
    return RemoteFile(name, url, size, md5)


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


def _fsd50k_sounds(paths: dict[str, Path]) -> Iterator[Sound]:
    with (
        open_zip([paths["FSD50K.metadata.zip"]]) as metadata,
        open_zip([paths["FSD50K.ground_truth.zip"]]) as truth,
    ):
        for part, names in FSD50K_PARTS.items():
            clips = json.loads(metadata.read(f"FSD50K.metadata/{part}_clips_info_FSD50K.json"))
            table = truth.read(f"FSD50K.ground_truth/{part}.csv").decode("utf-8")
            labels = {row["fname"]: row["labels"] for row in csv.DictReader(io.StringIO(table))}
            with open_zip([paths[name] for name in names]) as audio:
                for entry in audio.namelist():
                    if not entry.endswith(".wav"):
                        continue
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


def _loop_sounds(paths: dict[str, Path]) -> Iterator[Sound]:
    with open_zip([paths["FSL10K.zip"]]) as archive:
        loops = json.loads(archive.read("metadata.json"))
        for entry in archive.namelist():
            if not (entry.startswith("audio/") and entry.endswith(".wav")):
                continue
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


def _percussion_sounds(paths: dict[str, Path]) -> Iterator[Sound]:
    credits = json.loads(paths["licenses.txt"].read_text(encoding="utf-8"))
    with open_zip([paths["one_shot_percussive_sounds.zip"]]) as archive:
        for entry in archive.namelist():
            if not entry.endswith(".wav"):
                continue
            sound_id = PurePosixPath(entry).stem
            yield _freesound(
                sound_id,
                credits.get(sound_id, {}),
                "Percussion One-Shots",
                ["percussion", "one-shot"],
                "licenses.txt, https://zenodo.org/records/3665275",
                lambda entry=entry: archive.read(entry),  # type: ignore[misc]
            )


GUITAR_ZIPS = {
    "BluesDriver.zip": (486282388, "b1d6dce9064a25a1cff2a0c40c30a2e4"),
    "Chorus.zip": (440084981, "3698b3b1756917f93dadf27517d48479"),
    "Clean.zip": (431036829, "cdb1b401960f56becc8640387910e78a"),
    "Digital-Delay.zip": (431762831, "4a25d57bcb0083667bade7b3c42460bc"),
    "Flanger.zip": (442229457, "f3f7b39c895a400d35c5b1314a1122bd"),
    "Hall-Reverb.zip": (443452670, "c173bebdcbed50d4bc8803e0b30d6517"),
    "Phaser.zip": (428640814, "1842e2643dd34d7285a77506ca540df3"),
    "Plate-Reverb.zip": (433469529, "abbcc68d692f323e8af6aeb8d478c40d"),
    "RAT.zip": (487361491, "afe9fc757a51d04126c23159706f4e8e"),
    "Spring-Reverb.zip": (442162173, "21afc47594ed8f37db008f313e50c634"),
    "Sweep-Echo.zip": (436888284, "ea6dda440e9af6a19173facdf2bf17ac"),
    "TapeEcho.zip": (437933126, "77adf4a6a8ed4eb566b2b8e77735c7dc"),
    "TubeScreamer.zip": (471923566, "b9c46ed65037d0bd17bdf82dc3125beb"),
}


def _guitar_sounds(paths: dict[str, Path]) -> Iterator[Sound]:
    for path in paths.values():
        with open_zip([path]) as archive:
            for entry in archive.namelist():
                if not entry.endswith(".wav"):
                    continue
                effect, pickup, note = PurePosixPath(entry).with_suffix("").parts[-3:]
                # Files are named string-fret, with at least one exception in the published set.
                string, dash, fret = note.partition("-")
                position = f"string {string} fret {fret}" if dash else note
                title = f"Electric Guitar {effect} {pickup} {position}"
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


def _tinysol_sounds(paths: dict[str, Path]) -> Iterator[Sound]:
    table = paths["TinySOL_metadata.csv"].read_text(encoding="utf-8")
    notes = {row["Path"]: row for row in csv.DictReader(io.StringIO(table))}
    for name, data in read_tar_gz(paths["TinySOL.tar.gz"]):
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


def _versilian(
    id: str, name: str, repository: str, commit: str, size: int, unpacked: int
) -> Source:
    page = f"https://github.com/sgossner/{repository}"

    def sounds(paths: dict[str, Path]) -> Iterator[Sound]:
        with open_zip(list(paths.values())) as archive:
            for entry in archive.namelist():
                path = PurePosixPath(*PurePosixPath(entry).parts[1:])
                if entry.endswith("/") or path.suffix.lower() not in AUDIO_TYPES:
                    continue
                yield Sound(
                    key=f"{id}:{path}",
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

    archive = RemoteFile(f"{repository}.zip", f"{page}/archive/{commit}.zip", size)
    return Source(id, name, [archive], unpacked, sounds)


SOURCES = [
    Source(
        "fsd50k",
        "FSD50K",
        [
            _zenodo(4060432, name, size, md5)
            for name, size, md5 in [
                ("FSD50K.metadata.zip", 6700838, "b9ea0c829a411c1d42adb9da539ed237"),
                ("FSD50K.ground_truth.zip", 334701, "ca27382c195e37d2269c4c866dd73485"),
                ("FSD50K.dev_audio.z01", 3221225472, "faa7cf4cc076fc34a44a479a5ed862a3"),
                ("FSD50K.dev_audio.z02", 3221225472, "8f9b66153e68571164fb1315d00bc7bc"),
                ("FSD50K.dev_audio.z03", 3221225472, "1196ef47d267a993d30fa98af54b7159"),
                ("FSD50K.dev_audio.z04", 3221225472, "d088ac4e11ba53daf9f7574c11cccac9"),
                ("FSD50K.dev_audio.z05", 3221225472, "81356521aa159accd3c35de22da28c7f"),
                ("FSD50K.dev_audio.zip", 2306663327, "c480d119b8f7a7e32fdb58f3ea4d6c5a"),
                ("FSD50K.eval_audio.z01", 3221225472, "3090670eaeecc013ca1ff84fe4442aeb"),
                ("FSD50K.eval_audio.zip", 3037675767, "6fa47636c3a3ad5c7dfeba99f2637982"),
            ]
        ],
        30_000_000_000,
        _fsd50k_sounds,
    ),
    Source(
        "loops",
        "Freesound Loops",
        [_zenodo(3967852, "FSL10K.zip", 8841802341, "c260a1203a82c1dda80ec1de75e5e23f")],
        10_000_000_000,
        _loop_sounds,
    ),
    Source(
        "percussion",
        "Percussion One-Shots",
        [
            _zenodo(3665275, "licenses.txt", 1350776, "25f95a0e38d3ac4ae868f56c378fbccb"),
            _zenodo(
                3665275,
                "one_shot_percussive_sounds.zip",
                112614838,
                "278994c2a7b92a24a4daad99f40c13db",
            ),
        ],
        140_000_000,
        _percussion_sounds,
    ),
    Source(
        "guitar",
        "Electric Guitar",
        [_zenodo(7044411, name, size, md5) for name, (size, md5) in GUITAR_ZIPS.items()],
        6_500_000_000,
        _guitar_sounds,
    ),
    Source(
        "tinysol",
        "TinySOL",
        [
            _zenodo(3685367, "TinySOL_metadata.csv", 317576, "a86c9bb115f69e61f2f25872e397fc4a"),
            _zenodo(3685367, "TinySOL.tar.gz", 1026917185, "36030a7fe389da86c3419e5ee48e3b7f"),
        ],
        1_500_000_000,
        _tinysol_sounds,
    ),
    _versilian(
        "vcsl",
        "VCSL",
        "VCSL",
        "c1ea7bcc3c7309650ab0da9d15c9cd1fbc4a4c7e",
        5_000_000_000,
        6_000_000_000,
    ),
    _versilian(
        "vsco2",
        "VSCO 2",
        "VSCO-2-CE",
        "440300901dfe9275fd84e0b7763af1f8443ae62e",
        3_000_000_000,
        4_000_000_000,
    ),
]
