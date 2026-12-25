"""What the user does with several selected sounds at once."""

import sqlite3
from typing import Annotated

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.api.dependencies import Database

MOST_SELECTED = 500

router = APIRouter(prefix="/selection")


class Selection(BaseModel):
    sample_ids: Annotated[list[int], Field(min_length=1, max_length=MOST_SELECTED)]


@router.post("/drags", status_code=204)
def record_drags(selection: Selection, database: Database) -> None:
    """Remember that the sounds were dragged out of the app together, just now."""
    # The last one comes first in the list of recently used sounds, so this keeps their order.
    rows = [(sample_id,) for sample_id in reversed(selection.sample_ids)]
    try:
        with database:
            database.executemany("INSERT INTO drags (sample_id) VALUES (?)", rows)
    except sqlite3.IntegrityError as error:
        raise _not_found() from error


def _not_found() -> HTTPException:
    return HTTPException(404, "Some of these sounds are no longer in the library.")
