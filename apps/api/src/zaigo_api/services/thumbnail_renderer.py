from __future__ import annotations

import shutil
import subprocess
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from threading import Lock

from zaigo_api.schemas import SlideAnalysis, SlideThumbnail

OFFICE_BINARIES = ("soffice", "libreoffice")
PDF_RENDERER_BINARY = "pdftoppm"
PROBE_TIMEOUT_SECONDS = 3
PDF_RENDERER_VERSION_ARGS = ("-v",)


@dataclass(frozen=True)
class RendererCapability:
    available: bool
    binary_path: str | None = None
    pdf_renderer_path: str | None = None
    version: str | None = None
    error_code: str | None = None


_renderer_capability_cache: RendererCapability | None = None
_renderer_capability_lock = Lock()


class ThumbnailRenderer:
    """Capability-aware thumbnail renderer facade.

    Through Slice 4B2a this intentionally stops before LibreOffice PDF/PNG
    conversion. The abstraction caches whether the runtime can support that
    later pipeline and returns a controlled unavailable contract instead of
    failing uploads.
    """

    def probe(self) -> RendererCapability:
        return cached_renderer_capability()

    def render(
        self,
        deck_path: Path,
        slides: Sequence[SlideAnalysis],
        workdir: Path,
    ) -> list[SlideThumbnail]:
        _ = deck_path
        _ = workdir
        capability = self.probe()
        if not capability.available:
            return [_thumbnail_unavailable(capability.error_code) for _slide in slides]

        return [_thumbnail_unavailable("render_pipeline_not_implemented") for _slide in slides]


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
