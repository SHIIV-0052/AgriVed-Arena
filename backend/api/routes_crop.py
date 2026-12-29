"""Crop recommendation endpoint."""

from __future__ import annotations

from fastapi import APIRouter

from backend.core.crop_service import CropService
from backend.schemas import CropRecommendRequest, CropRecommendResponse
from backend.utils.logging import get_logger

LOGGER = get_logger(__name__)
router = APIRouter(prefix="/crop", tags=["crop recommendation"])
service = CropService()


@router.post(
    "/recommend",
    response_model=CropRecommendResponse,
    summary="Recommend crops from soil and climate readings",
)
def recommend(payload: CropRecommendRequest) -> dict:
    """Rank crops for the given N-P-K / climate context.

    Set ``sensor_noise`` above zero to inject reproducible probe noise and see
    how the recommendation survives degraded measurements.
    """
    result = service.recommend(payload)
    LOGGER.info(
        "crop recommendation top=%s confidence=%.3f noise=%.2f",
        result["prediction"]["key"],
        result["diagnostics"]["confidence"],
        payload.sensor_noise,
    )
    return result
