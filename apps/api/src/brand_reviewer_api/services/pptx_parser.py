from __future__ import annotations

import posixpath
import re
import zipfile
from dataclasses import dataclass
from pathlib import Path
from xml.etree import ElementTree as ET

from brand_reviewer_api.schemas import (
    BoundingBoxEmu,
    ChartAnalysis,
    SlideAnalysis,
    TableAnalysis,
    TableCellAnalysis,
    TableRowAnalysis,
    TextBlockAnalysis,
)

SLIDE_XML_RE = re.compile(r"^ppt/slides/slide(\d+)\.xml$")
SLIDE_RELS_RE = re.compile(r"^ppt/slides/_rels/slide(\d+)\.xml\.rels$")
NOTES_REL_TYPE = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/notesSlide"
SOURCE_NOTE_RE = re.compile(r"^\s*sources?\s*:", re.IGNORECASE)
CHART_TAG = "{http://schemas.openxmlformats.org/drawingml/2006/chart}chart"
REL_ID_ATTR = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"


@dataclass(frozen=True)
class ParsedDeck:
    slide_count: int
    slides: list[SlideAnalysis]


class PptxParseError(ValueError):
    pass


def parse_deck(path: Path) -> ParsedDeck:
    if not zipfile.is_zipfile(path):
        raise PptxParseError("file_is_not_a_zip_archive")

    with zipfile.ZipFile(path) as archive:
        names = set(archive.namelist())
        slide_numbers = _slide_numbers(names)
        if not slide_numbers:
            raise PptxParseError("no_slide_xml_files_found")

        slides = [
            _parse_slide(archive.read(f"ppt/slides/slide{slide_number}.xml"), archive, slide_number)
            for slide_number in slide_numbers
        ]

    return ParsedDeck(slide_count=len(slides), slides=slides)


def _slide_numbers(names: set[str]) -> list[int]:
    slide_numbers = sorted(
        {int(match.group(1)) for name in names if (match := SLIDE_XML_RE.match(name)) is not None}
    )
    return slide_numbers


def _parse_slide(slide_xml: bytes, archive: zipfile.ZipFile, slide_number: int) -> SlideAnalysis:
    root = ET.fromstring(slide_xml)
    text_fragments = [
        (element.text or "").strip()
        for element in root.iter()
        if element.tag.endswith("}t") and (element.text or "").strip()
    ]
    shapes = [element for element in root.iter() if element.tag.endswith("}sp")]
    table_elements = [element for element in root.iter() if element.tag.endswith("}tbl")]
    relationships = _slide_relationships(archive, slide_number)
    text_blocks = _text_blocks(shapes)
    tables = _tables(table_elements)
    charts = _charts(root, relationships)
    title = text_fragments[0] if text_fragments else None
    notes_present = _notes_present(relationships)
    return SlideAnalysis(
        slide_number=slide_number,
        title=title,
        text_fragments=text_fragments,
        text_blocks=text_blocks,
        tables=tables,
        charts=charts,
        source_note_candidates=_source_note_candidates(text_fragments),
        notes_present=notes_present,
        shape_count=len(shapes),
        table_count=len(table_elements),
        findings=[],
    )


def _slide_relationships(archive: zipfile.ZipFile, slide_number: int) -> dict[str, ET.Element]:
    rels_name = f"ppt/slides/_rels/slide{slide_number}.xml.rels"
    if rels_name not in archive.namelist():
        return {}
    root = ET.fromstring(archive.read(rels_name))
    relationships: dict[str, ET.Element] = {}
    for rel in root.findall(
        "{http://schemas.openxmlformats.org/package/2006/relationships}Relationship"
    ):
        rel_id = rel.attrib.get("Id")
        if rel_id:
            relationships[rel_id] = rel
    return relationships


def _notes_present(relationships: dict[str, ET.Element]) -> bool:
    return any(rel.attrib.get("Type") == NOTES_REL_TYPE for rel in relationships.values())


