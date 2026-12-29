"""Temporary: the size and checksum of the free key model."""

import hashlib

from tools.labeled_sounds import download

for revision in ("main", "214d1c7fdefb2510f3828047fc1da51391e00089"):
    data, _ = download(f"https://huggingface.co/lvndry/drone/resolve/{revision}/drone-v2.onnx")
    print("FILE", revision, len(data), hashlib.sha256(data).hexdigest())
print(download("https://huggingface.co/lvndry/drone/raw/main/README.md")[0].decode())
