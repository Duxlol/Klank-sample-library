"""Throwaway: how real loops survive stretching. Not for merging."""
import faulthandler, json, os, sys, tempfile, time, warnings
faulthandler.enable()
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import librosa, numpy as np
from scipy.signal import find_peaks
from app.analysis.audio import Audio, load_audio
from app.matching import Match, stretch
from tools.labeled_sounds import fetch_sounds, read_list
warnings.filterwarnings("ignore")
HOP = 64

def hits(x, sr):
    s = librosa.onset.onset_strength(y=x, sr=sr, hop_length=HOP, n_fft=512, n_mels=40)
    # librosa's own peak picking crashes with a hop this small, before anything is stretched.
    on, _ = find_peaks(s, height=s.max() * 0.25, distance=max(1, round(0.06 * sr / HOP)))
    return on, s

def attack(x, sr, at):
    """dB by which the level before a hit is lower than after it."""
    a = int(at); w = int(.02 * sr); g = int(.004 * sr)
    if a - w - g < 0 or a + w > len(x): return None
    return min(30.0, 10 * np.log10(((x[a:a+w]**2).mean() + 1e-9) / ((x[a-w-g:a-g]**2).mean() + 1e-9)))

def isolated(path):
    """In a process of its own, so that a crash names its file."""
    import subprocess
    r = subprocess.run([sys.executable, "-m", "tools.try_stretch", str(path)], capture_output=True, text=True, env=os.environ | {"NUMBA_CACHE_DIR": f"{tempfile.mkdtemp()}"})
    if r.returncode: return {"crash": r.returncode, "file": path.name, "why": r.stderr[-1500:]}
    return json.loads(r.stdout.splitlines()[-1])

def one(path):
    try: audio = load_audio(path)
    except Exception as e: return {"error": str(e), "file": path.name}
    if audio.seconds > 30 or audio.seconds < 1: return None
    print("info", path.name, audio.rate, audio.channels.shape, file=sys.stderr, flush=True)
    sr = audio.rate; mono = audio.mono
    H, P = librosa.effects.hpss(mono); perc = float((P**2).sum() / ((P**2).sum() + (H**2).sum()))
    on, s1 = hits(mono, sr); out = {"file": path.name, "perc": perc, "seconds": audio.seconds, "rows": []}
    chroma = librosa.feature.chroma_cqt(y=mono, sr=sr).mean(1)
    for speed, semis in ((.75,0),(.9,0),(1.1,0),(1.33,0),(1,2),(1,-5),(1.1,3)):
        for drums in (True, False):
            print(speed, semis, drums, file=sys.stderr, flush=True); t = time.perf_counter(); y = stretch(audio, Match(speed, semis, drums)); t = time.perf_counter() - t
            m = y.mean(1); on2, s2 = hits(m, sr)
            row = {"speed": speed, "semis": semis, "drums": drums, "ms_per_s": 1000 * t / audio.seconds,
                   "finite": bool(np.isfinite(y).all()), "level": float(20*np.log10((np.sqrt((y**2).mean())+1e-9)/(np.sqrt((audio.channels**2).mean())+1e-9))),
                   "peak": float(20*np.log10(np.abs(y).max()/np.abs(audio.channels).max()))}
            if len(on) and len(on2):
                W = round(.05 * sr / HOP); lags = []; same = []
                for o in on:
                    e = round(o / speed)
                    if o - W < 0 or o + W >= len(s1) or e - 2*W < 0 or e + 2*W >= len(s2): continue
                    q = s1[o-W:o+W+1]; best = max((float(np.corrcoef(q, s2[e+l-W:e+l+W+1])[0, 1]), -abs(l), l) for l in range(-W, W+1))
                    same.append(best[0] > .6); lags.append(abs(best[2]) * HOP / sr * 1000) if best[0] > .6 else None
                if same: row["found"] = float(np.mean(same)); row["late"] = float(np.median(lags or [50]))
                a = [(attack(mono, sr, o*HOP), attack(m, sr, o*HOP/speed)) for o in on]
                a = [q - p for p, q in a if p is not None and q is not None and p > 6]
                if a: row["softer"] = float(np.median(a))
            c = librosa.feature.chroma_cqt(y=m, sr=sr).mean(1)
            row["chroma"] = float(np.corrcoef(np.roll(chroma, semis), c)[0, 1])
            seam = lambda z: np.abs(z[0] - z[-1]).max()
            row["seam"] = float(seam(y) - seam(audio.channels)); out["rows"].append(row)
    return out

def main():
    sounds = [s for s in read_list() if s.collection == "loops"]; folder = Path("data/eval"); fetch_sounds(sounds, folder)
    with ThreadPoolExecutor(4) as pool: res = [r for r in pool.map(isolated, [s.path_in(folder) for s in sounds]) if r]
    for r in res:
        if "crash" in r: print("CRASH", r["file"], r["crash"], r["why"])
    res = [r for r in res if "crash" not in r]
    print("errors", [r for r in res if "error" in r]); res = [r for r in res if "error" not in r]
    print(len(res), "loops;", sum(len(r["rows"]) for r in res), "copies; not finite:", sum(not w["finite"] for r in res for w in r["rows"]))
    for group, keep in (("drums-like", lambda r: r["perc"] > .5), ("mixed", lambda r: .15 < r["perc"] <= .5), ("tonal", lambda r: r["perc"] <= .15)):
        g = [r for r in res if keep(r)]; print("\n", group, len(g))
        for i, w0 in enumerate(g[0]["rows"] if g else []):
            v = lambda k: np.array([r["rows"][i][k] for r in g if k in r["rows"][i]])
            print(f"{w0['speed']:5} {w0['semis']:+} {'30ms' if w0['drums'] else 'std ':5}"
                  f" hits kept {v('found').mean():.0%} off {np.median(v('late')):.1f} ms (90%: {np.quantile(v('late'), .9):.1f})"
                  f" attack {np.median(v('softer')):+.1f} dB (10%: {np.quantile(v('softer'), .1):+.1f})"
                  f" level {np.median(v('level')):+.1f} (min {v('level').min():+.1f}) peak max {v('peak').max():+.1f}"
                  f" chroma {np.median(v('chroma')):.3f} (10%: {np.quantile(v('chroma'), .1):.3f}) seam {np.quantile(v('seam'), .95):+.3f} {np.median(v('ms_per_s')):.0f} ms/s")
    bad = sorted(((w["level"], r["file"], w["speed"], w["semis"], w["drums"]) for r in res for w in r["rows"]))[:8]; print("quietest", bad)
if __name__ == "__main__": print(json.dumps(one(Path(sys.argv[1])))) if len(sys.argv) > 1 else main()
