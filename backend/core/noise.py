"""Noise models shared by training-time augmentation and runtime "what-if" tests.

Two families are provided:

* **Sensor noise** -- Gaussian/Poisson perturbations of the soil and weather
  signals returned by low-cost NPK probes and weather stations, plus image
  sensor noise. These are what the "noise-robust" part of AgriVed is trained
  against.
* **Domain shift** -- photometric and geometric distortions that separate a
  lab-captured leaf from a field-captured one.
"""

from __future__ import annotations

import io

import numpy as np
from PIL import Image, ImageEnhance, ImageFilter


def add_gaussian_noise(rgb: np.ndarray, sigma: float, rng: np.random.Generator) -> np.ndarray:
    """Additive white Gaussian noise on a ``[0, 1]`` RGB array."""
    if sigma <= 0:
        return rgb
    noisy = rgb + rng.normal(0.0, sigma, size=rgb.shape).astype(np.float32)
    return np.clip(noisy, 0.0, 1.0).astype(np.float32)


def add_shot_noise(rgb: np.ndarray, rng: np.random.Generator, scale: float = 60.0) -> np.ndarray:
    """Poisson (shot) noise, typical of small phone sensors in low light."""
    counts = rgb * scale
    noisy = rng.poisson(counts).astype(np.float32) / scale
    return np.clip(noisy, 0.0, 1.0).astype(np.float32)


def jpeg_artifacts(rgb: np.ndarray, quality: int) -> np.ndarray:
    """Round-trip through JPEG to emulate WhatsApp-style recompression."""
    buffer = io.BytesIO()
    Image.fromarray((np.clip(rgb, 0, 1) * 255).astype(np.uint8)).save(
        buffer, format="JPEG", quality=int(quality)
    )
    buffer.seek(0)
    with Image.open(buffer) as img:
        return np.asarray(img.convert("RGB"), dtype=np.float32) / 255.0


def simulate_field_shift(
    rgb: np.ndarray,
    rng: np.random.Generator,
    *,
    strength: float = 1.0,
) -> np.ndarray:
    """Photometric/geometric corruptions that mimic a field capture.

    ``strength`` in ``[0, 1.5]`` controls the magnitude; ``1.0`` is a realistic
    hand-held phone capture in partial shade.
    """
    strength = float(np.clip(strength, 0.0, 1.5))
    if strength == 0.0:
        return rgb.astype(np.float32)

    image = Image.fromarray((np.clip(rgb, 0, 1) * 255).astype(np.uint8))

    # Exposure / contrast / colour temperature jitter.
    image = ImageEnhance.Brightness(image).enhance(float(1.0 + rng.uniform(-0.25, 0.2) * strength))
    image = ImageEnhance.Contrast(image).enhance(float(1.0 + rng.uniform(-0.25, 0.25) * strength))
    image = ImageEnhance.Color(image).enhance(float(1.0 + rng.uniform(-0.3, 0.3) * strength))

    cast = rng.uniform(-0.08, 0.08, size=3) * strength
    array = np.asarray(image, dtype=np.float32) / 255.0 + cast
    array = np.clip(array, 0.0, 1.0)

    # Optical blur and down-sampling (motion blur / out-of-focus leaf).
    if rng.random() < 0.6:
        radius = float(rng.uniform(0.4, 1.6) * strength)
        array = (
            np.asarray(
                Image.fromarray((array * 255).astype(np.uint8)).filter(
                    ImageFilter.GaussianBlur(radius=radius)
                ),
                dtype=np.float32,
            )
            / 255.0
        )
    if rng.random() < 0.4:
        small = float(rng.uniform(0.55, 0.85))
        height, width = array.shape[:2]
        down = Image.fromarray((array * 255).astype(np.uint8)).resize(
            (max(1, int(width * small)), max(1, int(height * small))),
            Image.Resampling.BILINEAR,
        )
        array = (
            np.asarray(down.resize((width, height), Image.Resampling.BILINEAR), dtype=np.float32)
            / 255.0
        )

    # Sensor noise floor.
    array = add_gaussian_noise(array, 0.02 * strength, rng)
    array = add_shot_noise(array, rng, scale=90.0)

    # Network recompression.
    array = jpeg_artifacts(array, quality=int(rng.integers(35, 80)))
    return np.clip(array, 0.0, 1.0).astype(np.float32)


def perturb_feature_vector(
    features: np.ndarray,
    feature_std: np.ndarray,
    sigma: float,
    rng: np.random.Generator,
) -> np.ndarray:
    """Inject probe noise into tabular crop inputs.

    ``sigma`` is expressed as a fraction of each feature's standard deviation,
    which keeps the noise scale agronomically comparable across units
    (kg/ha vs. degrees vs. mm of rain).
    """
    if sigma <= 0:
        return features.astype(np.float32)
    noise = rng.normal(0.0, 1.0, size=features.shape).astype(np.float32)
    return (features + noise * (sigma * feature_std)).astype(np.float32)
