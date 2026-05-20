from __future__ import annotations

from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from fastapi import Request


def now_utc() -> datetime:
    return datetime.now(timezone.utc)


def request_id_from(request: Request) -> str:
    existing = getattr(request.state, "request_id", None)
    if isinstance(existing, str) and existing:
        return existing
    request_id = request.headers.get("x-request-id") or f"req_{uuid4().hex[:12]}"
    request.state.request_id = request_id
    return request_id


def envelope_meta(request_id: str) -> dict[str, Any]:
    return {"request_id": request_id, "timestamp": now_utc()}
