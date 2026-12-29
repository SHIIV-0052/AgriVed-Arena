"""Cross-domain normalisation for field-captured maize leaf photos.

PlantVillage-style datasets are photographed in uniform lab conditions. A
farmer's phone photo arrives with a different white balance, exposure, focus
and sensor noise profile. Feeding it directly to a lab-trained classifier
triggers *domain shift*.

The mitigation implemented here is applied at inference time only (so it needs
no extra training data):

1. **Gray-world white balance** removes global colour casts.
2. **CLAHE on the LAB lightness channel** normalises local contrast, which
   makes lesion edges comparably sharp in dim and bright captures.
3. **Reference moment matching** rescales channel means/stds towards the
   training distribution, with a damping factor so that the transform stays
   invertible in spirit and does not destroy disease colour cues.
"""

from __future__ import annotations

import warnings

import numpy as np
from skimage.color import lab2rgb, rgb2lab
from skimage.exposure import equalize_adapthist

EPS = 1e-6


def gray_world_balance(rgb: np.ndarray) -> np.ndarray:
    """Normalise channel means (von Kries / gray-world assumption)."""
    channel_means = rgb.reshape(-1, 3).mean(axis=0) + EPS
    target = float(channel_means.mean())
    balanced = rgb * (target / channel_means)
    return np.clip(balanced, 0.0, 1.0)


def apply_clahe(rgb: np.ndarray, clip_limit: float = 0.02) -> np.ndarray:
    """Contrast-limited adaptive histogram equalisation on the L channel."""
    lab = rgb2lab(rgb)
    lightness = lab[..., 0] / 100.0
    equalised = equalize_adapthist(lightness, clip_limit=clip_limit)
    lab[..., 0] = np.clip(equalised, 0.0, 1.0) * 100.0
    with warnings.catch_warnings():
        # Out-of-gamut pixels are clipped on purpose; the warning is noise.
        warnings.simplefilter("ignore", UserWarning)
        converted = lab2rgb(lab)
    return np.clip(converted, 0.0, 1.0).astype(np.float32)


def match_reference(
    rgb: np.ndarray,
    reference: dict[str, list[float]] | None,
    damping: float = 0.5,
) -> np.ndarray:
    """Partially match per-channel mean/std to the training reference."""
    if not reference:
        return rgb

    ref_mean = np.asarray(reference["mean"], dtype=np.float32)
    ref_std = np.asarray(reference["std"], dtype=np.float32) + EPS
    cur_mean = rgb.reshape(-1, 3).mean(axis=0) + EPS
    cur_std = rgb.reshape(-1, 3).std(axis=0) + EPS

    scale = (ref_std / cur_std) ** damping
    shift = (ref_mean - cur_mean) * damping
    adjusted = rgb * scale + shift
    return np.clip(adjusted, 0.0, 1.0).astype(np.float32)


def normalise_domain(
    rgb: np.ndarray,
    reference: dict[str, list[float]] | None = None,
    *,
    white_balance: bool = True,
    clahe: bool = True,
) -> np.ndarray:
    """Full multi-stage domain normalisation used before feature extraction."""
    out = rgb.astype(np.float32, copy=True)
    if white_balance:
        out = gray_world_balance(out)
    if clahe:
        out = apply_clahe(out)
    out = match_reference(out, reference)
    return out


def compute_reference_stats(images: list[np.ndarray]) -> dict[str, list[float]]:
    """Aggregate per-channel moments of the (already balanced) training corpus."""
    if not images:
        return {"mean": [0.5, 0.5, 0.5], "std": [0.25, 0.25, 0.25]}

    pixels = np.concatenate([img.reshape(-1, 3) for img in images], axis=0)
    return {
        "mean": [round(float(v), 6) for v in pixels.mean(axis=0)],
        "std": [round(float(v), 6) for v in pixels.std(axis=0)],
    }
