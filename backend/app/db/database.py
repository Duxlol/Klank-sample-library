import sqlite3
from contextlib import closing
from pathlib import Path

MIGRATIONS_DIR = Path(__file__).parent / "migrations"
BACKUP_NAME = "library.backup.db"


class DatabaseTooNewError(Exception):
    """The database was last opened by a newer version of the app."""


def connect(database_path: Path) -> sqlite3.Connection:
    database_path.parent.mkdir(parents=True, exist_ok=True)
    # FastAPI may open, use and close one request's connection on different threads, one at a time.
    connection = sqlite3.connect(database_path, check_same_thread=False)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA journal_mode = WAL")
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def schema_version(connection: sqlite3.Connection) -> int:
    version: int = connection.execute("PRAGMA user_version").fetchone()[0]
    return version


def migrate(connection: sqlite3.Connection, migrations_dir: Path = MIGRATIONS_DIR) -> None:
    """Apply each numbered SQL file that this database has not had yet, one transaction per file.

    An existing database is copied first, so a bad update cannot cost the owner their library.
    """
    migrations = {int(path.name[:4]): path for path in migrations_dir.glob("*.sql")}
    current = schema_version(connection)
    newest = max(migrations)
    if current > newest:
        raise DatabaseTooNewError(
            f"The database is at version {current}, but this app only knows version {newest}."
        )

    if 0 < current < newest:
        _back_up(connection)
    for version in sorted(migrations):
        if version <= current:
            continue
        sql = migrations[version].read_text(encoding="utf-8")
        try:
            connection.executescript(
                f"BEGIN IMMEDIATE;\n{sql}\nPRAGMA user_version = {version};\nCOMMIT;"
            )
        except sqlite3.Error:
            connection.rollback()
            raise


def _back_up(connection: sqlite3.Connection) -> None:
    """Save one copy next to the database, in place of the copy from the update before."""
    database_path = Path(connection.execute("PRAGMA database_list").fetchone()["file"])
    backup = database_path.with_name(BACKUP_NAME)
    # The last good copy stays until the new one is complete.
    partial = backup.with_name(f"{BACKUP_NAME}.part")
    with closing(sqlite3.connect(partial)) as copy:
        connection.backup(copy)
    partial.replace(backup)
