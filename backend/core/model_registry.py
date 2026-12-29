"""Lazy, thread-safe loading of the persisted model artifacts.

Models are loaded once per process on first use. A failed load raises
``ModelNotReadyError`` so the API can return a clean 503 instead of crashing the
worker -- important when the service is started before artifacts are trained.
"""

from __future__ import annotations

import json
import threading
from typing import Any

import joblib

from backend.config import (
    CROP_MODEL_PATH,
    DISEASE_MODEL_PATH,
    METRICS_PATH,
    MODEL_SCHEMA_VERSION,
)
from backend.utils.errors import ModelNotReadyError
from backend.utils.logging import get_logger

LOGGER = get_logger(__name__)


class ModelRegistry:
    """Process-wide singleton holding the crop and disease model bundles."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._crop: dict[str, Any] | None = None
        self._disease: dict[str, Any] | None = None
        self._metrics: dict[str, Any] | None = None

    # -- artifacts ---------------------------------------------------------
    def _load(self, path, kind: str) -> dict[str, Any]:
        if not path.exists():
            raise ModelNotReadyError(
                f"The {kind} model artifact is missing. Run the training script first "
                f"(expected at {path})."
            )
        try:
            bundle = joblib.load(path)
        except Exception as exc:  # pragma: no cover - corrupted artifact
            raise ModelNotReadyError(f"Could not load the {kind} model: {exc}") from exc

        if bundle.get("schema_version") != MODEL_SCHEMA_VERSION:
            LOGGER.warning(
                "%s model schema %s differs from service schema %s",
                kind,
                bundle.get("schema_version"),
                MODEL_SCHEMA_VERSION,
            )
        LOGGER.info("Loaded %s model (%s)", kind, bundle.get("model_kind"))
        return bundle

    @property
    def crop(self) -> dict[str, Any]:
        if self._crop is None:
            with self._lock:
                if self._crop is None:
                    self._crop = self._load(CROP_MODEL_PATH, "crop recommendation")
        return self._crop

    @property
    def disease(self) -> dict[str, Any]:
        if self._disease is None:
            with self._lock:
                if self._disease is None:
                    self._disease = self._load(DISEASE_MODEL_PATH, "maize disease")
        return self._disease

    @property
    def metrics(self) -> dict[str, Any]:
        if self._metrics is None:
            with self._lock:
                if self._metrics is None:
                    if METRICS_PATH.exists():
                        self._metrics = json.loads(METRICS_PATH.read_text(encoding="utf-8"))
                    else:  # pragma: no cover - metrics are produced with the models
                        self._metrics = {}
        return self._metrics

    # -- helpers -----------------------------------------------------------
    def status(self) -> dict[str, Any]:
        """Report which artifacts are available without forcing a load."""
        return {
            "crop_model": {
                "available": CROP_MODEL_PATH.exists(),
                "size_mb": (
                    round(CROP_MODEL_PATH.stat().st_size / 1e6, 2)
                    if CROP_MODEL_PATH.exists()
                    else None
                ),
            },
            "disease_model": {
                "available": DISEASE_MODEL_PATH.exists(),
                "size_mb": (
                    round(DISEASE_MODEL_PATH.stat().st_size / 1e6, 2)
                    if DISEASE_MODEL_PATH.exists()
                    else None
                ),
            },
            "metrics": METRICS_PATH.exists(),
        }

    def warm_up(self) -> dict[str, str]:
        """Force-load both artifacts at startup and report the outcome."""
        report: dict[str, str] = {}
        for name, accessor in (("crop", lambda: self.crop), ("disease", lambda: self.disease)):
            try:
                accessor()
                report[name] = "ready"
            except ModelNotReadyError as exc:
                report[name] = f"unavailable: {exc.message}"
                LOGGER.error("Warm-up failed for %s: %s", name, exc.message)
        return report


registry = ModelRegistry()
