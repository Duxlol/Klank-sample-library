import hashlib
import threading
from collections.abc import Iterator
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import pytest

import download
from download import DownloadError, RemoteFile, fetch

CONTENT = bytes(range(256)) * 2000


class Site(BaseHTTPRequestHandler):
    ranges: list[str | None] = []
    cut_first_reply = False

    def do_GET(self) -> None:
        requested = self.headers.get("Range")
        Site.ranges.append(requested)
        start = int(requested.removeprefix("bytes=").rstrip("-")) if requested else 0
        self.send_response(206 if requested else 200)
        self.send_header("Content-Length", str(len(CONTENT) - start))
        self.end_headers()
        end = 100_000 if Site.cut_first_reply and len(Site.ranges) == 1 else len(CONTENT)
        self.wfile.write(CONTENT[start:end])

    def log_message(self, format: str, *args: object) -> None:
        pass


@pytest.fixture
def url(monkeypatch: pytest.MonkeyPatch) -> Iterator[str]:
    monkeypatch.setattr(download, "RETRY_WAITS", (0, 0))
    Site.ranges, Site.cut_first_reply = [], False
    server = HTTPServer(("127.0.0.1", 0), Site)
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
    assert Site.ranges == ["bytes=1234-"]


def test_continues_after_the_connection_drops(url: str, tmp_path: Path) -> None:
    Site.cut_first_reply = True
    assert fetch(remote(url), tmp_path, ignore).read_bytes() == CONTENT
    assert len(Site.ranges) == 2


def test_damaged_download_is_removed(url: str, tmp_path: Path) -> None:
    with pytest.raises(DownloadError):
        fetch(remote(url, md5="0" * 32), tmp_path, ignore)
    assert list(tmp_path.iterdir()) == []
