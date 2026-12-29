"""Dataset acquisition and loading for AgriVed training.

Two datasets are used:

* **Crop recommendation** -- the widely used 2 200-sample, 22-class
  agronomic dataset (N, P, K, temperature, humidity, pH, rainfall).
* **Maize leaf disease** -- PlantVillage maize subset (4 classes:
  northern leaf blight, common rust, gray leaf spot, healthy), distributed as
  a Parquet file with embedded JPEG bytes.

Both loaders are deterministic and validate the files they read, so a broken or
truncated download fails loudly instead of silently degrading the model.
"""

from __future__ import annotations

import urllib.request
from pathlib import Path

import numpy as np

from backend.config import CACHE_DIR, IMAGE_SIZE, RAW_DATA_DIR
from backend.core.image_features import load_image_rgb
from backend.utils.errors import AgriVedError
from backend.utils.logging import get_logger

LOGGER = get_logger(__name__)

CROP_CSV_PATH = RAW_DATA_DIR / "crop_recommendation.csv"
CROP_CSV_URL = (
    "https://huggingface.co/datasets/Samarth-27/Crop-Recommendation-Parameters/"
    "resolve/main/Crop_recommendation.csv"
)

MAIZE_PARQUET_URL = (
    "https://huggingface.co/datasets/aquib1011/maize-leaf-disease/"
    "resolve/main/data/train-00000-of-00001-3b1e0906129238be.parquet"
)
MAIZE_CACHE_PATH = CACHE_DIR / "maize_train.parquet"
MAIZE_LOCAL_DIRS = (RAW_DATA_DIR / "maize", RAW_DATA_DIR / "maize_dataset")

# PlantVillage folder names -> canonical AgriVed disease keys.
LABEL_ALIASES: dict[str, str] = {
    "blight": "northern_leaf_blight",
    "northern_leaf_blight": "northern_leaf_blight",
    "northernleafblight": "northern_leaf_blight",
    "corn_blight": "northern_leaf_blight",
    "common_rust": "common_rust",
    "commonrust": "common_rust",
    "rust": "common_rust",
    "gray_leaf_spot": "gray_leaf_spot",
    "grayleafspot": "gray_leaf_spot",
    "gray_spot": "gray_leaf_spot",
    "grey_leaf_spot": "gray_leaf_spot",
    "healthy": "healthy",
    "health": "healthy",
    "corn_health": "healthy",
}

DISEASE_CLASSES = (
    "common_rust",
    "gray_leaf_spot",
    "northern_leaf_blight",
    "healthy",
)


class DatasetError(AgriVedError):
    """Raised when a dataset is missing or malformed."""

    status_code = 500
    code = "dataset_error"


def canonical_label(raw: str) -> str:
    """Map a dataset folder/label name onto a canonical disease key."""
    key = raw.strip().lower().replace("-", "_").replace(" ", "_")
    if key in LABEL_ALIASES:
        return LABEL_ALIASES[key]
    for alias, canonical in LABEL_ALIASES.items():
        if alias in key or key in alias:
            return canonical
    raise DatasetError(f"Unknown maize label: {raw!r}")


# ---------------------------------------------------------------------------
# Crop recommendation
# ---------------------------------------------------------------------------
def ensure_crop_dataset() -> Path:
    """Download the crop CSV on first use (no-op when already present)."""
    if CROP_CSV_PATH.exists() and CROP_CSV_PATH.stat().st_size > 1024:
        return CROP_CSV_PATH

    CROP_CSV_PATH.parent.mkdir(parents=True, exist_ok=True)
    LOGGER.info("Downloading crop recommendation dataset from %s", CROP_CSV_URL)
    try:
        urllib.request.urlretrieve(CROP_CSV_URL, CROP_CSV_PATH)  # noqa: S310 - trusted host
    except Exception as exc:  # pragma: no cover - network dependent
        raise DatasetError(f"Could not download the crop dataset: {exc}") from exc
    return CROP_CSV_PATH


