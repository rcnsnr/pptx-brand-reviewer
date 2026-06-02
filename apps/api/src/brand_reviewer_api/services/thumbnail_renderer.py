from __future__ import annotations

import base64
import os
import re
import shutil
import subprocess
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from threading import Lock

from brand_reviewer_api.schemas import SlideAnalysis, SlideThumbnail

OFFICE_BINARIES = ("soffice", "libreoffice")
PDF_RENDERER_BINARY = "pdftoppm"
PROBE_TIMEOUT_SECONDS = 3
PDF_RENDERER_VERSION_ARGS = ("-v",)
MAX_RENDERED_SLIDES = 12
PDF_RENDER_TIMEOUT_SECONDS = 60
PNG_RENDER_TIMEOUT_SECONDS = 15
MAX_PDF_BYTES = 20 * 1024 * 1024
MAX_PNG_BYTES = 350 * 1024
MAX_TOTAL_DATA_URL_BYTES = 2 * 1024 * 1024
PNG_DPI = 96
PNG_WIDTH_CAP = 960
PNG_CONTENT_TYPE = "image/png"
_PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
PDF_RENDER_TIMEOUT_ENV = "BRAND_REVIEWER_PDF_RENDER_TIMEOUT_SECONDS"
PNG_RENDER_TIMEOUT_ENV = "BRAND_REVIEWER_PNG_RENDER_TIMEOUT_SECONDS"
MAX_RENDERED_SLIDES_ENV = "BRAND_REVIEWER_MAX_RENDERED_SLIDES"
MAX_TOTAL_DATA_URL_BYTES_ENV = "BRAND_REVIEWER_MAX_TOTAL_THUMBNAIL_DATA_URL_BYTES"
MAX_PNG_BYTES_ENV = "BRAND_REVIEWER_MAX_PNG_BYTES_PER_SLIDE"


@dataclass(frozen=True)
class RendererCapability:
    available: bool
    binary_path: str | None = None
    pdf_renderer_path: str | None = None
    version: str | None = None
    error_code: str | None = None


@dataclass(frozen=True)
class _CommandResult:
    timed_out: bool = False
    failed: bool = False


@dataclass(frozen=True)
class _PdfRenderResult:
    pdf_path: Path | None = None
    error_code: str | None = None


@dataclass(frozen=True)
class _PngRenderResult:
    png_paths_by_slide: dict[int, Path] | None = None
    error_code: str | None = None


@dataclass(frozen=True)
class _PngDimensions:
    width_px: int
    height_px: int


@dataclass(frozen=True)
class ThumbnailRenderConfig:
    pdf_render_timeout_seconds: int = PDF_RENDER_TIMEOUT_SECONDS
    png_render_timeout_seconds: int = PNG_RENDER_TIMEOUT_SECONDS
    max_rendered_slides: int = MAX_RENDERED_SLIDES
    max_png_bytes: int = MAX_PNG_BYTES
    max_total_data_url_bytes: int = MAX_TOTAL_DATA_URL_BYTES


_renderer_capability_cache: RendererCapability | None = None
_renderer_capability_lock = Lock()


