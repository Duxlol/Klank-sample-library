"""Temporary: keeps small copies of the labeled loops, and lists every label."""

import json
import sys
import zipfile
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import librosa
import soundfile

from tools.labeled_sounds import read_list

source, folder = Path(sys.argv[1]), Path(sys.argv[2])
folder.mkdir(parents=True, exist_ok=True)
archive = zipfile.ZipFile(source)
names = archive.namelist()
print("TOP", Counter(n.split("/")[0] for n in names))
print("TOP2", Counter("/".join(n.split("/")[:2]) for n in names if n.count("/") > 1))
other = [n for n in names if not n.startswith(("ac_analysis", "fs_analysis", "audio/"))]
print("OTHER", len(other), other[:40])
meta = json.loads(archive.read("metadata.json"))
notes = {}
for n in other:
    if n.endswith(".json") and n.startswith("annotations"):
        notes[n] = json.loads(archive.read(n))
print("NOTE", list(notes.items())[:3])
test_authors = {s.author for s in read_list() if s.split == "test"}
scored = {Path(s.file).name.split("_")[0].split(".")[0] for s in read_list()}
wavs = {Path(n).name.split("_")[0].split(".")[0]: n for n in names if n.startswith("audio/") and n.endswith(".wav")}
noted = {Path(n).stem.removeprefix("sound-").split("_")[0].split("-")[-1] for n in notes}
print("NOTED", len(noted), len(noted & set(wavs)), list(noted)[:5], list(wavs)[:5])
wanted = [i for i in wavs if i in noted or i in scored]
json.dump(notes, (folder / "notes.json").open("w"))
json.dump(meta, (folder / "metadata.json").open("w"))


def keep(i: str) -> None:
    try:
        zf = zipfile.ZipFile(source)
        with zf.open(wavs[i]) as f:
            y, rate = soundfile.read(f, always_2d=True, dtype="float32")
        y = librosa.resample(y.mean(axis=1), orig_sr=rate, target_sr=22050)
        soundfile.write(folder / f"{i}.flac", y, 22050)
    except Exception as error:
        print("BAD", i, error)


with ThreadPoolExecutor(4) as pool:
    list(pool.map(keep, wanted))
print("KEPT", len(list(folder.glob("*.flac"))), "test authors left out later:", len(test_authors))
