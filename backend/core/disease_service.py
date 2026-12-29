"""Maize disease classification service with explicit cross-domain reporting."""

from __future__ import annotations

from typing import Any

import numpy as np

from backend.config import ALLOWED_IMAGE_TYPES  # noqa: F401  (re-exported for routes)
from backend.core import knowledge
from backend.core.domain_adapt import normalise_domain
from backend.core.image_features import (
    extract_feature_vector,
    leaf_statistics,
    load_image_rgb,
)
from backend.core.model_registry import ModelRegistry, registry as default_registry
from backend.utils.errors import InvalidImageError
from backend.utils.logging import get_logger

LOGGER = get_logger(__name__)

LOW_CONFIDENCE_THRESHOLD = 0.50
MIN_LEAF_RATIO = 0.18
MODES = ("normalised", "raw")


class DiseaseService:
    """Runs the maize classifier under both pre-processing regimes."""

    def __init__(self, registry: ModelRegistry | None = None) -> None:
        self.registry = registry or default_registry

    # -- public API --------------------------------------------------------
    def classify(self, payload: bytes, primary_mode: str | None = None) -> dict[str, Any]:
        bundle = self.registry.disease
        if len(payload) == 0:
            raise InvalidImageError("The uploaded image is empty.")

        rgb = load_image_rgb(payload, size=int(bundle.get("image_size", 128)))
        reference = bundle.get("domain_reference")
        statistics = leaf_statistics(rgb).as_dict()

        mode_results: dict[str, dict[str, Any]] = {}
        for mode in MODES:
            conditioned = normalise_domain(rgb, reference) if mode == "normalised" else rgb
            vector = extract_feature_vector(conditioned)
            mode_results[mode] = self._infer(bundle, vector)

        resolved_mode = primary_mode or str(bundle.get("default_mode", "normalised"))
        if resolved_mode not in mode_results:
            resolved_mode = "normalised"
        primary = mode_results[resolved_mode]
        disease_key = primary["predicted"]
        meta = knowledge.disease_metadata(disease_key)
        confidence = float(primary["confidence"])

        severity = knowledge.severity_band(disease_key, statistics["lesion_ratio"], confidence)
        severity["band_labels"] = knowledge.SEVERITY_LABELS[severity["band"]]

        advisories: list[dict[str, Any]] = []
        if confidence < LOW_CONFIDENCE_THRESHOLD:
            advisories.append(
                knowledge.advisory(
                    "low_confidence", "info", knowledge.ADVISORY_LOW_CONFIDENCE_DISEASE
                )
            )
        if statistics["leaf_ratio"] < MIN_LEAF_RATIO:
            advisories.append(
                knowledge.advisory("leaf_not_visible", "warning", knowledge.ADVISORY_LEAF_TOO_SMALL)
            )
        advisories.append(knowledge.advisory("scouting", "info", knowledge.ADVISORY_SCOUTING))

        return {
            "prediction": primary["candidates"][0],
            "candidates": primary["candidates"],
            "symptoms": dict(meta.get("symptoms", {})),
            "management": dict(meta.get("management", {})),
            "severity": severity,
            "leaf_statistics": statistics,
            "cross_domain": {
                "primary_mode": resolved_mode,
                "modes": {
                    mode: {
                        "predicted": result["predicted"],
                        "predicted_names": self._names(result["predicted"]),
                        "confidence": result["confidence"],
                        "probabilities": result["candidates"],
                    }
                    for mode, result in mode_results.items()
                },
                "benchmark": self._benchmark(),
            },
            "advisories": advisories,
            "model": self._model_card(bundle),
        }

    # -- helpers -----------------------------------------------------------
    def _infer(self, bundle: dict[str, Any], vector: np.ndarray) -> dict[str, Any]:
        model = bundle["pipeline"]
        probabilities = model.predict_proba(vector.reshape(1, -1))[0]
        classes = [str(label) for label in model.classes_]
        order = np.argsort(probabilities)[::-1]

        candidates = [
            {
                "key": classes[index],
                "name": self._names(classes[index])["en"],
                "names": self._names(classes[index]),
                "pathogen": knowledge.DISEASE_INFO.get(classes[index], {}).get("pathogen"),
                "probability": round(float(probabilities[index]), 4),
            }
            for index in order
        ]
        return {
            "predicted": candidates[0]["key"],
            "confidence": round(float(probabilities[order[0]]), 4),
            "candidates": candidates,
        }

    @staticmethod
    def _names(key: str) -> dict[str, str]:
        info = knowledge.DISEASE_INFO.get(key, {})
        return dict(info.get("names", {"en": key, "hi": key, "ta": key}))

    def _benchmark(self) -> dict[str, Any]:
        """Quote the measured domain-gap numbers from the model card."""
        metrics = self.registry.metrics.get("maize_disease", {})
        headline = metrics.get("headline", {})
        return {
            "note": (
                "Accuracy measured on the held-out PlantVillage maize split under "
                "simulated field capture. See the model card for the full matrix."
            ),
            "field_shift_accuracy": headline.get("field_shift_accuracy", {}),
            "mean_accuracy_under_shift": headline.get("mean_accuracy_under_shift", {}),
        }

    def _model_card(self, bundle: dict[str, Any]) -> dict[str, Any]:
        metrics = self.registry.metrics.get("maize_disease", {})
        return {
            "name": "AgriVed maize classifier (frozen hybrid descriptor + RBF-SVM)",
            "version": bundle.get("schema_version"),
            "feature_version": bundle.get("feature_version"),
            "trained_at": bundle.get("trained_at"),
            "train_size": bundle.get("train_size"),
            "support_vectors": bundle.get("n_support_vectors"),
            "classes": bundle.get("classes"),
            "default_mode": bundle.get("default_mode"),
            "headline": metrics.get("headline", {}),
        }
