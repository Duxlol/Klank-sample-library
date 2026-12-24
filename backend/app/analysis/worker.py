"""Analyzes every waiting sound, in a process of its own. Started by AnalysisRunner.

Each line it prints is a report for the app. If the app is gone, printing fails and this ends too.
"""

import json
import logging
import sqlite3
import sys
from contextlib import closing
from pathlib import Path
from urllib.error import URLError

from app.analysis.analyze import Analysis, Tagger, analyze_sound
from app.analysis.audio import Audio
from app.analysis.classify import Classifier, Guess, Vectors
from app.analysis.model_files import CLAP_FILES, download_model
from app.db.analysis import (
    imported_folder,
    next_waiting,
    save_analysis,
    save_failure,
    source_tags,
)
from app.db.database import connect
from app.db.samples import find_file

BATCH_SIZE = 50

logger = logging.getLogger(__name__)


class NoConnectionError(Exception):
    pass


def main(database: Path, models: Path) -> None:
    try:
        download_model(
            models, CLAP_FILES, lambda done, total: _report(downloaded=done, total=total)
        )
    except (URLError, ConnectionError, TimeoutError) as error:
        raise NoConnectionError(
            "The AI model could not be downloaded. Check your internet connection."
        ) from error
    with closing(connect(database)) as connection:
        analyze_waiting(connection, _load_tagger(models))


def analyze_waiting(connection: sqlite3.Connection, tag: Tagger) -> None:
    last_id = 0
    while batch := next_waiting(connection, last_id, BATCH_SIZE):
        # Results are saved together after the slow part, so the database is never locked for long.
        results = {sample_id: _analyze(connection, sample_id, tag) for sample_id in batch}
        with connection:
            for sample_id, result in results.items():
                if isinstance(result, Analysis):
                    save_analysis(connection, sample_id, result)
                elif result is not None:
                    save_failure(connection, sample_id, result)
        last_id = batch[-1]


def _analyze(connection: sqlite3.Connection, sample_id: int, tag: Tagger) -> Analysis | str | None:
    """Return the result, or what went wrong, or nothing if the file is not there right now."""
    _report()
    found = find_file(connection, sample_id)
    if found is None:
        return None
    path, _ = found
    folder = imported_folder(connection, path)
    try:
        return analyze_sound(path, folder, source_tags(connection, sample_id), tag)
    except Exception as error:
        # Audio files break in endless ways, and one of them must not stop all the others.
        logger.exception("Could not analyze %s", path)
        return str(error) or type(error).__name__


def _load_tagger(models: Path) -> Tagger:
    # The rest of this file has to work without the optional model packages.
    from app.analysis.clap import ClapModel

    # The part that reads text is large and only needed here, so its memory is freed right away.
    classifier = Classifier(ClapModel(models).embed_texts)
    model = ClapModel(models)

    def tag(audio: Audio) -> tuple[Vectors, Guess]:
        vector = model.embed_audio(audio)
        return vector, classifier.classify(vector)

    return tag


def _report(**values: int | str) -> None:
    print(json.dumps(values), flush=True)


if __name__ == "__main__":
    try:
        main(Path(sys.argv[1]), Path(sys.argv[2]))
    except Exception as error:
        logger.exception("The analysis stopped")
        _report(error=str(error) or type(error).__name__)
        sys.exit(1)
