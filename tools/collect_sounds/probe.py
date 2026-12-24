"""Temporary: run the real readers against the real archives without downloading them whole."""

import collections
import io
import sys
import urllib.request
import zipfile

import sources
from archives import open_split_zip
from licenses import allowed_license


class Remote(io.RawIOBase):
    def __init__(self, url, size):
        self.url, self.size, self.pos = url, size, 0

    def readable(self):
        return True

    def seekable(self):
        return True

    def tell(self):
        return self.pos

    def seek(self, offset, whence=0):
        self.pos = {0: 0, 1: self.pos, 2: self.size}[whence] + offset
        return self.pos

    def readinto(self, b):
        n = min(len(b), self.size - self.pos)
        if n <= 0:
            return 0
        headers = {"Range": f"bytes={self.pos}-{self.pos + n - 1}"}
        request = urllib.request.Request(self.url, headers=headers)
        data = urllib.request.urlopen(request, timeout=60).read()
        b[: len(data)] = data
        self.pos += len(data)
        return len(data)


def remote_zip(parts):
    files = [io.BufferedReader(Remote(p.url, p.size), 1 << 17) for p in parts]
    if len(files) == 1:
        return sources.zipfile.ZipFile(files[0])
    return open_split_zip(files, [p.size for p in parts])


sources.zipfile = zipfile
sources.open_zip = remote_zip
for source in sources.SOURCES:
    if source.id != sys.argv[1]:
        continue
    counts, examples = collections.Counter(), []
    for i, sound in enumerate(source.sounds({f.name: f for f in source.files})):
        license = allowed_license(sound.license_url)
        counts[license.id if license else f"REJECTED {sound.license_url}"] += 1
        counts["no author"] += not sound.author
        if source.id == "guitar" and " string " not in sound.title:
            print("ODD", sound.key)
        if license and i % 7000 == 50:
            print(sound.folder, "|", sound.file_stem, "|", sound.author, "|", sound.tags[:6])
            data = sound.read()
            print("   ", len(data), data[:4], flush=True)
    print(source.id, dict(counts))
