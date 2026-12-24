import csv
import io
import json
import tarfile
import zipfile
from pathlib import Path

from readers import Files, Sound
from sources import SOURCES

BY = "http://creativecommons.org/licenses/by/3.0/"


def sounds(source_id: str, paths: Files) -> list[Sound]:
    source = next(source for source in SOURCES if source.id == source_id)
    return list(source.sounds(paths))


def make_zip(path: Path, files: dict[str, str]) -> Path:
    with zipfile.ZipFile(path, "w") as archive:
        for name, content in files.items():
            archive.writestr(name, content)
    return path


def test_loops_use_the_metadata_of_their_own_sound(tmp_path: Path) -> None:
    info = {"name": "Dusty.wav", "username": "Ana", "license": BY, "annotations": {"bpm": 90}}
    path = make_zip(
        tmp_path / "loops.zip",
        {
            "metadata.json": json.dumps({"42": {**info, "tags": ["drums"]}}),
            "audio/wav/42_777.wav": "audio",
            "audio/wav/43_777.wav": "audio",
        },
    )
    known, unknown = sounds("loops", {"FSL10K.zip": path})
    assert (known.title, known.author, known.license_url) == ("Dusty", "Ana", BY)
    assert known.tags == ["drums", "90 bpm"]
    assert unknown.license_url is None


def test_percussion_reads_its_license_file(tmp_path: Path) -> None:
    licenses = tmp_path / "licenses.txt"
    licenses.write_text(json.dumps({"7": {"name": "clap.wav", "username": "Bo", "license": BY}}))
    path = make_zip(tmp_path / "p.zip", {"one_shot_percussive_sounds/1/7.wav": "x"})
    (clap,) = sounds(
        "percussion", {"licenses.txt": licenses, "one_shot_percussive_sounds.zip": path}
    )
    assert (clap.key, clap.author, clap.license_url) == ("freesound:7", "Bo", BY)


def test_small_percussion_leaves_out_sounds_with_a_better_copy(tmp_path: Path) -> None:
    by_nc = "http://creativecommons.org/licenses/by-nc/3.0/"
    licenses = tmp_path / "licenses.txt"
    licenses.write_text(json.dumps({id: {"username": "Bo", "license": BY} for id in "789"}))
    folder = "one_shot_percussive_sounds/1"
    files = {
        "licenses.txt": licenses,
        "one_shot_percussive_sounds.zip": make_zip(
            tmp_path / "p.zip", {f"{folder}/{id}.wav": "x" for id in "789"}
        ),
        "FSL10K.zip": make_zip(
            tmp_path / "l.zip",
            {"metadata.json": json.dumps({"7": {"license": BY}, "8": {"license": by_nc}})},
        ),
    }
    assert [sound.key for sound in sounds("percussion", files)] == ["freesound:8", "freesound:9"]


def test_tinysol_notes_get_their_instrument(tmp_path: Path) -> None:
    note = "Brass/Bass_Tuba/ordinario/BTb-ord-F#1-pp-N-N.wav"
    table = tmp_path / "t.csv"
    with table.open("w", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["Path", "Family", "Instrument (in full)", "Pitch", "Dynamics"])
        writer.writerow([note, "Brass", "Bass Tuba", "F#1", "pp"])
    archive_path = tmp_path / "t.tar.gz"
    with tarfile.open(archive_path, "w:gz") as archive:
        member = tarfile.TarInfo(f"TinySOL/{note}")
        member.size = 5
        archive.addfile(member, io.BytesIO(b"audio"))
    (tuba,) = sounds("tinysol", {"TinySOL_metadata.csv": table, "TinySOL.tar.gz": archive_path})
    assert (tuba.title, tuba.read()) == ("Bass Tuba F#1 pp", b"audio")


def test_versilian_folders_survive_without_the_github_wrapper(tmp_path: Path) -> None:
    path = make_zip(
        tmp_path / "v.zip", {"VCSL-c1ea/Idiophones/Gong 2/hit.WAV": "x", "VCSL-c1ea/LICENSE": "x"}
    )
    (gong,) = sounds("vcsl", {"VCSL.zip": path})
    assert (gong.folder, gong.title, gong.file_type) == ("VCSL/Idiophones/Gong 2", "hit", ".wav")


def test_guitar_titles_handle_both_file_name_styles(tmp_path: Path) -> None:
    path = make_zip(
        tmp_path / "f.zip", {"Flanger/Neck/6-16.wav": "x", "Flanger/Neck/3.19.wav": "x"}
    )
    assert [sound.title for sound in sounds("guitar", {"Flanger.zip": path})] == [
        "Electric Guitar Flanger Neck string 6 fret 16",
        "Electric Guitar Flanger Neck string 3 fret 19",
    ]
