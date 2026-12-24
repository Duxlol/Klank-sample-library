"""Turns a description such as "dusty vinyl snare" into a vector to compare sounds with."""

import importlib.util
import threading
from pathlib import Path
from typing import TYPE_CHECKING

from app.analysis.classify import Vectors
from app.analysis.model_files import CLAP_FILES

if TYPE_CHECKING:
    from app.analysis.clap import ClapModel

REMEMBERED_DESCRIPTIONS = 200


class ModelMissingError(Exception):
    """The AI model or the packages that run it are not on this computer yet."""


class DescriptionReader:
    """Loads the AI model at the first description, because most sessions may never need it."""

    def __init__(self, model_folder: Path) -> None:
        self._folder = model_folder
        self._lock = threading.Lock()
        self._model: ClapModel | None = None
        self._remembered: dict[str, Vectors] = {}

    def read(self, description: str) -> Vectors:
        with self._lock:
            if description not in self._remembered:
                vector = self._load().embed_texts([description])[0]
                if len(self._remembered) == REMEMBERED_DESCRIPTIONS:
                    del self._remembered[next(iter(self._remembered))]
                self._remembered[description] = vector
            return self._remembered[description]

    def _load(self) -> "ClapModel":
        if self._model is None:
            has_packages = all(
                importlib.util.find_spec(name) for name in ("onnxruntime", "tokenizers")
            )
            if not has_packages or not all(
                (self._folder / file.name).exists() for file in CLAP_FILES
            ):
                raise ModelMissingError
            from app.analysis.clap import ClapModel

            self._model = ClapModel(self._folder)
        return self._model
