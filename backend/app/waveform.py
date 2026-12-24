import sqlite3
from pathlib import Path

import numpy as np
import soundfile

from app.ingest.audio_file import UnreadableAudioError

SLICES = 200


def load_waveform(connection: sqlite3.Connection, sample_id: int, path: Path) -> bytes:
    """Return the sound's peaks, working them out the first time they are asked for."""
    row = connection.execute(
        "SELECT peaks FROM waveforms WHERE sample_id = ?", (sample_id,)
    ).fetchone()
    if row:
        stored: bytes = row["peaks"]
        return stored
    peaks = compute_peaks(path)
    with connection:
        connection.execute("INSERT OR REPLACE INTO waveforms VALUES (?, ?)", (sample_id, peaks))
    return peaks


def compute_peaks(path: Path) -> bytes:
    try:
        with soundfile.SoundFile(path) as sound:
            slices = min(SLICES, sound.frames)
            edges = [sound.frames * number // slices for number in range(slices + 1)]
            peaks = [
                # A damaged file can end before the length it claims, leaving empty slices.
                np.abs(sound.read(end - start, dtype="float32")).max(initial=0)
                for start, end in zip(edges, edges[1:], strict=False)
            ]
    except soundfile.LibsndfileError as error:
        raise UnreadableAudioError(error.error_string) from error
    levels = np.nan_to_num(np.array(peaks), nan=0, posinf=1).clip(0, 1)
    return bytes((levels * 255).round().astype(np.uint8))
