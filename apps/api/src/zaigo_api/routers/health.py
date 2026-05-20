from __future__ import annotations

from fastapi import APIRouter, Request

from zaigo_api.schemas import Envelope, HealthData, Meta
from zaigo_api.utils import now_utc, request_id_from

router = APIRouter(tags=["health"])


@router.get("/health", response_model=Envelope[HealthData])
def health(request: Request) -> Envelope[HealthData]:
    request_id = request_id_from(request)
    return Envelope[HealthData](
        data=HealthData(status="ok", service="zaigo-api", version="0.1.0"),
        error=None,
        meta=Meta(request_id=request_id, timestamp=now_utc()),
    )
