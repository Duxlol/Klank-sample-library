import sqlite3
from contextlib import closing
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.db.database import (
    BACKUP_NAME,
    DatabaseTooNewError,
    connect,
    migrate,
    schema_version,
)
from app.main import app


def table_names(connection: sqlite3.Connection) -> set[str]:
    return {row["name"] for row in connection.execute("SELECT name FROM sqlite_schema")}


def test_upgrade_keeps_existing_data(tmp_path: Path) -> None:
    (tmp_path / "0001_first.sql").write_text("CREATE TABLE notes (body TEXT);")
    with closing(connect(tmp_path / "library.db")) as connection:
        migrate(connection, tmp_path)
        with connection:
            connection.execute("INSERT INTO notes VALUES ('keep me')")

        (tmp_path / "0002_second.sql").write_text("ALTER TABLE notes ADD COLUMN author TEXT;")
        migrate(connection, tmp_path)

        assert schema_version(connection) == 2
        assert tuple(connection.execute("SELECT * FROM notes").fetchone()) == ("keep me", None)


def test_backs_up_the_database_before_each_update(tmp_path: Path) -> None:
    data = tmp_path / "Mina ljud"
    (tmp_path / "0001_first.sql").write_text("CREATE TABLE notes (body TEXT);")
    with closing(connect(data / "library.db")) as connection:
        migrate(connection, tmp_path)
        assert not (data / BACKUP_NAME).exists(), "a new database has nothing to back up"

        for version, body in [(2, "before the second"), (3, "before the third")]:
            with connection:
                connection.execute("INSERT INTO notes (body) VALUES (?)", (body,))
            (tmp_path / f"000{version}_next.sql").write_text("DELETE FROM notes;")
            migrate(connection, tmp_path)

            with closing(sqlite3.connect(data / BACKUP_NAME)) as backup:
                assert backup.execute("PRAGMA user_version").fetchone() == (version - 1,)
                assert backup.execute("SELECT body FROM notes").fetchall() == [(body,)]

    assert {path.name for path in data.iterdir()} == {"library.db", BACKUP_NAME}


def test_starting_without_an_update_keeps_the_last_backup(database: sqlite3.Connection) -> None:
    path = Path(database.execute("PRAGMA database_list").fetchone()["file"])
    backup = path.with_name(BACKUP_NAME)
    backup.write_text("from the last update")

    migrate(database)

    assert backup.read_text() == "from the last update"


def test_does_not_update_when_the_backup_fails(tmp_path: Path) -> None:
    (tmp_path / "0001_first.sql").write_text("CREATE TABLE notes (body TEXT);")
    with closing(connect(tmp_path / "library.db")) as connection:
        migrate(connection, tmp_path)
        (tmp_path / "0002_second.sql").write_text("DROP TABLE notes;")
        # A folder in the way stands in for a full disk or a locked file.
        (tmp_path / f"{BACKUP_NAME}.part").mkdir()

        with pytest.raises(sqlite3.OperationalError):
            migrate(connection, tmp_path)

        assert schema_version(connection) == 1
        assert "notes" in table_names(connection)


def test_migrating_twice_changes_nothing(database: sqlite3.Connection) -> None:
    before = table_names(database)

    migrate(database)

    assert table_names(database) == before


def test_failed_migration_leaves_nothing_behind(tmp_path: Path) -> None:
    (tmp_path / "0001_first.sql").write_text("CREATE TABLE notes (body TEXT);")
    (tmp_path / "0002_broken.sql").write_text("CREATE TABLE extra (body TEXT); NOT SQL;")
    with closing(connect(tmp_path / "library.db")) as connection:
        with pytest.raises(sqlite3.OperationalError):
            migrate(connection, tmp_path)

        assert schema_version(connection) == 1
        assert table_names(connection) == {"notes"}


def test_refuses_a_database_from_a_newer_app(database: sqlite3.Connection) -> None:
    database.execute("PRAGMA user_version = 999")

    with pytest.raises(DatabaseTooNewError):
        migrate(database)


def test_app_creates_its_database_on_start(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("SAMPLE_LIBRARY_DATA_DIR", str(tmp_path / "Mina ljud"))

    with TestClient(app):
        pass

    with closing(connect(tmp_path / "Mina ljud" / "library.db")) as connection:
        assert "samples" in table_names(connection)
