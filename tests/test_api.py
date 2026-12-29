"""End-to-end HTTP tests for the FastAPI surface."""

from __future__ import annotations

from fastapi.testclient import TestClient
from pathlib import Path

SAMPLE_LABELS = {"common_rust", "gray_leaf_spot", "healthy", "northern_leaf_blight"}


def test_health_reports_models(client: TestClient):
    payload = client.get("/api/health").json()
    assert payload["status"] == "ok"
    assert payload["models"]["crop_model"]["available"] is True
    assert payload["models"]["disease_model"]["available"] is True
    assert payload["languages"] == ["en", "hi", "ta"]


def test_catalogues(client: TestClient):
    crops = client.get("/api/crops").json()
    diseases = client.get("/api/diseases").json()
    fields = client.get("/api/crop-fields").json()

    assert crops["count"] == 22
    assert diseases["count"] == 4
    assert {item["key"] for item in diseases["diseases"]} == SAMPLE_LABELS
    assert [field["name"] for field in fields["fields"]] == [
        "N",
        "P",
        "K",
        "temperature",
        "humidity",
        "ph",
        "rainfall",
    ]


def test_crop_recommendation_roundtrip(client: TestClient):
    response = client.post(
        "/api/crop/recommend",
        json={
            "N": 90,
            "P": 42,
            "K": 43,
            "temperature": 24.5,
            "humidity": 82,
            "ph": 6.5,
            "rainfall": 202.9,
            "top_k": 3,
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert body["prediction"]["key"]
    assert len(body["ranking"]) == 3
    assert body["model"]["clean_test_accuracy"] > 0.9
    assert response.headers["X-Process-Time-ms"]


def test_crop_validation_rejects_out_of_range(client: TestClient):
    response = client.post(
        "/api/crop/recommend",
        json={
            "N": 9999,
            "P": 42,
            "K": 43,
            "temperature": 24.5,
            "humidity": 82,
            "ph": 6.5,
            "rainfall": 202.9,
        },
    )
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "validation_error"


def test_disease_classification_from_sample(client: TestClient):
    listing = client.get("/api/samples").json()
    assert listing, "demo images should be bundled"

    response = client.post(f"/api/disease/classify-sample/{listing[0]['id']}")
    assert response.status_code == 200
    body = response.json()
    assert {candidate["key"] for candidate in body["candidates"]} == SAMPLE_LABELS
    assert body["cross_domain"]["primary_mode"] in {"raw", "normalised"}
    assert set(body["cross_domain"]["modes"]) == {"raw", "normalised"}
    assert set(body["symptoms"]) == {"en", "hi", "ta"}


def test_disease_classification_from_upload(client: TestClient, leaf_sample_path: Path):
    with leaf_sample_path.open("rb") as handle:
        response = client.post(
            "/api/disease/classify",
            files={"file": ("leaf.jpg", handle, "image/jpeg")},
            data={"mode": "raw"},
        )
    assert response.status_code == 200
    body = response.json()
    assert body["cross_domain"]["primary_mode"] == "raw"
    assert 0.0 <= body["prediction"]["probability"] <= 1.0


def test_disease_rejects_non_image(client: TestClient):
    response = client.post(
        "/api/disease/classify",
        files={"file": ("notes.txt", b"not an image", "text/plain")},
    )
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "invalid_image"


def test_unknown_sample_is_404(client: TestClient):
    response = client.post("/api/disease/classify-sample/not_a_sample")
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "not_found"


def test_model_card_contains_robustness_gain(client: TestClient):
    card = client.get("/api/model-card").json()
    crop_models = card["crop_recommendation"]["models"]
    assert crop_models["noise_robust_agrived"]["noisy"]["0.20"]["accuracy"] > (
        crop_models["clean_baseline"]["noisy"]["0.20"]["accuracy"]
    )

    headline = card["maize_disease"]["headline"]["field_shift_accuracy"]
    assert headline["agrived_proposed_normalised"] > headline["clean_baseline_raw"]
    assert len(card["limitations"]) >= 3


def test_static_frontend_and_docs(client: TestClient):
    page = client.get("/")
    assert page.status_code == 200
    assert "AgriVed" in page.text
    assert client.get("/api/openapi.json").status_code == 200
