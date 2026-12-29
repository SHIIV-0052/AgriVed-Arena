"""Training-time augmentation for the maize leaf classifier.

Augmentation is the mechanism that makes the classifier *noise-robust* and
*domain-robust*: every training photo is re-rendered under the same
photometric distortions that the runtime domain model can produce, so the
decision boundary learns invariance instead of memorising one camera.
"""

from __future__ import annotations

import numpy as np
from PIL import Image

from backend.core.noise import (
    add_gaussian_noise,
    add_shot_noise,
    jpeg_artifacts,
    simulate_field_shift,
)


def _to_pil(rgb: np.ndarray) -> Image.Image:
    return Image.fromarray((np.clip(rgb, 0.0, 1.0) * 255).astype(np.uint8))


def _to_array(image: Image.Image) -> np.ndarray:
    return np.asarray(image.convert("RGB"), dtype=np.float32) / 255.0


def _geometric(rgb: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    """Flip, rotate and crop-zoom while keeping the 128x128 canvas."""
    image = _to_pil(rgb)

    if rng.random() < 0.5:
        image = image.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    if rng.random() < 0.3:
        image = image.transpose(Image.Transpose.FLIP_TOP_BOTTOM)

    angle = float(rng.uniform(-25.0, 25.0))
    image = image.rotate(angle, resample=Image.Resampling.BILINEAR, expand=False)

    if rng.random() < 0.5:
        width, height = image.size
        zoom = float(rng.uniform(0.75, 0.95))
        crop_w, crop_h = int(width * zoom), int(height * zoom)
        left = int(rng.integers(0, width - crop_w + 1))
        top = int(rng.integers(0, height - crop_h + 1))
        image = image.crop((left, top, left + crop_w, top + crop_h)).resize(
            (width, height), Image.Resampling.BILINEAR
        )

    return _to_array(image)


def augment_image(
    rgb: np.ndarray,
    rng: np.random.Generator,
    *,
    strength: float = 1.0,
) -> np.ndarray:
    """Return one augmented replica of a ``[0, 1]`` RGB leaf image."""
    out = _geometric(rgb, rng)

    # Low-strength domain shift keeps disease colours recognisable while
    # teaching the model about capture conditions.
    out = simulate_field_shift(out, rng, strength=float(rng.uniform(0.25, 0.85) * strength))

    if rng.random() < 0.5:
        out = add_gaussian_noise(out, float(rng.uniform(0.01, 0.04)), rng)
    if rng.random() < 0.3:
        out = add_shot_noise(out, rng, scale=float(rng.uniform(50.0, 120.0)))
    if rng.random() < 0.3:
        out = jpeg_artifacts(out, quality=int(rng.integers(40, 85)))

    return np.clip(out, 0.0, 1.0).astype(np.float32)
