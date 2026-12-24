import sqlite3
from collections.abc import Iterator
from contextlib import closing
from typing import Annotated

from fastapi import Depends, Request

from app.analysis.runner import AnalysisRunner
from app.db.database import connect
from app.ingest.runner import ImportRunner
from app.search.descriptions import DescriptionReader
from app.search.similar import SoundVectors
from app.settings import database_path


def _open_database() -> Iterator[sqlite3.Connection]:
    with closing(connect(database_path())) as connection:
        yield connection


def _import_runner(request: Request) -> ImportRunner:
    runner: ImportRunner = request.app.state.import_runner
    return runner


def _analysis_runner(request: Request) -> AnalysisRunner:
    runner: AnalysisRunner = request.app.state.analysis_runner
    return runner


def _sound_vectors(request: Request) -> SoundVectors:
    vectors: SoundVectors = request.app.state.sound_vectors
    return vectors


def _description_reader(request: Request) -> DescriptionReader:
    reader: DescriptionReader = request.app.state.description_reader
    return reader


Database = Annotated[sqlite3.Connection, Depends(_open_database)]
Runner = Annotated[ImportRunner, Depends(_import_runner)]
Analyzer = Annotated[AnalysisRunner, Depends(_analysis_runner)]
VectorStore = Annotated[SoundVectors, Depends(_sound_vectors)]
Descriptions = Annotated[DescriptionReader, Depends(_description_reader)]
