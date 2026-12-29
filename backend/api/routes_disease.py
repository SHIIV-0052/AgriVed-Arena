"""Maize leaf disease classification endpoints."""

from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter, File, Form, UploadFile

from backend.config import ALLOWED_IMAGE_TYPES, MAX_UPLOAD_BYTES
from backend.core.disease_service import DiseaseService
from backend.schemas import DiseaseClassifyResponse
from backend.utils.errors import InvalidImageError, NotFoundError
from backend.utils.logging import get_logger

LOGGER = get_logger(__name__)
router = APIRouter(prefix="/disease", tags=["maize disease"])
service = DiseaseService()

SAMPLES_DIR = Path(__file__).resolve().parents[2] / "frontend" / "assets" / "samples"


@router.post(
    "/classify",
    response_model=DiseaseClassifyResponse,
    summary="Classify a maize leaf photo",
)
async def classify(
    file: UploadFile = File(..., description="Leaf photo (JPEG/PNG/WebP, max 8 MB)"),
    mode: str = Form(
        "normalised",
        description="Pre-processing regime used for the headline prediction.",
    ),
) -> dict:
    """Classify rust / gray leaf spot / northern leaf blight / healthy.

    Both the raw and the domain-normalised prediction are returned so the
    cross-domain behaviour is visible to the user.
    """
    if mode not in {"normalised", "raw"}:
        raise InvalidImageError("mode must be either 'normalised' or 'raw'.")

    payload = await file.read()
    if len(payload) > MAX_UPLOAD_BYTES:
        raise InvalidImageError(f"Image is larger than {MAX_UPLOAD_BYTES // (1024 * 1024)} MB.")
    if file.content_type and file.content_type not in ALLOWED_IMAGE_TYPES:
        LOGGER.warning("Unexpected content type %s; attempting decode anyway.", file.content_type)

    result = service.classify(payload, primary_mode=mode)
    LOGGER.info(
        "disease prediction=%s confidence=%.3f mode=%s",
        result["prediction"]["key"],
        result["prediction"]["probability"],
        mode,
    )
    return result


@router.post(
    "/classify-sample/{sample_id}",
    response_model=DiseaseClassifyResponse,
    summary="Classify one of the bundled demo images",
)
def classify_sample(sample_id: str) -> dict:
    if not sample_id.replace("_", "").isalnum():
        raise InvalidImageError("Invalid sample id.")
    matches = list(SAMPLES_DIR.glob(f"{sample_id}.jpg"))
    if not matches:
        raise NotFoundError(f"No bundled sample named {sample_id!r}.")
    return service.classify(matches[0].read_bytes())
