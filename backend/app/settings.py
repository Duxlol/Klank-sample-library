import os
from pathlib import Path

DEFAULT_DATA_DIR = Path(__file__).parents[2] / "data"


def database_path() -> Path:
    data_dir = os.environ.get("SAMPLE_LIBRARY_DATA_DIR")
    return (Path(data_dir) if data_dir else DEFAULT_DATA_DIR) / "library.db"
