"""Centralised error types and FastAPI exception handlers.

Every error response uses the uniform envelope:
    {"error": {"code": str, "message": str, "request_id": str, "fields": {...}?}}

`message` is always a safe, user-facing string — never a stack trace,
SQL error, provider payload, or secret.
"""

import logging
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.core.context import get_request_id

logger = logging.getLogger("parivaar.api")

# Stable internal error codes (superset of LLD §15.1 taxonomy).
class ErrorCode:
    AUTH_REQUIRED = "AUTH_REQUIRED"
    AUTH_INVALID = "AUTH_INVALID"
    VALIDATION_ERROR = "VALIDATION_ERROR"
    NOT_FOUND = "NOT_FOUND"
    DUPLICATE_POSSIBLE = "DUPLICATE_POSSIBLE"
    FORBIDDEN = "FORBIDDEN"
    AI_TIMEOUT = "AI_TIMEOUT"
    AI_RATE_LIMIT = "AI_RATE_LIMIT"
    AI_INVALID_OUTPUT = "AI_INVALID_OUTPUT"
    DB_UNAVAILABLE = "DB_UNAVAILABLE"
    AUDIO_INVALID = "AUDIO_INVALID"
    QUOTA_EXCEEDED = "QUOTA_EXCEEDED"
    PAYLOAD_TOO_LARGE = "PAYLOAD_TOO_LARGE"
    RATE_LIMITED = "RATE_LIMITED"
    INTERNAL_ERROR = "INTERNAL_ERROR"


# HTTP status -> default error code for framework-raised HTTPExceptions.
_HTTP_CODE_MAP = {
    400: "VALIDATION_ERROR",
    401: ErrorCode.AUTH_REQUIRED,
    403: ErrorCode.FORBIDDEN,
    404: ErrorCode.NOT_FOUND,
    405: "METHOD_NOT_ALLOWED",
    409: "CONFLICT",
    413: ErrorCode.PAYLOAD_TOO_LARGE,
    422: ErrorCode.VALIDATION_ERROR,
    429: ErrorCode.RATE_LIMITED,
}

_USER_MESSAGES = {
    401: "Please sign in to continue.",
    403: "You don't have permission to do that.",
    404: "We couldn't find that item.",
    405: "That action isn't supported.",
    409: "That conflicts with an existing item.",
    413: "That request is too large.",
    422: "Check the highlighted fields and try again.",
    429: "Too many requests. Please wait a moment and try again.",
    500: "Something went wrong. Please try again.",
    503: "A service is temporarily unavailable. Please try again.",
}


class AppError(Exception):
    """Business/application error rendered through the standard envelope."""

    def __init__(
        self,
        status_code: int,
        code: str,
        message: str,
        *,
        fields: dict[str, str] | None = None,
        headers: dict[str, str] | None = None,
    ) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.code = code
        self.message = message
        self.fields = fields
        self.headers = headers


def _envelope(code: str, message: str, fields: dict[str, str] | None = None) -> dict[str, Any]:
    error: dict[str, Any] = {
        "code": code,
        "message": message,
        "request_id": get_request_id(),
    }
    if fields:
        error["fields"] = fields
    return {"error": error}


def _respond(status_code: int, code: str, message: str, fields=None, headers=None) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content=_envelope(code, message, fields),
        headers=headers,
    )


async def app_error_handler(_request: Request, exc: AppError) -> JSONResponse:
    return _respond(exc.status_code, exc.code, exc.message, exc.fields, exc.headers)


async def http_exception_handler(_request: Request, exc: StarletteHTTPException) -> JSONResponse:
    status = exc.status_code
    code = _HTTP_CODE_MAP.get(status, "REQUEST_ERROR" if status < 500 else "INTERNAL_ERROR")
    # Prefer our stable user-safe message over arbitrary detail strings.
    message = _USER_MESSAGES.get(status) or (exc.detail if isinstance(exc.detail, str) else None) or _USER_MESSAGES[500]
    return _respond(status, code, message, headers=getattr(exc, "headers", None))


async def validation_exception_handler(_request: Request, exc: RequestValidationError) -> JSONResponse:
    fields: dict[str, str] = {}
    for err in exc.errors():
        loc = err.get("loc", ())
        # Skip the leading 'body'/'query'/'path' segment for readability.
        key = ".".join(str(p) for p in loc[1:]) or "body"
        fields[key] = err.get("msg", "Invalid value")
    return _respond(422, ErrorCode.VALIDATION_ERROR, _USER_MESSAGES[422], fields=fields)


async def unhandled_exception_handler(_request: Request, exc: Exception) -> JSONResponse:
    logger.exception(
        "unhandled_exception",
        extra={"error_type": type(exc).__name__},
    )
    return _respond(500, ErrorCode.INTERNAL_ERROR, _USER_MESSAGES[500])


def register_exception_handlers(app: FastAPI) -> None:
    app.add_exception_handler(AppError, app_error_handler)
    app.add_exception_handler(StarletteHTTPException, http_exception_handler)
    app.add_exception_handler(RequestValidationError, validation_exception_handler)
    app.add_exception_handler(Exception, unhandled_exception_handler)
