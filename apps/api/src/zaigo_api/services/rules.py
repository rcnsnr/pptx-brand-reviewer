from __future__ import annotations

import re
from collections.abc import Sequence

from zaigo_api.schemas import BrandRule, DeckAnalysis, Finding, SlideAnalysis

EVIDENCE_MAX_CHARS = 180

DRAFT_RULE = BrandRule(
    rule_key="visible_draft_marker",
    title="Visible draft marker",
    category="text",
    description="Flags visible DRAFT markers in slide text.",
    severity="high",
)

PERCENTILE_RULE = BrandRule(
    rule_key="percentile_should_use_ile",
    title="Use %ile instead of Percentile",
    category="terminology",
    description="Flags Percentile wording when the expected shorthand is %ile.",
    severity="medium",
)

DRAFT_RE = re.compile(r"\bdraft\b", re.IGNORECASE)
PERCENTILE_RE = re.compile(r"\bpercentile\b", re.IGNORECASE)


def analyze_deck(deck: DeckAnalysis) -> DeckAnalysis:
    findings = detect_findings(deck.slides)
    findings_by_slide = _findings_by_slide(findings)
    analyzed_slides = [
        slide.model_copy(update={"findings": findings_by_slide.get(slide.slide_number, [])})
        for slide in deck.slides
    ]
    return deck.model_copy(
        update={
            "analysis_status": "analyzed",
            "slides": analyzed_slides,
            "findings": findings,
        }
    )


def detect_findings(slides: Sequence[SlideAnalysis]) -> list[Finding]:
    candidates: list[Finding] = []
    for slide in slides:
        candidates.extend(_visible_draft_findings(slide))
        candidates.extend(_percentile_findings(slide))
    return _collapse_duplicates(candidates)


def _visible_draft_findings(slide: SlideAnalysis) -> list[Finding]:
    evidence = _matching_evidence(slide.text_fragments, DRAFT_RE)
    if not evidence:
        return []
    return [
        Finding(
            finding_id=_finding_id(slide.slide_number, DRAFT_RULE.rule_key),
            rule_key=DRAFT_RULE.rule_key,
            title=DRAFT_RULE.title,
            summary="Visible DRAFT marker found in slide text.",
            severity=DRAFT_RULE.severity,
            confidence=1.0,
            slide_number=slide.slide_number,
            evidence=evidence,
            brand_rule=DRAFT_RULE,
        )
    ]


def _percentile_findings(slide: SlideAnalysis) -> list[Finding]:
    evidence = _matching_evidence(slide.text_fragments, PERCENTILE_RE)
    if not evidence:
        return []
    return [
        Finding(
            finding_id=_finding_id(slide.slide_number, PERCENTILE_RULE.rule_key),
            rule_key=PERCENTILE_RULE.rule_key,
            title=PERCENTILE_RULE.title,
            summary="Use %ile instead of Percentile terminology.",
            severity=PERCENTILE_RULE.severity,
            confidence=1.0,
            slide_number=slide.slide_number,
            evidence=evidence,
            brand_rule=PERCENTILE_RULE,
        )
    ]


def _matching_evidence(fragments: Sequence[str], pattern: re.Pattern[str]) -> list[str]:
    evidence: list[str] = []
    seen: set[str] = set()
    for fragment in fragments:
        if not pattern.search(fragment):
            continue
        normalized = _normalize_evidence(fragment)
        if normalized and normalized not in seen:
            evidence.append(normalized)
            seen.add(normalized)
    return evidence


def _normalize_evidence(value: str) -> str:
    normalized = " ".join(value.split())
    if len(normalized) <= EVIDENCE_MAX_CHARS:
        return normalized
    return f"{normalized[: EVIDENCE_MAX_CHARS - 1]}…"


def _collapse_duplicates(findings: Sequence[Finding]) -> list[Finding]:
    collapsed: dict[tuple[int | None, str], Finding] = {}
    for finding in findings:
        key = (finding.slide_number, finding.rule_key)
        existing = collapsed.get(key)
        if existing is None:
            collapsed[key] = finding
            continue
        collapsed[key] = existing.model_copy(
            update={"evidence": _merge_evidence(existing.evidence, finding.evidence)}
        )
    return list(collapsed.values())


def _merge_evidence(left: Sequence[str], right: Sequence[str]) -> list[str]:
    merged: list[str] = []
    seen: set[str] = set()
    for item in [*left, *right]:
        if item not in seen:
            merged.append(item)
            seen.add(item)
    return merged


def _findings_by_slide(findings: Sequence[Finding]) -> dict[int, list[Finding]]:
    by_slide: dict[int, list[Finding]] = {}
    for finding in findings:
        if finding.slide_number is None:
            continue
        by_slide.setdefault(finding.slide_number, []).append(finding)
    return by_slide


def _finding_id(slide_number: int, rule_key: str) -> str:
    return f"slide-{slide_number}:{rule_key}"
