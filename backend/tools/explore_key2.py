"""Temporary: checks the built key finder on the labeled loops."""

import json, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from app.analysis.model_files import KEY_FILE, download_model
from app.settings import model_dir

source = Path("tools/explore_all.py").read_text()
start = source.index("def fetch"); end = source.index("def keys(")
import struct, zlib
from tools.labeled_sounds import LOOPS_URL, download
folder = Path("/tmp/loops"); folder.mkdir(exist_ok=True)
exec(source[start:end])
from app.analysis.audio import load_audio
from app.analysis.key import find_key
from app.analysis.key_model import load_hearing

download_model(model_dir(), (KEY_FILE,), lambda a, b: None)
hear = load_hearing(model_dir())
part = int(sys.argv[1])
picked = [p for p in json.loads(Path("tools/picked.json").read_text()) if p[0] in set(json.loads(Path("tools/keyed.json").read_text()))][part::4]


def run(item):
    try:
        path = fetch(item); audio = load_audio(path); path.unlink()
        begin = time.monotonic(); key = find_key(hear(audio))
        return [item[0], key and [key.root, key.mode, round(key.confidence, 3)], round(time.monotonic() - begin, 2)]
    except Exception as error:
        return [item[0], repr(error)[:100], 0]


with ThreadPoolExecutor(6) as pool:
    for row in pool.map(run, picked): print("@@K2", json.dumps(row), flush=True)
