"""Tests for the frozen image descriptor and domain-normalisation stack."""

from __future__ import annotations

import numpy as np
import pytest

from backend.core.domain_adapt import (
    compute_reference_stats,
    gray_world_balance,
    normalise_domain,
)
from backend.core.image_features import (
    extract_feature_vector,
    feature_names,
    leaf_statistics,
    load_image_rgb,
)
from backend.core.noise import add_gaussian_noise, simulate_field_shift
from backend.utils.errors import InvalidImageError


def test_descriptor_is_412_and_named():
    names = feature_names()
    assert len(names) == len(set(names)) == 412


def test_load_and_extract_from_png(synthetic_leaf_png: bytes):
    rgb = load_image_rgb(synthetic_leaf_png)
    assert rgb.shape == (128, 128, 3)
    assert rgb.dtype == np.float32
    assert 0.0 <= float(rgb.min()) and float(rgb.max()) <= 1.0

    vector = extract_feature_vector(rgb)
    assert vector.shape == (len(feature_names()),)
    assert np.isfinite(vector).all()


def test_extraction_is_deterministic(leaf_sample_bytes: bytes):
    rgb = load_image_rgb(leaf_sample_bytes)
    assert np.allclose(extract_feature_vector(rgb), extract_feature_vector(rgb))


def test_rejects_corrupt_bytes():
    with pytest.raises(InvalidImageError):
        load_image_rgb(b"definitely-not-an-image")


def test_leaf_statistics_are_bounded(leaf_sample_bytes: bytes):
    stats = leaf_statistics(load_image_rgb(leaf_sample_bytes)).as_dict()
    for value in stats.values():
        assert 0.0 <= value <= 1.0


def test_gray_world_balance_equalises_channels():
    rgb = np.zeros((16, 16, 3), dtype=np.float32)
    rgb[..., 0], rgb[..., 1], rgb[..., 2] = 0.6, 0.4, 0.2
    balanced = gray_world_balance(rgb)
    means = balanced.reshape(-1, 3).mean(axis=0)
    assert np.allclose(means, means.mean(), atol=1e-4)


def test_domain_normalisation_preserves_shape(leaf_sample_bytes: bytes):
    rgb = load_image_rgb(leaf_sample_bytes)
    reference = compute_reference_stats([rgb])
    out = normalise_domain(rgb, reference)
    assert out.shape == rgb.shape
    assert 0.0 <= float(out.min()) and float(out.max()) <= 1.0


def test_domain_shift_changes_descriptor(leaf_sample_bytes: bytes):
    rgb = load_image_rgb(leaf_sample_bytes)
    rng = np.random.default_rng(0)
    shifted = simulate_field_shift(rgb, rng, strength=1.0)
    noisy = add_gaussian_noise(rgb, 0.06, rng)
    clean_vector = extract_feature_vector(rgb)

    assert not np.allclose(clean_vector, extract_feature_vector(shifted))
    assert not np.allclose(clean_vector, extract_feature_vector(noisy))