def load_crop_dataframe():
    """Load and validate the crop-recommendation dataset as a DataFrame."""
    import pandas as pd

    from backend.config import CROP_FEATURES

    path = ensure_crop_dataset()
    frame = pd.read_csv(path)
    frame.columns = [c.strip() for c in frame.columns]

    missing = [c for c in [*CROP_FEATURES, "label"] if c not in frame.columns]
    if missing:
        raise DatasetError(f"Crop dataset is missing columns: {missing}")

    frame = frame[[*CROP_FEATURES, "label"]].dropna()
    frame = frame.drop_duplicates().reset_index(drop=True)
    if len(frame) < 100:
        raise DatasetError("Crop dataset has too few rows to train on.")
    return frame


# ---------------------------------------------------------------------------
# Maize leaf disease
# ---------------------------------------------------------------------------
def ensure_maize_dataset() -> Path:
    """Return a local Parquet path, downloading it into the cache if needed."""
    for candidate in (MAIZE_CACHE_PATH, *(d / "maize_plantvillage.parquet" for d in MAIZE_LOCAL_DIRS)):
        if candidate.exists() and candidate.stat().st_size > 1024 * 1024:
            return candidate

    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    LOGGER.info("Downloading PlantVillage maize subset from %s", MAIZE_PARQUET_URL)
    try:
        urllib.request.urlretrieve(MAIZE_PARQUET_URL, MAIZE_CACHE_PATH)  # noqa: S310
    except Exception as exc:  # pragma: no cover - network dependent
        raise DatasetError(
            "Could not download the maize dataset. Place a Parquet file at "
            f"{MAIZE_CACHE_PATH} or a class-folder tree under data/raw/maize/."
        ) from exc
    return MAIZE_CACHE_PATH


def load_maize_samples(max_per_class: int | None = None) -> list[tuple[str, bytes]]:
    """Return ``(canonical_label, jpeg_bytes)`` pairs for the maize dataset.

    Images stay encoded as JPEG so 3 000+ samples fit comfortably in memory.
    A class-folder tree (``data/raw/maize/<Class>/*.jpg``) is also supported,
    which makes it trivial to plug in a local field dataset.
    """
    samples: list[tuple[str, bytes]] = []

    folder_roots = [d for d in MAIZE_LOCAL_DIRS if d.is_dir()]
    if folder_roots:
        for root in folder_roots:
            for class_dir in sorted(p for p in root.iterdir() if p.is_dir()):
                label = canonical_label(class_dir.name)
                for image_path in sorted(class_dir.glob("*")):
                    if image_path.suffix.lower() in {".jpg", ".jpeg", ".png", ".webp"}:
                        samples.append((label, image_path.read_bytes()))
        if samples:
            LOGGER.info("Loaded %s maize images from folder tree", len(samples))
            return _limit_per_class(samples, max_per_class)

    import pyarrow.parquet as pq

    path = ensure_maize_dataset()
    parquet = pq.ParquetFile(path)
    metadata = parquet.schema_arrow.metadata or {}
    names: list[str] = list(DISEASE_CLASSES)
    if b"huggingface" in metadata:
        import json

        info = json.loads(metadata[b"huggingface"]).get("info", {})
        label_spec = info.get("features", {}).get("label", {})
        if label_spec.get("names"):
            names = list(label_spec["names"])

    for row_group in range(parquet.num_row_groups):
        table = parquet.read_row_group(row_group, columns=["image", "label"])
        for record in table.to_pylist():
            label_index = int(record["label"])
            if not 0 <= label_index < len(names):
                continue
            payload = record["image"]["bytes"]
            if payload:
                samples.append((canonical_label(names[label_index]), payload))

    if not samples:
        raise DatasetError("Maize dataset produced no usable samples.")
    LOGGER.info("Loaded %s maize images from %s", len(samples), path.name)
    return _limit_per_class(samples, max_per_class)


def _limit_per_class(
    samples: list[tuple[str, bytes]], max_per_class: int | None
) -> list[tuple[str, bytes]]:
    if max_per_class is None:
        return samples

    counts: dict[str, int] = {}
    limited: list[tuple[str, bytes]] = []
    for label, payload in samples:
        if counts.get(label, 0) >= max_per_class:
            continue
        counts[label] = counts.get(label, 0) + 1
        limited.append((label, payload))
    return limited


def decode_sample(payload: bytes, size: int = IMAGE_SIZE) -> np.ndarray:
    """Decode one cached sample to a ``[0, 1]`` RGB array."""
    return load_image_rgb(payload, size=size)
