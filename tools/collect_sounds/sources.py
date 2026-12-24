"""The approved sources and the exact files each one is made of.

docs/sources.md explains why each source is allowed. Order matters: where the Freesound
collections overlap, the first one wins, so the lower-quality percussion set comes last.
"""

from collections.abc import Callable, Iterator
from dataclasses import dataclass
from functools import partial

from download import RemoteFile
from readers import (
    FSD50K_PARTS,
    Files,
    Sound,
    fsd50k_sounds,
    guitar_sounds,
    loop_sounds,
    percussion_sounds,
    tinysol_sounds,
    versilian_sounds,
)


@dataclass(frozen=True)
class Source:
    """`name` is also the folder its sounds go in."""

    id: str
    name: str
    files: list[RemoteFile]
    unpacked_bytes: int
    sounds: Callable[[Files], Iterator[Sound]]
    read_from_web: tuple[RemoteFile, ...] = ()

    @property
    def download_bytes(self) -> int:
        return sum(file.size for file in self.files)


def _zenodo(record: int, name: str, size: int, md5: str) -> RemoteFile:
    url = f"https://zenodo.org/api/records/{record}/files/{name}/content"
    return RemoteFile(name, url, size, md5)


def _versilian(
    id: str, name: str, repository: str, commit: str, size: int, unpacked: int
) -> Source:
    page = f"https://github.com/sgossner/{repository}"
    archive = RemoteFile(f"{repository}.zip", f"{page}/archive/{commit}.zip", size)
    sounds = partial(versilian_sounds, name=name, page=page, commit=commit)
    return Source(id, name, [archive], unpacked, sounds)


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
        fsd50k_sounds,
    ),
    Source(
        "loops",
        "Freesound Loops",
        [_zenodo(3967852, "FSL10K.zip", 8841802341, "c260a1203a82c1dda80ec1de75e5e23f")],
        10_000_000_000,
        loop_sounds,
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
        percussion_sounds,
    ),
    Source(
        "guitar",
        "Electric Guitar",
        [_zenodo(7044411, name, size, md5) for name, (size, md5) in GUITAR_ZIPS.items()],
        6_500_000_000,
        guitar_sounds,
    ),
    Source(
        "tinysol",
        "TinySOL",
        [
            _zenodo(3685367, "TinySOL_metadata.csv", 317576, "a86c9bb115f69e61f2f25872e397fc4a"),
            _zenodo(3685367, "TinySOL.tar.gz", 1026917185, "36030a7fe389da86c3419e5ee48e3b7f"),
        ],
        1_500_000_000,
        tinysol_sounds,
    ),
    _versilian(
        "vcsl",
        "VCSL",
        "VCSL",
        "c1ea7bcc3c7309650ab0da9d15c9cd1fbc4a4c7e",
        5_000_000_000,
        6_500_000_000,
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

_BY_ID = {source.id: source for source in SOURCES}
_FILES = {file.name: file for source in SOURCES for file in source.files}

# About 5 GB for trying out the app. It shares its folder with the full set, which later skips
# what is already there. An id is only shared where the small set takes the whole source, because
# a finished id is never collected again.
SMALL_SOURCES = [
    Source(
        "fsd50k-small",
        "FSD50K",
        [_FILES["FSD50K.metadata.zip"], _FILES["FSD50K.ground_truth.zip"]],
        1_600_000_000,
        partial(fsd50k_sounds, limit=1_600_000_000),
        tuple(_FILES[name] for name in FSD50K_PARTS["dev"]),
    ),
    Source(
        "loops-small",
        "Freesound Loops",
        [],
        1_600_000_000,
        partial(loop_sounds, limit=1_600_000_000),
        (_FILES["FSL10K.zip"],),
    ),
    Source(
        "percussion-small",
        "Percussion One-Shots",
        [*_BY_ID["percussion"].files, _FILES["FSD50K.metadata.zip"]],
        140_000_000,
        percussion_sounds,
        (_FILES["FSL10K.zip"],),
    ),
    Source(
        "guitar-small",
        "Electric Guitar",
        [],
        400_000_000,
        partial(guitar_sounds, limit=30_000_000),
        tuple(_FILES[name] for name in GUITAR_ZIPS),
    ),
    _BY_ID["tinysol"],
]
