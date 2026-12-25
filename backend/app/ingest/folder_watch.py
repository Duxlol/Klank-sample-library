import logging
import sqlite3
import threading
from collections.abc import Callable
from contextlib import closing
from pathlib import Path

from app.db.database import connect
from app.ingest.local_folder import Stamp, import_changes
from app.ingest.runner import ImportRunner

# The start of the app comes first. Looking through a large library keeps the disk busy.
FIRST_LOOK_SECONDS = 30
PAUSE_SECONDS = 180
SETTLE_SECONDS = 5

logger = logging.getLogger(__name__)


class FolderWatch:
    """Looks for new, changed and deleted files in the imported folders every few minutes.

    It gives way to an import that the user starts. Folders whose import was stopped or failed
    are left alone until the user updates them.
    """

    def __init__(
        self, database_path: Path, importer: ImportRunner, on_new_sounds: Callable[[], None]
    ) -> None:
        self._database_path = database_path
        self._importer = importer
        self._on_new_sounds = on_new_sounds
        self._closed = threading.Event()
        self._tried: dict[Path, Stamp] = {}
        self._thread = threading.Thread(target=self._run, daemon=True)

    def start(self) -> None:
        self._thread.start()

    def close(self) -> None:
        self._closed.set()
        # Listing a slow drive cannot be interrupted, and must not keep the app open.
        self._thread.join(timeout=2)

    def look(self) -> None:
        with closing(connect(self._database_path)) as connection:
            rows = connection.execute("SELECT id FROM imports WHERE status = 'finished'").fetchall()
            for row in rows:
                if self._should_stop():
                    return
                if import_changes(
                    connection,
                    row["id"],
                    self._tried,
                    settle=lambda: self._closed.wait(SETTLE_SECONDS),
                    should_stop=self._should_stop,
                ):
                    self._on_new_sounds()

    def _should_stop(self) -> bool:
        return self._closed.is_set() or self._importer.is_running()

    def _run(self) -> None:
        pause = FIRST_LOOK_SECONDS
        while not self._closed.wait(pause):
            pause = PAUSE_SECONDS
            try:
                self.look()
            except (OSError, sqlite3.Error):
                # Such as a full disk. The next look tries again.
                logger.exception("Could not look for new sounds")
