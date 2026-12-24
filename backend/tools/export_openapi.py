"""Writes the API's description to a file. The frontend's types are generated from it."""

import json
from pathlib import Path

from app.main import app

OPENAPI_FILE = Path(__file__).parents[2] / "frontend" / "openapi.json"


def current_openapi() -> str:
    return json.dumps(app.openapi(), indent=2) + "\n"


if __name__ == "__main__":
    OPENAPI_FILE.write_text(current_openapi(), encoding="utf-8", newline="\n")
