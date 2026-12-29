"""FastAPI application factory for AgriVed.

Layout
------
* ``/api/...``   -- JSON API (documented at ``/api/docs``)
* ``/``          -- the single-page multilingual frontend

The frontend is served from the same origin as the API, which removes CORS and
mixed-content problems on village-level deployments where the whole stack runs
on one district server.
"""

from __future__ import annotations

import time
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from backend.api import routes_crop, routes_disease, routes_meta
from backend.config import APP_DESCRIPTION, APP_NAME, APP_VERSION, CORS_ORIGINS, FRONTEND_DIR
from backend.core.model_registry import registry
from backend.utils.errors import AgriVedError
from backend.utils.logging import configure_logging, get_logger

LOGGER = get_logger(__name__)
API_PREFIX = "/api"


@asynccontextmanager
async def lifespan(_: FastAPI):
    """Warm up model artifacts so the first user request is fast."""
    configure_logging()
    LOGGER.info("Starting %s v%s", APP_NAME, APP_VERSION)
    report = registry.warm_up()
    LOGGER.info("Model warm-up: %s", report)
    yield
    LOGGER.info("Shutting down %s", APP_NAME)


def create_app() -> FastAPI:
    app = FastAPI(
        title=f"{APP_NAME} API",
        description=APP_DESCRIPTION,
        version=APP_VERSION,
        lifespan=lifespan,
        docs_url=f"{API_PREFIX}/docs",
        redoc_url=f"{API_PREFIX}/redoc",
        openapi_url=f"{API_PREFIX}/openapi.json",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=CORS_ORIGINS or ["*"],
        allow_credentials=False,
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["*"],
    )

    @app.middleware("http")
    async def add_process_time_header(request: Request, call_next):
        started = time.perf_counter()
        response = await call_next(request)
        elapsed_ms = (time.perf_counter() - started) * 1000.0
        response.headers["X-Process-Time-ms"] = f"{elapsed_ms:.1f}"
        if elapsed_ms > 1500:
            LOGGER.warning(
                "Slow request %s %s (%.0f ms)", request.method, request.url.path, elapsed_ms
            )
        return response

    # -- error handling ----------------------------------------------------
    @app.exception_handler(AgriVedError)
    async def handle_domain_error(_: Request, exc: AgriVedError) -> JSONResponse:
        LOGGER.warning("%s: %s", exc.code, exc.message)
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "error": {
                    "code": exc.code,
                    "message": exc.message,
                    "details": jsonable_encoder(exc.details),
                }
            },
        )

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(_: Request, exc: RequestValidationError) -> JSONResponse:
        return JSONResponse(
            status_code=422,
            content={
                "error": {
                    "code": "validation_error",
                    "message": "One or more input values are outside the accepted range.",
                    "details": jsonable_encoder(exc.errors()),
                }
            },
        )

    @app.exception_handler(Exception)
    async def handle_unexpected_error(request: Request, exc: Exception) -> JSONResponse:
        LOGGER.exception("Unhandled error on %s: %s", request.url.path, exc)
        return JSONResponse(
            status_code=500,
            content={
                "error": {
                    "code": "internal_error",
                    "message": "Unexpected server error. Please retry or contact support.",
                }
            },
        )

    # -- routes ------------------------------------------------------------
    app.include_router(routes_meta.router, prefix=API_PREFIX)
    app.include_router(routes_crop.router, prefix=API_PREFIX)
    app.include_router(routes_disease.router, prefix=API_PREFIX)

    # -- static frontend (mounted last so the API keeps precedence) --------
    if FRONTEND_DIR.is_dir():
        app.mount("/", StaticFiles(directory=str(FRONTEND_DIR), html=True), name="frontend")
    else:  # pragma: no cover - defensive
        LOGGER.error("Frontend directory not found at %s", FRONTEND_DIR)

    return app


app = create_app()
