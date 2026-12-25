"""Structured JSON logging.

Privacy rule (LLD §16.3/§17): logs must never contain prompts, transcripts,
memory/chat content, tokens or secrets. Callers are responsible for logging
IDs, timings, model names and error codes only.
"""

import json
import logging
import sys
from datetime import UTC, datetime

from app.core.context import get_request_id, get_user_id


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "timestamp": datetime.now(UTC).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "request_id": get_request_id() or getattr(record, "request_id", None),
        }
        user_hash = get_user_id()
        if user_hash:
            # Only a request-scoped opaque id placeholder; services should log
            # the HMAC hash (see application_logs), not raw ids, in persisted logs.
            payload["user_id_present"] = True
        for key in ("component", "operation", "status", "duration_ms", "error_code", "error_type", "model"):
            value = getattr(record, key, None)
            if value is not None:
                payload[key] = value
        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)
        return json.dumps(payload, default=str)


def setup_logging(level: str = "INFO") -> None:
    root = logging.getLogger()
    # Avoid duplicate handlers on repeated calls (e.g. TestClient reloads).
    if not any(isinstance(h.formatter, JsonFormatter) for h in root.handlers):
        handler = logging.StreamHandler(sys.stdout)
        handler.setFormatter(JsonFormatter())
        root.addHandler(handler)
    root.setLevel(getattr(logging, level.upper(), logging.INFO))

    # Quiet noisy third-party loggers.
    for name in ("uvicorn.access", "httpx", "httpcore"):
        logging.getLogger(name).setLevel(logging.WARNING)
