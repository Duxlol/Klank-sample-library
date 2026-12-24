from dataclasses import dataclass
from pathlib import Path

import numpy as np
import soundfile

from app.ingest.audio_file import UnreadableAudioError

# Anything longer is a song or a recording session. Reading all of it could fill the memory.
MAX_SECONDS = 300

Samples = np.ndarray[tuple[int, ...], np.dtype[np.float32]]


@dataclass(frozen=True)
class Audio:
    """`channels` has one row per moment and one column per channel."""

    channels: Samples
    rate: int
    is_complete: bool

    @property
    def mono(self) -> Samples:
        mixed: Samples = self.channels.mean(axis=1)
        return mixed

    @property
    def seconds(self) -> float:
        return len(self.channels) / self.rate


def load_audio(path: Path) -> Audio:
    try:
        with soundfile.SoundFile(path) as file:
            channels = file.read(MAX_SECONDS * file.samplerate, dtype="float32", always_2d=True)
            is_complete = file.tell() >= file.frames
            rate: int = file.samplerate
    except soundfile.LibsndfileError as error:
        raise UnreadableAudioError(error.error_string) from error
    if len(channels) == 0:
        raise UnreadableAudioError("The file contains no audio.")
    # Float files can hold broken values, and one of them would spoil every measurement.
    return Audio(np.nan_to_num(channels, posinf=0, neginf=0), rate, is_complete)
