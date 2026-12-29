"""Temporary: hears the notes of single instrument notes and of everyday sounds."""

import base64
import gzip
import json
import random
import re
import subprocess
import sys
import urllib.parse
import urllib.request
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import librosa
import numpy as np
import onnxruntime

from app.analysis.audio import load_audio
from tools.labeled_sounds import fetch_sounds, read_list

options = onnxruntime.SessionOptions()
options.intra_op_num_threads = 1
model = onnxruntime.InferenceSession(sys.argv[1], options)
WINDOW, EDGE = 43844, 15
COMMIT = "c1ea7bcc3c7309650ab0da9d15c9cd1fbc4a4c7e"
NOTE = re.compile(r"(?<![A-Za-z0-9])([A-G])(#|b)?-?[0-8](?![A-Za-z0-9#])")


def measure(item):
    name, path = item
    try:
        audio = load_audio(path)
        y = librosa.resample(audio.mono, orig_sr=audio.rate, target_sr=22050)[: 30 * 22050]
        step = WINDOW - 2 * EDGE * 256
        padded = np.pad(y, (EDGE * 256, WINDOW))
        notes = []
        for a in range(0, len(y), step):
            clip = padded[a : a + WINDOW][None, :, None].astype("float32")
            notes.append(model.run(["StatefulPartitionedCall:1"], {"serving_default_input_2:0": clip})[0][0, EDGE : EDGE + step // 256])
        note = np.concatenate(notes)[: max(1, len(y) // 256)]
        out = []
        for t in (0.25, 0.3, 0.5):
            out.append(np.where(note > t, note, 0).sum(0).round(1).tolist())
        return [name, round(audio.seconds, 2), len(note), out, note.max(0).round(2).tolist()]
    except Exception as error:
        print("BAD", name, repr(error)[:150])
        return None


def show(tag, value):
    text = base64.b64encode(gzip.compress(json.dumps(value).encode())).decode()
    for i in range(0, len(text), 30000):
        print(f"@@{tag} {text[i : i + 30000]}", flush=True)


git = ["git", "clone", "-q", "--filter=blob:none", "--no-checkout", "https://github.com/sgossner/VCSL", "/tmp/vcsl"]
subprocess.run(git, check=True)
names = subprocess.run(["git", "-C", "/tmp/vcsl", "ls-tree", "-r", "-z", "--name-only", COMMIT], check=True, capture_output=True, text=True).stdout.split("\0")
groups = defaultdict(list)
for name in names:
    if name.lower().endswith((".wav", ".flac")) and NOTE.search(Path(name).stem.replace("_", " ")):
        groups[str(Path(name).parent)].append(name)
print("GROUPS", len(groups), sum(map(len, groups.values())))
random.seed(1)
chosen = [n for g in sorted(groups) for n in random.sample(groups[g], min(len(groups[g]), max(2, 400 // len(groups))))]
Path("/tmp/notes").mkdir()


def fetch(pair):
    i, name = pair
    path = Path(f"/tmp/notes/{i}{Path(name).suffix}")
    try:
        with urllib.request.urlopen(f"https://raw.githubusercontent.com/sgossner/VCSL/{COMMIT}/{urllib.parse.quote(name)}", timeout=60) as r:
            path.write_bytes(r.read())
        return name, path
    except Exception as error:
        print("BAD fetch", name, repr(error)[:100])


with ThreadPoolExecutor(8) as pool:
    files = [f for f in pool.map(fetch, enumerate(chosen)) if f]
with ThreadPoolExecutor(4) as pool:
    show("VCSL", [r for r in pool.map(measure, files) if r])
    folder = Path("/tmp/clips")
    sounds = [s for s in read_list() if s.collection == "fsd50k"]
    fetch_sounds(sounds, folder)
    show("FSD", [r for r in pool.map(measure, [(s.file, s.path_in(folder)) for s in sounds]) if r])