class ThumbnailRenderer:
    """Capability-aware thumbnail renderer facade.

    Slice 4B2b renders bounded reviewer thumbnails when LibreOffice and poppler
    are available. Rendering remains best-effort: failures return a controlled
    thumbnail contract and never fail deck upload or deterministic rules.
    """

    def probe(self) -> RendererCapability:
        return cached_renderer_capability()

    def render(
        self,
        deck_path: Path,
        slides: Sequence[SlideAnalysis],
        workdir: Path,
    ) -> list[SlideThumbnail]:
        capability = self.probe()
        if not capability.available:
            return [_thumbnail_unavailable(capability.error_code) for _slide in slides]

        config = thumbnail_render_config()
        render_count = min(len(slides), config.max_rendered_slides)
        thumbnails = [_thumbnail_unavailable("render_slide_limit_exceeded") for _slide in slides]
        if render_count == 0:
            return thumbnails

        if capability.binary_path is None or capability.pdf_renderer_path is None:
            return [_thumbnail_unavailable("render_capability_unavailable") for _slide in slides]

        render_dir = workdir / "render"
        profile_dir = render_dir / "lo-profile"
        pdf_dir = render_dir / "pdf"
        png_dir = render_dir / "png"
        profile_dir.mkdir(parents=True, exist_ok=True)
        pdf_dir.mkdir(parents=True, exist_ok=True)
        png_dir.mkdir(parents=True, exist_ok=True)

        pdf_result = _render_pdf(
            office_binary_path=capability.binary_path,
            deck_path=deck_path,
            profile_dir=profile_dir,
            pdf_dir=pdf_dir,
            timeout_seconds=config.pdf_render_timeout_seconds,
        )
        if pdf_result.error_code is not None or pdf_result.pdf_path is None:
            return _apply_render_failure(thumbnails, render_count, pdf_result.error_code)

        png_result = _render_pngs(
            pdf_renderer_path=capability.pdf_renderer_path,
            pdf_path=pdf_result.pdf_path,
            png_dir=png_dir,
            slide_count=render_count,
            timeout_seconds=config.png_render_timeout_seconds,
        )
        if png_result.error_code is not None or png_result.png_paths_by_slide is None:
            return _apply_render_failure(thumbnails, render_count, png_result.error_code)

        total_data_url_bytes = 0
        for slide_index in _thumbnail_assignment_order(slides, render_count):
            slide_number = slide_index + 1
            png_path = png_result.png_paths_by_slide.get(slide_number)
            if png_path is None:
                thumbnails[slide_index] = _thumbnail_failed("png_output_missing")
                continue

            thumbnail = _thumbnail_from_png(png_path, max_png_bytes=config.max_png_bytes)
            if thumbnail.status != "rendered" or thumbnail.data_url is None:
                thumbnails[slide_index] = thumbnail
                continue

            next_total = total_data_url_bytes + len(thumbnail.data_url.encode("utf-8"))
            if next_total > config.max_total_data_url_bytes:
                thumbnails[slide_index] = _thumbnail_unavailable(
                    "thumbnail_payload_budget_exceeded"
                )
                continue

            total_data_url_bytes = next_total
            thumbnails[slide_index] = thumbnail

        return thumbnails


def thumbnail_render_config() -> ThumbnailRenderConfig:
    return ThumbnailRenderConfig(
        pdf_render_timeout_seconds=_positive_int_env(
            PDF_RENDER_TIMEOUT_ENV, PDF_RENDER_TIMEOUT_SECONDS
        ),
        png_render_timeout_seconds=_positive_int_env(
            PNG_RENDER_TIMEOUT_ENV, PNG_RENDER_TIMEOUT_SECONDS
        ),
        max_rendered_slides=_positive_int_env(MAX_RENDERED_SLIDES_ENV, MAX_RENDERED_SLIDES),
        max_png_bytes=_positive_int_env(MAX_PNG_BYTES_ENV, MAX_PNG_BYTES),
        max_total_data_url_bytes=_positive_int_env(
            MAX_TOTAL_DATA_URL_BYTES_ENV, MAX_TOTAL_DATA_URL_BYTES
        ),
    )


def _positive_int_env(name: str, default: int) -> int:
    value = os.environ.get(name)
    if value is None:
        return default

    try:
        parsed = int(value)
    except ValueError:
        return default

    if parsed <= 0:
        return default
    return parsed


def cached_renderer_capability() -> RendererCapability:
    global _renderer_capability_cache
    with _renderer_capability_lock:
        if _renderer_capability_cache is None:
            _renderer_capability_cache = _probe_renderer_capability()
        return _renderer_capability_cache


def reset_renderer_capability_cache() -> None:
    global _renderer_capability_cache
    with _renderer_capability_lock:
        _renderer_capability_cache = None


def render_slide_thumbnails(
    deck_path: Path,
    slides: Sequence[SlideAnalysis],
    workdir: Path,
) -> list[SlideThumbnail]:
    try:
        return ThumbnailRenderer().render(deck_path=deck_path, slides=slides, workdir=workdir)
    except Exception:
        return [_thumbnail_failed("thumbnail_renderer_exception") for _slide in slides]


