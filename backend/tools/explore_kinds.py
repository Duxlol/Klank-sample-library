"""Temporary: counts the labeled sounds of each kind, and lists the rare ones."""

import json
import urllib.request
from collections import Counter

from tools.training_sounds import _fsd50k, _library, _loops, label_of
from tools.labeled_sounds import read_list

test = {s.author for s in read_list() if s.split == "test"}
RARE = {"808/Sub", "Synth Bass", "Bass Guitar", "Riser", "Pluck", "Stab/Chord", "Tom", "Lead", "Pad", "Sweep", "Impact"}
counts, people, left = Counter(), {}, Counter()
rows = []
for name, source in (("fsd", _fsd50k), ("loops", _loops), ("library", _library)):
    for s in source():
        label = label_of(s)
        if label is None:
            continue
        counts[name, *label] += 1
        people.setdefault((name, *label), set()).add(s.author)
        left[(name, *label)] += s.author in test
        if label[1] in RARE and name != "library":
            rows.append((name, label[1], s.author in test, s.author, s.title[:60]))
for k, n in sorted(counts.items(), key=str):
    print("@@N", *k, n, "people", len(people[k]), "by test people", left[k])
for r in rows[:: max(1, len(rows) // 1500)]:
    print("@@R", *r, sep="|")
try:
    item = json.loads(urllib.request.urlopen("https://archive.org/metadata/producer-space-cc0-sample-library", timeout=60).read())
    packs = Counter(f["name"].rsplit("/", 1)[0] for f in item["files"] if f.get("source") == "original")
    for p, n in packs.items():
        print("@@P", n, p)
except Exception as error:
    print("@@P", repr(error))
