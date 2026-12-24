import os
from pathlib import Path

DEFAULT_DATA_DIR = Path(__file__).parents[2] / "data"


def data_dir() -> Path:
    configured = os.environ.get("SAMPLE_LIBRARY_DATA_DIR")
    return Path(configured) if configured else DEFAULT_DATA_DIR


def database_path() -> Path:
    return data_dir() / "library.db"


def preview_cache_dir() -> Path:
    return data_dir() / "previews"


def models_dir() -> Path:
    return data_dir() / "models"


def analysis_enabled() -> bool:
    """Off in automatic checks, because analysis downloads a large AI model first."""
    return os.environ.get("SAMPLE_LIBRARY_ANALYSIS") != "off"
