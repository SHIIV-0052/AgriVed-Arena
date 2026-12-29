"""Train the cross-domain maize leaf disease classifier.

Experiment design
-----------------
* **M1 clean baseline** -- trained on unmodified lab images, raw descriptors.
  This is the standard PlantVillage-style pipeline.
* **M2 noise-robust** -- trained on lab images plus photometric/geometric
  augmentations, raw descriptors.
* **M3 AgriVed (proposed)** -- trained on the union of raw *and*
  domain-normalised descriptors of clean *and* augmented images, i.e. the
  model is explicitly taught that both capture regimes are the same class.
  Domain normalisation (gray-world + CLAHE + reference matching) is applied at
  inference.

All three models are scored on the same held-out split under four conditions
(clean, two sensor-noise levels, simulated field capture) and two
pre-processing modes, producing the cross-domain matrix shown in the app's
model card and in ``models/metrics.json``.

Usage
-----
    python -m ml.train_disease --test-size 0.25 --workers 2
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import multiprocessing as mp
from pathlib import Path

import joblib
import numpy as np
import sklearn
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC

from backend.config import (
    CACHE_DIR,
    IMAGE_FEATURE_VERSION,
    IMAGE_SIZE,
    METRICS_PATH,
    MODEL_SCHEMA_VERSION,
    MODELS_DIR,
)
from backend.core.domain_adapt import compute_reference_stats, normalise_domain
from backend.core.image_features import extract_feature_vector, load_image_rgb
from backend.core.noise import (
    add_gaussian_noise,
    add_shot_noise,
    jpeg_artifacts,
    simulate_field_shift,
)
from backend.utils.logging import get_logger
from ml.augment import augment_image
from ml.datasets import load_maize_samples

LOGGER = get_logger(__name__)

TRAIN_VARIANTS = ("clean", "augmented")
EVAL_VARIANTS = ("clean", "sensor_noise_low", "sensor_noise_high", "field_shift")
MODES = ("raw", "normalised")
REFERENCE_SAMPLE_SIZE = 400
FEATURE_CACHE_DIR = CACHE_DIR / "features"


# ---------------------------------------------------------------------------
# Image corruption / conditioning (module level so workers can pickle it)
# ---------------------------------------------------------------------------
def condition_image(
    payload: bytes, variant: str, seed: int, reference: dict | None, mode: str
) -> np.ndarray:
    """Decode one JPEG, apply the requested corruption and pre-processing mode."""
    rgb = load_image_rgb(payload)
    rng = np.random.default_rng(seed)

    if variant == "clean":
        pass
    elif variant == "augmented":
        rgb = augment_image(rgb, rng, strength=1.0)
    elif variant == "sensor_noise_low":
        rgb = add_gaussian_noise(rgb, 0.03, rng)
        rgb = add_shot_noise(rgb, rng, scale=120.0)
    elif variant == "sensor_noise_high":
        rgb = add_gaussian_noise(rgb, 0.06, rng)
        rgb = add_shot_noise(rgb, rng, scale=60.0)
        rgb = jpeg_artifacts(rgb, quality=40)
    elif variant == "field_shift":
        rgb = simulate_field_shift(rgb, rng, strength=1.0)
    else:  # pragma: no cover - defensive
        raise ValueError(f"Unknown variant {variant!r}")

    if mode == "normalised":
        rgb = normalise_domain(rgb, reference)

    return extract_feature_vector(rgb)


def _extract_job(job: tuple[bytes, str, int, dict | None, str]) -> np.ndarray:
    payload, variant, seed, reference, mode = job
    return condition_image(payload, variant, seed, reference, mode)


# ---------------------------------------------------------------------------
# Feature matrix construction (with an on-disk cache)
# ---------------------------------------------------------------------------
def _cache_path(tag: str) -> Path:
    digest = hashlib.sha1(
        f"{tag}|{IMAGE_FEATURE_VERSION}|{IMAGE_SIZE}".encode(), usedforsecurity=False
    ).hexdigest()[:16]
    return FEATURE_CACHE_DIR / f"{tag}_{digest}.npz"


def build_matrix(
    samples: list[tuple[str, bytes]],
    variant: str,
    mode: str,
    reference: dict | None,
    seed: int,
    workers: int,
    tag: str,
) -> tuple[np.ndarray, np.ndarray]:
    """Extract (or load) the descriptor matrix for one condition."""
    labels = np.array([label for label, _ in samples])
    FEATURE_CACHE_DIR.mkdir(parents=True, exist_ok=True)
    path = _cache_path(tag)

    if path.exists():
        cached = np.load(path, allow_pickle=False)
        if cached["x"].shape[0] == len(samples) and np.array_equal(cached["y"], labels):
            LOGGER.info("Feature cache hit: %s", path.name)
            return cached["x"], cached["y"]
        LOGGER.warning("Feature cache mismatch for %s, recomputing.", path.name)

    jobs = [(payload, variant, seed, reference, mode) for _, payload in samples]
    if workers > 1:
        context = mp.get_context("fork")
        with context.Pool(processes=workers) as pool:
            rows = list(pool.imap(_extract_job, jobs, chunksize=16))
    else:
        rows = [_extract_job(job) for job in jobs]

    x = np.vstack(rows).astype(np.float32)
    np.savez_compressed(path, x=x, y=labels)
    LOGGER.info("Extracted %s features for %s (%.1f MB)", x.shape, tag, x.nbytes / 1e6)
    return x, labels


# ---------------------------------------------------------------------------
# Model factory
# ---------------------------------------------------------------------------
def build_classifier(seed: int, *, probability: bool = False) -> Pipeline:
    """Standardised RBF-SVM: strong on frozen descriptors, ~10 ms inference."""
    return Pipeline(
        [
            ("scale", StandardScaler()),
            (
                "svc",
                SVC(
                    C=10.0,
                    gamma="scale",
                    kernel="rbf",
                    probability=probability,
                    cache_size=200,
                    class_weight="balanced",
                    random_state=seed,
                ),
            ),
        ]
    )


def score(model: Pipeline, x: np.ndarray, y: np.ndarray) -> dict:
    predictions = model.predict(x)
    labels = sorted(set(y.tolist()))
    return {
        "accuracy": round(float(accuracy_score(y, predictions)), 4),
        "macro_f1": round(float(f1_score(y, predictions, average="macro")), 4),
        "per_class_f1": {
            label: round(float(f1_score(y == label, predictions == label)), 4) for label in labels
        },
    }


def update_metrics(section: str, payload: dict) -> None:
    METRICS_PATH.parent.mkdir(parents=True, exist_ok=True)
    metrics: dict = {}
    if METRICS_PATH.exists():
        metrics = json.loads(METRICS_PATH.read_text(encoding="utf-8"))
    metrics[section] = payload
    metrics.setdefault("schema_version", MODEL_SCHEMA_VERSION)
    METRICS_PATH.write_text(json.dumps(metrics, indent=2), encoding="utf-8")


# ---------------------------------------------------------------------------
# Training entry point
# ---------------------------------------------------------------------------
def main() -> None:
    parser = argparse.ArgumentParser(description="Train the AgriVed maize classifier.")
    parser.add_argument("--test-size", type=float, default=0.25)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--workers", type=int, default=1)
    parser.add_argument("--max-per-class", type=int, default=None)
    parser.add_argument("--output", type=Path, default=MODELS_DIR / "disease_model.joblib")
    args = parser.parse_args()

    samples = load_maize_samples(max_per_class=args.max_per_class)
    labels = np.array([label for label, _ in samples])
    indices = np.arange(len(samples))

    train_idx, test_idx = train_test_split(
        indices, test_size=args.test_size, stratify=labels, random_state=args.seed
    )
    train_samples = [samples[i] for i in train_idx]
    test_samples = [samples[i] for i in test_idx]
    LOGGER.info("Maize data: %s train / %s test", len(train_samples), len(test_samples))

    # Domain reference moments: computed on balanced clean training images.
    rng = np.random.default_rng(args.seed)
    per_class: dict[str, list[int]] = {}
    for i in train_idx:
        per_class.setdefault(labels[i], []).append(int(i))
    reference_pool: list[int] = []
    for class_indices in per_class.values():
        choice = rng.choice(
            class_indices,
            size=min(len(class_indices), REFERENCE_SAMPLE_SIZE // len(per_class)),
            replace=False,
        )
        reference_pool.extend(int(v) for v in choice)
    reference = compute_reference_stats(
        [normalise_domain(load_image_rgb(samples[i][1]), None) for i in reference_pool]
    )
    LOGGER.info("Reference colour moments: %s", reference["mean"])

    # --- training matrices -------------------------------------------------
    train_matrices: dict[tuple[str, str], tuple[np.ndarray, np.ndarray]] = {}
    for variant in TRAIN_VARIANTS:
        for mode in MODES:
            train_matrices[(variant, mode)] = build_matrix(
                train_samples,
                variant,
                mode,
                reference,
                args.seed,
                args.workers,
                tag=f"train_{variant}_{mode}",
            )

    x_clean_raw, y_train = train_matrices[("clean", "raw")]
    x_clean_norm, _ = train_matrices[("clean", "normalised")]
    x_aug_raw, _ = train_matrices[("augmented", "raw")]
    x_aug_norm, _ = train_matrices[("augmented", "normalised")]

    LOGGER.info("Training M1 clean baseline ...")
    m1 = build_classifier(args.seed).fit(x_clean_raw, y_train)

    LOGGER.info("Training M2 noise-robust ...")
    m2 = build_classifier(args.seed).fit(
        np.vstack([x_clean_raw, x_aug_raw]), np.concatenate([y_train, y_train])
    )

    LOGGER.info("Training M3 AgriVed domain-agnostic ...")
    x_m3 = np.vstack([x_clean_raw, x_aug_raw, x_clean_norm, x_aug_norm])
    y_m3 = np.concatenate([y_train] * 4)
    m3 = build_classifier(args.seed).fit(x_m3, y_m3)

    # --- evaluation matrices ----------------------------------------------
    eval_features: dict[tuple[str, str], tuple[np.ndarray, np.ndarray]] = {}
    for variant in EVAL_VARIANTS:
        for mode in MODES:
            eval_features[(variant, mode)] = build_matrix(
                test_samples,
                variant,
                mode,
                reference,
                args.seed + 1000,
                args.workers,
                tag=f"test_{variant}_{mode}",
            )

    models = {"clean_baseline": m1, "noise_robust": m2, "agrived_proposed": m3}
    table: dict[str, dict[str, dict[str, dict]]] = {}
    for model_name, model in models.items():
        table[model_name] = {}
        for variant in EVAL_VARIANTS:
            table[model_name][variant] = {}
            for mode in MODES:
                x_eval, y_eval = eval_features[(variant, mode)]
                table[model_name][variant][mode] = score(model, x_eval, y_eval)
                LOGGER.info(
                    "%-17s %-17s %-10s acc=%.4f",
                    model_name,
                    variant,
                    mode,
                    table[model_name][variant][mode]["accuracy"],
                )

    # --- production artifact ----------------------------------------------
    LOGGER.info("Fitting calibrated production model ...")
    production = build_classifier(args.seed, probability=True).fit(x_m3, y_m3)

    x_clean_eval, y_eval = eval_features[("clean", "normalised")]
    predicted = production.predict(x_clean_eval)
    class_order = sorted(set(y_eval.tolist()))
    matrix = confusion_matrix(y_eval, predicted, labels=class_order)

    artifact = {
        "schema_version": MODEL_SCHEMA_VERSION,
        "model_kind": "svc_rbf_frozen_descriptor",
        "feature_version": IMAGE_FEATURE_VERSION,
        "image_size": IMAGE_SIZE,
        "classes": class_order,
        "pipeline": production,
        "domain_reference": reference,
        "default_mode": "normalised",
        "trained_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "train_size": int(len(x_m3)),
        "clean_size": int(len(x_clean_raw)),
        "n_support_vectors": int(production.named_steps["svc"].support_vectors_.shape[0]),
        "sklearn_version": sklearn.__version__,
        "class_support": {label: int((y_train == label).sum()) for label in class_order},
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(artifact, args.output, compress=3)
    LOGGER.info("Saved maize model -> %s", args.output)

    def mean_accuracy(model_name: str, mode: str) -> float:
        variants = [v for v in EVAL_VARIANTS if v != "clean"]
        return round(float(np.mean([table[model_name][v][mode]["accuracy"] for v in variants])), 4)

    update_metrics(
        "maize_disease",
        {
            "dataset": {
                "name": "PlantVillage maize subset (blight, common rust, gray leaf spot, healthy)",
                "samples": int(len(samples)),
                "per_class": {
                    label: int((labels == label).sum()) for label in sorted(set(labels.tolist()))
                },
                "train": int(len(train_samples)),
                "test": int(len(test_samples)),
            },
            "protocol": {
                "eval_variants": list(EVAL_VARIANTS),
                "preprocessing_modes": list(MODES),
                "feature_version": IMAGE_FEATURE_VERSION,
                "descriptor_dim": int(x_clean_raw.shape[1]),
                "reference_mean_rgb": reference["mean"],
            },
            "models": table,
            "headline": {
                "clean_accuracy": {
                    "clean_baseline": table["clean_baseline"]["clean"]["raw"]["accuracy"],
                    "agrived_proposed": table["agrived_proposed"]["clean"]["normalised"][
                        "accuracy"
                    ],
                },
                "mean_accuracy_under_shift": {
                    "clean_baseline": mean_accuracy("clean_baseline", "raw"),
                    "noise_robust": mean_accuracy("noise_robust", "raw"),
                    "agrived_proposed": mean_accuracy("agrived_proposed", "normalised"),
                },
                "field_shift_accuracy": {
                    "clean_baseline_raw": table["clean_baseline"]["field_shift"]["raw"]["accuracy"],
                    "noise_robust_raw": table["noise_robust"]["field_shift"]["raw"]["accuracy"],
                    "agrived_proposed_normalised": table["agrived_proposed"]["field_shift"][
                        "normalised"
                    ]["accuracy"],
                },
            },
            "confusion_matrix": {
                "labels": class_order,
                "matrix": matrix.tolist(),
                "note": "AgriVed production model, clean test data, normalised mode.",
            },
        },
    )
    LOGGER.info(
        "Headline metrics: %s",
        json.dumps(
            {
                "clean": table["agrived_proposed"]["clean"]["normalised"]["accuracy"],
                "field_shift": table["agrived_proposed"]["field_shift"]["normalised"]["accuracy"],
                "baseline_field_shift": table["clean_baseline"]["field_shift"]["raw"]["accuracy"],
            }
        ),
    )


if __name__ == "__main__":
    main()
