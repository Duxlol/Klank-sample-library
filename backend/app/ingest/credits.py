"""Reads the credits that the sound collector saves next to its sounds, in sounds.jsonl."""

import sqlite3
from itertools import batched
from pathlib import Path

from pydantic import BaseModel, ValidationError

CREDITS_FILE = "sounds.jsonl"
BATCH_SIZE = 1000

SourceKey = tuple[str, str, str, str, str]


class Credit(BaseModel):
    key: str
    sha256: str
    title: str
    author: str
    source_url: str
    license_id: str
    license_url: str
    license_evidence: str
    retrieved_at: str
    tags: list[str]

    @property
    def kind(self) -> str:
        """The collection a sound came from: "freesound" in the key "freesound:1234"."""
        return self.key.partition(":")[0]


def import_credits(connection: sqlite3.Connection, credits_file: Path) -> int:
    """Link each sound in the library to its credit. Return how many lines were unreadable."""
    source_ids: dict[SourceKey, int] = {
        (row["kind"], row["source_url"], row["title"], row["author"], row["license_id"]): row["id"]
        for row in connection.execute("SELECT * FROM sources")
    }
    unreadable = 0
    with credits_file.open("rb") as lines:
        for batch in batched(lines, BATCH_SIZE, strict=False):
            with connection:
                for line in batch:
                    try:
                        credit = Credit.model_validate_json(line)
                    except ValidationError:
                        unreadable += 1
                        continue
                    _save_credit(connection, credit, source_ids)
    return unreadable


def _save_credit(
    connection: sqlite3.Connection, credit: Credit, source_ids: dict[SourceKey, int]
) -> None:
    # The hash finds the sound even if its file was moved or renamed.
    sample = connection.execute(
        "SELECT id FROM samples WHERE sha256 = ?", (credit.sha256,)
    ).fetchone()
    if sample is None:
        return
    source_key = (
        credit.kind,
        credit.source_url,
        credit.title,
        credit.author,
        credit.license_id,
    )
    if source_key not in source_ids:
        source_ids[source_key] = connection.execute(
            """
            INSERT INTO sources (kind, source_url, title, author, license_id,
                license_url, license_evidence, retrieved_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?) RETURNING id
            """,
            (*source_key, credit.license_url, credit.license_evidence, credit.retrieved_at),
        ).fetchone()["id"]
    connection.execute(
        "INSERT OR IGNORE INTO sample_sources VALUES (?, ?)",
        (sample["id"], source_ids[source_key]),
    )
    for tag in credit.tags:
        connection.execute("INSERT OR IGNORE INTO tags (name) VALUES (?)", (tag,))
        connection.execute(
            """
            INSERT OR IGNORE INTO sample_tags (sample_id, tag_id, origin)
            SELECT ?, id, 'source' FROM tags WHERE name = ?
            """,
            (sample["id"], tag),
        )
