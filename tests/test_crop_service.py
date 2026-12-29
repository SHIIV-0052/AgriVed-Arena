"""Behavioural tests for the crop recommendation service."""

from __future__ import annotations

import pytest

from backend.core.crop_service import CropService
from backend.core.noise import perturb_feature_vector
from backend.schemas import CropRecommendRequest

BASE = {
    "N": 90,
    "P": 42,
    "K": 43,
    "temperature": 24.5,
    "humidity": 82,
    "ph": 6.5,
    "rainfall": 202.9,
}


@pytest.fixture(scope="module")
def service() -> CropService:
    return CropService()


def make_request(**overrides) -> CropRecommendRequest:
    return CropRecommendRequest(**{**BASE, **overrides})


def test_returns_ranked_candidates(service: CropService):
    result = service.recommend(make_request(top_k=3))
    ranking = result["ranking"]

    assert len(ranking) == 3
    assert [item["rank"] for item in ranking] == [1, 2, 3]
    probabilities = [item["probability"] for item in ranking]
    assert probabilities == sorted(probabilities, reverse=True)
    assert result["prediction"]["key"] == ranking[0]["key"]
    assert 0.0 <= probabilities[0] <= 1.0


def test_names_are_multilingual(service: CropService):
    result = service.recommend(make_request())
    names = result["prediction"]["names"]
    assert set(names) == {"en", "hi", "ta"}
    assert all(names.values())


def test_explanation_reports_deviations(service: CropService):
    result = service.recommend(make_request())
    assert 1 <= len(result["explanation"]) <= 3
    for item in result["explanation"]:
        assert item["direction"] in {"above", "below"}
        assert set(item["label"]) == {"en", "hi", "ta"}


def test_noise_is_reproducible_with_seed(service: CropService):
    first = service.recommend(make_request(sensor_noise=0.2, seed=7))
    second = service.recommend(make_request(sensor_noise=0.2, seed=7))
    assert (
        first["diagnostics"]["values_used_by_model"]
        == second["diagnostics"]["values_used_by_model"]
    )

    third = service.recommend(make_request(sensor_noise=0.2, seed=99))
    assert (
        third["diagnostics"]["values_used_by_model"] != first["diagnostics"]["values_used_by_model"]
    )


def test_measured_values_are_untouched_by_noise(service: CropService):
    result = service.recommend(make_request(sensor_noise=0.2, seed=3))
    assert result["diagnostics"]["measured_values"]["N"] == pytest.approx(BASE["N"])


def test_advisories_fire_on_deficient_soil(service: CropService):
    result = service.recommend(make_request(N=20, P=10, K=15, ph=5.0, rainfall=40))
    ids = {advisory["id"] for advisory in result["advisories"]}
    assert {"low_nitrogen", "low_phosphorus", "low_potassium", "acidic_soil", "low_rainfall"} <= ids
    for advisory in result["advisories"]:
        assert set(advisory["message"]) == {"en", "hi", "ta"}


def test_diagnostics_contain_ood_verdict(service: CropService):
    diagnostics = service.recommend(make_request())["diagnostics"]
    assert isinstance(diagnostics["out_of_distribution"], bool)
    assert diagnostics["ood_threshold"] > 0


def test_perturbation_scale_matches_feature_std():
    """sigma is a fraction of each feature's std, checked over many draws."""
    import numpy as np

    vector = np.zeros(7, dtype=np.float32)
    feature_std = np.ones(7, dtype=np.float32)
    rng = np.random.default_rng(0)
    draws = np.stack([perturb_feature_vector(vector, feature_std, 0.1, rng) for _ in range(2000)])

    assert draws.mean() == pytest.approx(0.0, abs=0.01)
    # mean |x| of a normal with sigma 0.1 equals 0.1 * sqrt(2 / pi)
    assert np.abs(draws).mean() == pytest.approx(0.1 * 0.7979, abs=0.005)
    assert draws.std() == pytest.approx(0.1, abs=0.005)
