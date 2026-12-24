import hashlib
import urllib.error
from pathlib import Path

import pytest

from app.analysis.model_files import DamagedDownloadError, ModelFile, download_model


def model_file(tmp_path: Path, name: str, content: bytes) -> ModelFile:
    source = tmp_path / "web" / name
    source.parent.mkdir(exist_ok=True)
    source.write_bytes(content)
    return ModelFile(name, source.as_uri(), len(content), hashlib.sha256(content).hexdigest())


def ignore_progress(done: int, total: int) -> None:
    pass


def test_download_reports_progress(tmp_path: Path) -> None:
    files = (model_file(tmp_path, "a", b"12345"), model_file(tmp_path, "b", b"678"))
    progress: list[tuple[int, int]] = []
    download_model(tmp_path / "models", files, lambda done, total: progress.append((done, total)))
    assert (tmp_path / "models" / "a").read_bytes() == b"12345"
    assert (tmp_path / "models" / "b").read_bytes() == b"678"
    assert progress[-1] == (8, 8)
    assert progress == sorted(progress)


def test_finished_files_are_not_downloaded_again(tmp_path: Path) -> None:
    file = model_file(tmp_path, "a", b"12345")
    download_model(tmp_path / "models", (file,), ignore_progress)
    (tmp_path / "web" / "a").unlink()
    download_model(tmp_path / "models", (file,), ignore_progress)


def test_a_damaged_download_leaves_nothing_behind(tmp_path: Path) -> None:
    file = model_file(tmp_path, "a", b"12345")
    (tmp_path / "web" / "a").write_bytes(b"other")
    with pytest.raises(DamagedDownloadError):
        download_model(tmp_path / "models", (file,), ignore_progress)
    assert list((tmp_path / "models").iterdir()) == []


def test_a_failed_download_can_be_tried_again(tmp_path: Path) -> None:
    file = model_file(tmp_path, "a", b"12345")
    (tmp_path / "web" / "a").rename(tmp_path / "web" / "gone")
    with pytest.raises(urllib.error.URLError):
        download_model(tmp_path / "models", (file,), ignore_progress)
    (tmp_path / "web" / "gone").rename(tmp_path / "web" / "a")
    download_model(tmp_path / "models", (file,), ignore_progress)
    assert (tmp_path / "models" / "a").read_bytes() == b"12345"
