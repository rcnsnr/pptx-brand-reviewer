from __future__ import annotations

import io
import tempfile
import zipfile
from pathlib import Path

from brand_reviewer_api.services.pptx_parser import parse_deck


def _build_pptx_with_text_table_and_notes() -> bytes:
    buffer = io.BytesIO()
    slide_xml = """
    <p:sld xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"
           xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">
      <p:cSld>
        <p:spTree>
          <p:sp>
            <p:nvSpPr>
              <p:cNvPr id="2" name="Title 1"/>
              <p:cNvSpPr/>
              <p:nvPr><p:ph type="title"/></p:nvPr>
            </p:nvSpPr>
            <p:txBody>
              <a:p><a:r><a:t>Title line 1</a:t></a:r></a:p>
              <a:p><a:r><a:t>Title line 2</a:t></a:r></a:p>
              <a:p><a:r><a:t>Title line 3</a:t></a:r></a:p>
              <a:p><a:r><a:t>Title line 4</a:t></a:r></a:p>
            </p:txBody>
          </p:sp>
          <p:sp>
            <p:nvSpPr>
              <p:cNvPr id="3" name="Body 1"/>
              <p:cNvSpPr/>
              <p:nvPr/>
            </p:nvSpPr>
            <p:txBody>
              <a:p><a:r><a:t>Body copy</a:t></a:r></a:p>
              <a:p><a:r><a:t>Source: Synthetic public filing</a:t></a:r></a:p>
            </p:txBody>
          </p:sp>
          <p:graphicFrame>
            <a:graphic>
              <a:graphicData>
                <a:tbl>
                  <a:tr>
                    <a:tc><a:txBody><a:p><a:r><a:t>Header A</a:t></a:r></a:p></a:txBody></a:tc>
                    <a:tc><a:txBody><a:p><a:r><a:t>Header B</a:t></a:r></a:p></a:txBody></a:tc>
                  </a:tr>
                  <a:tr>
                    <a:tc><a:txBody><a:p><a:r><a:t>Cell A1</a:t></a:r></a:p></a:txBody></a:tc>
                    <a:tc><a:txBody><a:p><a:r><a:t>Cell B1</a:t></a:r></a:p></a:txBody></a:tc>
                  </a:tr>
                </a:tbl>
              </a:graphicData>
            </a:graphic>
          </p:graphicFrame>
          <p:graphicFrame>
            <a:graphic>
              <a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/chart">
                <c:chart xmlns:c="http://schemas.openxmlformats.org/drawingml/2006/chart"
                         xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"
                         r:id="rId2"/>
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
      <Relationship Id="rId2"
        Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/chart"
        Target="../charts/chart1.xml"/>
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
        archive.writestr(
            "ppt/charts/chart1.xml",
            '<c:chartSpace xmlns:c="http://schemas.openxmlformats.org/drawingml/2006/chart"/>',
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
    assert slide.title == "Title line 1"
    assert slide.text_fragments == [
        "Title line 1",
        "Title line 2",
        "Title line 3",
        "Title line 4",
        "Body copy",
        "Source: Synthetic public filing",
        "Header A",
        "Header B",
        "Cell A1",
        "Cell B1",
    ]
    assert slide.notes_present is True
    assert slide.shape_count == 2
    assert slide.table_count == 1
    assert slide.text_blocks[0].block_id == "2"
    assert slide.text_blocks[0].placeholder_type == "title"
    assert slide.text_blocks[0].paragraphs == [
        "Title line 1",
        "Title line 2",
        "Title line 3",
        "Title line 4",
    ]
    assert slide.text_blocks[0].explicit_line_count == 4
    assert slide.text_blocks[0].text == "Title line 1 Title line 2 Title line 3 Title line 4"
    assert slide.text_blocks[0].bbox_emu is None
    assert slide.text_blocks[1].block_id == "3"
    assert slide.text_blocks[1].paragraphs == ["Body copy", "Source: Synthetic public filing"]
    assert slide.tables[0].table_index == 0
    assert [[cell.text for cell in row.cells] for row in slide.tables[0].rows] == [
        ["Header A", "Header B"],
        ["Cell A1", "Cell B1"],
    ]
    assert slide.tables[0].rows[1].cells[1].row_index == 1
    assert slide.tables[0].rows[1].cells[1].column_index == 1
    assert slide.charts[0].chart_index == 0
    assert slide.charts[0].relationship_id == "rId2"
    assert slide.charts[0].target == "ppt/charts/chart1.xml"
    assert slide.source_note_candidates == ["Source: Synthetic public filing"]
    assert slide.thumbnail is None
    assert slide.findings == []
