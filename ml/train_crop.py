"""Train the noise-robust crop recommendation ensemble.

Context
-------
Crop recommendation models are usually evaluated on pristine laboratory data.
In the field, N-P-K values come from cheap colorimetric kits or handheld
probes, temperature/humidity from consumer weather stations and rainfall from
sparse gauges -- so the inference signal is noisy. A model that is only
accurate on clean data therefore fails exactly where it is needed.

What this script does
---------------------
1. Trains a *clean* baseline (soft-voting RF + ExtraTrees + HistGradientBoosting).
2. Trains a *noise-robust* twin on the same data plus Gaussian probe-noise
   replicas (sigma uniform in [0.02, 0.20] x per-feature std).
3. Benchmarks both models on clean and increasingly noisy held-out data and
   persists the comparison to ``models/metrics.json`` for the model card.

Usage
-----
    python -m ml.train_crop --test-size 0.25 --seed 42
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
from pathlib import Path

import joblib
import numpy as np
import sklearn
from sklearn.ensemble import (
    ExtraTreesClassifier,
    HistGradientBoostingClassifier,
    RandomForestClassifier,
    VotingClassifier,
)
from sklearn.metrics import accuracy_score, f1_score, top_k_accuracy_score
from sklearn.model_selection import train_test_split

from backend.config import CROP_FEATURES, MODEL_SCHEMA_VERSION, MODELS_DIR, METRICS_PATH
from backend.core.noise import perturb_feature_vector
from backend.utils.logging import get_logger
from ml.datasets import load_crop_dataframe

LOGGER = get_logger(__name__)

NOISE_LEVELS = (0.05, 0.10, 0.20, 0.35)
NOISE_REPEATS = 5
TRAIN_NOISE_RANGE = (0.02, 0.20)
TRAIN_NOISE_REPLICAS = 3


def build_ensemble(seed: int) -> VotingClassifier:
    """Soft-voting ensemble: bagging + boosting give complementary errors.

    Tree depth is capped and the artifact is LZMA-compressed at dump time so the
    shipped model stays under 20 MB -- important when the service is deployed to
    a district-level server with a metered connection.
    """
    return VotingClassifier(
        estimators=[
            (
                "random_forest",
                RandomForestClassifier(
                    n_estimators=250,
                    max_features="sqrt",
                    max_depth=16,
                    random_state=seed,
                    n_jobs=2,
                ),
            ),
            (
                "extra_trees",
                ExtraTreesClassifier(
                    n_estimators=250,
                    max_features="sqrt",
                    max_depth=16,
                    random_state=seed,
                    n_jobs=2,
                ),
            ),
            (
                "hist_gradient_boosting",
                HistGradientBoostingClassifier(
                    max_iter=200,
                    learning_rate=0.10,
                    random_state=seed,
                ),
            ),
        ],
        voting="soft",
        n_jobs=1,
    )


def make_noisy_training_set(
    x_train: np.ndarray,
    y_train: np.ndarray,
    feature_std: np.ndarray,
    seed: int,
) -> tuple[np.ndarray, np.ndarray]:
    """Replicate the training set with realistic probe-noise perturbations."""
    rng = np.random.default_rng(seed)
    features = [x_train]
    targets = [y_train]
    for replica in range(TRAIN_NOISE_REPLICAS):
        sigma = rng.uniform(*TRAIN_NOISE_RANGE, size=(len(x_train), 1))
        noise = rng.normal(0.0, 1.0, size=x_train.shape) * sigma * feature_std
        features.append((x_train + noise).astype(np.float32))
        targets.append(y_train)
        LOGGER.debug("Created noisy replica %s", replica)
    return np.vstack(features), np.concatenate(targets)


def evaluate(
    model,
    x_clean: np.ndarray,
    y_test: np.ndarray,
    feature_std: np.ndarray,
    seed: int,
) -> dict:
    """Accuracy/F1 on clean data and on four synthetic probe-noise levels."""
    classes = np.asarray(model.classes_)

    clean_proba = model.predict_proba(x_clean)
    clean_pred = classes[clean_proba.argmax(axis=1)]
    report: dict = {
        "clean": {
            "accuracy": round(float(accuracy_score(y_test, clean_pred)), 4),
            "macro_f1": round(float(f1_score(y_test, clean_pred, average="macro")), 4),
            "top3_accuracy": round(
                float(top_k_accuracy_score(y_test, clean_proba, k=3, labels=classes)),
                4,
            ),
        },
        "noisy": {},
    }

    rng = np.random.default_rng(seed)
    for sigma in NOISE_LEVELS:
        accs, f1s = [], []
        for _ in range(NOISE_REPEATS):
            x_noisy = perturb_feature_vector(x_clean, feature_std, sigma, rng)
            pred = model.predict(x_noisy)
            accs.append(float(accuracy_score(y_test, pred)))
            f1s.append(float(f1_score(y_test, pred, average="macro")))
        report["noisy"][f"{sigma:.2f}"] = {
            "accuracy": round(float(np.mean(accs)), 4),
            "accuracy_std": round(float(np.std(accs)), 4),
            "macro_f1": round(float(np.mean(f1s)), 4),
        }

    pred = model.predict(x_clean)
    labels = sorted(set(y_test.tolist()) | set(pred.tolist()))
    report["per_class_f1"] = {
        label: round(float(f1_score(y_test == label, pred == label)), 4) for label in labels
    }
    return report


def class_statistics(x_train: np.ndarray, y_train: np.ndarray) -> dict[str, dict[str, list[float]]]:
    """Per-class feature moments used for "why this crop?" explanations."""
    stats: dict[str, dict[str, list[float]]] = {}
    for label in sorted(set(y_train.tolist())):
        subset = x_train[y_train == label]
        stats[label] = {
            "mean": [round(float(v), 4) for v in subset.mean(axis=0)],
            "std": [round(float(v), 4) for v in subset.std(axis=0) + 1e-6],
            "support": int(len(subset)),
        }
    return stats


def out_of_distribution_threshold(model, x_train: np.ndarray, feature_std: np.ndarray) -> float:
    """95th percentile of the distance from a sample to its predicted centroid."""
    classes = np.asarray(model.classes_)
    proba = model.predict_proba(x_train)
    nearest = classes[proba.argmax(axis=1)]
    distances = []
    for label in np.unique(nearest):
        subset = x_train[nearest == label]
        centroid = subset.mean(axis=0)
        d = np.linalg.norm((subset - centroid) / feature_std, axis=1)
        distances.extend(d.tolist())
    return round(float(np.percentile(distances, 95)), 4)


def update_metrics(section: str, payload: dict) -> None:
    """Merge one experiment section into ``models/metrics.json``."""
    METRICS_PATH.parent.mkdir(parents=True, exist_ok=True)
    metrics: dict = {}
    if METRICS_PATH.exists():
        metrics = json.loads(METRICS_PATH.read_text(encoding="utf-8"))
    metrics[section] = payload
    metrics.setdefault("schema_version", MODEL_SCHEMA_VERSION)
    METRICS_PATH.write_text(json.dumps(metrics, indent=2), encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="Train the AgriVed crop recommender.")
    parser.add_argument("--test-size", type=float, default=0.25)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--output", type=Path, default=MODELS_DIR / "crop_model.joblib")
    args = parser.parse_args()

    frame = load_crop_dataframe()
    x = frame[CROP_FEATURES].to_numpy(dtype=np.float32)
    y = frame["label"].astype(str).to_numpy()

    x_train, x_test, y_train, y_test = train_test_split(
        x, y, test_size=args.test_size, stratify=y, random_state=args.seed
    )
    feature_std = x_train.std(axis=0) + 1e-6
    LOGGER.info("Crop data: %s train / %s test, %s classes", len(x_train), len(x_test), len(set(y)))

    LOGGER.info("Training clean baseline ...")
    clean_model = build_ensemble(args.seed).fit(x_train, y_train)

    x_robust, y_robust = make_noisy_training_set(x_train, y_train, feature_std, args.seed)
    LOGGER.info("Training noise-robust twin on %s samples ...", len(x_robust))
    robust_model = build_ensemble(args.seed).fit(x_robust, y_robust)

    baseline_report = evaluate(clean_model, x_test, y_test, feature_std, args.seed)
    robust_report = evaluate(robust_model, x_test, y_test, feature_std, args.seed)

    production = robust_model
    artifact = {
        "schema_version": MODEL_SCHEMA_VERSION,
        "model_kind": "crop_soft_voting_ensemble",
        "feature_names": CROP_FEATURES,
        "classes": sorted(set(y_train.tolist())),
        "pipeline": production,
        "feature_mean": [round(float(v), 4) for v in x_train.mean(axis=0)],
        "feature_std": [round(float(v), 6) for v in feature_std],
        "class_stats": class_statistics(x_train, y_train),
        "ood_threshold": out_of_distribution_threshold(production, x_train, feature_std),
        "trained_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "train_size": int(len(x_train)),
        "sklearn_version": sklearn.__version__,
    }

    args.output.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(artifact, args.output, compress=3)
    LOGGER.info("Saved crop model -> %s", args.output)

    update_metrics(
        "crop_recommendation",
        {
            "dataset": {
                "name": "Crop Recommendation Dataset (N-P-K, climate)",
                "samples": int(len(frame)),
                "classes": int(frame["label"].nunique()),
                "train": int(len(x_train)),
                "test": int(len(x_test)),
            },
            "protocol": {
                "noise_model": "Gaussian probe noise, sigma = fraction of per-feature std",
                "noise_levels": list(NOISE_LEVELS),
                "repeats": NOISE_REPEATS,
                "train_noise_range": list(TRAIN_NOISE_RANGE),
                "train_noise_replicas": TRAIN_NOISE_REPLICAS,
            },
            "models": {
                "clean_baseline": baseline_report,
                "noise_robust_agrived": robust_report,
            },
            "oom_threshold": artifact["ood_threshold"],
        },
    )
    LOGGER.info("Clean baseline clean-acc: %s", baseline_report["clean"]["accuracy"])
    LOGGER.info("AgriVed clean-acc: %s", robust_report["clean"]["accuracy"])
    for sigma in NOISE_LEVELS:
        key = f"{sigma:.2f}"
        LOGGER.info(
            "sigma=%s | baseline %.4f | agrived %.4f",
            key,
            baseline_report["noisy"][key]["accuracy"],
            robust_report["noisy"][key]["accuracy"],
        )


if __name__ == "__main__":
    main()
