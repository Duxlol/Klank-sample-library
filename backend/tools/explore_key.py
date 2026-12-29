"""Temporary: checks the built key method on the labeled loops, and times it."""

import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

part = int(sys.argv[1])
sys.argv = ["x", "/tmp/loops", "/tmp", str(part), "3", "app/analysis/notes_model.onnx"]
import tools.explore_features as f
from app.analysis.audio import load_audio
from app.analysis.key import find_key
from app.analysis.notes import NoteModel

hear = NoteModel().hear


def run(path):
    try:
        audio = load_audio(path)
        begin = time.monotonic()
        key = find_key(hear(audio))
        return [path.stem, key and [key.root, key.mode, round(key.confidence, 3)], round(time.monotonic() - begin, 2), round(audio.seconds, 1)]
    except Exception as error:
        return [path.stem, repr(error)[:80], 0, 0]


with ThreadPoolExecutor(4) as pool:
    for row in pool.map(run, f.paths):
        print("@@KEY", json.dumps(row), flush=True)