def _text_blocks(shapes: list[ET.Element]) -> list[TextBlockAnalysis]:
    blocks: list[TextBlockAnalysis] = []
    for shape_index, shape in enumerate(shapes):
        paragraphs = _paragraph_texts(shape)
        if not paragraphs:
            continue
        text = " ".join(paragraphs)
        blocks.append(
            TextBlockAnalysis(
                block_id=_shape_block_id(shape, shape_index),
                text=text,
                paragraphs=paragraphs,
                explicit_line_count=len(paragraphs),
                placeholder_type=_placeholder_type(shape),
                bbox_emu=_bbox_emu(shape),
            )
        )
    return blocks


def _tables(table_elements: list[ET.Element]) -> list[TableAnalysis]:
    tables: list[TableAnalysis] = []
    for table_index, table in enumerate(table_elements):
        rows: list[TableRowAnalysis] = []
        row_elements = [element for element in table if element.tag.endswith("}tr")]
        for row_index, row in enumerate(row_elements):
            cells: list[TableCellAnalysis] = []
            cell_elements = [element for element in row if element.tag.endswith("}tc")]
            for column_index, cell in enumerate(cell_elements):
                cells.append(
                    TableCellAnalysis(
                        row_index=row_index,
                        column_index=column_index,
                        text=_element_text(cell),
                    )
                )
            rows.append(TableRowAnalysis(row_index=row_index, cells=cells))
        tables.append(TableAnalysis(table_index=table_index, rows=rows))
    return tables


def _charts(root: ET.Element, relationships: dict[str, ET.Element]) -> list[ChartAnalysis]:
    charts: list[ChartAnalysis] = []
    for chart_index, chart in enumerate(root.iter(CHART_TAG)):
        relationship_id = chart.attrib.get(REL_ID_ATTR, "")
        target = _relationship_target(relationships.get(relationship_id))
        charts.append(
            ChartAnalysis(
                chart_index=chart_index,
                relationship_id=relationship_id,
                target=target,
            )
        )
    return charts


def _paragraph_texts(element: ET.Element) -> list[str]:
    paragraphs: list[str] = []
    for paragraph in element.iter():
        if not paragraph.tag.endswith("}p"):
            continue
        text = _element_text(paragraph)
        if text:
            paragraphs.append(text)
    return paragraphs


def _element_text(element: ET.Element) -> str:
    values = [
        (item.text or "").strip()
        for item in element.iter()
        if item.tag.endswith("}t") and (item.text or "").strip()
    ]
    return " ".join(values)


def _shape_block_id(shape: ET.Element, shape_index: int) -> str:
    for element in shape.iter():
        if element.tag.endswith("}cNvPr") and element.attrib.get("id"):
            return element.attrib["id"]
    return str(shape_index)


def _placeholder_type(shape: ET.Element) -> str | None:
    for element in shape.iter():
        if element.tag.endswith("}ph"):
            return element.attrib.get("type")
    return None


def _bbox_emu(shape: ET.Element) -> BoundingBoxEmu | None:
    for transform in shape.iter():
        if not transform.tag.endswith("}xfrm"):
            continue
        off = next((child for child in transform if child.tag.endswith("}off")), None)
        ext = next((child for child in transform if child.tag.endswith("}ext")), None)
        if off is None or ext is None:
            return None
        try:
            return BoundingBoxEmu(
                x=int(off.attrib["x"]),
                y=int(off.attrib["y"]),
                cx=int(ext.attrib["cx"]),
                cy=int(ext.attrib["cy"]),
            )
        except (KeyError, ValueError):
            return None
    return None


def _relationship_target(relationship: ET.Element | None) -> str | None:
    if relationship is None:
        return None
    target = relationship.attrib.get("Target")
    if not target:
        return None
    if target.startswith("/"):
        return posixpath.normpath(target.lstrip("/"))
    return posixpath.normpath(posixpath.join("ppt/slides", target))


def _source_note_candidates(text_fragments: list[str]) -> list[str]:
    return [fragment for fragment in text_fragments if SOURCE_NOTE_RE.search(fragment)]
