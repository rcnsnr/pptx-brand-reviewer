# Zaigo ACME Brand Reviewer

Private case-study repository for a low-noise PPTX brand-compliance reviewer.

## Current Status

This repository is bootstrapped for implementation.
The first goal is a working vertical slice:

1. PPTX upload
2. Slide parsing
3. Deterministic high-confidence findings
4. Reviewer-friendly per-slide review UI
5. Password-protected demo deployment

## Principles

- Deterministic checks first
- Low false-positive rate
- Explainable findings
- No hardcoding to the provided decks
- No private case assets committed to git

## Planned Structure

- `apps/api/` - backend parsing and findings pipeline
- `apps/web/` - review UI
- `docs/` - architecture, plan, rule taxonomy, checklist
- `samples/` - local-only test assets and future synthetic fixtures
- `scripts/` - local helper scripts

## Local Asset Boundary

Provided case-study source assets stay outside versioned source control.
This repository should remain safe to share privately with reviewers without
leaking local machine or internal framework details.
