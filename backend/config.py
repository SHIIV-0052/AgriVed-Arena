"""Central configuration for the AgriVed decision-support service.

Every path is derived from the repository root so the project can be cloned
and started from any working directory.
"""

from __future__ import annotations

import os
from pathlib import Path

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
BACKEND_DIR = Path(__file__).resolve().parent
ROOT_DIR = BACKEND_DIR.parent
FRONTEND_DIR = ROOT_DIR / "frontend"
MODELS_DIR = ROOT_DIR / "models"
DATA_DIR = ROOT_DIR / "data"
RAW_DATA_DIR = DATA_DIR / "raw"
CACHE_DIR = Path(os.environ.get("AGRIVED_CACHE_DIR", Path.home() / ".cache" / "agrived"))

CROP_MODEL_PATH = MODELS_DIR / "crop_model.joblib"
DISEASE_MODEL_PATH = MODELS_DIR / "disease_model.joblib"
METRICS_PATH = MODELS_DIR / "metrics.json"

# ---------------------------------------------------------------------------
# Service metadata
# ---------------------------------------------------------------------------
APP_NAME = "AgriVed"
APP_DESCRIPTION = (
    "Noise-robust crop recommendation and cross-domain maize disease "
    "classification inside a multilingual agricultural decision-support "
    "architecture."
)
APP_VERSION = "1.0.0"
MODEL_SCHEMA_VERSION = "1.0.0"

# ---------------------------------------------------------------------------
# Crop recommendation feature contract
# ---------------------------------------------------------------------------
CROP_FEATURES: list[str] = [
    "N",
    "P",
    "K",
    "temperature",
    "humidity",
    "ph",
    "rainfall",
]

# Plausible agronomic sampling ranges used for request validation.
CROP_FEATURE_BOUNDS: dict[str, tuple[float, float]] = {
    "N": (0.0, 250.0),  # kg / ha
    "P": (0.0, 250.0),  # kg / ha
    "K": (0.0, 350.0),  # kg / ha
    "temperature": (-5.0, 55.0),  # deg C
    "humidity": (1.0, 100.0),  # %
    "ph": (3.0, 10.0),
    "rainfall": (0.0, 500.0),  # mm
}

CROP_TOP_K_DEFAULT = 3
CROP_TOP_K_MAX = 5

# ---------------------------------------------------------------------------
# Image / maize disease configuration
# ---------------------------------------------------------------------------
# Images are resized to a fixed square before feature extraction so that the
# descriptor has a stable dimensionality regardless of the uploaded photo.
IMAGE_SIZE = 128
IMAGE_FEATURE_VERSION = "maize-hybrid-v1"

MAX_UPLOAD_BYTES = 8 * 1024 * 1024  # 8 MB
ALLOWED_IMAGE_TYPES = {
    "image/jpeg",
    "image/jpg",
    "image/png",
    "image/webp",
    "image/bmp",
}

# Maximum synthetic sensor noise (fraction of the per-feature standard
# deviation) that the API will accept for a "what-if" robustness query.
MAX_SENSOR_NOISE = 0.25

# ---------------------------------------------------------------------------
# Server
# ---------------------------------------------------------------------------
HOST = os.environ.get("AGRIVED_HOST", "0.0.0.0")
PORT = int(os.environ.get("AGRIVED_PORT", "8000"))
CORS_ORIGINS = [o for o in os.environ.get("AGRIVED_CORS_ORIGINS", "*").split(",") if o]
LOG_LEVEL = os.environ.get("AGRIVED_LOG_LEVEL", "INFO")
SUPPORTED_LANGUAGES = ("en", "hi", "ta")
DEFAULT_LANGUAGE = "en"
