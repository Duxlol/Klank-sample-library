"""Temporary: lists the experts' key and tempo labels of the Freesound Loop Dataset (CC BY 4.0)."""

import base64
import gzip
import io
import json
import zipfile
from collections import Counter

from tools.labeled_sounds import download

RECORD = "https://zenodo.org/api/records/3967852/files/{}/content"
print(download(RECORD.format("README.md"))[0].decode())
archive = zipfile.ZipFile(io.BytesIO(download(RECORD.format("annotations.zip"))[0]))
names = [n for n in archive.namelist() if n.endswith(".json")]
print("FILES", len(names), Counter(n.rsplit("/", 1)[0] for n in names))
labels = {n: json.loads(archive.read(n)) for n in names}
print("FIRST", json.dumps(list(labels.items())[:3])[:3000])
text = base64.b64encode(gzip.compress(json.dumps(labels).encode())).decode()
for i in range(0, len(text), 30000):
    print(f"@@ANN {text[i : i + 30000]}", flush=True)
