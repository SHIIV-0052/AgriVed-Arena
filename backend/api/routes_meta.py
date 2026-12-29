"""Metadata, catalogue and model-card endpoints."""

from __future__ import annotations

import time
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Request

from backend import __version__ as backend_version
from backend.config import (
    APP_DESCRIPTION,
    APP_NAME,
    APP_VERSION,
    CROP_FEATURE_BOUNDS,
    CROP_FEATURES,
    CROP_TOP_K_MAX,
    DEFAULT_LANGUAGE,
    IMAGE_FEATURE_VERSION,
    MAX_SENSOR_NOISE,
    SUPPORTED_LANGUAGES,
)
from backend.core import knowledge
from backend.core.crop_service import CropService
from backend.core.model_registry import registry
from backend.schemas import HealthResponse, SampleImage

router = APIRouter(tags=["metadata"])

SAMPLES_DIR = Path(__file__).resolve().parents[2] / "frontend" / "assets" / "samples"
START_TIME = time.time()

# Kept multilingual so the model card reads natively like the rest of the UI.
LIMITATIONS: list[dict[str, str]] = [
    {
        "en": "Advisories are decision support, not a substitute for a soil test or an extension officer's visit.",
        "hi": "सलाहें निर्णय सहायता हैं; ये मिट्टी जाँच या कृषि अधिकारी के दौरे का विकल्प नहीं हैं।",
        "ta": "ஆலோசனைகள் முடிவு ஆதரவு மட்டுமே; மண் பரிசோதனை அல்லது வேளாண் அதிகாரி வருகைக்கு மாற்று அல்ல.",
    },
    {
        "en": "The crop model is trained on a public 2 200-row agronomic dataset, so local soil series may shift the priors.",
        "hi": "फसल मॉडल सार्वजनिक 2 200 पंक्तियों के कृषि डेटासेट पर प्रशिक्षित है, इसलिए स्थानीय मिट्टी प्रकार प्राथमिकताएँ बदल सकते हैं।",
        "ta": "பயிர் மாதிரி பொது 2 200 வரிசை வேளாண் தரவில் பயிற்றுவிக்கப்பட்டது; எனவே உள்ளூர் மண் வகைகள் முன்னுரிமைகளை மாற்றலாம்.",
    },
    {
        "en": "Maize classification was validated on PlantVillage imagery with simulated field shift, not on a district-level field trial.",
        "hi": "मक्का वर्गीकरण PlantVillage चित्रों पर सिम्युलेटेड फील्ड-शिफ्ट के साथ जाँचा गया है, जिला-स्तरीय क्षेत्र परीक्षण पर नहीं।",
        "ta": "மக்காச்சோள வகைப்படுத்தல் PlantVillage படங்களில் உருவகப்படுத்தப்பட்ட கள மாற்றத்துடன் சரிபார்க்கப்பட்டது; மாவட்ட அளவிலான வயல் சோதனையில் அல்ல.",
    },
    {
        "en": "Pesticide dosages must always be confirmed against the current product label and local regulations.",
        "hi": "कीटनाशक की खुराक हमेशा वर्तमान उत्पाद लेबल और स्थानीय नियमों से पुष्टि करें।",
        "ta": "பூச்சிக்கொல்லி அளவுகளை எப்போதும் தற்போதைய தயாரிப்பு லேபிள் மற்றும் உள்ளூர் விதிமுறைகளுடன் உறுதிப்படுத்தவும்.",
    },
]


@router.get("/health", response_model=HealthResponse, summary="Service health")
def health() -> dict[str, Any]:
    """Liveness probe reporting which model artifacts are deployed."""
    return {
        "status": "ok",
        "version": APP_VERSION,
        "uptime_seconds": round(time.time() - START_TIME, 3),
        "models": registry.status(),
        "languages": list(SUPPORTED_LANGUAGES),
    }


@router.get("/app-info", summary="Application metadata and capability flags")
def app_info() -> dict[str, Any]:
    return {
        "name": APP_NAME,
        "description": APP_DESCRIPTION,
        "version": APP_VERSION,
        "backend_version": backend_version,
        "languages": list(SUPPORTED_LANGUAGES),
        "default_language": DEFAULT_LANGUAGE,
        "features": {
            "crop_recommendation": True,
            "maize_disease_classification": True,
            "domain_normalisation": True,
            "sensor_noise_simulation": {"max": MAX_SENSOR_NOISE},
            "top_k_max": CROP_TOP_K_MAX,
        },
        "feature_version": IMAGE_FEATURE_VERSION,
    }


@router.get("/crops", summary="All crops the recommender can return")
def crops() -> dict[str, Any]:
    return {
        "count": len(knowledge.CROP_INFO),
        "crops": [knowledge.crop_metadata(key) for key in sorted(knowledge.CROP_INFO)],
    }


@router.get("/diseases", summary="All maize disease classes")
def diseases() -> dict[str, Any]:
    return {
        "count": len(knowledge.DISEASE_INFO),
        "diseases": [knowledge.disease_metadata(key) for key in sorted(knowledge.DISEASE_INFO)],
    }


@router.get("/crop-fields", summary="Input fields, bounds and dataset averages")
def crop_fields() -> dict[str, Any]:
    bounds = {
        name: {
            "min": CROP_FEATURE_BOUNDS[name][0],
            "max": CROP_FEATURE_BOUNDS[name][1],
        }
        for name in CROP_FEATURES
    }
    try:
        fields = CropService().field_catalogue()
    except Exception:  # pragma: no cover - model not trained yet
        fields = [
            {
                "name": name,
                "label": knowledge.FEATURE_LABELS[name],
                "unit": knowledge.FEATURE_UNITS[name],
                "mean": None,
                "std": None,
            }
            for name in CROP_FEATURES
        ]
    for field in fields:
        field.update(bounds[field["name"]])
    return {"fields": fields}


@router.get("/model-card", summary="Measured robustness benchmarks")
def model_card() -> dict[str, Any]:
    metrics = registry.metrics
    return {
        "schema_version": metrics.get("schema_version"),
        "crop_recommendation": metrics.get("crop_recommendation", {}),
        "maize_disease": metrics.get("maize_disease", {}),
        "limitations": LIMITATIONS,
    }


@router.get("/samples", response_model=list[SampleImage], summary="Demo leaf images")
def samples() -> list[dict[str, Any]]:
    """List the bundled demonstration images (one folder per class)."""
    if not SAMPLES_DIR.is_dir():
        return []

    items: list[dict[str, Any]] = []
    for path in sorted(SAMPLES_DIR.glob("*.jpg")):
        disease_key = path.stem.rsplit("_", 1)[0]
        if disease_key not in knowledge.DISEASE_INFO:
            continue
        items.append(
            {
                "id": path.stem,
                "label": disease_key,
                "names": knowledge.DISEASE_INFO[disease_key]["names"],
                "url": f"/assets/samples/{path.name}",
            }
        )
    return items


@router.get("/request-echo", include_in_schema=False)
def request_echo(request: Request) -> dict[str, str]:
    """Small diagnostic helper used by the frontend status bar."""
    return {"client": request.client.host if request.client else "unknown"}
