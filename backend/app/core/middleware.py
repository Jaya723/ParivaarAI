"""HTTP middleware: request IDs, security headers, request size limits."""

from collections.abc import Callable

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse, Response

from app.core.config import get_settings
from app.core.context import get_request_id, set_request_id
from app.core.errors import ErrorCode

_REQUEST_ID_HEADER = "X-Request-ID"

_SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "strict-origin-when-cross-origin",
    "Permissions-Policy": "camera=(), microphone=(self), geolocation=()",
}


class RequestIdMiddleware(BaseHTTPMiddleware):
    """Assign/propagate a request ID and echo it on the response."""

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        rid = set_request_id(request.headers.get(_REQUEST_ID_HEADER))
        response = await call_next(request)
        response.headers[_REQUEST_ID_HEADER] = rid
        return response


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        response = await call_next(request)
        for key, value in _SECURITY_HEADERS.items():
            response.headers.setdefault(key, value)
        return response


class RequestSizeLimitMiddleware(BaseHTTPMiddleware):
    """Reject oversized requests early, before routing/parsing."""

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        limit = get_settings().max_request_bytes
        content_length = request.headers.get("content-length")
        if content_length is not None:
            try:
                if int(content_length) > limit:
                    return _too_large(limit)
            except ValueError:
                pass
        # Chunked bodies without Content-Length are bounded by the server/proxy;
        # document that Render/uvicorn applies its own limits.
        return await call_next(request)


def _too_large(limit: int) -> JSONResponse:
    body = {
        "error": {
            "code": ErrorCode.PAYLOAD_TOO_LARGE,
            "message": "That request is too large.",
            "request_id": get_request_id(),
        }
    }
    return JSONResponse(status_code=413, content=body)
