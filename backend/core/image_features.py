"""Hand-crafted image descriptor used by the maize disease classifier.

The descriptor is a *hybrid* of colour, texture and shape/lesion statistics.
It was chosen over a deep CNN for three engineering reasons that matter for a
rural, low-bandwidth deployment:

1. Inference costs ~10 ms on a CPU and needs no GPU.
2. The frozen feature space makes the cross-domain comparison (lab -> field)
   directly measurable, because we can re-extract identical descriptors from
   normalised images.
3. A linear/RBF kernel over these descriptors generalises to unseen capture
   devices better than a small CNN trained on a single lab-scale dataset.

This module is the single source of truth: both the training scripts in
``ml/`` and the serving code in ``backend/`` import it, which guarantees that
offline and online features are byte-for-byte consistent.
"""

from __future__ import annotations

import io
from dataclasses import dataclass

import numpy as np
from PIL import Image, ImageOps, UnidentifiedImageError
from skimage.color import rgb2gray, rgb2hsv
from skimage.feature import graycomatrix, graycoprops, hog, local_binary_pattern

from backend.config import IMAGE_SIZE
from backend.utils.errors import InvalidImageError

# --- descriptor layout ------------------------------------------------------
HUE_BINS = 12
SAT_BINS = 8
VAL_BINS = 8
LBP_BINS = 10
GLCM_DISTANCES = (1, 3)
GLCM_ANGLES = (0.0, np.pi / 4, np.pi / 2, 3 * np.pi / 4)
HOG_ORIENTATIONS = 9
HOG_CELL = 32
HOG_BLOCK = 2


def feature_names() -> list[str]:
    """Return the ordered descriptor names, used for explainability output."""
    names: list[str] = []
    names += [f"rgb_mean_{c}" for c in "rgb"]
    names += [f"rgb_std_{c}" for c in "rgb"]
    names += [f"hsv_mean_{c}" for c in "hsv"]
    names += [f"hsv_std_{c}" for c in "hsv"]
    names += ["exg_mean", "exg_std", "exg_fraction"]
    names += [f"hue_hist_{i}" for i in range(HUE_BINS)]
    names += [f"sat_hist_{i}" for i in range(SAT_BINS)]
    names += [f"val_hist_{i}" for i in range(VAL_BINS)]
    names += [f"lbp_hist_{i}" for i in range(LBP_BINS)]
    for prop in ("contrast", "homogeneity", "energy", "correlation"):
        for dist in GLCM_DISTANCES:
            for angle_idx in range(len(GLCM_ANGLES)):
                names.append(f"glcm_{prop}_d{dist}_a{angle_idx}")
    cells = IMAGE_SIZE // HOG_CELL
    blocks = cells - HOG_BLOCK + 1
    hog_len = HOG_BLOCK * HOG_BLOCK * HOG_ORIENTATIONS
    names += [
        f"hog_{block}_{offset}" for block in range(blocks * blocks) for offset in range(hog_len)
    ]
    names += ["leaf_ratio", "lesion_ratio", "lesion_heterogeneity"]
    return names


# --- image loading ----------------------------------------------------------
def load_image_rgb(payload: bytes, size: int = IMAGE_SIZE) -> np.ndarray:
    """Decode raw bytes into a float32 ``[0, 1]`` RGB array of ``size`` x ``size``.

    Handles EXIF orientation, palette/alpha images and exotic colour modes so
    that a photo straight from a phone camera is always usable.
    """
    if not payload:
        raise InvalidImageError("Empty image payload.")

    try:
        with Image.open(io.BytesIO(payload)) as raw:
            raw.load()
            image = ImageOps.exif_transpose(raw)
            if image.mode in {"RGBA", "LA"} or (image.mode == "P" and "transparency" in image.info):
                background = Image.new("RGB", image.size, (255, 255, 255))
                rgba = image.convert("RGBA")
                background.paste(rgba, mask=rgba.split()[-1])
                image = background
            else:
                image = image.convert("RGB")
            image = image.resize((size, size), Image.Resampling.BILINEAR)
            array = np.asarray(image, dtype=np.float32) / 255.0
    except (UnidentifiedImageError, OSError, ValueError) as exc:  # pragma: no cover
        raise InvalidImageError(f"Unsupported or corrupted image: {exc}") from exc

    if array.ndim != 3 or array.shape[2] != 3:
        raise InvalidImageError("Image must contain exactly three colour channels.")
    return np.ascontiguousarray(array, dtype=np.float32)


