import sqlite3
from collections.abc import Iterator
from contextlib import closing
from typing import Annotated

from fastapi import Depends, Request

from app.db.database import connect
from app.ingest.runner import ImportRunner
from app.settings import database_path


def _open_database() -> Iterator[sqlite3.Connection]:
    with closing(connect(database_path())) as connection:
        yield connection


def _import_runner(request: Request) -> ImportRunner:
    runner: ImportRunner = request.app.state.import_runner
    return runner


Database = Annotated[sqlite3.Connection, Depends(_open_database)]
Runner = Annotated[ImportRunner, Depends(_import_runner)]
