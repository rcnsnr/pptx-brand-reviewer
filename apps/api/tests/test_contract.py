from __future__ import annotations

import io
import zipfile

from fastapi.testclient import TestClient
from pytest import MonkeyPatch

from brand_reviewer_api.main import app
from brand_reviewer_api.services import thumbnail_renderer

client = TestClient(app)
PROXY_SECRET = "test-proxy-secret"


def _build_minimal_pptx() -> bytes:
    buffer = io.BytesIO()
    slide_xml = """
    <p:sld xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"
           xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">
      <p:cSld>
        <p:spTree>
          <p:sp>
            <p:txBody>
              <a:p><a:r><a:t>Synthetic title</a:t></a:r></a:p>
              <a:p><a:r><a:t>DRAFT Percentile summary</a:t></a:r></a:p>
              <a:p><a:r><a:t>These materials are confidential</a:t></a:r></a:p>
            </p:txBody>
          </p:sp>
        </p:spTree>
      </p:cSld>
    </p:sld>
    """.strip()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("[Content_Types].xml", "<Types></Types>")
        archive.writestr("ppt/presentation.xml", "<p:presentation></p:presentation>")
        archive.writestr("ppt/slides/slide1.xml", slide_xml)
    return buffer.getvalue()


def _minimal_pptx_files() -> dict[str, tuple[str, bytes, str]]:
    return {
        "file": (
            "synthetic.pptx",
            _build_minimal_pptx(),
            "application/vnd.openxmlformats-officedocument.presentationml.presentation",
        )
    }


def _disable_thumbnail_rendering(monkeypatch: MonkeyPatch) -> None:
    thumbnail_renderer.reset_renderer_capability_cache()
    monkeypatch.setattr(thumbnail_renderer, "_find_office_binary", lambda: None)


def test_health_returns_envelope(monkeypatch: MonkeyPatch) -> None:
    monkeypatch.setenv("BRAND_REVIEWER_PROXY_SHARED_SECRET", PROXY_SECRET)

    response = client.get("/health", headers={"x-request-id": "req_test_1"})

    assert response.status_code == 200
    body = response.json()
    assert body["data"]["status"] == "ok"
    assert body["data"]["service"] == "pptx-brand-reviewer-api"
    assert body["error"] is None
    assert body["meta"]["request_id"] == "req_test_1"


def test_upload_rejects_non_pptx(monkeypatch: MonkeyPatch) -> None:
    monkeypatch.delenv("BRAND_REVIEWER_PROXY_SHARED_SECRET", raising=False)

    response = client.post("/decks", files={"file": ("notes.txt", b"hello", "text/plain")})

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "expected_a_pptx_file"


def test_upload_requires_proxy_secret_when_configured(monkeypatch: MonkeyPatch) -> None:
    monkeypatch.setenv("BRAND_REVIEWER_PROXY_SHARED_SECRET", PROXY_SECRET)

    response = client.post("/decks", files=_minimal_pptx_files())

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "proxy_secret_required"


def test_upload_rejects_wrong_proxy_secret_when_configured(monkeypatch: MonkeyPatch) -> None:
    monkeypatch.setenv("BRAND_REVIEWER_PROXY_SHARED_SECRET", PROXY_SECRET)

    response = client.post(
        "/decks",
        headers={"x-brand-reviewer-proxy-secret": "wrong-secret"},
        files=_minimal_pptx_files(),
    )

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "proxy_secret_required"


def test_upload_accepts_minimal_pptx_and_returns_deck_analysis(
    monkeypatch: MonkeyPatch,
) -> None:
    monkeypatch.setenv("BRAND_REVIEWER_PROXY_SHARED_SECRET", PROXY_SECRET)
    _disable_thumbnail_rendering(monkeypatch)

    response = client.post(
        "/decks",
        headers={"x-brand-reviewer-proxy-secret": PROXY_SECRET},
        files=_minimal_pptx_files(),
    )

    assert response.status_code == 201
    body = response.json()
    assert body["error"] is None
    assert body["data"]["original_filename"] == "synthetic.pptx"
    assert body["data"]["slide_count"] == 1
    assert body["data"]["analysis_status"] == "analyzed"
    assert body["data"]["slides"][0]["slide_number"] == 1
    assert body["data"]["slides"][0]["text_blocks"][0]["paragraphs"] == [
        "Synthetic title",
        "DRAFT Percentile summary",
        "These materials are confidential",
    ]
    assert body["data"]["slides"][0]["thumbnail"] == {
        "status": "unavailable",
        "content_type": None,
        "width_px": None,
        "height_px": None,
        "data_url": None,
        "error_code": "renderer_binary_not_found",
    }
    assert body["data"]["slides"][0]["tables"] == []
    assert body["data"]["slides"][0]["charts"] == []
    assert body["data"]["slides"][0]["source_note_candidates"] == []
    assert [finding["rule_key"] for finding in body["data"]["findings"]] == [
        "visible_draft_marker",
        "percentile_should_use_ile",
    ]
    assert [finding["rule_key"] for finding in body["data"]["slides"][0]["findings"]] == [
        "visible_draft_marker",
        "percentile_should_use_ile",
    ]


def test_openapi_contract_contains_expected_paths() -> None:
    spec = app.openapi()
    assert spec["openapi"] == "3.1.0"
    assert "/health" in spec["paths"]
    assert "/decks" in spec["paths"]
    assert spec["paths"]["/decks"]["post"]["responses"]["201"]["content"]["application/json"]
    thumbnail_schema = spec["components"]["schemas"]["SlideThumbnail"]
    assert thumbnail_schema["properties"]["status"]["enum"] == [
        "rendered",
        "unavailable",
        "failed",
    ]
