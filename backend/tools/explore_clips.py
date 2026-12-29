"""Temporary: measures the rhythm of labeled sounds that are mostly not loops."""

import base64
import gzip
import json
import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import librosa
import numpy as np

from app.analysis.audio import load_audio
from app.analysis.classify import WEIGHTS, Classifier, choose
from app.analysis.clap import ClapAudioModel
from app.analysis.model_files import CLAP_FILES, download_model
from app.analysis.rhythm import measure_rhythm
from app.settings import model_dir
from tools.labeled_sounds import fetch_sounds, read_list

folder = Path("/tmp/clips")
sounds = [s for s in read_list() if s.collection == "fsd50k"]
fetch_sounds(sounds, folder)
download_model(model_dir(), CLAP_FILES[:1], lambda done, total: None)
clap, classifier = ClapAudioModel(model_dir(), 1), Classifier(np.load(WEIGHTS))


def measure(sound):
    audio = load_audio(sound.path_in(folder))
    y = librosa.resample(audio.mono, orig_sr=audio.rate, target_sr=22050)[: 60 * 22050]
    guess = choose(classifier.shares(clap.embed_audio(audio)))
    strength = librosa.onset.onset_strength(y=np.pad(y, (2205, 0)), sr=22050, hop_length=256)
    top = float(strength.max()) or 1.0
    curve = base64.b64encode((strength / top * 255).astype("uint8").tobytes()).decode()
    rhythm = measure_rhythm(audio)
    slices = [float(np.abs(p).mean()) for p in np.array_split(y, 10)]
    cqt = np.abs(librosa.cqt(np.pad(y, (0, max(0, 3 * 22050 - len(y)))), sr=22050, n_bins=84)).sum(axis=1)
    notes = (cqt / (cqt.max() + 1e-9) * 999).round().astype(int).tolist()
    return [sound.file, audio.seconds, guess.category, guess.sub_category, round(guess.confidence, 2),
            [rhythm.sample_type, rhythm.bpm, rhythm.bpm_confidence], top, curve, slices, notes]


with ThreadPoolExecutor(4) as pool:
    rows = list(pool.map(measure, sounds))
text = base64.b64encode(gzip.compress(json.dumps(rows).encode())).decode()
for i in range(0, len(text), 30000):
    print(f"@@CLIPS {text[i : i + 30000]}", flush=True)