def _thumbnail_assignment_order(
    slides: Sequence[SlideAnalysis],
    render_count: int,
) -> list[int]:
    slide_indexes = list(range(render_count))
    return sorted(
        slide_indexes,
        key=lambda slide_index: (not slides[slide_index].findings, slide_index),
    )


def _find_office_binary() -> str | None:
    for binary_name in OFFICE_BINARIES:
        binary_path = shutil.which(binary_name)
        if binary_path:
            return binary_path
    return None


def _find_pdf_renderer_binary() -> str | None:
    return shutil.which(PDF_RENDERER_BINARY)


def _probe_renderer_capability() -> RendererCapability:
    binary_path = _find_office_binary()
    if binary_path is None:
        return RendererCapability(available=False, error_code="renderer_binary_not_found")

    office_version = _probe_version(binary_path, ("--version",))
    if office_version.error_code is not None:
        return RendererCapability(
            available=False,
            binary_path=binary_path,
            version=office_version.version,
            error_code=office_version.error_code,
        )

    pdf_renderer_path = _find_pdf_renderer_binary()
    if pdf_renderer_path is None:
        return RendererCapability(
            available=False,
            binary_path=binary_path,
            version=office_version.version,
            error_code="pdf_renderer_binary_not_found",
        )

    pdf_renderer_version = _probe_version(pdf_renderer_path, PDF_RENDERER_VERSION_ARGS)
    if pdf_renderer_version.error_code is not None:
        return RendererCapability(
            available=False,
            binary_path=binary_path,
            pdf_renderer_path=pdf_renderer_path,
            version=office_version.version,
            error_code="pdf_renderer_probe_failed",
        )

    return RendererCapability(
        available=True,
        binary_path=binary_path,
        pdf_renderer_path=pdf_renderer_path,
        version=office_version.version,
    )


@dataclass(frozen=True)
class _VersionProbeResult:
    version: str | None = None
    error_code: str | None = None


def _probe_version(binary_path: str, version_args: Sequence[str]) -> _VersionProbeResult:
    try:
        result = subprocess.run(
            [binary_path, *version_args],
            check=False,
            capture_output=True,
            text=True,
            timeout=PROBE_TIMEOUT_SECONDS,
        )
    except subprocess.TimeoutExpired:
        return _VersionProbeResult(error_code="renderer_probe_timeout")
    except OSError:
        return _VersionProbeResult(error_code="renderer_probe_failed")

    version = (result.stdout or result.stderr).strip() or None
    if result.returncode != 0:
        return _VersionProbeResult(version=version, error_code="renderer_probe_failed")
    return _VersionProbeResult(version=version)


def _render_pdf(
    office_binary_path: str,
    deck_path: Path,
    profile_dir: Path,
    pdf_dir: Path,
    timeout_seconds: int,
) -> _PdfRenderResult:
    command = [
        office_binary_path,
        "--headless",
        "--nologo",
        "--nofirststartwizard",
        "--norestore",
        f"-env:UserInstallation={profile_dir.resolve().as_uri()}",
        "--convert-to",
        "pdf",
        "--outdir",
        str(pdf_dir),
        str(deck_path),
    ]
    result = _run_command(command, timeout=timeout_seconds)
    if result.timed_out:
        return _PdfRenderResult(error_code="pdf_render_timeout")
    if result.failed:
        return _PdfRenderResult(error_code="pdf_render_failed")

    pdf_path = _find_rendered_pdf(deck_path=deck_path, pdf_dir=pdf_dir)
    if pdf_path is None:
        return _PdfRenderResult(error_code="pdf_output_missing")
    if pdf_path.stat().st_size > MAX_PDF_BYTES:
        return _PdfRenderResult(error_code="pdf_output_too_large")
    return _PdfRenderResult(pdf_path=pdf_path)


