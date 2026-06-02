from __future__ import annotations

import base64
import subprocess
from pathlib import Path
from subprocess import CompletedProcess

from pytest import MonkeyPatch

from brand_reviewer_api.schemas import BrandRule, Finding, SlideAnalysis
from brand_reviewer_api.services import thumbnail_renderer
from brand_reviewer_api.services.thumbnail_renderer import (
    ThumbnailRenderer,
    reset_renderer_capability_cache,
)

_VALID_PNG = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMB/axvZ0kAAAAASUVORK5CYII="
)


def _slides(count: int) -> list[SlideAnalysis]:
    return [SlideAnalysis(slide_number=slide_number) for slide_number in range(1, count + 1)]


def _finding(slide_number: int) -> Finding:
    rule = BrandRule(
        rule_key="test_rule",
        title="Test rule",
        category="text",
        description="Test rule.",
        severity="medium",
    )
    return Finding(
        finding_id=f"slide-{slide_number}:test_rule",
        rule_key=rule.rule_key,
        title=rule.title,
        summary="Test finding.",
        severity=rule.severity,
        confidence=1.0,
        slide_number=slide_number,
        evidence=[],
        brand_rule=rule,
    )


def _set_available_capability(monkeypatch: MonkeyPatch) -> None:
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


def _write_pdf(args: list[str]) -> Path:
    output_dir = Path(args[args.index("--outdir") + 1])
    deck_path = Path(args[-1])
    pdf_path = output_dir / f"{deck_path.stem}.pdf"
    pdf_path.write_bytes(b"%PDF-1.7\n")
    return pdf_path


def _write_pngs(args: list[str]) -> None:
    first_page = int(args[args.index("-f") + 1])
    last_page = int(args[args.index("-l") + 1])
    prefix = Path(args[-1])
    for page_number in range(first_page, last_page + 1):
        (prefix.parent / f"{prefix.name}-{page_number}.png").write_bytes(_VALID_PNG)


def _successful_render_run(args: list[str], **_kwargs: object) -> CompletedProcess[str]:
    if "--convert-to" in args:
        _write_pdf(args)
    elif "-png" in args:
        _write_pngs(args)
    return CompletedProcess(args=args, returncode=0, stdout="", stderr="")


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


def test_thumbnail_renderer_renders_png_data_url_with_request_local_profile(
    monkeypatch: MonkeyPatch,
    tmp_path: Path,
) -> None:
    _set_available_capability(monkeypatch)
    commands: list[list[str]] = []
    timeouts: list[object] = []

    def fake_run(args: list[str], **kwargs: object) -> CompletedProcess[str]:
        commands.append(args)
        timeouts.append(kwargs["timeout"])
        assert kwargs["check"] is False
        assert kwargs["capture_output"] is True
        assert kwargs["text"] is True
        return _successful_render_run(args)

    monkeypatch.setattr(subprocess, "run", fake_run)

    thumbnails = ThumbnailRenderer().render(
        deck_path=tmp_path / "deck.pptx",
        slides=[SlideAnalysis(slide_number=1)],
        workdir=tmp_path,
    )

    assert thumbnails[0].status == "rendered"
    assert thumbnails[0].content_type == "image/png"
    assert thumbnails[0].width_px == 1
    assert thumbnails[0].height_px == 1
    assert thumbnails[0].data_url is not None
    assert thumbnails[0].data_url.startswith("data:image/png;base64,")
    assert thumbnails[0].error_code is None
    assert commands[0][0] == "/usr/bin/soffice"
    assert "--headless" in commands[0]
    assert (
        f"-env:UserInstallation={(tmp_path / 'render' / 'lo-profile').resolve().as_uri()}"
        in commands[0]
    )
    assert commands[1][0] == "/usr/bin/pdftoppm"
    assert commands[1][commands[1].index("-r") + 1] == "96"
    assert commands[1][commands[1].index("-scale-to") + 1] == "960"
    assert timeouts == [
        thumbnail_renderer.PDF_RENDER_TIMEOUT_SECONDS,
        thumbnail_renderer.PNG_RENDER_TIMEOUT_SECONDS,
    ]


