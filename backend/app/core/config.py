import logging
import os
from pathlib import Path
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[3]
load_dotenv(PROJECT_ROOT / ".env")

DATA_DIR = PROJECT_ROOT / "ml_pipeline" / "data"
MODELS_DIR = PROJECT_ROOT / "ml_pipeline" / "models"
MLRUNS_DIR = PROJECT_ROOT / "mlruns"

DEFAULT_TICKER = os.getenv("DEFAULT_TICKER", "AAPL").strip().upper()
FETCH_PERIOD = os.getenv("FETCH_PERIOD", "5y").strip()
CACHE_MAX_AGE_HOURS = float(os.getenv("CACHE_MAX_AGE_HOURS", "12"))
API_VERSION = "1.0.0"

DEFAULT_SQLITE_URL = f"sqlite:///{(PROJECT_ROOT / 'ml_pipeline' / 'candlesense.db').as_posix()}"
DATABASE_URL = os.getenv("DATABASE_URL", DEFAULT_SQLITE_URL).strip() or DEFAULT_SQLITE_URL

_raw_origins = os.getenv("CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173")
CORS_ORIGINS = [origin.strip() for origin in _raw_origins.split(",") if origin.strip()]

MLFLOW_TRACKING_URI = os.getenv(
    "MLFLOW_TRACKING_URI",
    f"sqlite:///{(MLRUNS_DIR / 'mlflow.db').as_posix()}",
)

PATTERN_VERSION = "v2-10-patterns"
FEATURE_VERSION = "v3-stationary-16-features"


def setup_logging() -> None:
    level_name = os.getenv("LOG_LEVEL", "INFO").upper()
    level = getattr(logging, level_name, logging.INFO)
    logging.basicConfig(
        level=level,
        format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
    )
