"""Temporary: measures the labeled loops for the bigger key and tempo test, as numbers in the log."""

import base64
import gzip
import json
import struct
import sys
import zlib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import librosa
import numpy as np
import onnxruntime

from app.analysis.audio import load_audio
from app.analysis.key import find_key
from app.analysis.notes import NoteModel
from app.analysis.rhythm import _hit_strength, measure_rhythm
from tools.labeled_sounds import LOOPS_URL, download

part, parts = int(sys.argv[1]), int(sys.argv[2])
folder = Path("/tmp/loops")
folder.mkdir()
model = NoteModel()
options = onnxruntime.SessionOptions()
options.intra_op_num_threads = 1
Path("/tmp/drone.onnx").write_bytes(
    download("https://huggingface.co/lvndry/drone/resolve/main/drone-v2.onnx")[0]
)
drone = onnxruntime.InferenceSession("/tmp/drone.onnx", options)
LOWEST = librosa.note_to_hz("C1") * 2 ** (-4 / 12)


def pack(values):
    return base64.b64encode((np.clip(values, 0, 1) * 255).astype("uint8").tobytes()).decode()


def fetch(item):
    i, offset, size = item
    data, _ = download(LOOPS_URL, f"bytes={offset}-{offset + size + 2000}")
    method, packed = struct.unpack("<H", data[8:10])[0], struct.unpack("<I", data[18:22])[0]
    start = 30 + sum(struct.unpack("<HH", data[26:30]))
    body = data[start : start + packed] if packed else data[start:]
    path = folder / f"{i}.wav"
    path.write_bytes(zlib.decompressobj(-15).decompress(body) if method == 8 else body[:size])
    return path


def keys(y):
    cqt = np.abs(librosa.cqt(y, sr=22050, hop_length=4096, fmin=LOWEST, n_bins=208, bins_per_octave=24))
    features = np.log1p(cqt)[8:200].astype(np.float32)
    logits = drone.run(["logits"], {"features": features[None]})[0][0]
    return logits.round(3).tolist(), features.mean(axis=1).round(3).tolist()


def measure(item):
    try:
        path = fetch(item)
        audio = load_audio(path)
        path.unlink()
        y = librosa.resample(audio.mono, orig_sr=audio.rate, target_sr=22050)[: 60 * 22050]
        notes = model.hear(audio)
        pooled = np.pad(notes, ((0, -len(notes) % 16), (0, 0))).reshape(-1, 16, 88).mean(axis=1)
        once = keys(np.pad(y, (0, max(0, 45056 - len(y)))))
        again = keys(np.tile(y, int(np.ceil(20 * 22050 / len(y))))[: max(len(y), 20 * 22050)])
        times, strength = _hit_strength(y)
        hits = librosa.onset.onset_detect(onset_envelope=strength, sr=22050, hop_length=256)
        rhythm, key = measure_rhythm(audio), find_key(notes)
        return [item[0], round(audio.seconds, 4), len(notes), pack(pooled),
                np.where(notes > 0.3, notes, 0).sum(axis=0).round(1).tolist(), once, again,
                float(strength.max()), pack(strength / (strength.max() or 1)), len(hits),
                float(times[hits[-1]]) if len(hits) else 0,
                [rhythm.sample_type, rhythm.bpm, rhythm.bpm_confidence],
                key and [key.root, key.mode, key.confidence]]
    except Exception as error:
        print("BAD", item[0], repr(error)[:150], flush=True)


picked = json.loads(Path("tools/picked.json").read_text())[part::parts]
with ThreadPoolExecutor(6) as pool:
    rows = [row for row in pool.map(measure, picked) if row]
print("ROWS", len(rows))
text = base64.b64encode(gzip.compress(json.dumps(rows).encode())).decode()
for i in range(0, len(text), 30000):
    print(f"@@ALL{part} {text[i : i + 30000]}", flush=True)
if part == 0:
    import zipfile, io
    from tools.labeled_sounds import READ_AHEAD_BYTES, WebFile
    with zipfile.ZipFile(io.BufferedReader(WebFile(LOOPS_URL), READ_AHEAD_BYTES)) as archive:
        meta = json.loads(archive.read("metadata.json"))
    text = base64.b64encode(gzip.compress(json.dumps({i: m["license"] for i, m in meta.items()}).encode())).decode()
    for i in range(0, len(text), 30000):
        print(f"@@LIC {text[i : i + 30000]}", flush=True)
