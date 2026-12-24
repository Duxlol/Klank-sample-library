import sqlite3
from typing import Annotated

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, StringConstraints

from app.api.dependencies import Database

router = APIRouter(prefix="/collections")

# A sound without a location was replaced by an edited version of its file, and is not listed.
SELECT_COLLECTIONS = """
    SELECT id, name, (
        SELECT count(*) FROM collection_samples
        WHERE collection_id = collections.id
            AND sample_id IN (SELECT sample_id FROM sample_locations)
    ) AS count
    FROM collections
"""


class CollectionName(BaseModel):
    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]


class Collection(BaseModel):
    id: int
    name: str
    count: int


@router.get("")
def list_collections(database: Database) -> list[Collection]:
    rows = database.execute(f"{SELECT_COLLECTIONS} ORDER BY name COLLATE NOCASE")
    return [Collection.model_validate(dict(row)) for row in rows]


@router.post("", status_code=201)
def create_collection(request: CollectionName, database: Database) -> Collection:
    _refuse_used_name(database, request.name)
    with database:
        created = database.execute(
            "INSERT INTO collections (name) VALUES (?) RETURNING id", (request.name,)
        ).fetchone()
    return _collection_or_404(database, created["id"])


@router.patch("/{collection_id}")
def rename_collection(
    collection_id: int, request: CollectionName, database: Database
) -> Collection:
    _collection_or_404(database, collection_id)
    _refuse_used_name(database, request.name, except_id=collection_id)
    with database:
        database.execute(
            "UPDATE collections SET name = ? WHERE id = ?", (request.name, collection_id)
        )
    return _collection_or_404(database, collection_id)


@router.delete("/{collection_id}", status_code=204)
def delete_collection(collection_id: int, database: Database) -> None:
    """Delete the collection. Its sounds stay in the library."""
    _collection_or_404(database, collection_id)
    with database:
        database.execute("DELETE FROM collections WHERE id = ?", (collection_id,))


@router.put("/{collection_id}/samples/{sample_id}", status_code=204)
def add_to_collection(collection_id: int, sample_id: int, database: Database) -> None:
    try:
        with database:
            database.execute(
                "INSERT INTO collection_samples VALUES (?, ?) ON CONFLICT DO NOTHING",
                (collection_id, sample_id),
            )
    except sqlite3.IntegrityError as error:
        raise HTTPException(404, "There is no such collection or sound.") from error


@router.delete("/{collection_id}/samples/{sample_id}", status_code=204)
def remove_from_collection(collection_id: int, sample_id: int, database: Database) -> None:
    with database:
        database.execute(
            "DELETE FROM collection_samples WHERE collection_id = ? AND sample_id = ?",
            (collection_id, sample_id),
        )


def _refuse_used_name(database: Database, name: str, except_id: int | None = None) -> None:
    # Collections become Windows folders later, where "Drums" and "drums" are the same name.
    used = database.execute(
        "SELECT id FROM collections WHERE name = ? COLLATE NOCASE AND id IS NOT ?",
        (name, except_id),
    ).fetchone()
    if used:
        raise HTTPException(409, "There already is a collection with that name.")


def _collection_or_404(database: Database, collection_id: int) -> Collection:
    row = database.execute(f"{SELECT_COLLECTIONS} WHERE id = ?", (collection_id,)).fetchone()
    if row is None:
        raise HTTPException(404, "There is no such collection.")
    return Collection.model_validate(dict(row))
