"""Judges the key of a sound as a whole, with a small AI model.

Needs the optional `models` packages. The model is drone-v2 by lvndry (MIT), which learned from
6,263 songs with a known key.
"""

from collections.abc import Callable
from pathlib import Path

import librosa
import numpy as np
import onnxruntime

from app.analysis.audio import Audio
from app.analysis.classify import Vectors
from app.analysis.key import Heard
from app.analysis.model_files import KEY_FILE
from app.analysis.notes import NoteModel

# These settings are part of the model: it was trained on audio prepared exactly this way.
RATE = 22_050
HOP = 4096
BINS_PER_OCTAVE = 24
BINS = 208
# Four semitones below the lowest C of a piano.
LOWEST_HERTZ = 32.703 * 2 ** (-4 / 12)
USED_BINS = slice(8, 200)

# It learned from clips of 30 seconds, and does worse on a short loop that plays only once.
MIN_SECONDS = 20
MAX_SECONDS = 60


class KeyModel:
    """Load it once and reuse it. Several sounds can use it at once."""

    def __init__(self, folder: Path) -> None:
        options = onnxruntime.SessionOptions()
        options.intra_op_num_threads = 1
        self._session = onnxruntime.InferenceSession(folder / KEY_FILE.name, options)

    def judge(self, audio: Audio) -> Vectors:
        """A score for C major, C minor, C# major and so on. Higher is more likely."""
        mono = audio.mono[: MAX_SECONDS * audio.rate]
        mono = librosa.resample(mono, orig_sr=audio.rate, target_sr=RATE)
        shortest = MIN_SECONDS * RATE
        if len(mono) < shortest:
            mono = np.resize(mono, shortest)
        pitches = librosa.cqt(
            mono,
            sr=RATE,
            hop_length=HOP,
            fmin=LOWEST_HERTZ,
            n_bins=BINS,
            bins_per_octave=BINS_PER_OCTAVE,
        )
        features = np.log1p(np.abs(pitches))[USED_BINS].astype(np.float32)
        scores: Vectors = self._session.run(["logits"], {"features": features[np.newaxis]})[0][0]
        return scores


def load_hearing(models: Path) -> Callable[[Audio], Heard]:
    """Everything that `find_key` needs to know about a sound."""
    note_model, key_model = NoteModel(), KeyModel(models)
    return lambda audio: Heard(note_model.hear(audio), key_model.judge(audio))
