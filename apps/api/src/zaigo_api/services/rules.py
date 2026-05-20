from __future__ import annotations

import re
from collections.abc import Iterable

from zaigo_api.schemas import BrandRule, DeckAnalysis, Finding, SlideAnalysis

DRAFT_RE = re.compile(r"\bdraft\b", re.IGNORECASE)
PERCENTILE_RE = re.compile(r"\bpercentile\b", re.IGNORECASE)
PRIVACY_HINT_RE = re.compile(r"\b(confidentiality|privacy)\b", re.IGNORECASE)
BUSINESS_CONTEXT_RE = re.compile(r"\b(compensation|peer|review|assessment|analysis|board)\b", re.IGNORECASE)


def apply_deterministic_rules(deck: DeckAnalysis) -> DeckAnalysis:
    slides: list[SlideAnalysis] = []
    deck_findings: list[Finding] = _dedupe_findings(_find_deck_findings(deck.slides))

    for slide in deck.slides:
        slide_findings = _dedupe_findings(_find_slide_findings(slide))
        slides.append(slide.model_copy(update={"findings": slide_findings}))
        deck_findings.extend(slide_findings)

    return deck.model_copy(update={"analysis_status": "analyzed", "slides": slides, "findings": deck_findings})


def _dedupe_findings(findings: Iterable[Finding]) -> list[Finding]:
    unique: dict[tuple[int | None, str], Finding] = {}
    for finding in findings:
        key = (finding.slide_number, finding.rule_key)
        unique.setdefault(key, finding)
    return list(unique.values())


def _find_slide_findings(slide: SlideAnalysis) -> list[Finding]:
    findings: list[Finding] = []
    text = " \n ".join(slide.text_fragments)
    if DRAFT_RE.search(text):
        findings.append(
            _build_finding(
                slide_number=slide.slide_number,
                rule_key="visible_draft_marker",
                title="Visible draft marker",
                summary="Slide text contains a visible DRAFT marker.",
                severity="high",
                confidence=0.98,
                evidence=_evidence_fragments(slide.text_fragments, DRAFT_RE),
            )
        )

    if PERCENTILE_RE.search(text) and "%ile" not in text.lower():
        findings.append(
            _build_finding(
                slide_number=slide.slide_number,
                rule_key="percentile_wording",
                title="Percentile wording should use %ile",
                summary="Slide text uses 'percentile' where the brand convention expects %ile.",
                severity="medium",
                confidence=0.93,
                evidence=_evidence_fragments(slide.text_fragments, PERCENTILE_RE),
            )
        )

    return findings


def _find_deck_findings(slides: list[SlideAnalysis]) -> list[Finding]:
    deck_text = " \n ".join(fragment for slide in slides for fragment in slide.text_fragments)
    if not deck_text:
        return []
    if not BUSINESS_CONTEXT_RE.search(deck_text):
        return []
    if PRIVACY_HINT_RE.search(deck_text):
        return []
    return [
        _build_finding(
            slide_number=None,
            rule_key="missing_confidentiality_privacy_statement",
            title="Confidentiality / privacy statement missing",
            summary="Business-context deck text does not mention confidentiality or privacy.",
            severity="medium",
            confidence=0.74,
            evidence=_evidence_fragments([deck_text], BUSINESS_CONTEXT_RE),
        )
    ]


def _build_finding(
    *,
    slide_number: int | None,
    rule_key: str,
    title: str,
    summary: str,
    severity: str,
    confidence: float,
    evidence: list[str],
) -> Finding:
    return Finding(
        finding_id=f"slide_{slide_number or 'deck'}_{rule_key}",
        rule_key=rule_key,
        title=title,
        summary=summary,
        severity=severity,  # type: ignore[arg-type]
        confidence=confidence,
        slide_number=slide_number,
        evidence=evidence,
        brand_rule=BrandRule(
            rule_key=rule_key,
            title=title,
            category="deterministic",
            description=summary,
            severity=severity,  # type: ignore[arg-type]
        ),
    )


def _evidence_fragments(fragments: list[str], pattern: re.Pattern[str]) -> list[str]:
    return [fragment for fragment in fragments if pattern.search(fragment)]
