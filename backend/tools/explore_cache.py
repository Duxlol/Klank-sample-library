"""Temporary: gives the vectors that were already heard to `just train-tagger`."""

import glob
import json

import numpy as np

from app.settings import data_dir

files, vectors = [], []
for path in glob.glob("/tmp/vec/**/train-*.npz", recursive=True):
    with np.load(path) as part:
        files += [row[1] for row in json.loads(str(part["rows"]))]
        vectors.append(part["vectors"])
folder = data_dir() / "training-sounds"
folder.mkdir(parents=True, exist_ok=True)
np.savez(folder / "vectors.npz", files=np.array(files), vectors=np.concatenate(vectors))
print("CACHED", len(files))
