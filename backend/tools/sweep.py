"""Temporary: compares limits for tempo and key on the tuning half."""

from concurrent.futures import ProcessPoolExecutor
from itertools import product

import librosa
import numpy as np

from app.analysis import key, rhythm
from app.analysis.audio import load_audio
from app.settings import data_dir
from tools.labeled_sounds import read_list

ERRORS = (0.1, 0.15, 0.2, 0.3)


def look(sound):
    audio = load_audio(sound.path_in(data_dir() / "labeled-sounds"))
    beats = {}
    hits_count, late = 0, False
    if audio.is_complete and 1 <= audio.seconds <= 60 and audio.channels.any():
        mono = librosa.resample(audio.mono, orig_sr=audio.rate, target_sr=rhythm.RATE)
        times, strength = rhythm._hit_strength(mono)
        hits = librosa.onset.onset_detect(onset_envelope=strength, sr=rhythm.RATE, hop_length=rhythm.HOP)
        hits_count = len(hits)
        if hits_count >= 4:
            late = times[hits[-1]] > audio.seconds / 2
            for error in ERRORS:
                rhythm.MAX_STEP_ERROR = error
                n, pulse = rhythm._find_beats(strength, audio.seconds)
                if n:
                    beats[error] = (60 * n / audio.seconds, pulse)
    fits = []
    if audio.seconds >= 0.5 and audio.channels.any():
        mono = audio.mono[: 60 * audio.rate]
        mono = librosa.resample(mono, orig_sr=audio.rate, target_sr=key.RATE)
        mono = np.pad(mono, (0, max(0, 3 * key.RATE - len(mono))))
        chroma = {"raw": librosa.feature.chroma_cqt(y=mono, sr=key.RATE, norm=None).sum(axis=1)}
        if sound.key:
            harmonic = librosa.effects.harmonic(mono, margin=4)
            chroma["harmonic"] = librosa.feature.chroma_cqt(y=harmonic, sr=key.RATE, norm=None).sum(axis=1)
            chroma["log"] = np.log1p(librosa.feature.chroma_cqt(y=mono, sr=key.RATE, norm=None)).sum(axis=1)
        for name, p in chroma.items():
            if np.ptp(p):
                found = sorted(
                    ((float(np.corrcoef(p, np.roll(prof, s))[0, 1]), f"{root} {mode}")
                     for mode, prof in key.PROFILES.items() for s, root in enumerate(key.PITCHES)),
                    reverse=True)[:2]
                fits.append((name, found))
    return sound, audio.seconds, hits_count, late, beats, fits


def main():
    sounds = [s for s in read_list() if s.split == "tune"]
    with ProcessPoolExecutor(4) as pool:
        rows = list(pool.map(look, sounds, chunksize=4))
    lines = []
    for error, evidence in product(ERRORS, (1.5, 2, 2.5, 3, 3.5, 4.5)):
        r = w = e = loops = false = 0
        for s, _, n, late, beats, _ in rows:
            ok = error in beats and late and n * beats[error][1] ** 2 >= evidence
            if s.collection == "loops":
                loops += ok
            elif s.sub_category != "Full Loop":
                false += ok
            if s.bpm:
                if not ok: e += 1
                elif abs(beats[error][0] - s.bpm) <= 1: r += 1
                else: w += 1
        lines.append(f"{error} {evidence}: tempo {r}/{w}/{e} loops {loops}/81 false loops {false}")
    print("::notice title=rhythm::" + "%0A".join(lines))
    lines = []
    for name, fit, lead in product(("raw", "harmonic", "log"), (0, .5, .6, .7), (0, .01, .02, .03, .05)):
        r = w = e = 0
        for s, *_, fits in rows:
            if not s.key: continue
            f = dict(fits).get(name)
            if not f or f[0][0] < fit or f[0][0] - f[1][0] < lead: e += 1
            elif f[0][1] == s.key: r += 1
            else: w += 1
        lines.append(f"{name} {fit} {lead}: {r}/{w}/{e}")
    print("::notice title=key::" + "%0A".join(lines))
    lines = [f"{s.bpm:g} {sec:.3f}s bars {sec * s.bpm / 240:.3f} hits {n} late {late} " + " ".join(f"{k}:{b:.1f}/{p:.2f}" for k, (b, p) in beats.items()) + f" {s.title}"
             for s, sec, n, late, beats, _ in rows if s.bpm]
    print("::notice title=tempo detail::" + "%0A".join(lines))


if __name__ == "__main__":
    main()
