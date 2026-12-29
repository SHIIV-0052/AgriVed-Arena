"""Export a handful of labelled demo images for the web app.

Run once after training:

    python -m ml.make_samples

The exporter keeps only two images per class, downscaled to 512 px, so the
repository stays small while the UI can still offer one-tap demo predictions.
"""

from __future__ import annotations

import io
from pathlib import Path

from PIL import Image

from backend.config import FRONTEND_DIR
from backend.utils.logging import get_logger
from ml.datasets import load_maize_samples

LOGGER = get_logger(__name__)
OUTPUT_DIR = FRONTEND_DIR / "assets" / "samples"
PER_CLASS = 2
SIZE = 512
JPEG_QUALITY = 82


def main() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    samples = load_maize_samples()

    written: dict[str, int] = {}
    for label, payload in samples:
        index = written.get(label, 0)
        if index >= PER_CLASS:
            continue

        with Image.open(io.BytesIO(payload)) as image:
            image = image.convert("RGB")
            image.thumbnail((SIZE, SIZE), Image.Resampling.LANCZOS)
            target = OUTPUT_DIR / f"{label}_{index + 1}.jpg"
            image.save(target, format="JPEG", quality=JPEG_QUALITY, optimize=True)

        written[label] = index + 1
        LOGGER.info("Wrote %s (%.1f KB)", target.name, target.stat().st_size / 1024)

    LOGGER.info("Exported %s demo images to %s", sum(written.values()), OUTPUT_DIR)


if __name__ == "__main__":
    main()
