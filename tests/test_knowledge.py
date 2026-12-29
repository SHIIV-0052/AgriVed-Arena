"""Content-integrity tests for the multilingual knowledge base."""

from __future__ import annotations

import pytest

from backend.core import knowledge


def test_every_crop_has_three_languages():
    for crop_key, info in knowledge.CROP_INFO.items():
        names = info["names"]
        assert set(names) == {"en", "hi", "ta"}, crop_key
        assert all(str(value).strip() for value in names.values()), crop_key
        assert info["family"] in knowledge.FAMILY_LABELS
        assert info["season"] in knowledge.SEASON_LABELS


def test_every_disease_has_symptoms_and_management():
    for disease_key, info in knowledge.DISEASE_INFO.items():
        for field in ("symptoms", "management"):
            texts = info[field]
            assert set(texts) == {"en", "hi", "ta"}, f"{disease_key}.{field}"
            assert all(len(text) > 20 for text in texts.values()), f"{disease_key}.{field}"


def test_rules_generate_multilingual_advisories():
    context = {
        "N": 10,
        "P": 5,
        "K": 5,
        "temperature": 40,
        "humidity": 95,
        "ph": 4.5,
        "rainfall": 20,
    }
    advisories = knowledge.crop_advisories(context)
    assert advisories
    for advisory in advisories:
        assert set(advisory["message"]) == {"en", "hi", "ta"}
        assert advisory["level"] in {"info", "caution", "warning"}


def test_healthy_has_zero_severity():
    severity = knowledge.severity_band("healthy", lesion_ratio=0.3, confidence=0.9)
    assert severity["score"] == 0.0
    assert severity["band"] == "low"


@pytest.mark.parametrize(
    ("lesion_ratio", "expected_order"),
    [(0.01, 0), (0.25, 1), (0.6, 2)],
)
def test_severity_increases_with_lesion_load(lesion_ratio, expected_order):
    scores = [
        knowledge.severity_band("northern_leaf_blight", ratio, 0.8)["score"]
        for ratio in (0.01, 0.25, 0.6)
    ]
    assert scores == sorted(scores)
    assert scores[expected_order] > 0


def test_feature_labels_cover_model_inputs():
    from backend.config import CROP_FEATURES

    for feature in CROP_FEATURES:
        assert feature in knowledge.FEATURE_LABELS
        assert set(knowledge.FEATURE_LABELS[feature]) == {"en", "hi", "ta"}
        assert feature in knowledge.FEATURE_UNITS
