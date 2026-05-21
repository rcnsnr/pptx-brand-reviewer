from __future__ import annotations

from pathlib import Path

from pytest import MonkeyPatch

from zaigo_api.schemas import SlideAnalysis
from zaigo_api.services import thumbnail_renderer
from zaigo_api.services.thumbnail_renderer import ThumbnailRenderer


def test_thumbnail_renderer_returns_unavailable_when_office_binary_is_missing(
    monkeypatch: MonkeyPatch,
    tmp_path: Path,
) -> None:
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