def test_thumbnail_renderer_uses_env_overrides_for_render_timeouts_and_slide_cap(
    monkeypatch: MonkeyPatch,
    tmp_path: Path,
) -> None:
    _set_available_capability(monkeypatch)
    monkeypatch.setenv(thumbnail_renderer.PDF_RENDER_TIMEOUT_ENV, "90")
    monkeypatch.setenv(thumbnail_renderer.PNG_RENDER_TIMEOUT_ENV, "22")
    monkeypatch.setenv(thumbnail_renderer.MAX_RENDERED_SLIDES_ENV, "1")
    timeouts: list[object] = []

    def fake_run(args: list[str], **kwargs: object) -> CompletedProcess[str]:
        timeouts.append(kwargs["timeout"])
        return _successful_render_run(args)

    monkeypatch.setattr(subprocess, "run", fake_run)

    thumbnails = ThumbnailRenderer().render(tmp_path / "deck.pptx", _slides(2), tmp_path)

    assert [thumbnail.status for thumbnail in thumbnails] == ["rendered", "unavailable"]
    assert thumbnails[1].error_code == "render_slide_limit_exceeded"
    assert timeouts == [90, 22]


def test_thumbnail_renderer_uses_env_override_for_png_byte_cap(
    monkeypatch: MonkeyPatch,
    tmp_path: Path,
) -> None:
    _set_available_capability(monkeypatch)
    monkeypatch.setenv(thumbnail_renderer.MAX_PNG_BYTES_ENV, "4")
    monkeypatch.setattr(subprocess, "run", _successful_render_run)

    thumbnails = ThumbnailRenderer().render(tmp_path / "deck.pptx", _slides(2), tmp_path)

    assert [thumbnail.status for thumbnail in thumbnails] == ["failed", "failed"]
    assert {thumbnail.error_code for thumbnail in thumbnails} == {"thumbnail_payload_too_large"}


def test_thumbnail_renderer_uses_env_override_for_total_payload_cap(
    monkeypatch: MonkeyPatch,
    tmp_path: Path,
) -> None:
    _set_available_capability(monkeypatch)
    monkeypatch.setenv(thumbnail_renderer.MAX_TOTAL_DATA_URL_BYTES_ENV, "30")
    monkeypatch.setattr(subprocess, "run", _successful_render_run)

    thumbnails = ThumbnailRenderer().render(tmp_path / "deck.pptx", _slides(2), tmp_path)

    assert [thumbnail.status for thumbnail in thumbnails] == ["unavailable", "unavailable"]
    assert {thumbnail.error_code for thumbnail in thumbnails} == {
        "thumbnail_payload_budget_exceeded"
    }


def test_thumbnail_renderer_ignores_invalid_env_overrides(
    monkeypatch: MonkeyPatch,
    tmp_path: Path,
) -> None:
    _set_available_capability(monkeypatch)
    monkeypatch.setenv(thumbnail_renderer.PDF_RENDER_TIMEOUT_ENV, "not-an-int")
    monkeypatch.setenv(thumbnail_renderer.PNG_RENDER_TIMEOUT_ENV, "0")
    monkeypatch.setenv(thumbnail_renderer.MAX_RENDERED_SLIDES_ENV, "-1")
    monkeypatch.setenv(thumbnail_renderer.MAX_PNG_BYTES_ENV, "0")
    monkeypatch.setenv(thumbnail_renderer.MAX_TOTAL_DATA_URL_BYTES_ENV, "-1")
    timeouts: list[object] = []

    def fake_run(args: list[str], **kwargs: object) -> CompletedProcess[str]:
        timeouts.append(kwargs["timeout"])
        return _successful_render_run(args)

    monkeypatch.setattr(subprocess, "run", fake_run)

    thumbnails = ThumbnailRenderer().render(tmp_path / "deck.pptx", _slides(2), tmp_path)

    assert [thumbnail.status for thumbnail in thumbnails] == ["rendered", "rendered"]
    assert timeouts == [
        thumbnail_renderer.PDF_RENDER_TIMEOUT_SECONDS,
        thumbnail_renderer.PNG_RENDER_TIMEOUT_SECONDS,
    ]


def test_thumbnail_renderer_returns_failed_on_libreoffice_timeout(
    monkeypatch: MonkeyPatch,
    tmp_path: Path,
) -> None:
    _set_available_capability(monkeypatch)

    def fake_run(args: list[str], **kwargs: object) -> CompletedProcess[str]:
        timeout = kwargs.get("timeout", 0)
        assert isinstance(timeout, int | float)
        raise subprocess.TimeoutExpired(cmd=args, timeout=float(timeout))

    monkeypatch.setattr(subprocess, "run", fake_run)

    thumbnails = ThumbnailRenderer().render(tmp_path / "deck.pptx", _slides(1), tmp_path)

    assert thumbnails[0].status == "failed"
    assert thumbnails[0].error_code == "pdf_render_timeout"


