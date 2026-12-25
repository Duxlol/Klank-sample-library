import logging
from concurrent.futures import ThreadPoolExecutor
from app.analysis import classify
from app.analysis.audio import load_audio
from app.analysis.clap import ClapModel
from app.analysis.model_files import CLAP_FILES, download_model
from app.analysis.taxonomy import DESCRIPTIONS as BASE
from app.settings import data_dir, model_dir
from tools.labeled_sounds import fetch_sounds, read_list

sounds = [s for s in read_list() if s.category]
folder = data_dir() / "labeled-sounds"
fetch_sounds(sounds, folder)
download_model(model_dir(), CLAP_FILES, lambda a, b: None)
model = ClapModel(model_dir(), threads=1)
with ThreadPoolExecutor(4) as pool:
    vec = list(pool.map(lambda s: model.embed_audio(load_audio(s.path_in(folder))), sounds))
memo = {}


def texts(ts):
    import numpy as np

    for t in ts:
        if t not in memo:
            memo[t] = model.embed_texts([t])[0]
    return np.stack([memo[t] for t in ts])


new = classify.Classifier(texts)
FIRST = {"Phrase": "a person singing a phrase", "Chop": "a short vocal chop", "Spoken": "a person speaking"}
classify.DESCRIPTIONS = {k: (FIRST[k[1]],) if k[0] == "Vocals" else v for k, v in BASE.items()}
old = classify.Classifier(texts)
for v, s in zip(vec, sounds):
    shares = old.shares(v)
    a, b = classify.choose(shares), new.classify(v)
    if a.category == "Vocals" and a.confidence < 0.45:
        a = classify.Guess(None, None, a.confidence)
    print("ROW", s.collection, s.file, f"{a.category}|{a.sub_category}|{a.confidence:.3f}|{b.category}|{b.sub_category}|{b.confidence:.3f}")
