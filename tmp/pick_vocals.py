"""Prints about 100 openly licensed vocals from FSD50K as rows for eval/sounds.csv."""
import csv, io, json, random, sys, urllib.request
BASE = "https://huggingface.co/datasets/Fhrozen/FSD50k/resolve/ccf1acaff12f3f4a4c10052dddafbb6d22152c9b"
get = lambda p: urllib.request.urlopen(f"{BASE}/{p}", timeout=120).read().decode()
KINDS = [  # label, sub_category, how many
    ("Singing", "Phrase", 34), ("Speech", "Spoken", 24), ("Whispering", "Spoken", 6),
    ("Shout", "", 8), ("Yell", "", 6), ("Screaming", "", 6), ("Laughter", "", 8),
]
MUSICAL_CHOP = ("vocal chop", "vox chop", "vocal shot", "vocal hit", "vox hit", "vocal stab", "adlib", "ad-lib", "vocal sample", "acapella", "vox")
old = list(csv.DictReader(open("eval/sounds.csv", encoding="utf-8")))
used, side = {r["file"] for r in old}, {r["author"]: r["split"] for r in old}
clips = []
for part in ("dev", "eval"):
    info = json.loads(get(f"metadata/{part}_clips_info_FSD50K.json"))
    for row in csv.DictReader(io.StringIO(get(f"labels/{part}.csv"))):
        i = info.get(row["fname"], {}); lic = (i.get("license") or "").lower()
        ok = "publicdomain/zero" in lic or ("/licenses/by/" in lic)
        file = f"clips/{part}/{row['fname']}.wav"
        if ok and file not in used:
            clips.append((set(row["labels"].split(",")), file, i["title"], i.get("uploader", ""), i["license"], " ".join(i.get("tags", []))))
random.Random(7).shuffle(clips)
per_author, picked = {}, []
# Another main sound in the clip would make the label unfair.
OTHER = {"Music", "Musical_instrument", "Animal", "Vehicle", "Engine", "Domestic_sounds_and_home_sounds", "Crowd", "Wind", "Water", "Percussion"}
def take(kind, sub, count, evidence, test):
    n = 0
    for c in clips:
        if n == count: break
        if c in picked or per_author.get(c[3], 0) >= 2 or not test(c): continue
        picked.append(c); per_author[c[3]] = per_author.get(c[3], 0) + 1; n += 1
        split = side.setdefault(c[3], random.Random(c[3]).choice(["tune", "test"]))
        rows.append([split, "fsd50k", c[1], "Vocals", sub, "", "", evidence, c[2], c[3], c[4]])
    print(kind, n, file=sys.stderr)
rows = []
take("chops", "Chop", 14, "title and label", lambda c: "Human_voice" in c[0] and any(w in f"{c[2]} {c[5]}".lower() for w in MUSICAL_CHOP) and not c[0] & (OTHER - {"Music"}))
for label, sub, n in KINDS:
    take(label, sub, n, "checked label", lambda c: label in c[0] and not c[0] & (OTHER - ({"Music"} if label == "Singing" else set())))
out = csv.writer(sys.stdout, lineterminator="\n"); print("ROWS"); out.writerows(rows); print("END")
