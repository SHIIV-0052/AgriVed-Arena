"""Pydantic request/response contracts for the AgriVed API."""

from __future__ import annotations

from typing import Annotated, Any

from pydantic import BaseModel, ConfigDict, Field

from backend.config import (
    CROP_FEATURE_BOUNDS,
    CROP_TOP_K_DEFAULT,
    CROP_TOP_K_MAX,
    MAX_SENSOR_NOISE,
)


def _bounded(feature: str) -> Any:
    low, high = CROP_FEATURE_BOUNDS[feature]
    return Annotated[float, Field(ge=low, le=high)]


class CropFeatures(BaseModel):
    """Raw field measurements feeding the crop recommender."""

    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={
            "example": {
                "N": 90,
                "P": 42,
                "K": 43,
                "temperature": 24.5,
                "humidity": 82,
                "ph": 6.5,
                "rainfall": 202.9,
            }
        },
    )

    N: _bounded("N") = Field(description="Soil nitrogen (kg/ha)")
    P: _bounded("P") = Field(description="Soil phosphorus (kg/ha)")
    K: _bounded("K") = Field(description="Soil potassium (kg/ha)")
    temperature: _bounded("temperature") = Field(description="Mean temperature (°C)")
    humidity: _bounded("humidity") = Field(description="Relative humidity (%)")
    ph: _bounded("ph") = Field(description="Soil pH (1-14 scale)")
    rainfall: _bounded("rainfall") = Field(description="Seasonal rainfall (mm)")


class CropRecommendRequest(CropFeatures):
    """Crop recommendation query with an optional probe-noise simulation."""

    top_k: int = Field(
        default=CROP_TOP_K_DEFAULT,
        ge=1,
        le=CROP_TOP_K_MAX,
        description="How many ranked crops to return.",
    )
    sensor_noise: float = Field(
        default=0.0,
        ge=0.0,
        le=MAX_SENSOR_NOISE,
        description=(
            "Simulated probe noise as a fraction of each feature's standard "
            "deviation. Used to demonstrate noise robustness."
        ),
    )
    seed: int | None = Field(
        default=None,
        ge=0,
        le=2**31 - 1,
        description="Optional RNG seed so a noisy query can be reproduced.",
    )


class Advisory(BaseModel):
    """One multilingual agronomic advisory."""

    id: str
    level: str = Field(description="One of: info, caution, warning")
    message: dict[str, str] = Field(description="Translations keyed by language code")


class CropCandidate(BaseModel):
    key: str
    name: str = Field(description="Resolved English name for convenience")
    names: dict[str, str] = Field(description="Translations keyed by language code")
    scientific: str | None = None
    probability: float
    rank: int


class ExplanationItem(BaseModel):
    feature: str
    label: dict[str, str] = Field(description="Translations keyed by language code")
    value: float
    unit: str
    typical: float
    deviation: float = Field(description="Z-score against the predicted crop's training mean")
    direction: str = Field(description="'above' or 'below'")


class CropRecommendResponse(BaseModel):
    prediction: CropCandidate
    ranking: list[CropCandidate]
    explanation: list[ExplanationItem]
    advisories: list[Advisory]
    profile: dict[str, Any] = Field(description="Typical feature ranges of the top crop")
    diagnostics: dict[str, Any]
    model: dict[str, Any]


class DiseaseCandidate(BaseModel):
    key: str
    name: str
    names: dict[str, str]
    pathogen: str | None = None
    probability: float


class ModeResult(BaseModel):
    mode: str = Field(description="'raw' or 'normalised' pre-processing")
    predicted: str
    confidence: float
    probabilities: list[DiseaseCandidate]


class DiseaseClassifyResponse(BaseModel):
    prediction: DiseaseCandidate
    candidates: list[DiseaseCandidate]
    symptoms: dict[str, str]
    management: dict[str, str]
    severity: dict[str, Any]
    leaf_statistics: dict[str, float]
    cross_domain: dict[str, Any] = Field(
        description="Per-mode predictions plus the measured domain-gap accuracy table"
    )
    advisories: list[Advisory]
    model: dict[str, Any]


class SampleImage(BaseModel):
    id: str
    label: str
    names: dict[str, str]
    url: str


class HealthResponse(BaseModel):
    status: str
    version: str
    uptime_seconds: float
    models: dict[str, Any]
    languages: list[str]