def _render_pngs(
    pdf_renderer_path: str,
    pdf_path: Path,
    png_dir: Path,
    slide_count: int,
    timeout_seconds: int,
) -> _PngRenderResult:
    png_prefix = png_dir / "slide"
    command = [
        pdf_renderer_path,
        "-png",
        "-f",
        "1",
        "-l",
        str(slide_count),
        "-r",
        str(PNG_DPI),
        "-scale-to",
        str(PNG_WIDTH_CAP),
        str(pdf_path),
        str(png_prefix),
    ]
    result = _run_command(command, timeout=timeout_seconds)
    if result.timed_out:
        return _PngRenderResult(error_code="png_render_timeout")
    if result.failed:
        return _PngRenderResult(error_code="png_render_failed")

    png_paths_by_slide = _collect_png_outputs(png_dir=png_dir, prefix_name=png_prefix.name)
    if not png_paths_by_slide:
        return _PngRenderResult(error_code="png_output_missing")
    return _PngRenderResult(png_paths_by_slide=png_paths_by_slide)


def _run_command(command: Sequence[str], timeout: int) -> _CommandResult:
    try:
        result = subprocess.run(
            list(command),
            check=False,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
    except subprocess.TimeoutExpired:
        return _CommandResult(timed_out=True)
    except OSError:
        return _CommandResult(failed=True)

    return _CommandResult(failed=result.returncode != 0)


def _find_rendered_pdf(deck_path: Path, pdf_dir: Path) -> Path | None:
    expected_path = pdf_dir / f"{deck_path.stem}.pdf"
    if expected_path.is_file():
        return expected_path

    pdf_paths = sorted(path for path in pdf_dir.glob("*.pdf") if path.is_file())
    if len(pdf_paths) == 1:
        return pdf_paths[0]
    return None


def _collect_png_outputs(png_dir: Path, prefix_name: str) -> dict[int, Path]:
    png_paths_by_slide: dict[int, Path] = {}
    page_pattern = re.compile(rf"^{re.escape(prefix_name)}-(\d+)\.png$")
    for png_path in sorted(png_dir.glob(f"{prefix_name}-*.png")):
        match = page_pattern.match(png_path.name)
        if match is None:
            continue
        page_number = int(match.group(1))
        if page_number >= 1:
            png_paths_by_slide[page_number] = png_path
    return png_paths_by_slide


def _thumbnail_from_png(png_path: Path, max_png_bytes: int) -> SlideThumbnail:
    if png_path.stat().st_size > max_png_bytes:
        return _thumbnail_failed("thumbnail_payload_too_large")

    png_bytes = png_path.read_bytes()
    dimensions = _read_png_dimensions(png_bytes)
    if dimensions is None:
        return _thumbnail_failed("png_output_invalid")

    encoded = base64.b64encode(png_bytes).decode("ascii")
    return SlideThumbnail(
        status="rendered",
        content_type=PNG_CONTENT_TYPE,
        width_px=dimensions.width_px,
        height_px=dimensions.height_px,
        data_url=f"data:{PNG_CONTENT_TYPE};base64,{encoded}",
        error_code=None,
    )


def _read_png_dimensions(png_bytes: bytes) -> _PngDimensions | None:
    if len(png_bytes) < 24 or not png_bytes.startswith(_PNG_SIGNATURE):
        return None

    width_px = int.from_bytes(png_bytes[16:20], byteorder="big")
    height_px = int.from_bytes(png_bytes[20:24], byteorder="big")
    if width_px < 1 or height_px < 1:
        return None
    return _PngDimensions(width_px=width_px, height_px=height_px)


def _apply_render_failure(
    thumbnails: list[SlideThumbnail],
    render_count: int,
    error_code: str | None,
) -> list[SlideThumbnail]:
    fallback = _thumbnail_failed(error_code or "thumbnail_renderer_exception")
    for slide_index in range(render_count):
        thumbnails[slide_index] = fallback
    return thumbnails


def _thumbnail_unavailable(error_code: str | None) -> SlideThumbnail:
    return SlideThumbnail(
        status="unavailable",
        content_type=None,
        width_px=None,
        height_px=None,
        data_url=None,
        error_code=error_code or "thumbnail_renderer_unavailable",
    )


def _thumbnail_failed(error_code: str) -> SlideThumbnail:
    return SlideThumbnail(
        status="failed",
        content_type=None,
        width_px=None,
        height_px=None,
        data_url=None,
        error_code=error_code,
    )
