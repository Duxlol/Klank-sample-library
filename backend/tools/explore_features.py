"""Temporary: measures the labeled loops in several ways, as numbers in the log."""

import base64
import gzip
import json
import struct
import zlib
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1")
import librosa
import numpy as np
import onnxruntime
import torch
from beat_this.inference import Audio2Beats

from app.analysis.audio import load_audio
from app.analysis.classify import WEIGHTS, Classifier, choose
from app.analysis.key import find_key
from app.analysis.model_files import CLAP_FILES, download_model
from app.analysis.rhythm import measure_rhythm
from app.settings import model_dir
from tools.labeled_sounds import LOOPS_URL, download

torch.set_num_threads(1)
folder, extra, part, parts = Path(sys.argv[1]), Path(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])


def show(tag: str, value: object) -> None:
    text = base64.b64encode(gzip.compress(json.dumps(value).encode())).decode()
    for i in range(0, len(text), 30000):
        print(f"@@{tag}{part} {text[i : i + 30000]}", flush=True)


print("SKEY", (extra / "config.json").read_text())


def fetch(item: list) -> Path | None:
    i, offset, size = item
    path = folder / f"{i}.wav"
    try:
        data, _ = download(LOOPS_URL, f"bytes={offset}-{offset + size + 2000}")
        method, packed = struct.unpack("<H", data[8:10])[0], struct.unpack("<I", data[18:22])[0]
        start = 30 + sum(struct.unpack("<HH", data[26:30]))
        body = data[start : start + packed] if packed else data[start:]
        path.write_bytes(zlib.decompressobj(-15).decompress(body) if method == 8 else body[:size])
        return path
    except Exception as error:
        print("BAD fetch", i, repr(error)[:200])
        return None


folder.mkdir(parents=True, exist_ok=True)
picked = json.loads(Path("tools/picked.json").read_text())[part::parts]
begin = time.monotonic()
with ThreadPoolExecutor(8) as pool:
    paths = [p for p in pool.map(fetch, picked) if p]
print("FETCHED", len(paths), time.monotonic() - begin, flush=True)
from app.analysis.clap import ClapAudioModel

download_model(model_dir(), CLAP_FILES[:1], lambda done, total: None)
clap, classifier = ClapAudioModel(model_dir()), Classifier(np.load(WEIGHTS))
options = onnxruntime.SessionOptions()
options.intra_op_num_threads = 1
skey = onnxruntime.InferenceSession(extra / "skey.onnx", options)
beats = Audio2Beats(checkpoint_path="small0", device="cpu", dbn=False)
took = {"key": 0.0, "skey": 0.0, "beats": 0.0}


def measure(path: Path) -> list[object] | None:
    try:
        audio = load_audio(path)
        y = librosa.resample(audio.mono, orig_sr=audio.rate, target_sr=22050)[: 60 * 22050]
        guess = choose(classifier.shares(clap.embed_audio(audio)))
        key, rhythm = find_key(audio), measure_rhythm(audio)
        padded = np.pad(y, (0, max(0, 3 * 22050 - len(y))))
        begin = time.monotonic()
        cqt = np.abs(librosa.cqt(padded, sr=22050, n_bins=84))
        notes = [cqt.sum(axis=1), np.log1p(1000 * cqt).sum(axis=1)]
        loud = cqt / (cqt.max(axis=0, keepdims=True) + 1e-3)
        notes.append(loud.sum(axis=1))
        notes = [(n / (n.max() + 1e-9) * 999).round().astype(int).tolist() for n in notes]
        took["key"] += time.monotonic() - begin
        begin = time.monotonic()
        probs = skey.run(None, {"audio": (padded / (np.abs(padded).max() + 1e-9))[None].astype("float32")})[0]
        took["skey"] += time.monotonic() - begin
        front = np.pad(y, (2205, 0))
        strength = librosa.onset.onset_strength(y=front, sr=22050, hop_length=256)
        top = float(strength.max()) or 1.0
        curve = base64.b64encode((strength / top * 255).astype("uint8").tobytes()).decode()
        begin = time.monotonic()
        found, downs = beats(y, 22050)
        took["beats"] += time.monotonic() - begin
        level = np.sqrt(np.mean(y**2) + 1e-12)
        ends = [int(np.flatnonzero(np.abs(y) > level * f)[-1]) for f in (0.05, 0.2)]
        return [path.stem, audio.seconds, guess.category, guess.sub_category, round(guess.confidence, 2),
                [rhythm.sample_type, rhythm.bpm, rhythm.bpm_confidence],
                key and [key.root, key.mode, round(key.confidence, 3)], notes,
                [round(float(p), 4) for p in np.ravel(probs)],
                np.round(found, 2).tolist(), np.round(downs, 2).tolist(), ends, top, curve]
    except Exception as error:
        print("BAD", path.stem, repr(error)[:200])
        return None


begin = time.monotonic()
with ThreadPoolExecutor(4) as pool:
    rows = [row for row in pool.map(measure, paths) if row]
print("TIMES", len(rows), time.monotonic() - begin, took)
show("ROWS", rows)
