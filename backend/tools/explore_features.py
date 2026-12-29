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

from app.analysis.audio import load_audio
from tools.labeled_sounds import LOOPS_URL, download

folder, extra, part, parts = Path(sys.argv[1]), Path(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])


def show(tag: str, value: object) -> None:
    text = base64.b64encode(gzip.compress(json.dumps(value).encode())).decode()
    for i in range(0, len(text), 30000):
        print(f"@@{tag}{part} {text[i : i + 30000]}", flush=True)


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

options = onnxruntime.SessionOptions()
options.intra_op_num_threads = 1
model = onnxruntime.InferenceSession(sys.argv[5], options)
WINDOW, FRAMES, EDGE = 43844, 172, 15


def pack(values: np.ndarray) -> str:
    return base64.b64encode((np.clip(values, 0, 1) * 255).astype("uint8").tobytes()).decode()


def measure(path: Path) -> list[object] | None:
    try:
        audio = load_audio(path)
        y = librosa.resample(audio.mono, orig_sr=audio.rate, target_sr=22050)[: 30 * 22050]
        step = WINDOW - 2 * EDGE * 256
        padded = np.pad(y, (EDGE * 256, WINDOW))
        starts = range(0, len(y), step)
        clips = np.stack([padded[a : a + WINDOW] for a in starts])[:, :, None].astype("float32")
        begin = time.monotonic()
        onsets, notes, _ = [], [], None
        for clip in clips:
            on, no, _ = model.run(None, {"serving_default_input_2:0": clip[None]})
            onsets.append(on[0, EDGE : EDGE + step // 256])
            notes.append(no[0, EDGE : EDGE + step // 256])
        took.append(time.monotonic() - begin)
        count = max(1, len(y) // 256)
        note, onset = np.concatenate(notes)[:count], np.concatenate(onsets)[:count]
        pool = 8
        extra = -len(note) % pool
        rolls = [np.pad(a, ((0, extra), (0, 0))).reshape(-1, pool, 88) for a in (note, onset)]
        return [path.stem, len(rolls[0]), pack(rolls[0].mean(axis=1)), pack(rolls[1].max(axis=1))]
    except Exception as error:
        print("BAD", path.stem, repr(error)[:200])
        return None


took: list[float] = []
with ThreadPoolExecutor(4) as pool:
    rows = [row for row in pool.map(measure, paths) if row]
print("TIMES", len(rows), sum(took))
show("BP", rows)
