"""Temporary: lists the names and labels of the loop collection."""

import base64
import gzip
import io
import json
import time
import urllib.request
import zipfile
from collections import Counter

from tools.labeled_sounds import LOOPS_URL, READ_AHEAD_BYTES, WebFile


def show(tag: str, value: object) -> None:
    text = base64.b64encode(gzip.compress(json.dumps(value).encode())).decode()
    for i in range(0, len(text), 30000):
        print(f"@@{tag} {text[i : i + 30000]}", flush=True)


begin = time.monotonic()
request = urllib.request.Request(LOOPS_URL, headers={"Range": "bytes=100000000-120000000"})
with urllib.request.urlopen(request, timeout=120) as response:
    size = len(response.read())
print("SPEED", size / (time.monotonic() - begin) / 1e6, "MB/s")
with zipfile.ZipFile(io.BufferedReader(WebFile(LOOPS_URL), READ_AHEAD_BYTES)) as archive:
    infos = archive.infolist()
    names = [i.filename for i in infos]
    print("TOTAL GB", sum(i.compress_size for i in infos) / 1e9)
    print("TOP", Counter(n.split("/")[0] for n in names))
    other = [n for n in names if not n.startswith(("ac_analysis", "fs_analysis", "audio/"))]
    print("OTHER", len(other), other[:60])
    meta = json.loads(archive.read("metadata.json"))
    show("META", {i: [m["name"], m["username"], m["tags"], (m.get("annotations") or {}).get("bpm"),
                      m.get("pack_name"), m.get("description", "")[:300]] for i, m in meta.items()})
    show("OTHER", other)
    show("SIZES", [[i.filename, i.header_offset, i.file_size] for i in infos if i.filename.endswith(".wav")])
    for n in other:
        if n.endswith((".json", ".csv", ".txt", ".md")) and archive.getinfo(n).file_size < 3000000 and n != "metadata.json" and "/" not in n:
            print("FILE", n, archive.read(n).decode()[:1500])
    small = [n for n in other if "/" in n and n.endswith(".json")]
    print("SMALL", len(small))
    for n in small[:5]:
        print(n, archive.read(n).decode()[:1200])
