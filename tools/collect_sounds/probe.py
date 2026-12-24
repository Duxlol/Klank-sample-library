"""Temporary: print what the sources really contain, without downloading the audio."""
import collections, io, json, subprocess, traceback, urllib.request, zipfile

def get(url, rng=None):
    h = {"User-Agent": "sound-collector"}
    if rng: h["Range"] = rng
    r = urllib.request.urlopen(urllib.request.Request(url, headers=h), timeout=120)
    if rng and r.status != 206: raise OSError("no range support")
    return r

class Remote(io.RawIOBase):
    def __init__(self, url, size): self.url, self.size, self.pos = url, size, 0
    def seekable(self): return True
    def readable(self): return True
    def tell(self): return self.pos
    def seek(self, o, w=0):
        self.pos = {0: 0, 1: self.pos, 2: self.size}[w] + o; return self.pos
    def readinto(self, b):
        n = min(len(b), self.size - self.pos)
        if n <= 0: return 0
        d = get(self.url, f"bytes={self.pos}-{self.pos+n-1}").read()
        b[:len(d)] = d; self.pos += len(d); return len(d)

def rz(files, k):
    return zipfile.ZipFile(io.BufferedReader(Remote(*files[k]), 1 << 20))

def show(z, n=12):
    i = z.infolist(); print("entries", len(i), "unzipped", sum(x.file_size for x in i))
    print("ext", collections.Counter(x.filename.rsplit(".", 1)[-1] for x in i if not x.is_dir()))
    for x in i[:n] + i[-3:]: print("  ", x.filename, x.file_size, "enc" if x.flag_bits & 1 else "", x.compress_type)

def step(f):
    print("\n#####", f.__name__, flush=True)
    try: f()
    except Exception: traceback.print_exc()

rec = {}
def records():
    for r in ("4060432", "3967852", "3665275", "3685367", "7044411"):
        d = json.load(get(f"https://zenodo.org/api/records/{r}"))
        print("==", r, d["metadata"]["title"], d["metadata"].get("license"))
        rec[r] = {}
        for f in d["files"]:
            rec[r][f["key"]] = (f["links"]["self"], f["size"]); print(f["key"], f["size"], f["checksum"], f["links"]["self"])
ids = {}
def lic(name, items):
    print(name, len(items), collections.Counter(items.values())); ids[name] = set(items)
def percussion():
    d = json.load(get(rec["3665275"]["licenses.txt"][0])); print(list(d.items())[:3])
    lic("perc", {k: v.get("license") for k, v in d.items()})
    show(rz(rec["3665275"], "one_shot_percussive_sounds.zip"), 5)
def fsd():
    z = zipfile.ZipFile(io.BytesIO(get(rec["4060432"]["FSD50K.metadata.zip"][0]).read())); show(z)
    for s in ("dev", "eval"):
        n = next(x for x in z.namelist() if x.endswith(f"{s}_clips_info_FSD50K.json") and "MACOSX" not in x)
        d = json.load(z.open(n)); print(list(d.items())[:2]); lic("fsd_" + s, {k: v.get("license") for k, v in d.items()})
    z = zipfile.ZipFile(io.BytesIO(get(rec["4060432"]["FSD50K.ground_truth.zip"][0]).read())); show(z)
def loops():
    z = rz(rec["3967852"], "FSL10K.zip"); show(z, 15)
    print(collections.Counter("/".join(n.split("/")[:3]) if n.count("/") > 2 else n.rsplit("/", 1)[0] for n in z.namelist()).most_common(30))
    d = json.load(z.open(next(n for n in z.namelist() if n.endswith("metadata.json") and "MACOSX" not in n)))
    print(type(d), len(d)); it = list(d.items())[:2] if isinstance(d, dict) else d[:2]; print(json.dumps(it)[:3500])
    if isinstance(d, dict): lic("loops", {k: v.get("license") for k, v in d.items()})
def egfx():
    print(get(rec["7044411"]["egfxset_metadata.csv"][0]).read().decode())
    for k in rec["7044411"]:
        if k.endswith("zip"):
            i = [x for x in rz(rec["7044411"], k).infolist() if x.filename.lower().endswith(".wav")]
            print(k, len(i), sum(x.file_size for x in i), [x.filename for x in i[:4]])
def tinysol():
    print(get(rec["3685367"]["TinySOL_metadata.csv"][0]).read().decode()[:900])
def github():
    for r in ("VCSL", "VSCO-2-CE"):
        subprocess.run(["git", "clone", "-q", "--filter=blob:none", "--no-checkout", f"https://github.com/sgossner/{r}", f"/tmp/{r}"], check=True)
        g = lambda *a: subprocess.run(["git", "-C", f"/tmp/{r}", *a], capture_output=True, text=True).stdout
        names = g("ls-tree", "-r", "--name-only", "HEAD").splitlines(); sha = g("rev-parse", "HEAD").strip()
        print("==", r, sha, len(names), collections.Counter(n.rsplit(".", 1)[-1] for n in names).most_common(8))
        print(collections.Counter("/".join(n.split("/")[:2]) for n in names).most_common(60)); print(names[:5], names[::max(1, len(names)//25)])
        for n in names:
            if "/" not in n and n.lower().startswith(("license", "readme", "copying")): print("--", n, g("show", f"HEAD:{n}")[:1500])
        resp = get(f"https://codeload.github.com/sgossner/{r}/zip/{sha}"); t = 0
        while b := resp.read(1 << 20): t += len(b)
        print("zip bytes", t)
def splitzip():
    for k in ("FSD50K.dev_audio.zip", "FSD50K.eval_audio.zip"):
        u, s = rec["4060432"][k]; t = get(u, f"bytes={s-200}-{s-1}").read(); print(k, t[-120:])
def overlap():
    allf = ids["fsd_dev"] | ids["fsd_eval"]
    print("perc&fsd", len(ids["perc"] & allf), "loops&fsd", len(ids["loops"] & allf), "perc&loops", len(ids["perc"] & ids["loops"]))
for f in (records, percussion, fsd, loops, egfx, tinysol, github, splitzip, overlap): step(f)
