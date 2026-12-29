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

