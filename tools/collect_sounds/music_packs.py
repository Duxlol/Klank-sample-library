"""Vocals, loops and drums from Producer Space and Signature Sounds.

Producer Space is fetched one file at a time from the Internet Archive, so that its spoken words
can stay there. The owner downloads the zips of Signature Sounds, because its site does not say
whether a program may.
"""

import json
import re
import zipfile
from collections.abc import Iterator
from dataclasses import dataclass
from functools import partial
from pathlib import Path, PurePosixPath
from typing import Any
from urllib.parse import quote

from download import DownloadError, RemoteFile, fetch_page, fetch_small
from licenses import CC0, allowed_license
from readers import AUDIO_TYPES, Files, Sound
from sources import Source

ITEM = "producer-space-cc0-sample-library"
ARCHIVE_PAGE = f"https://archive.org/details/{ITEM}"
# The starts of folder names, because the shouts come in two packs.
PRODUCER_SPACE_PACKS = (
    "Dance Vocal Shouts",
    "Euphoric Trance Vocals",
    "Provocative Whispers",
    "Soulful House Vocals",
    "Spanish Dance Vocals",
    "Vocal Percussion FX",
)

HOME = "https://signaturesounds.org/"


@dataclass(frozen=True)
class Pack:
    """`words` are in the name of its zip, which is often not the name on the site."""

    name: str
    words: tuple[str, ...]
    page: str = HOME

    @property
    def id(self) -> str:
        return "signature-" + "-".join(re.findall(r"[a-z0-9]+", self.name.lower()))


def _pack(name: str, words: str, page: str) -> Pack:
    return Pack(name, tuple(words.split()), f"{HOME}store/p/{page}")


# Each page said CC0 on 2026-12-29. Three packs are only on the home page.
# "Trap Vault 808s" and "Kick Drums 2" come before the packs whose words they also have.
SIGNATURE_PACKS = (
    _pack("FUTURA Future House", "future house", "futura-future-house"),
    _pack("Folk Guitar Loops", "folk guitar", "folk-guitar-loops-and-midi"),
    _pack("Synthetic Guitar Loops", "plucked energetic", "synthetic-guitar-loops"),
    _pack(
        "Grand Piano Loops",
        "grand piano",
        "grand-piano-loops-midi-free-download-cc0-wav-sample-pack-",
    ),
    _pack("Zither Loops", "zither", "basic-zither-loops-free-download-cc0-wav-sample-pack-"),
    _pack("Trap Vault 808s", "trap 808", "trap-vault-808s"),
    _pack(
        "Trap Vault Drum Loops",
        "trap vault",
        "trap-vault-drum-loops-free-download-cc0-wav-sample-pack-",
    ),
    _pack("Industrial Drum Loops", "industrial drum", "industrial-drum-loops"),
    _pack(
        "Wartime Drum Loops",
        "wartime drum",
        "wartime-drum-loops-free-download-cc0-wav-sample-pack-",
    ),
    _pack("4X4 Kick Loops", "4x4 kick", "4x4-kick-loops"),
    Pack("Warm House Loops", ("warm", "house")),
    Pack("Celestial Choir Loops", ("celestial", "choir")),
    Pack("Japanese Styles Loops", ("japanese", "loops")),
    _pack(
        "Homemade Drum Kit",
        "homemade drum",
        "homemade-drum-kit-free-download-cc0-wav-sample-pack-",
    ),
    _pack(
        "Forest Organics Drum Kit",
        "forest kit",
        "forest-organics-drum-kit-free-download-cc0-wav-sample-pack-",
    ),
    _pack(
        "Fred Again Style Drum Kit",
        "fred again",
        "fred-again-style-drum-kit-free-download-cc0-wav-sample-pack-",
    ),
    _pack(
        "Multi-Genre Kick Drums 2",
        "multi kick vol2",
        "multi-genre-kick-drums-vol-2-free-download-cc0-wav-sample-pack-",
    ),
    _pack(
        "Multi-Genre Kick Drums",
        "multi genre kick",
        "multi-genre-kick-drums-free-download-cc0-wav-sample-pack-",
    ),
    _pack(
        "Burial-Style Kick Drums",
        "burial kick",
        "burial-style-kick-drums-free-download-cc0-wav-sample-pack-",
    ),
)


