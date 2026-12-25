"""Per-request context propagated across layers without parameter threading."""

from contextvars import ContextVar
from uuid import UUID, uuid4

request_id_var: ContextVar[str] = ContextVar("request_id", default="")
user_id_var: ContextVar[str] = ContextVar("user_id", default="")


def new_request_id() -> str:
    return str(uuid4())


def get_request_id() -> str:
    rid = request_id_var.get()
    if not rid:
        rid = new_request_id()
        request_id_var.set(rid)
    return rid


def set_request_id(request_id: str | UUID | None) -> str:
    rid = str(request_id) if request_id else new_request_id()
    request_id_var.set(rid)
    return rid


def get_user_id() -> str:
    """JWT-derived user id for the current request (empty outside requests)."""
    return user_id_var.get()


def set_user_id(user_id: str | UUID | None) -> None:
    user_id_var.set(str(user_id) if user_id else "")