def test_thumbnail_renderer_returns_failed_on_libreoffice_nonzero(
    monkeypatch: MonkeyPatch,
    tmp_path: Path,
) -> None:
    _set_available_capability(monkeypatch)
    monkeypatch.setattr(
        subprocess,
        "run",
        lambda args, **kwargs: CompletedProcess(args=args, returncode=1, stdout="", stderr="bad"),
    )

    thumbnails = ThumbnailRenderer().render(tmp_path / "deck.pptx", _slides(1), tmp_path)

    assert thumbnails[0].status == "failed"
    assert thumbnails[0].error_code == "pdf_render_failed"


def test_thumbnail_renderer_returns_failed_when_pdf_is_missing(
    monkeypatch: MonkeyPatch,
    tmp_path: Path,
) -> None:
    _set_available_capability(monkeypatch)
    monkeypatch.setattr(
        subprocess,
        "run",
        lambda args, **kwargs: CompletedProcess(args=args, returncode=0, stdout="", stderr=""),
    )

    thumbnails = ThumbnailRenderer().render(tmp_path / "deck.pptx", _slides(1), tmp_path)

    assert thumbnails[0].status == "failed"
    assert thumbnails[0].error_code == "pdf_output_missing"


def test_thumbnail_renderer_returns_failed_when_pdf_is_too_large(
    monkeypatch: MonkeyPatch,
    tmp_path: Path,
) -> None:
    _set_available_capability(monkeypatch)
    monkeypatch.setattr(thumbnail_renderer, "MAX_PDF_BYTES", 4)

    def fake_run(args: list[str], **_kwargs: object) -> CompletedProcess[str]:
        if "--convert-to" in args:
            _write_pdf(args)
        return CompletedProcess(args=args, returncode=0, stdout="", stderr="")

    monkeypatch.setattr(subprocess, "run", fake_run)

    thumbnails = ThumbnailRenderer().render(tmp_path / "deck.pptx", _slides(1), tmp_path)

    assert thumbnails[0].status == "failed"
    assert thumbnails[0].error_code == "pdf_output_too_large"


def test_thumbnail_renderer_returns_failed_on_pdftoppm_timeout(
    monkeypatch: MonkeyPatch,
    tmp_path: Path,
) -> None:
    _set_available_capability(monkeypatch)

    def fake_run(args: list[str], **kwargs: object) -> CompletedProcess[str]:
        if "--convert-to" in args:
            _write_pdf(args)
            return CompletedProcess(args=args, returncode=0, stdout="", stderr="")
        timeout = kwargs.get("timeout", 0)
        assert isinstance(timeout, int | float)
        raise subprocess.TimeoutExpired(cmd=args, timeout=float(timeout))

    monkeypatch.setattr(subprocess, "run", fake_run)

    thumbnails = ThumbnailRenderer().render(tmp_path / "deck.pptx", _slides(1), tmp_path)

    assert thumbnails[0].status == "failed"
    assert thumbnails[0].error_code == "png_render_timeout"


def test_thumbnail_renderer_returns_failed_on_pdftoppm_nonzero(
    monkeypatch: MonkeyPatch,
    tmp_path: Path,
) -> None:
    _set_available_capability(monkeypatch)

    def fake_run(args: list[str], **_kwargs: object) -> CompletedProcess[str]:
        if "--convert-to" in args:
            _write_pdf(args)
            return CompletedProcess(args=args, returncode=0, stdout="", stderr="")
        return CompletedProcess(args=args, returncode=1, stdout="", stderr="bad")

    monkeypatch.setattr(subprocess, "run", fake_run)

    thumbnails = ThumbnailRenderer().render(tmp_path / "deck.pptx", _slides(1), tmp_path)

    assert thumbnails[0].status == "failed"
    assert thumbnails[0].error_code == "png_render_failed"


