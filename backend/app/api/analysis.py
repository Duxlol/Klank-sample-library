from typing import Literal

from fastapi import APIRouter
from pydantic import BaseModel

from app.api.dependencies import Analyzer, Database
from app.db.analysis import read_progress

router = APIRouter(prefix="/analysis")


class AnalysisStatus(BaseModel):
    state: Literal["idle", "running", "paused", "failed"]
    error: str | None
    waiting: int
    analyzed: int
    failed: int
    downloaded_bytes: int | None
    download_size: int | None


@router.get("")
def read_status(database: Database, analyzer: Analyzer) -> AnalysisStatus:
    """How far the background analysis is. The download fields are only set during a download."""
    status, progress = analyzer.status, read_progress(database)
    return AnalysisStatus(
        state=status.state,
        error=status.error,
        waiting=progress.waiting,
        analyzed=progress.analyzed,
        failed=progress.failed,
        downloaded_bytes=status.downloaded_bytes,
        download_size=status.download_size,
    )


@router.post("/pause")
def pause(database: Database, analyzer: Analyzer) -> AnalysisStatus:
    analyzer.pause()
    return read_status(database, analyzer)


@router.post("/resume")
def resume(database: Database, analyzer: Analyzer) -> AnalysisStatus:
    """Continue after a pause, or try again after a failure."""
    analyzer.resume()
    return read_status(database, analyzer)
