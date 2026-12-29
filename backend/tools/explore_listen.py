"""Temporary: the AI model's vectors of all labeled sounds, in parts."""

import hashlib
import json
import logging
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

from app.analysis.audio import load_audio
from app.analysis.clap import ClapAudioModel, ClapTextModel
from app.analysis.model_files import CLAP_FILES, download_model
from app.settings import model_dir
from tools.labeled_sounds import fetch_sounds, read_list
from tools.train_tagger import describe
from tools.training_sounds import _fsd50k, _library, _listen, _loops, _mixed, label_of

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
part, parts = int(sys.argv[1]), int(sys.argv[2])
out = Path("/tmp/out")
out.mkdir()
download_model(model_dir(), CLAP_FILES if part == 0 else CLAP_FILES[:1], lambda done, total: None)
model = ClapAudioModel(model_dir(), threads=1)
embed = lambda path: model.embed_audio(load_audio(path))


def save(name, rows, vectors):
    np.savez(out / f"{name}-{part}.npz", rows=np.array(json.dumps(rows)), vectors=np.array(vectors, dtype=np.float32))


if part == 0:
    from tools.made_sounds import made_sounds

    with ThreadPoolExecutor(4) as pool:
        made = list(pool.map(lambda m: (m[0], *m[1], model.embed_audio(m[2])), made_sounds()))
    save("made", [m[:3] for m in made], [m[3] for m in made])
    scored = read_list()
    folder = Path("/tmp/scored")
    fetch_sounds(scored, folder)
    with ThreadPoolExecutor(4) as pool:
        save("scored", [s.__dict__ for s in scored], list(pool.map(lambda s: embed(s.path_in(folder)), scored)))
    described = describe(ClapTextModel(model_dir()).embed_texts)
    save("words", list(described), list(described.values()))
    logging.info("made and scored done")

per_person, per_kind, chosen = Counter(), Counter(), []
for source in sorted([*_fsd50k(), *_loops(), *_library()], key=_mixed):
    label = label_of(source)
    if label is None:
        continue
    per_person[source.author, label] += 1
    if per_person[source.author, label] > 60 or per_kind[label] >= 3500:
        continue
    per_kind[label] += 1
    chosen.append((source, label))
print("CHOSEN", len(chosen))
mine = chosen[part::parts]
vectors = _listen(Path("/tmp/vectors.npz"), [s for s, _ in mine], embed)
mine = [(s, l) for s, l in mine if s.file in vectors]
save("train", [[s.collection, s.file, s.title, s.author, *l] for s, l in mine], [vectors[s.file] for s, _ in mine])
