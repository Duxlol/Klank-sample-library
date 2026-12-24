"""Measures each test sound with the packaged app's own Python. Loads the AI engine, not the model."""

import sys
from pathlib import Path

import app.analysis.clap  # noqa: F401
from app.analysis.audio import load_audio
from app.analysis.key import find_key
from app.analysis.levels import measure_levels
from app.analysis.rhythm import measure_rhythm

for path in sorted(Path(sys.argv[1]).iterdir()):
    audio = load_audio(path)
    print("ok: analyzed", path.name, measure_levels(audio), measure_rhythm(audio), find_key(audio))