def test_thumbnail_renderer_returns_failed_when_png_is_missing(
    monkeypatch: MonkeyPatch,
    tmp_path: Path,
) -> None:
    _set_available_capability(monkeypatch)

    def fake_run(args: list[str], **_kwargs: object) -> CompletedProcess[str]:
        if "--convert-to" in args:
            _write_pdf(args)
        return CompletedProcess(args=args, returncode=0, stdout="", stderr="")

    monkeypatch.setattr(subprocess, "run", fake_run)

    thumbnails = ThumbnailRenderer().render(tmp_path / "deck.pptx", _slides(1), tmp_path)

    assert thumbnails[0].status == "failed"
    assert thumbnails[0].error_code == "png_output_missing"


def test_thumbnail_renderer_returns_failed_when_png_is_invalid(
    monkeypatch: MonkeyPatch,
    tmp_path: Path,
) -> None:
    _set_available_capability(monkeypatch)

    def fake_run(args: list[str], **_kwargs: object) -> CompletedProcess[str]:
        if "--convert-to" in args:
            _write_pdf(args)
        elif "-png" in args:
            prefix = Path(args[-1])
            (prefix.parent / f"{prefix.name}-1.png").write_bytes(b"not a png")
        return CompletedProcess(args=args, returncode=0, stdout="", stderr="")

    monkeypatch.setattr(subprocess, "run", fake_run)

    thumbnails = ThumbnailRenderer().render(tmp_path / "deck.pptx", _slides(1), tmp_path)

    assert thumbnails[0].status == "failed"
    assert thumbnails[0].error_code == "png_output_invalid"


def test_thumbnail_renderer_returns_failed_when_png_is_too_large(
    monkeypatch: MonkeyPatch,
    tmp_path: Path,
) -> None:
    _set_available_capability(monkeypatch)
    monkeypatch.setattr(thumbnail_renderer, "MAX_PNG_BYTES", 4)
    monkeypatch.setattr(subprocess, "run", _successful_render_run)

    thumbnails = ThumbnailRenderer().render(tmp_path / "deck.pptx", _slides(1), tmp_path)

    assert thumbnails[0].status == "failed"
    assert thumbnails[0].error_code == "thumbnail_payload_too_large"


def test_thumbnail_renderer_enforces_total_payload_budget(
    monkeypatch: MonkeyPatch,
    tmp_path: Path,
) -> None:
    _set_available_capability(monkeypatch)
    monkeypatch.setattr(thumbnail_renderer, "MAX_TOTAL_DATA_URL_BYTES", 30)
    monkeypatch.setattr(subprocess, "run", _successful_render_run)

    thumbnails = ThumbnailRenderer().render(tmp_path / "deck.pptx", _slides(2), tmp_path)

    assert [thumbnail.status for thumbnail in thumbnails] == ["unavailable", "unavailable"]
    assert {thumbnail.error_code for thumbnail in thumbnails} == {
        "thumbnail_payload_budget_exceeded"
    }


def test_thumbnail_renderer_prioritizes_finding_slides_under_total_payload_budget(
    monkeypatch: MonkeyPatch,
    tmp_path: Path,
) -> None:
    _set_available_capability(monkeypatch)
    data_url_bytes = len(
        f"data:image/png;base64,{base64.b64encode(_VALID_PNG).decode('ascii')}".encode()
    )
    monkeypatch.setattr(thumbnail_renderer, "MAX_TOTAL_DATA_URL_BYTES", data_url_bytes)
    monkeypatch.setattr(subprocess, "run", _successful_render_run)
    slides = [
        SlideAnalysis(slide_number=1),
        SlideAnalysis(slide_number=2, findings=[_finding(2)]),
    ]

    thumbnails = ThumbnailRenderer().render(tmp_path / "deck.pptx", slides, tmp_path)

    assert thumbnails[0].status == "unavailable"
    assert thumbnails[0].error_code == "thumbnail_payload_budget_exceeded"
    assert thumbnails[1].status == "rendered"
    assert thumbnails[1].data_url is not None


def test_thumbnail_renderer_marks_slides_beyond_render_limit_unavailable(
    monkeypatch: MonkeyPatch,
    tmp_path: Path,
) -> None:
    _set_available_capability(monkeypatch)
    monkeypatch.setattr(subprocess, "run", _successful_render_run)

    thumbnails = ThumbnailRenderer().render(tmp_path / "deck.pptx", _slides(13), tmp_path)

    assert [thumbnail.status for thumbnail in thumbnails[:12]] == ["rendered"] * 12
    assert thumbnails[12].status == "unavailable"
    assert thumbnails[12].error_code == "render_slide_limit_exceeded"
