from __future__ import annotations

import shutil
import subprocess
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from zaigo_api.schemas import SlideAnalysis, SlideThumbnail

OFFICE_BINARIES = ("soffice", "libreoffice")
PROBE_TIMEOUT_SECONDS = 3


@dataclass(frozen=True)
class RendererCapability:
    available: bool
    binary_path: str | None = None
    version: str | None = None
    error_code: str | None = None


class ThumbnailRenderer:
    """Capability-aware thumbnail renderer facade.

    Slice 4B1 intentionally stops before LibreOffice PDF/PNG conversion. The
    abstraction probes whether the runtime can support that later pipeline and
    returns a controlled unavailable contract instead of failing uploads.
    """

    def probe(self) -> RendererCapability:
        binary_path = _find_office_binary()
        if binary_path is None:
            return RendererCapability(available=False, error_code="renderer_binary_not_found")

        try:
            result = subprocess.run(
                [binary_path, "--version"],
                check=False,
                capture_output=True,
                text=True,
                timeout=PROBE_TIMEOUT_SECONDS,
            )
        except subprocess.TimeoutExpired:
            return RendererCapability(
                available=False,
                binary_path=binary_path,
                error_code="renderer_probe_timeout",
            )
        except OSError:
            return RendererCapability(
                available=False,
                binary_path=binary_path,
                error_code="renderer_probe_failed",
            )

        version = (result.stdout or result.stderr).strip() or None
        if result.returncode != 0:
            return RendererCapability(
                available=False,
                binary_path=binary_path,
                version=version,
                error_code="renderer_probe_failed",
            )
        return RendererCapability(available=True, binary_path=binary_path, version=version)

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
