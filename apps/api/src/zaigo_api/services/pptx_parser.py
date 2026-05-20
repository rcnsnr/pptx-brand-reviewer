from __future__ import annotations

import re
import zipfile
from dataclasses import dataclass
from pathlib import Path
from xml.etree import ElementTree as ET

from zaigo_api.schemas import SlideAnalysis

SLIDE_XML_RE = re.compile(r"^ppt/slides/slide(\d+)\.xml$")
SLIDE_RELS_RE = re.compile(r"^ppt/slides/_rels/slide(\d+)\.xml\.rels$")
NOTES_REL_TYPE = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/notesSlide"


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
        {
            int(match.group(1))
            for name in names
            if (match := SLIDE_XML_RE.match(name)) is not None
        }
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
    tables = [element for element in root.iter() if element.tag.endswith("}tbl")]
    title = text_fragments[0] if text_fragments else None
    notes_present = _notes_present(archive, slide_number)
    return SlideAnalysis(
        slide_number=slide_number,
        title=title,
        text_fragments=text_fragments,
        notes_present=notes_present,
        shape_count=len(shapes),
        table_count=len(tables),
        findings=[],
    )


def _notes_present(archive: zipfile.ZipFile, slide_number: int) -> bool:
    rels_name = f"ppt/slides/_rels/slide{slide_number}.xml.rels"
    if rels_name not in archive.namelist():
        return False
    root = ET.fromstring(archive.read(rels_name))
    for rel in root.findall("{http://schemas.openxmlformats.org/package/2006/relationships}Relationship"):
        if rel.attrib.get("Type") == NOTES_REL_TYPE:
            return True
    return False
