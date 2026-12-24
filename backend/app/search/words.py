"""Finds sounds by the words in their file names, tags and authors."""

import re
import sqlite3
import unicodedata

from app.ingest.audio_file import AUDIO_SUFFIXES

BATCH_SIZE = 5000

# Where a joined name like "HardKick808" splits: before a capital, and between letters and digits.
JOINED = re.compile(r"(?<=[a-z])(?=[A-Z])|(?<=[^\W\d_])(?=\d)|(?<=\d)(?=[^\W\d_])")
WORD = re.compile(r"[^\W_]+")
# Left out, or "w" would find every .wav file.
EXTENSION = re.compile(rf"\.({'|'.join(suffix[1:] for suffix in AUDIO_SUFFIXES)})$", re.IGNORECASE)


def index_outdated(connection: sqlite3.Connection) -> None:
    """Index the sounds whose words changed since the last time."""
    # Checked first, so that an ordinary search never has to wait for a running import.
    while connection.execute("SELECT 1 FROM search_outdated LIMIT 1").fetchone():
        try:
            with connection:
                connection.execute("BEGIN IMMEDIATE")
                _index_batch(connection)
        except sqlite3.OperationalError as error:
            if error.sqlite_errorcode != sqlite3.SQLITE_BUSY:
                raise
            # An import is writing. The newest sounds become searchable a little later.
            return


def _index_batch(connection: sqlite3.Connection) -> None:
    rows = connection.execute(
        """
        SELECT sample_id, filename,
            (SELECT group_concat(name, ' ') FROM tags WHERE id IN (
                SELECT tag_id FROM sample_tags WHERE sample_id = search_outdated.sample_id
            )) AS tags,
            (SELECT group_concat(author, ' ') FROM sources WHERE id IN (
                SELECT source_id FROM sample_sources WHERE sample_id = search_outdated.sample_id
            )) AS authors
        FROM search_outdated LEFT JOIN samples ON samples.id = sample_id
        ORDER BY sample_id LIMIT ?
        """,
        (BATCH_SIZE,),
    ).fetchall()
    ids = [(row["sample_id"],) for row in rows]
    connection.executemany("DELETE FROM search_words WHERE rowid = ?", ids)
    connection.executemany(
        "INSERT INTO search_words (rowid, words) VALUES (?, ?)",
        (
            (
                row["sample_id"],
                _searchable(EXTENSION.sub("", row["filename"]), row["tags"], row["authors"]),
            )
            for row in rows
            if row["filename"] is not None  # The sound was deleted.
        ),
    )
    connection.executemany("DELETE FROM search_outdated WHERE sample_id = ?", ids)


def _searchable(*texts: str | None) -> str:
    text = unicodedata.normalize("NFC", " ".join(text for text in texts if text))
    return f"{text} {JOINED.sub(' ', text)}"


def search_expression(query: str) -> str | None:
    """Return an FTS5 query for sounds that have every word, or None if there are no words."""
    terms = []
    for word in unicodedata.normalize("NFC", query).split():
        word = EXTENSION.sub("", word)
        whole = " ".join(WORD.findall(word))
        if whole:
            split = " ".join(WORD.findall(JOINED.sub(" ", word)))
            # Quotes keep FTS5 from reading "OR" as a command. The star matches beginnings.
            terms.append(f'"{whole}"*' if split == whole else f'("{whole}"* OR "{split}"*)')
    return " AND ".join(terms) or None
