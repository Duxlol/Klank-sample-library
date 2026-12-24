import sqlite3
from pathlib import Path

MIGRATIONS_DIR = Path(__file__).parent / "migrations"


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
    """Apply each numbered SQL file that this database has not had yet, one transaction per file."""
    migrations = {int(path.name[:4]): path for path in migrations_dir.glob("*.sql")}
    current = schema_version(connection)
    newest = max(migrations)
    if current > newest:
        raise DatabaseTooNewError(
            f"The database is at version {current}, but this app only knows version {newest}."
        )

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
