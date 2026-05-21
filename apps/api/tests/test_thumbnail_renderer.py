from __future__ import annotations

import subprocess
from pathlib import Path
from subprocess import CompletedProcess

from pytest import MonkeyPatch

from zaigo_api.schemas import SlideAnalysis
from zaigo_api.services import thumbnail_renderer
from zaigo_api.services.thumbnail_renderer import (
    ThumbnailRenderer,
    reset_renderer_capability_cache,
)


def test_thumbnail_renderer_returns_unavailable_when_office_binary_is_missing(
    monkeypatch: MonkeyPatch,
    tmp_path: Path,
) -> None:
    reset_renderer_capability_cache()
    monkeypatch.setattr(thumbnail_renderer, "_find_office_binary", lambda: None)

    thumbnails = ThumbnailRenderer().render(
        deck_path=tmp_path / "deck.pptx",
        slides=[SlideAnalysis(slide_number=1)],
        workdir=tmp_path,
    )

    assert len(thumbnails) == 1
    assert thumbnails[0].status == "unavailable"
    assert thumbnails[0].content_type is None
    assert thumbnails[0].width_px is None
    assert thumbnails[0].height_px is None
    assert thumbnails[0].data_url is None
    assert thumbnails[0].error_code == "renderer_binary_not_found"


def test_thumbnail_renderer_caches_missing_capability(
    monkeypatch: MonkeyPatch,
    tmp_path: Path,
) -> None:
    reset_renderer_capability_cache()
    probe_count = 0

    def missing_office_binary() -> str | None:
        nonlocal probe_count
        probe_count += 1
        return None

    monkeypatch.setattr(thumbnail_renderer, "_find_office_binary", missing_office_binary)
    renderer = ThumbnailRenderer()

    for _request_number in range(2):
        thumbnails = renderer.render(
            deck_path=tmp_path / "deck.pptx",
            slides=[SlideAnalysis(slide_number=1)],
            workdir=tmp_path,
        )
        assert thumbnails[0].status == "unavailable"
        assert thumbnails[0].error_code == "renderer_binary_not_found"

    assert probe_count == 1


def test_thumbnail_renderer_requires_poppler_binary_for_available_capability(
    monkeypatch: MonkeyPatch,
) -> None:
    reset_renderer_capability_cache()
    monkeypatch.setattr(thumbnail_renderer, "_find_office_binary", lambda: "/usr/bin/soffice")
    monkeypatch.setattr(thumbnail_renderer, "_find_pdf_renderer_binary", lambda: None)
    monkeypatch.setattr(
        subprocess,
        "run",
        lambda *args, **kwargs: CompletedProcess(
            args=args[0],
            returncode=0,
            stdout="LibreOffice",
            stderr="",
        ),
    )

    capability = ThumbnailRenderer().probe()

    assert capability.available is False
    assert capability.binary_path == "/usr/bin/soffice"
    assert capability.error_code == "pdf_renderer_binary_not_found"


def test_thumbnail_renderer_reports_available_when_required_binaries_probe_successfully(
    monkeypatch: MonkeyPatch,
) -> None:
    reset_renderer_capability_cache()
    commands: list[list[str]] = []
    monkeypatch.setattr(thumbnail_renderer, "_find_office_binary", lambda: "/usr/bin/soffice")
    monkeypatch.setattr(
        thumbnail_renderer,
        "_find_pdf_renderer_binary",
        lambda: "/usr/bin/pdftoppm",
    )

    def fake_run(
        args: list[str],
        check: bool,
        capture_output: bool,
        text: bool,
        timeout: int,
    ) -> CompletedProcess[str]:
        commands.append(args)
        assert check is False
        assert capture_output is True
        assert text is True
        assert timeout == thumbnail_renderer.PROBE_TIMEOUT_SECONDS
        return CompletedProcess(args=args, returncode=0, stdout="tool version", stderr="")

    monkeypatch.setattr(subprocess, "run", fake_run)

    capability = ThumbnailRenderer().probe()

    assert capability.available is True
    assert capability.binary_path == "/usr/bin/soffice"
    assert capability.pdf_renderer_path == "/usr/bin/pdftoppm"
    assert commands == [["/usr/bin/soffice", "--version"], ["/usr/bin/pdftoppm", "-v"]]


def test_thumbnail_renderer_keeps_unavailable_fallback_until_render_pipeline_exists(
    monkeypatch: MonkeyPatch,
    tmp_path: Path,
) -> None:
    reset_renderer_capability_cache()
    monkeypatch.setattr(
        thumbnail_renderer,
        "cached_renderer_capability",
        lambda: thumbnail_renderer.RendererCapability(
            available=True,
            binary_path="/usr/bin/soffice",
            pdf_renderer_path="/usr/bin/pdftoppm",
            version="tool version",
        ),
    )

    thumbnails = ThumbnailRenderer().render(
        deck_path=tmp_path / "deck.pptx",
        slides=[SlideAnalysis(slide_number=1)],
        workdir=tmp_path,
    )

    assert thumbnails[0].status == "unavailable"
    assert thumbnails[0].error_code == "render_pipeline_not_implemented"
