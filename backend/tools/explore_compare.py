"""Temporary: the old and new weights on each scored sound."""

import glob
import json

import numpy as np

from app.analysis.classify import WEIGHTS, Classifier

path = glob.glob("/tmp/vec/**/scored-0.npz", recursive=True)[0]
with np.load(path) as z:
    rows, vectors = json.loads(str(z["rows"])), z["vectors"]
old, new = Classifier(np.load(WEIGHTS)), Classifier(np.load("tools/new_weights.npy"))
for s, v in zip(rows, vectors, strict=True):
    if s["category"]:
        a, b = old.classify(v), new.classify(v)
        print("@@C", json.dumps([s["split"], s["category"], s["sub_category"], a.category, a.sub_category, round(a.confidence, 2), b.category, b.sub_category, round(b.confidence, 2), s["title"][:50], s["author"]]))
