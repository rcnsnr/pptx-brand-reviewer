from __future__ import annotations

import io
import tempfile
import zipfile
from pathlib import Path

from zaigo_api.services.pptx_parser import parse_deck


def _build_pptx_with_text_table_and_notes() -> bytes:
    buffer = io.BytesIO()
    slide_xml = """
    <p:sld xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"
           xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">
      <p:cSld>
        <p:spTree>
          <p:sp>
            <p:txBody>
              <a:p><a:r><a:t>Title text</a:t></a:r></a:p>
              <a:p><a:r><a:t>Body copy</a:t></a:r></a:p>
            </p:txBody>
          </p:sp>
          <p:graphicFrame>
            <a:graphic>
              <a:graphicData>
                <a:tbl>
                  <a:tr>
                    <a:tc><a:txBody><a:p><a:r><a:t>Cell 1</a:t></a:r></a:p></a:txBody></a:tc>
                  </a:tr>
                </a:tbl>
              </a:graphicData>
            </a:graphic>
          </p:graphicFrame>
        </p:spTree>
      </p:cSld>
    </p:sld>
    """.strip()
    rels_xml = """
    <Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
      <Relationship Id="rId1"
        Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/notesSlide"
        Target="../notesSlides/notesSlide1.xml"/>
    </Relationships>
    """.strip()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("ppt/presentation.xml", "<p:presentation></p:presentation>")
        archive.writestr("ppt/slides/slide1.xml", slide_xml)
        archive.writestr("ppt/slides/_rels/slide1.xml.rels", rels_xml)
        archive.writestr(
            "ppt/notesSlides/notesSlide1.xml",
            '<p:notes xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"></p:notes>',
        )
    return buffer.getvalue()


def test_parse_deck_extracts_slide_text_metadata_and_notes() -> None:
    with tempfile.NamedTemporaryFile(suffix=".pptx", delete=False) as handle:
        handle.write(_build_pptx_with_text_table_and_notes())
        temp_path = handle.name
    try:
        parsed = parse_deck(Path(temp_path))
    finally:
        Path(temp_path).unlink(missing_ok=True)

    assert parsed.slide_count == 1
    slide = parsed.slides[0]
    assert slide.slide_number == 1
    assert slide.title == "Title text"
    assert slide.text_fragments == ["Title text", "Body copy", "Cell 1"]
    assert slide.notes_present is True
    assert slide.shape_count == 1
    assert slide.table_count == 1
    assert slide.findings == []