def producer_space_sounds(paths: Files) -> Iterator[Sound]:
    item = json.loads(fetch_page(f"https://archive.org/metadata/{ITEM}"))
    license_url = item["metadata"].get("licenseurl")
    if allowed_license(license_url) is None:
        raise DownloadError(f"{ARCHIVE_PAGE} no longer says that the sounds are CC0")
    wanted = [(pack, file) for file in item["files"] if (pack := _producer_space_pack(file))]
    for start in PRODUCER_SPACE_PACKS:
        if not any(pack.startswith(start) for pack, _ in wanted):
            raise DownloadError(f"{ARCHIVE_PAGE} has no pack called {start}")
    for pack, file in wanted:
        path = PurePosixPath(file["name"])
        url = f"https://archive.org/download/{ITEM}/{quote(file['name'])}"
        remote = RemoteFile(path.name, url, int(file["size"]), file["md5"])
        yield Sound(
            key=f"producerspace:{path}",
            folder=f"Producer Space/{pack}",
            title=path.stem,
            file_stem=path.stem,
            file_type=path.suffix.lower(),
            author="Producer Space",
            license_url=license_url,
            license_evidence=f"https://producerspace.com/license and {ARCHIVE_PAGE}",
            source_url=ARCHIVE_PAGE,
            tags=[pack],
            read=partial(fetch_small, remote),
        )


def _producer_space_pack(file: dict[str, Any]) -> str | None:
    # The Internet Archive adds its own MP3 copies and pictures, which are not "original".
    path = PurePosixPath(file["name"])
    if file.get("source") != "original" or path.suffix.lower() != ".wav":
        return None
    return next((part for part in path.parts[:-1] if part.startswith(PRODUCER_SPACE_PACKS)), None)


PRODUCER_SPACE = Source(
    "producer-space", "Producer Space", [], 1_600_000_000, producer_space_sounds
)


def signature_sources(folder: Path) -> list[Source]:
    """One source for each zip in the folder, so that others can be added later."""
    found: dict[str, Source] = {}
    for path in sorted(folder.glob("*.zip")):
        pack = _pack_of(path)
        if pack is None:
            print(f"  Left out {path.name}, because it is not on the list of checked packs.")
        elif pack.id not in found:
            # Audio hardly gets smaller in a zip, so twice its size is always enough.
            size = 2 * path.stat().st_size
            sounds = partial(_signature_sounds, path=path, pack=pack)
            found[pack.id] = Source(pack.id, f"Signature Sounds/{pack.name}", [], size, sounds)
    print(f"Found {len(found)} of the {len(SIGNATURE_PACKS)} packs in {folder}")
    for pack in SIGNATURE_PACKS:
        if pack.id not in found:
            print(f"  Not there: {pack.name}")
    return list(found.values())


def _pack_of(path: Path) -> Pack | None:
    name = "".join(re.findall(r"[a-z0-9]+", path.stem.lower()))
    return next((p for p in SIGNATURE_PACKS if all(word in name for word in p.words)), None)


def _signature_sounds(paths: Files, path: Path, pack: Pack) -> Iterator[Sound]:
    with zipfile.ZipFile(path) as archive:
        entries = [entry for entry in archive.namelist() if _is_audio(PurePosixPath(entry))]
        if not entries:
            raise zipfile.BadZipFile(f"there are no sounds in {path.name}")
        for entry in entries:
            file = PurePosixPath(entry)
            # "01.wav" says nothing once it is in a list with other sounds.
            has_word = re.search(r"[A-Za-z]{3}", file.stem)
            title = file.stem if has_word else f"{pack.name} {file.stem}"
            yield Sound(
                key=f"signaturesounds:{pack.id}/{entry}",
                folder=f"Signature Sounds/{pack.name}",
                title=title,
                file_stem=title,
                file_type=file.suffix.lower(),
                author="Signature Sounds",
                license_url=CC0.url,
                license_evidence=f"CC0 on {pack.page}, read on 2026-12-29",
                source_url=pack.page,
                tags=[pack.name, *file.parts[:-1]],
                read=partial(archive.read, entry),
            )


def _is_audio(path: PurePosixPath) -> bool:
    # Macs add a hidden "._" twin of every file.
    return path.suffix.lower() in AUDIO_TYPES and not path.name.startswith(".")
