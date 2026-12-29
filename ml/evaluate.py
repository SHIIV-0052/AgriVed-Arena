"""Turn ``models/metrics.json`` into a human-readable results report.

python -m ml.evaluate            # print to stdout and refresh docs/results.md
python -m ml.evaluate --no-write # print only
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from backend.config import METRICS_PATH, ROOT_DIR
from backend.utils.logging import get_logger

LOGGER = get_logger(__name__)
REPORT_PATH = ROOT_DIR / "docs" / "results.md"

MODEL_TITLES = {
    "clean_baseline": "M1 · clean baseline",
    "noise_robust": "M2 · noise-robust",
    "noise_robust_agrived": "AgriVed · noise-robust",
    "agrived_proposed": "M3 · AgriVed (proposed)",
}
CONDITION_TITLES = {
    "clean": "clean",
    "sensor_noise_low": "noise σ0.03",
    "sensor_noise_high": "noise σ0.06",
    "field_shift": "field shift",
}


def pct(value: float | None) -> str:
    return "—" if value is None else f"{value * 100:.1f}%"


def load_metrics() -> dict:
    if not METRICS_PATH.exists():
        raise SystemExit(
            f"{METRICS_PATH} not found. Train the models first:\n"
            "  python -m ml.train_crop\n  python -m ml.train_disease"
        )
    return json.loads(METRICS_PATH.read_text(encoding="utf-8"))


def crop_section(metrics: dict) -> list[str]:
    crop = metrics.get("crop_recommendation", {})
    if not crop:
        return ["_No crop metrics found._", ""]

    models = crop.get("models", {})
    levels = list(models.get("noise_robust_agrived", {}).get("noisy", {}).keys())
    dataset = crop.get("dataset", {})

    lines = [
        "### Crop recommendation — probe-noise sweep",
        "",
        f"Dataset: {dataset.get('samples')} samples · {dataset.get('classes')} crops · "
        f"{dataset.get('train')} train / {dataset.get('test')} test.",
        "",
        "| noise σ | clean baseline | AgriVed (noise-robust) | Δ |",
        "| --- | --- | --- | --- |",
    ]

    baseline = models.get("clean_baseline", {})
    robust = models.get("noise_robust_agrived", {})
    lines.append(
        f"| 0.00 (clean) | {pct(baseline.get('clean', {}).get('accuracy'))} | "
        f"{pct(robust.get('clean', {}).get('accuracy'))} | "
        f"{_delta(baseline.get('clean', {}).get('accuracy'), robust.get('clean', {}).get('accuracy'))} |"
    )
    for level in levels:
        base = baseline.get("noisy", {}).get(level, {}).get("accuracy")
        prop = robust.get("noisy", {}).get(level, {}).get("accuracy")
        lines.append(f"| {level} | {pct(base)} | {pct(prop)} | {_delta(base, prop)} |")

    lines += [
        "",
        f"Top-3 accuracy on clean data: {pct(robust.get('clean', {}).get('top3_accuracy'))}.",
        "",
    ]
    return lines


def _delta(baseline: float | None, proposed: float | None) -> str:
    if baseline is None or proposed is None:
        return "—"
    return f"{(proposed - baseline) * 100:+.1f} pt"


def disease_section(metrics: dict) -> list[str]:
    maize = metrics.get("maize_disease", {})
    if not maize:
        return ["_No maize metrics found._", ""]

    models = maize.get("models", {})
    dataset = maize.get("dataset", {})
    protocol = maize.get("protocol", {})
    variants = protocol.get("eval_variants", list(models.get("clean_baseline", {}).keys()))

    lines = [
        "### Maize disease — cross-domain matrix",
        "",
        f"Dataset: {dataset.get('samples')} images · {len(dataset.get('per_class', {}))} classes · "
        f"{dataset.get('train')} train / {dataset.get('test')} test · "
        f"{protocol.get('descriptor_dim')}-d descriptor ({protocol.get('feature_version')}).",
        "",
        "| model | " + " | ".join(CONDITION_TITLES.get(v, v) for v in variants) + " |",
        "| --- | " + " | ".join("---" for _ in variants) + " |",
    ]

    for key, table in models.items():
        cells = []
        for variant in variants:
            cell = table.get(variant, {})
            raw = cell.get("raw", {}).get("accuracy")
            norm = cell.get("normalised", {}).get("accuracy")
            cells.append(f"{pct(raw)} / {pct(norm)}")
        lines.append(f"| {MODEL_TITLES.get(key, key)} | " + " | ".join(cells) + " |")

    lines += [
        "",
        "Cells are `raw / domain-normalised` accuracy. AgriVed serves the normalised column of M3.",
        "",
    ]

    headline = maize.get("headline", {})
    shift = headline.get("field_shift_accuracy", {})
    if shift:
        lines += [
            "**Headline**",
            "",
            f"* Field-shift accuracy: baseline {pct(shift.get('clean_baseline_raw'))} → "
            f"AgriVed {pct(shift.get('agrived_proposed_normalised'))}.",
            f"* Clean accuracy: baseline "
            f"{pct(headline.get('clean_accuracy', {}).get('clean_baseline'))} vs AgriVed "
            f"{pct(headline.get('clean_accuracy', {}).get('agrived_proposed'))} (robustness/accuracy trade-off).",
            "",
        ]

    confusion = maize.get("confusion_matrix", {})
    if confusion:
        labels = confusion["labels"]
        lines += [
            "Confusion matrix — AgriVed, clean test data:",
            "",
            "| true ↓ / pred → | " + " | ".join(labels) + " |",
            "| --- | " + " | ".join("---" for _ in labels) + " |",
        ]
        for label, row in zip(labels, confusion["matrix"], strict=True):
            lines.append(f"| {label} | " + " | ".join(str(value) for value in row) + " |")
        lines.append("")

    return lines


def build_report(metrics: dict) -> str:
    lines = [
        "# AgriVed — measured results",
        "",
        "Generated by `python -m ml.evaluate` from `models/metrics.json`.",
        "Every number below is produced by re-running the training scripts in this repository.",
        "",
    ]
    lines += crop_section(metrics)
    lines += disease_section(metrics)
    lines += [
        "### Reproducing",
        "",
        "```bash",
        "python -m ml.train_crop      # crop ensemble + noise sweep",
        "python -m ml.train_disease   # maize descriptor model + domain-shift matrix",
        "python -m ml.evaluate        # refresh this report",
        "```",
        "",
    ]
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description="Render the AgriVed results report.")
    parser.add_argument(
        "--no-write", action="store_true", help="Print without writing docs/results.md"
    )
    args = parser.parse_args()

    metrics = load_metrics()
    report = build_report(metrics)
    print(report)

    if not args.no_write:
        REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
        REPORT_PATH.write_text(report, encoding="utf-8")
        LOGGER.info("Wrote %s", REPORT_PATH)


if __name__ == "__main__":
    main()
