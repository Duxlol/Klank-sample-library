"""Hears which notes a sound plays, with a small AI model.

Needs the optional `models` packages. `notes_model.onnx` is Spotify's Basic Pitch 0.4.0
(Apache-2.0), unchanged. Its license is in `notes_model_license.txt`.
"""

from pathlib import Path

import librosa
import numpy as np
import onnxruntime

from app.analysis.audio import Audio
from app.analysis.classify import Vectors

MODEL = Path(__file__).with_name("notes_model.onnx")
# The model was trained on two seconds at a time, prepared exactly this way.
RATE = 22_050
WINDOW = 43_844
HOP = 256
# It hears the first and last moments of a window badly, so the windows overlap by this many.
EDGE = 15
STEP = WINDOW - 2 * EDGE * HOP
# The key rarely changes within a loop, and this keeps long files quick.
MAX_SECONDS = 60


class NoteModel:
    """Load it once and reuse it. Several sounds can use it at once."""

    def __init__(self) -> None:
        options = onnxruntime.SessionOptions()
        options.intra_op_num_threads = 1
        self._session = onnxruntime.InferenceSession(MODEL, options)

    def hear(self, audio: Audio) -> Vectors:
        """How sure the model is of each piano key, from the lowest A up. One row per moment."""
        mono = audio.mono[: MAX_SECONDS * audio.rate]
        mono = librosa.resample(mono, orig_sr=audio.rate, target_sr=RATE)
        padded = np.pad(mono, (EDGE * HOP, WINDOW)).astype(np.float32)
        rows = [self._hear_window(padded[at : at + WINDOW]) for at in range(0, len(mono), STEP)]
        notes: Vectors = np.concatenate(rows)[: max(1, len(mono) // HOP)]
        return notes

    def _hear_window(self, window: Vectors) -> Vectors:
        inputs = {"serving_default_input_2:0": window[np.newaxis, :, np.newaxis]}
        notes: Vectors = self._session.run(["StatefulPartitionedCall:1"], inputs)[0][0]
        return notes[EDGE : EDGE + STEP // HOP]
