import hashlib
import io
import threading
import zipfile
from collections.abc import Iterator
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

import download
from archives import open_zip
from download import DownloadError, RemoteFile, fetch

CONTENT = bytes(range(256)) * 2000


class Site(BaseHTTPRequestHandler):
    ranges: list[str | None] = []
    cut_first_reply = False
    content = CONTENT

    def do_GET(self) -> None:
        requested = self.headers.get("Range")
        Site.ranges.append(requested)
        first, _, last = (requested or "bytes=0-").removeprefix("bytes=").partition("-")
        start, stop = int(first), int(last) + 1 if last else len(Site.content)
        self.send_response(206 if requested else 200)
        self.send_header("Content-Length", str(stop - start))
        self.end_headers()
        end = 100_000 if Site.cut_first_reply and len(Site.ranges) == 1 else stop
        self.wfile.write(Site.content[start:end])

    def log_message(self, format: str, *args: object) -> None:
        pass


@pytest.fixture
def url(monkeypatch: pytest.MonkeyPatch) -> Iterator[str]:
    monkeypatch.setattr(download, "RETRY_WAITS", (0, 0))
    Site.ranges, Site.cut_first_reply, Site.content = [], False, CONTENT
    server = ThreadingHTTPServer(("127.0.0.1", 0), Site)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_port}/file"
    server.shutdown()


def remote(url: str, md5: str | None = None) -> RemoteFile:
    return RemoteFile("file.zip", url, len(CONTENT), md5 or hashlib.md5(CONTENT).hexdigest())


def ignore(name: str, done: int, total: int) -> None:
    pass


def test_continues_a_partial_file_from_an_earlier_run(url: str, tmp_path: Path) -> None:
    (tmp_path / "file.zip.part").write_bytes(CONTENT[:1234])
    assert fetch(remote(url), tmp_path, ignore).read_bytes() == CONTENT
    assert min(int(part[6:].split("-")[0]) for part in Site.ranges if part) == 1234


def test_parts_arrive_in_order_when_downloaded_together(
    url: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(download, "PART_SIZE", 10_000)
    monkeypatch.setattr(download, "STEP", 40_000)
    assert fetch(remote(url), tmp_path, ignore).read_bytes() == CONTENT
    assert len(Site.ranges) == 52


def test_zip_without_a_checksum_must_be_whole(url: str, tmp_path: Path) -> None:
    with pytest.raises(DownloadError):
        fetch(RemoteFile("file.zip", url, 0), tmp_path, ignore)
    assert Site.ranges == [None]
    assert list(tmp_path.iterdir()) == []


def test_continues_after_the_connection_drops(url: str, tmp_path: Path) -> None:
    Site.cut_first_reply = True
    assert fetch(remote(url), tmp_path, ignore).read_bytes() == CONTENT
    assert len(Site.ranges) == 2


def test_damaged_download_is_removed(url: str, tmp_path: Path) -> None:
    with pytest.raises(DownloadError):
        fetch(remote(url, md5="0" * 32), tmp_path, ignore)
    assert list(tmp_path.iterdir()) == []


def test_reads_single_sounds_from_an_archive_on_the_web(
    url: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("archives.STEP", 4096)
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        for number in range(50):
            archive.writestr(f"{number}.wav", bytes([number]) * 20_000)
    Site.content = buffer.getvalue()
    Site.cut_first_reply = False
    with open_zip([RemoteFile("a.zip", url, len(Site.content))]) as archive:
        assert archive.read("30.wav") == bytes([30]) * 20_000
    assert None not in Site.ranges
    assert len(Site.ranges) < 12