# --- descriptor -------------------------------------------------------------
def extract_feature_vector(rgb: np.ndarray) -> np.ndarray:
    """Compute the 412-dimensional maize-leaf descriptor for one RGB array."""
    if rgb.dtype != np.float32:
        rgb = rgb.astype(np.float32)
    if rgb.max() > 1.0:
        rgb = rgb / 255.0

    hsv = rgb2hsv(rgb)
    gray = rgb2gray(rgb)
    gray_u8 = np.clip(gray * 255.0, 0, 255).astype(np.uint8)

    parts: list[np.ndarray] = [
        rgb.mean(axis=(0, 1)),
        rgb.std(axis=(0, 1)),
        hsv.mean(axis=(0, 1)),
        hsv.std(axis=(0, 1)),
    ]

    # Excess-green index: a cheap, illuminant-tolerant vegetation signal.
    exg = 2.0 * rgb[..., 1] - rgb[..., 0] - rgb[..., 2]
    parts.append(np.array([exg.mean(), exg.std(), float((exg > 0.1).mean())]))

    parts.append(_normalised_hist(hsv[..., 0], HUE_BINS, (0.0, 1.0)))
    parts.append(_normalised_hist(hsv[..., 1], SAT_BINS, (0.0, 1.0)))
    parts.append(_normalised_hist(hsv[..., 2], VAL_BINS, (0.0, 1.0)))

    # Rotation-invariant micro-texture: uniform LBP over 8 neighbours.
    lbp = local_binary_pattern(gray_u8, P=8, R=1, method="uniform")
    parts.append(_normalised_hist(lbp, LBP_BINS, (0.0, 10.0)))

    # Coarse texture: GLCM statistics at two distances and four orientations.
    quantised = np.clip(gray * 15.0, 0, 15).astype(np.uint8)
    glcm = graycomatrix(
        quantised,
        distances=list(GLCM_DISTANCES),
        angles=list(GLCM_ANGLES),
        levels=16,
        symmetric=True,
        normed=True,
    )
    for prop in ("contrast", "homogeneity", "energy", "correlation"):
        parts.append(np.nan_to_num(graycoprops(glcm, prop).ravel()))

    # Global lesion geometry, kept as a block of gradients.
    parts.append(
        hog(
            gray,
            orientations=HOG_ORIENTATIONS,
            pixels_per_cell=(HOG_CELL, HOG_CELL),
            cells_per_block=(HOG_BLOCK, HOG_BLOCK),
            feature_vector=True,
        )
    )

    stats = leaf_statistics(rgb)
    parts.append(
        np.array(
            [
                stats.leaf_ratio,
                stats.lesion_ratio,
                stats.lesion_heterogeneity,
            ]
        )
    )

    vector = np.concatenate(parts).astype(np.float32)
    vector = np.nan_to_num(vector, nan=0.0, posinf=0.0, neginf=0.0)
    return vector


def _normalised_hist(values: np.ndarray, bins: int, value_range: tuple[float, float]) -> np.ndarray:
    hist, _ = np.histogram(values, bins=bins, range=value_range)
    hist = hist.astype(np.float32)
    total = hist.sum()
    return hist / total if total > 0 else hist


# --- interpretable leaf statistics -----------------------------------------
@dataclass(frozen=True)
class LeafStatistics:
    """Human-readable metrics shown next to the model prediction."""

    leaf_ratio: float
    lesion_ratio: float
    lesion_heterogeneity: float
    chlorosis_index: float
    mean_saturation: float
    mean_value: float

    def as_dict(self) -> dict[str, float]:
        return {
            "leaf_ratio": round(self.leaf_ratio, 4),
            "lesion_ratio": round(self.lesion_ratio, 4),
            "lesion_heterogeneity": round(self.lesion_heterogeneity, 4),
            "chlorosis_index": round(self.chlorosis_index, 4),
            "mean_saturation": round(self.mean_saturation, 4),
            "mean_value": round(self.mean_value, 4),
        }


def leaf_statistics(rgb: np.ndarray) -> LeafStatistics:
    """Derive interpretable vegetation/lesion statistics from an RGB image."""
    hsv = rgb2hsv(rgb)
    hue, sat, val = hsv[..., 0], hsv[..., 1], hsv[..., 2]

    # Green/yellow-green foliage mask (maize leaves span ~0.12-0.45 in hue).
    foliage = (hue > 0.12) & (hue < 0.45) & (sat > 0.12)
    background_ratio = 1.0 - float(foliage.mean())

    if foliage.any():
        foliage_pixels = rgb[foliage]
        foliage_val = val[foliage]
        # Lesion = desaturated / darkened / brown pixels inside the leaf.
        brown = ((hsv[..., 0][foliage] < 0.12) | (hsv[..., 0][foliage] > 0.9)) | (
            sat[foliage] < 0.18
        )
        lesion_ratio = float(brown.mean()) * float(foliage.mean())
        heterogeneity = float(np.std(foliage_val))
        chlorosis = float(np.clip(1.0 - foliage_pixels[:, 1].mean(), 0.0, 1.0))
    else:
        lesion_ratio = 0.0
        heterogeneity = 0.0
        chlorosis = 0.0

    return LeafStatistics(
        leaf_ratio=float(foliage.mean()),
        lesion_ratio=min(background_ratio * 0.5 + lesion_ratio, 1.0),
        lesion_heterogeneity=heterogeneity,
        chlorosis_index=chlorosis,
        mean_saturation=float(sat.mean()),
        mean_value=float(val.mean()),
    )
