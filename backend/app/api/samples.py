from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, Response
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from app.api.dependencies import Database
from app.db.corrections import (
    STORED_FIELDS,
    Correction,
    InvalidCorrectionError,
    save_correction,
)
from app.db.samples import find_file, read_samples, search_samples
from app.ingest.audio_file import UnreadableAudioError
from app.preview import playable_file
from app.search.counts import FilterCounts, OptionCount, count_options, count_tags
from app.search.filters import Filters, SampleType
from app.search.words import index_outdated
from app.settings import preview_cache_dir
from app.waveform import load_waveform

router = APIRouter(prefix="/samples")


class Sample(BaseModel):
    id: int
    filename: str
    filepath: str
    duration_ms: int
    is_missing: bool
    category: str | None
    sub_category: str | None
    sample_type: SampleType
    bpm: float | None
    key: str | None


class SampleDetails(Sample):
    tags: list[str]
    corrected: list[str]
    """Fields whose value comes from the user."""


class Credit(BaseModel):
    title: str | None
    author: str | None
    source_url: str | None
    license_id: str


class SamplePage(BaseModel):
    total: int
    items: list[Sample]


class PageOfFilters(Filters):
    limit: int = Field(100, ge=1, le=500)
    offset: int = Field(0, ge=0)


@router.get("")
def list_samples(database: Database, query: Annotated[PageOfFilters, Query()]) -> SamplePage:
    filters = Filters(**query.model_dump(exclude={"limit", "offset"}))
    _prepare_search(database, filters)
    total, rows = search_samples(database, filters, query.limit, query.offset)
    return SamplePage(total=total, items=[Sample.model_validate(dict(row)) for row in rows])


@router.get("/counts")
def read_counts(database: Database, filters: Annotated[Filters, Query()]) -> FilterCounts:
    """How many sounds each option would show, given the other filters."""
    _prepare_search(database, filters)
    return count_options(database, filters)


@router.get("/tag-counts")
def read_tag_counts(database: Database, filters: Annotated[Filters, Query()]) -> list[OptionCount]:
    """The most common tags among the sounds that pass the other filters."""
    _prepare_search(database, filters)
    return count_tags(database, filters)


@router.get("/{sample_id}")
def read_sample(sample_id: int, database: Database) -> SampleDetails:
    return _details_or_404(database, sample_id)


@router.patch("/{sample_id}")
def correct_sample(sample_id: int, correction: Correction, database: Database) -> SampleDetails:
    """Save the user's corrections. They win over the analysis, also when it runs again."""
    current = _details_or_404(database, sample_id)
    try:
        save_correction(database, sample_id, correction, current.category, current.sub_category)
    except InvalidCorrectionError as error:
        raise HTTPException(422, str(error)) from error
    return _details_or_404(database, sample_id)


@router.get("/{sample_id}/audio", response_class=FileResponse)
def read_audio(sample_id: int, database: Database) -> FileResponse:
    """The sound as the window can play it. Supports byte ranges."""
    path, sha256 = _file_or_404(database, sample_id)
    try:
        playable, media_type = playable_file(path, sha256, preview_cache_dir())
    except UnreadableAudioError as error:
        raise HTTPException(422, str(error)) from error
    return FileResponse(playable, media_type=media_type)


@router.get(
    "/{sample_id}/waveform",
    response_class=Response,
    responses={200: {"content": {"application/octet-stream": {}}}},
)
def read_waveform(sample_id: int, database: Database) -> Response:
    """One byte per slice of the sound, from 0 (silent) to 255 (full volume)."""
    path, _ = _file_or_404(database, sample_id)
    try:
        peaks = load_waveform(database, sample_id, path)
    except UnreadableAudioError as error:
        raise HTTPException(422, str(error)) from error
    return Response(peaks, media_type="application/octet-stream")


@router.get("/{sample_id}/credits")
def list_credits(sample_id: int, database: Database) -> list[Credit]:
    """Everyone to credit for a sound. Empty means its license is unknown."""
    rows = database.execute(
        """
        SELECT title, author, source_url, license_id
        FROM sources JOIN sample_sources ON source_id = sources.id
        WHERE sample_id = ? ORDER BY sources.id
        """,
        (sample_id,),
    )
    return [Credit.model_validate(dict(row)) for row in rows]


def _details_or_404(database: Database, sample_id: int) -> SampleDetails:
    rows = read_samples(database, [sample_id])
    # A sound without a location was replaced by an edited version of its file.
    if not rows or rows[0]["filepath"] is None:
        raise HTTPException(404, "There is no such sound.")
    tags = database.execute(
        "SELECT name FROM tags WHERE id IN (SELECT tag_id FROM sample_tags WHERE sample_id = ?)"
        " ORDER BY name",
        (sample_id,),
    )
    corrected = {
        row["field"]
        for row in database.execute(
            "SELECT field FROM user_overrides WHERE sample_id = ?", (sample_id,)
        )
    }
    return SampleDetails(
        **rows[0],
        tags=[row["name"] for row in tags],
        corrected=[name for name, stored in STORED_FIELDS.items() if corrected & set(stored)],
    )


def _prepare_search(database: Database, filters: Filters) -> None:
    if filters.q:
        index_outdated(database)


def _file_or_404(database: Database, sample_id: int) -> tuple[Path, str]:
    found = find_file(database, sample_id)
    if found is None:
        raise HTTPException(404, "The sound's file could not be found.")
    return found
