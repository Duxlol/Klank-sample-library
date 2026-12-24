import sqlite3
from collections.abc import Iterator
from contextlib import closing
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.db.database import connect, migrate
from app.main import app


@pytest.fixture
def database(tmp_path: Path) -> Iterator[sqlite3.Connection]:
    with closing(connect(tmp_path / "library.db")) as connection:
        migrate(connection)
        yield connection


@pytest.fixture
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[TestClient]:
    monkeypatch.setenv("SAMPLE_LIBRARY_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setenv("SAMPLE_LIBRARY_ANALYSIS", "off")
    with TestClient(app, base_url="http://127.0.0.1") as test_client:
        yield test_client
