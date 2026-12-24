import os
import subprocess
import sys
from pathlib import Path

import httpx2


def test_runs_until_the_window_closes(tmp_path: Path) -> None:
    process = subprocess.Popen(  # noqa: S603
        [sys.executable, "-m", "app.desktop"],
        cwd=Path(__file__).parents[1],
        env=os.environ | {"SAMPLE_LIBRARY_DATA_DIR": str(tmp_path)},
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    try:
        assert process.stdout
        port = int(process.stdout.readline())

        response = httpx2.get(f"http://127.0.0.1:{port}/api/samples", timeout=10)
        assert response.json() == {"total": 0, "items": []}

        # This closes its input, as Windows does when the app ends.
        process.communicate(timeout=10)
        assert process.returncode == 0
    finally:
        process.kill()
