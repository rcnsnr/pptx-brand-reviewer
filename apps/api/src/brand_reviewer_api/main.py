from __future__ import annotations

from collections.abc import Awaitable, Callable
from typing import Any, cast

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, Response

from brand_reviewer_api.routers.decks import router as decks_router
from brand_reviewer_api.routers.health import router as health_router
from brand_reviewer_api.schemas import APIError, APIErrorDetail, Envelope, Meta
from brand_reviewer_api.utils import now_utc, request_id_from

APP_VERSION = "0.1.0"

app = FastAPI(
    title="PPTX Brand Reviewer API",
    version=APP_VERSION,
    openapi_version="3.1.0",
)

app.include_router(health_router)
app.include_router(decks_router)


@app.middleware("http")
async def inject_request_id(
    request: Request, call_next: Callable[[Request], Awaitable[Response]]
) -> Response:
    request_id_from(request)
    response = await call_next(request)
    response.headers["x-request-id"] = request_id_from(request)
    return response


def _meta(request: Request) -> Meta:
    return Meta(request_id=request_id_from(request), timestamp=now_utc())


@app.exception_handler(RequestValidationError)
async def validation_error_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
    details = [
        APIErrorDetail(field=".".join(str(part) for part in error["loc"]), reason=error["msg"])
        for error in exc.errors()
    ]
    payload = Envelope[dict[str, Any]](
        data=None,
        error=APIError(
            code="validation_failed",
            message="One or more fields are invalid.",
            details=details,
            retryable=False,
        ),
        meta=_meta(request),
    )
    return JSONResponse(status_code=422, content=payload.model_dump(mode="json"))


@app.exception_handler(HTTPException)
async def http_error_handler(request: Request, exc: HTTPException) -> JSONResponse:
    detail = cast(object, exc.detail)
    if isinstance(detail, dict):
        code = str(detail.get("code", "bad_request"))
        message = str(detail.get("message", "Request failed."))
        raw_details = detail.get("details", [])
        details: list[APIErrorDetail] = [
            APIErrorDetail(
                field=str(item.get("field", "unknown")),
                reason=str(item.get("reason", "unknown")),
            )
            for item in raw_details
            if isinstance(item, dict)
        ]
        retryable = bool(detail.get("retryable", False))
    else:
        code = "bad_request"
        message = str(detail)
        details = []
        retryable = False

    payload = Envelope[dict[str, Any]](
        data=None,
        error=APIError(code=code, message=message, details=details, retryable=retryable),
        meta=_meta(request),
    )
    return JSONResponse(status_code=exc.status_code, content=payload.model_dump(mode="json"))


@app.exception_handler(Exception)
async def unhandled_error_handler(request: Request, exc: Exception) -> JSONResponse:
    payload = Envelope[dict[str, Any]](
        data=None,
        error=APIError(
            code="internal_server_error",
            message="Unexpected server error.",
            details=[],
            retryable=True,
        ),
        meta=_meta(request),
    )
    return JSONResponse(status_code=500, content=payload.model_dump(mode="json"))
