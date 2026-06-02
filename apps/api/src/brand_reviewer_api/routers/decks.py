from __future__ import annotations

import hmac
import os
import uuid
from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, Depends, File, HTTPException, Request, UploadFile

from brand_reviewer_api.schemas import DeckAnalysis, Envelope, Meta, SlideAnalysis, SlideThumbnail
from brand_reviewer_api.services.pptx_parser import PptxParseError, parse_deck
from brand_reviewer_api.services.rules import analyze_deck
from brand_reviewer_api.services.thumbnail_renderer import render_slide_thumbnails
from brand_reviewer_api.services.workdir import deck_workdir
from brand_reviewer_api.utils import now_utc, request_id_from

router = APIRouter(prefix="/decks", tags=["decks"])

PPTX_MIME_TYPES = {
    "application/vnd.openxmlformats-officedocument.presentationml.presentation",
    "application/octet-stream",
}


def _clean_filename(filename: str) -> str:
    return Path(filename).name or "uploaded.pptx"


def require_proxy_secret(request: Request) -> None:
    expected_secret = os.environ.get("BRAND_REVIEWER_PROXY_SHARED_SECRET", "").strip()
    if not expected_secret:
        return

    provided_secret = request.headers.get("x-brand-reviewer-proxy-secret", "")
    if not hmac.compare_digest(provided_secret, expected_secret):
        raise HTTPException(
            status_code=401,
            detail={
                "code": "proxy_secret_required",
                "message": "Authorized proxy access is required.",
                "details": [{"field": "x-brand-reviewer-proxy-secret", "reason": "missing_or_invalid"}],
                "retryable": False,
            },
        )


def _invalid_pptx(code: str, message: str, field: str, reason: str) -> HTTPException:
    return HTTPException(
        status_code=422,
        detail={
            "code": code,
            "message": message,
            "details": [{"field": field, "reason": reason}],
            "retryable": False,
        },
    )


@router.post("", response_model=Envelope[DeckAnalysis], status_code=201)
def upload_deck(
    request: Request,
    _proxy_guard: Annotated[None, Depends(require_proxy_secret)],
    file: Annotated[UploadFile, File()],
) -> Envelope[DeckAnalysis]:
    original_name = file.filename or "uploaded.pptx"
    if file.content_type not in PPTX_MIME_TYPES and not original_name.lower().endswith(".pptx"):
        raise _invalid_pptx(
            "expected_a_pptx_file",
            "Expected a PPTX file.",
            "file",
            "unsupported_file_type",
        )

    deck_id = f"deck_{uuid.uuid4().hex}"
    cleaned_name = _clean_filename(original_name)
    request_id = request_id_from(request)

    content = file.file.read()
    file_size_bytes = len(content)

    with deck_workdir(deck_id) as workdir:
        target = workdir / cleaned_name
        target.write_bytes(content)
        try:
            parsed = parse_deck(target)
        except PptxParseError as exc:
            code = str(exc)
            if code == "file_is_not_a_zip_archive":
                raise _invalid_pptx(
                    code,
                    "Expected a PPTX zip archive.",
                    "file",
                    "not_a_zip_archive",
                ) from exc
            raise _invalid_pptx(
                code,
                "The file could not be parsed as a PPTX deck.",
                "file",
                "parse_failed",
            ) from exc
        parsed_analysis = DeckAnalysis(
            deck_id=deck_id,
            original_filename=cleaned_name,
            uploaded_at=now_utc(),
            file_size_bytes=file_size_bytes,
            slide_count=parsed.slide_count,
            analysis_status="parsed",
            slides=parsed.slides,
            findings=[],
        )
        analyzed = analyze_deck(parsed_analysis)
        analyzed_slides = _slides_with_thumbnails(
            analyzed.slides,
            render_slide_thumbnails(target, analyzed.slides, workdir),
        )
        analyzed = analyzed.model_copy(update={"slides": analyzed_slides})

    return Envelope[DeckAnalysis](
        data=analyzed,
        error=None,
        meta=Meta(request_id=request_id, timestamp=now_utc()),
    )


def _slides_with_thumbnails(
    slides: list[SlideAnalysis],
    thumbnails: list[SlideThumbnail],
) -> list[SlideAnalysis]:
    merged: list[SlideAnalysis] = []
    for slide_index, slide in enumerate(slides):
        thumbnail = (
            thumbnails[slide_index]
            if slide_index < len(thumbnails)
            else SlideThumbnail(status="failed", error_code="thumbnail_result_missing")
        )
        merged.append(slide.model_copy(update={"thumbnail": thumbnail}))
    return merged
