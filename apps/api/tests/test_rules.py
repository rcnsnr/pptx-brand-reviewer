from __future__ import annotations

from datetime import UTC, datetime

from zaigo_api.schemas import DeckAnalysis, SlideAnalysis
from zaigo_api.services.rules import analyze_deck, detect_findings


def _slide(slide_number: int, text_fragments: list[str]) -> SlideAnalysis:
    return SlideAnalysis(slide_number=slide_number, text_fragments=text_fragments)


def _deck(slides: list[SlideAnalysis]) -> DeckAnalysis:
    return DeckAnalysis(
        deck_id="deck_test",
        original_filename="synthetic.pptx",
        uploaded_at=datetime(2026, 1, 1, tzinfo=UTC),
        file_size_bytes=123,
        slide_count=len(slides),
        analysis_status="parsed",
        slides=slides,
        findings=[],
    )


def test_detect_findings_flags_visible_draft_text() -> None:
    findings = detect_findings([_slide(1, ["Quarterly results", "DRAFT for review"])])

    assert len(findings) == 1
    finding = findings[0]
    assert finding.rule_key == "visible_draft_marker"
    assert finding.finding_id == "slide-1:visible_draft_marker"
    assert finding.slide_number == 1
    assert finding.confidence == 1.0
    assert finding.evidence == ["DRAFT for review"]


def test_detect_findings_flags_percentile_terminology() -> None:
    findings = detect_findings([_slide(2, ["90th Percentile benchmark"])])

    assert len(findings) == 1
    finding = findings[0]
    assert finding.rule_key == "percentile_should_use_ile"
    assert finding.summary == "Use %ile instead of Percentile terminology."
    assert finding.finding_id == "slide-2:percentile_should_use_ile"
    assert finding.evidence == ["90th Percentile benchmark"]


def test_detect_findings_collapses_duplicate_findings_per_slide_and_rule() -> None:
    findings = detect_findings([_slide(3, ["DRAFT", "draft", "DRAFT", "Percentile", "percentile"])])

    by_rule = {finding.rule_key: finding for finding in findings}
    assert sorted(by_rule) == ["percentile_should_use_ile", "visible_draft_marker"]
    assert by_rule["visible_draft_marker"].evidence == ["DRAFT", "draft"]
    assert by_rule["percentile_should_use_ile"].evidence == ["Percentile", "percentile"]


def test_analyze_deck_attaches_collapsed_findings_to_deck_and_slides() -> None:
    deck = _deck(
        [
            _slide(1, ["DRAFT", "DRAFT"]),
            _slide(2, ["Use Percentile label"]),
            _slide(3, ["Clean slide"]),
        ]
    )

    analyzed = analyze_deck(deck)

    assert analyzed.analysis_status == "analyzed"
    assert [finding.rule_key for finding in analyzed.findings] == [
        "visible_draft_marker",
        "percentile_should_use_ile",
    ]
    assert [finding.rule_key for finding in analyzed.slides[0].findings] == ["visible_draft_marker"]
    assert [finding.rule_key for finding in analyzed.slides[1].findings] == [
        "percentile_should_use_ile"
    ]
    assert analyzed.slides[2].findings == []
    assert deck.analysis_status == "parsed"
    assert deck.findings == []
