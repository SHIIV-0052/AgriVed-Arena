"""Crop recommendation service: prediction, explanation and advisory generation."""

from __future__ import annotations

from typing import Any

import numpy as np

from backend.core import knowledge
from backend.core.model_registry import ModelRegistry, registry as default_registry
from backend.core.noise import perturb_feature_vector
from backend.schemas import CropRecommendRequest
from backend.utils.logging import get_logger

LOGGER = get_logger(__name__)

LOW_CONFIDENCE_THRESHOLD = 0.45


class CropService:
    """Wraps the persisted crop ensemble with domain-aware post-processing."""

    def __init__(self, registry: ModelRegistry | None = None) -> None:
        self.registry = registry or default_registry

    # -- public API --------------------------------------------------------
    def recommend(self, request: CropRecommendRequest) -> dict[str, Any]:
        bundle = self.registry.crop
        feature_names: list[str] = list(bundle["feature_names"])
        feature_std = np.asarray(bundle["feature_std"], dtype=np.float32)
        model = bundle["pipeline"]

        measured = np.asarray([getattr(request, name) for name in feature_names], dtype=np.float32)
        rng = np.random.default_rng(request.seed)
        used = (
            perturb_feature_vector(measured, feature_std, request.sensor_noise, rng)
            if request.sensor_noise > 0
            else measured
        )

        probabilities = model.predict_proba(used.reshape(1, -1))[0]
        classes = [str(label) for label in model.classes_]
        order = np.argsort(probabilities)[::-1]

        ranking = [
            self._candidate(classes[index], float(probabilities[index]), rank)
            for rank, index in enumerate(order[: request.top_k], start=1)
        ]
        top_key = ranking[0]["key"]
        top_probability = float(probabilities[order[0]])

        advisories = knowledge.crop_advisories(
            {name: float(getattr(request, name)) for name in feature_names}
        )
        diagnostics = self._diagnostics(bundle, used, classes, probabilities, feature_std)

        if top_probability < LOW_CONFIDENCE_THRESHOLD:
            advisories.insert(
                0,
                knowledge.advisory(
                    "low_confidence", "info", knowledge.ADVISORY_LOW_CONFIDENCE_CROP
                ),
            )
        if diagnostics["out_of_distribution"]:
            advisories.insert(
                0,
                knowledge.advisory(
                    "out_of_distribution",
                    "warning",
                    knowledge.ADVISORY_OUT_OF_DISTRIBUTION,
                ),
            )

        return {
            "prediction": ranking[0],
            "ranking": ranking,
            "explanation": self._explain(bundle, top_key, measured, feature_names),
            "advisories": advisories,
            "profile": self._profile(bundle, top_key, feature_names),
            "diagnostics": {
                **diagnostics,
                "sensor_noise": request.sensor_noise,
                "measured_values": {
                    name: round(float(getattr(request, name)), 3) for name in feature_names
                },
                "values_used_by_model": {
                    name: round(float(value), 3)
                    for name, value in zip(feature_names, used, strict=True)
                },
                "confidence": round(top_probability, 4),
            },
            "model": self._model_card(bundle, request.sensor_noise),
        }

    # -- helpers -----------------------------------------------------------
    def _candidate(self, key: str, probability: float, rank: int) -> dict[str, Any]:
        meta = knowledge.crop_metadata(key)
        names = dict(meta.get("names", {"en": key, "hi": key, "ta": key}))
        return {
            "key": key,
            "name": names["en"],
            "names": names,
            "scientific": meta.get("scientific"),
            "probability": round(float(probability), 4),
            "rank": rank,
            "family": meta.get("family"),
            "season": meta.get("season"),
        }

    def _explain(
        self,
        bundle: dict[str, Any],
        crop_key: str,
        measured: np.ndarray,
        feature_names: list[str],
    ) -> list[dict[str, Any]]:
        """Compare the measured values with the predicted crop's typical window."""
        stats = bundle["class_stats"].get(crop_key)
        if not stats:
            return []

        mean = np.asarray(stats["mean"], dtype=np.float32)
        std = np.asarray(stats["std"], dtype=np.float32) + 1e-6
        deviations = (measured - mean) / std

        indices = np.argsort(np.abs(deviations))[::-1][:3]
        items = []
        for index in indices:
            name = feature_names[int(index)]
            items.append(
                {
                    "feature": name,
                    "label": knowledge.FEATURE_LABELS[name],
                    "value": round(float(measured[index]), 3),
                    "unit": knowledge.FEATURE_UNITS[name],
                    "typical": round(float(mean[index]), 3),
                    "deviation": round(float(deviations[index]), 3),
                    "direction": "above" if deviations[index] > 0 else "below",
                }
            )
        return items

    def _profile(
        self, bundle: dict[str, Any], crop_key: str, feature_names: list[str]
    ) -> dict[str, Any]:
        """Typical (mean +/- std) agronomic window of the recommended crop."""
        stats = bundle["class_stats"].get(crop_key)
        if not stats:
            return {}
        return {
            "support": stats.get("support"),
            "features": {
                name: {
                    "mean": stats["mean"][index],
                    "std": stats["std"][index],
                    "unit": knowledge.FEATURE_UNITS[name],
                }
                for index, name in enumerate(feature_names)
            },
        }

    def _diagnostics(
        self,
        bundle: dict[str, Any],
        used: np.ndarray,
        classes: list[str],
        probabilities: np.ndarray,
        feature_std: np.ndarray,
    ) -> dict[str, Any]:
        """Out-of-distribution check via distance to the nearest class centroid."""
        top_index = int(np.argmax(probabilities))
        top_key = classes[top_index]
        stats = bundle["class_stats"].get(top_key, {})
        distance = 0.0
        if stats:
            centroid = np.asarray(stats["mean"], dtype=np.float32)
            distance = float(np.linalg.norm((used - centroid) / feature_std))

        threshold = float(bundle.get("ood_threshold", 12.0))
        entropy = float(-np.sum(probabilities * np.log(probabilities + 1e-9)))
        return {
            "centroid_distance": round(distance, 3),
            "ood_threshold": round(threshold, 3),
            "out_of_distribution": distance > threshold,
            "entropy": round(entropy, 4),
            "normalised_entropy": round(entropy / float(np.log(len(classes))), 4),
        }

    def _model_card(self, bundle: dict[str, Any], sensor_noise: float) -> dict[str, Any]:
        metrics = self.registry.metrics.get("crop_recommendation", {})
        models = metrics.get("models", {})
        robust = models.get("noise_robust_agrived", {})
        baseline = models.get("clean_baseline", {})
        noisy_key = f"{sensor_noise:.2f}"
        return {
            "name": "AgriVed crop ensemble (RF + ExtraTrees + HistGradientBoosting)",
            "version": bundle.get("schema_version"),
            "trained_at": bundle.get("trained_at"),
            "train_size": bundle.get("train_size"),
            "feature_count": len(bundle.get("feature_names", [])),
            "clean_test_accuracy": robust.get("clean", {}).get("accuracy"),
            "baseline_clean_accuracy": baseline.get("clean", {}).get("accuracy"),
            "noise_benchmark": {
                "requested_sigma": noisy_key,
                "agrived_accuracy": robust.get("noisy", {}).get(noisy_key, {}).get("accuracy"),
                "baseline_accuracy": baseline.get("noisy", {}).get(noisy_key, {}).get("accuracy"),
            },
        }

    def field_catalogue(self) -> list[dict[str, Any]]:
        """Field metadata + dataset means used to populate the input form."""
        bundle = self.registry.crop
        feature_names: list[str] = list(bundle["feature_names"])
        means = dict(zip(feature_names, bundle["feature_mean"], strict=True))
        stds = dict(zip(feature_names, bundle["feature_std"], strict=True))
        return [
            {
                "name": name,
                "label": knowledge.FEATURE_LABELS[name],
                "unit": knowledge.FEATURE_UNITS[name],
                "mean": round(float(means[name]), 3),
                "std": round(float(stds[name]), 6),
            }
            for name in feature_names
        ]
