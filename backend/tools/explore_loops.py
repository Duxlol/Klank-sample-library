"""Temporary: shows how the loop collection is labeled."""

import io
import json
import zipfile
from collections import Counter

from tools.labeled_sounds import LOOPS_URL, READ_AHEAD_BYTES, WebFile

with zipfile.ZipFile(io.BufferedReader(WebFile(LOOPS_URL), READ_AHEAD_BYTES)) as archive:
    names = archive.namelist()
    print(Counter("wav" if "wav" in n else "/".join(n.split("/")[:3])[:40] for n in names).most_common(30))
    notes = [n for n in names if n.endswith(".json")]
    print(len(notes), notes[:5], notes[-5:])
    for n in notes[:3] + notes[-3:]:
        if archive.getinfo(n).file_size < 20000:
            print(n, archive.read(n).decode()[:1500])
    meta = json.loads(archive.read("metadata.json"))
    print(len(meta))
    for k in list(meta)[:2]:
        print(k, json.dumps(meta[k])[:2500])
