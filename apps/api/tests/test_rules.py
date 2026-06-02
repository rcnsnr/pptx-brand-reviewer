from __future__ import annotations

from datetime import UTC, datetime

from brand_reviewer_api.schemas import DeckAnalysis, SlideAnalysis
from brand_reviewer_api.services.rules import analyze_deck, detect_findings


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
    findings = detect_findings(
        [_slide(1, ["These materials are confidential", "Quarterly results", "DRAFT for review"])]
    )

    assert len(findings) == 1
    finding = findings[0]
    assert finding.rule_key == "visible_draft_marker"
    assert finding.finding_id == "slide-1:visible_draft_marker"
    assert finding.slide_number == 1
    assert finding.confidence == 1.0
    assert finding.evidence == ["DRAFT for review"]


def test_detect_findings_flags_percentile_terminology() -> None:
    findings = detect_findings(
        [_slide(2, ["These materials are confidential", "90th Percentile benchmark"])]
    )

    assert len(findings) == 1
    finding = findings[0]
    assert finding.rule_key == "percentile_should_use_ile"
    assert finding.title == "Use `%ile` abbreviation"
    assert finding.summary == "Replace `Percentile` with `%ile` to match ACME terminology."
    assert finding.finding_id == "slide-2:percentile_should_use_ile"
    assert finding.evidence == ["90th Percentile benchmark"]


def test_detect_findings_collapses_duplicate_findings_per_slide_and_rule() -> None:
    findings = detect_findings(
        [
            _slide(
                3,
                [
                    "These materials are confidential",
                    "DRAFT",
                    "draft",
                    "DRAFT",
                    "Percentile",
                    "percentile",
                ],
            )
        ]
    )

    by_rule = {finding.rule_key: finding for finding in findings}
    assert sorted(by_rule) == ["percentile_should_use_ile", "visible_draft_marker"]
    assert by_rule["visible_draft_marker"].evidence == ["DRAFT", "draft"]
    assert by_rule["percentile_should_use_ile"].evidence == ["Percentile", "percentile"]


def test_detect_findings_flags_missing_confidentiality_language_carefully() -> None:
    findings = detect_findings([_slide(4, ["Quarterly update", "Clean slide"])])

    assert len(findings) == 1
    finding = findings[0]
    assert finding.rule_key == "confidentiality_statement_missing"
    assert finding.finding_id == "slide-4:confidentiality_statement_missing"
    assert (
        finding.summary
        == "Expected confidentiality language was not detected in extracted slide text."
    )
    assert finding.confidence == 0.75
    assert finding.evidence == []


def test_detect_findings_does_not_flag_confidentiality_when_term_is_present() -> None:
    findings = detect_findings([_slide(5, ["Confidentiality notice", "Clean slide"])])

    assert findings == []


def test_detect_findings_flags_incumbent_without_header_claim() -> None:
    findings = detect_findings(
        [_slide(6, ["These materials are confidential", "Incumbent", "Incumbency planning"])]
    )

    assert len(findings) == 1
    finding = findings[0]
    assert finding.rule_key == "incumbent_term_used"
    assert finding.finding_id == "slide-6:incumbent_term_used"
    assert finding.title == "Use Executive terminology"
    assert (
        finding.summary
        == "Replace `Incumbent` with `Executive` where employee-table terminology is expected."
    )
    assert finding.confidence == 0.75
    assert finding.evidence == ["Incumbent"]


def test_analyze_deck_attaches_collapsed_findings_to_deck_and_slides() -> None:
    deck = _deck(
        [
            _slide(1, ["These materials are confidential", "DRAFT", "DRAFT"]),
            _slide(2, ["These materials are confidential", "Use Percentile label"]),
            _slide(3, ["Clean slide"]),
        ]
    )

    analyzed = analyze_deck(deck)

    assert analyzed.analysis_status == "analyzed"
    assert [finding.rule_key for finding in analyzed.findings] == [
        "visible_draft_marker",
        "percentile_should_use_ile",
        "confidentiality_statement_missing",
    ]
    assert [finding.rule_key for finding in analyzed.slides[0].findings] == ["visible_draft_marker"]
    assert [finding.rule_key for finding in analyzed.slides[1].findings] == [
        "percentile_should_use_ile"
    ]
    assert [finding.rule_key for finding in analyzed.slides[2].findings] == [
        "confidentiality_statement_missing"
    ]
    assert deck.analysis_status == "parsed"
    assert deck.findings == []
