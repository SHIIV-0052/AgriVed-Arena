"""Shared pytest fixtures."""

from __future__ import annotations

import io
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from PIL import Image

from backend.app import create_app

SAMPLES_DIR = Path(__file__).resolve().parents[1] / "frontend" / "assets" / "samples"


@pytest.fixture(scope="session")
def client() -> TestClient:
    """Session-scoped test client so models are loaded only once."""
    with TestClient(create_app()) as test_client:
        yield test_client


@pytest.fixture(scope="session")
def leaf_sample_path() -> Path:
    path = SAMPLES_DIR / "northern_leaf_blight_1.jpg"
    if not path.exists():
        pytest.skip("Bundled demo images are missing; run `python -m ml.make_samples`.")
    return path


@pytest.fixture(scope="session")
def leaf_sample_bytes(leaf_sample_path: Path) -> bytes:
    return leaf_sample_path.read_bytes()


@pytest.fixture(scope="session")
def synthetic_leaf_png() -> bytes:
    """A generated foliage-like image, used when no dataset is available."""
    image = Image.new("RGB", (256, 256), (48, 122, 46))
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()
