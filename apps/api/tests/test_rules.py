from __future__ import annotations

from datetime import datetime, timezone

from zaigo_api.schemas import DeckAnalysis, SlideAnalysis
from zaigo_api.services.rules import apply_deterministic_rules


def _deck_with_slide(text_fragments: list[str]) -> DeckAnalysis:
    return DeckAnalysis(
        deck_id="deck_test",
        original_filename="sample.pptx",
        uploaded_at=datetime(2026, 1, 1, tzinfo=timezone.utc),
        file_size_bytes=123,
        slide_count=1,
        analysis_status="parsed",
        slides=[
            SlideAnalysis(
                slide_number=1,
                title=text_fragments[0] if text_fragments else None,
                text_fragments=text_fragments,
                notes_present=False,
                shape_count=1,
                table_count=0,
                findings=[],
            )
        ],
        findings=[],
    )


def test_apply_deterministic_rules_emits_conservative_findings_and_collapses_duplicates() -> None:
    deck = _deck_with_slide([
        "DRAFT",
        "Body mentions percentile and another DRAFT marker",
        "percentile",
    ])

    analyzed = apply_deterministic_rules(deck)

    assert analyzed.analysis_status == "analyzed"
    assert len(analyzed.findings) == 2
    assert {finding.rule_key for finding in analyzed.findings} == {"visible_draft_marker", "percentile_wording"}
    assert len(analyzed.slides[0].findings) == 2
    assert analyzed.slides[0].findings[0].confidence >= 0.93
    assert analyzed.slides[0].findings[1].confidence >= 0.93
    assert analyzed.findings[0].slide_number == 1


def test_apply_deterministic_rules_flags_missing_confidentiality_statement_for_business_context() -> None:
    deck = DeckAnalysis(
        deck_id="deck_test",
        original_filename="sample.pptx",
        uploaded_at=datetime(2026, 1, 1, tzinfo=timezone.utc),
        file_size_bytes=123,
        slide_count=2,
        analysis_status="parsed",
        slides=[
            SlideAnalysis(
                slide_number=1,
                title="Peer group assessment",
                text_fragments=["Peer group assessment", "Compensation review"],
                notes_present=False,
                shape_count=1,
                table_count=0,
                findings=[],
            ),
            SlideAnalysis(
                slide_number=2,
                title="Appendix",
                text_fragments=["Appendix", "Board analysis"],
                notes_present=False,
                shape_count=1,
                table_count=0,
                findings=[],
            ),
        ],
        findings=[],
    )

    analyzed = apply_deterministic_rules(deck)

    assert any(finding.rule_key == "missing_confidentiality_privacy_statement" for finding in analyzed.findings)
    assert any(finding.slide_number is None for finding in analyzed.findings)
