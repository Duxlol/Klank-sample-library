from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, Response
from fastapi.responses import FileResponse
from pydantic import BaseModel

from app.api.dependencies import Database
from app.db.samples import find_file, search_samples
from app.ingest.audio_file import UnreadableAudioError
from app.preview import playable_file
from app.settings import preview_cache_dir
from app.waveform import load_waveform

router = APIRouter(prefix="/samples")


class Sample(BaseModel):
    id: int
    filename: str
    filepath: str
    duration_ms: int
    is_missing: bool


class Credit(BaseModel):
    title: str | None
    author: str | None
    source_url: str | None
    license_id: str


class SamplePage(BaseModel):
    total: int
    items: list[Sample]


@router.get("")
def list_samples(
    database: Database,
    q: str = "",
    limit: Annotated[int, Query(ge=1, le=500)] = 100,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> SamplePage:
    total, rows = search_samples(database, q, limit, offset)
    return SamplePage(total=total, items=[Sample.model_validate(dict(row)) for row in rows])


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


def _file_or_404(database: Database, sample_id: int) -> tuple[Path, str]:
    found = find_file(database, sample_id)
    if found is None:
        raise HTTPException(404, "The sound's file could not be found.")
    return found
