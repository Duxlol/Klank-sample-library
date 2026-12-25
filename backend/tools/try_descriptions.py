import logging
from concurrent.futures import ThreadPoolExecutor
from app.analysis import classify
from app.analysis.audio import load_audio
from app.analysis.clap import ClapModel
from app.analysis.model_files import CLAP_FILES, download_model
from app.analysis.taxonomy import DESCRIPTIONS as BASE
from app.settings import data_dir, model_dir
from tools.labeled_sounds import fetch_sounds, read_list
P, C, S = [("Vocals", n) for n in ("Phrase", "Chop", "Spoken")]
A = {P: ("a choir singing", "a singing voice")}
B = {C: ("a person shouting a word", "a person laughing or screaming")}
W = {S: ("a person whispering", "a voice saying a word")}
def join(*parts):
    out = {}
    for part in parts:
        for k, v in part.items(): out[k] = out.get(k, ()) + v
    return out
G = {P: ("an acapella vocal", "processed vocals with effects")}
V = {"base": {}, "A sing": A, "B shout": B, "C speak": W, "A+B": join(A, B), "A+B+C": join(A, B, W),
     "A+B+C+voice": join(A, B, W, {S: ("a human voice",)}), "A+B+C+G": join(A, B, W, G),
     "choir": {P: ("a choir singing",)}, "laugh": {C: ("a person laughing or screaming",)}, "shout+laugh+whisper": join(B, {S: ("a person whispering",)}),
     "vowel": join(A, B, W, {C: ("a person singing ooh or aah",)})}
sounds = [s for s in read_list() if s.split == "tune" and s.category]
folder = data_dir() / "labeled-sounds"
fetch_sounds(sounds, folder); download_model(model_dir(), CLAP_FILES, lambda a, b: None)
model = ClapModel(model_dir(), threads=1)
with ThreadPoolExecutor(4) as pool:
    vec = list(pool.map(lambda s: model.embed_audio(load_audio(s.path_in(folder))), sounds))
memo = {}
def texts(ts):
    import numpy as np
    for t in ts:
        if t not in memo: memo[t] = model.embed_texts([t])[0]
    return np.stack([memo[t] for t in ts])
isv = [s.category == "Vocals" for s in sounds]
n, m = sum(isv), len(sounds) - sum(isv)
for name, extra in V.items():
    classify.DESCRIPTIONS = {k: v + extra.get(k, ()) for k, v in BASE.items()}
    c = classify.Classifier(texts)
    shares = [c.shares(v) for v in vec]
    for limit in (0.35, 0.45):
        g = [classify.choose(s, limit) for s in shares]
        vr = sum(x.category == "Vocals" for x, i in zip(g, isv) if i)
        ve = sum(x.category is None for x, i in zip(g, isv) if i)
        fp = sum(x.category == "Vocals" for x, i in zip(g, isv) if not i)
        o = [(x.category == s.category, x.category is None) for x, s, i in zip(g, sounds, isv) if not i]
        t = sum((x.category, x.sub_category) == (s.category, s.sub_category) for x, s in zip(g, sounds) if s.sub_category)
        print(f"TRY {name:20} limit {limit}: vocals {vr}/{n} ({ve} empty), falsely vocal {fp}, others right {sum(a for a,_ in o)}/{m} empty {sum(b for _,b in o)}, types {t}")
    if name in ("base", "A+B+C"):
        for x, s in zip(g, sounds):
            if (x.category == "Vocals") != (s.category == "Vocals"):
                print(f"MISS {name}: {s.category}/{s.sub_category} -> {x.category}/{x.sub_category} {x.confidence:.2f}: {s.title}")
