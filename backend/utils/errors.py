"""Domain-specific exceptions mapped to HTTP responses by the API layer."""

from __future__ import annotations


class AgriVedError(Exception):
    """Base class for recoverable application errors."""

    status_code = 400
    code = "agrived_error"

    def __init__(self, message: str, *, details: dict | None = None) -> None:
        super().__init__(message)
        self.message = message
        self.details = details or {}


class ModelNotReadyError(AgriVedError):
    status_code = 503
    code = "model_not_ready"


class InvalidImageError(AgriVedError):
    status_code = 422
    code = "invalid_image"


class InvalidPayloadError(AgriVedError):
    status_code = 422
    code = "invalid_payload"


class NotFoundError(AgriVedError):
    status_code = 404
    code = "not_found"
