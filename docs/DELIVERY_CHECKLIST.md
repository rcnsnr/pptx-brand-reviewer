# Delivery Checklist

Public showcase readiness checklist for the PPTX brand reviewer.

## Repo Safety

- [x] No `.env` or real credentials committed
- [x] No raw private PPTX / PDF assets committed
- [x] No home-directory paths or internal framework references leaked
- [x] No private symlinked agent/runtime surfaces committed

## Product Baseline

- [x] Upload flow works
- [x] Parser returns normalized deck analysis
- [x] Deterministic findings are explainable
- [x] Review UI supports per-slide inspection
- [x] Password gate protects the workspace

## Showcase QA

- [x] Findings manually spot-checked against synthetic or local sample decks
- [x] README is honest about limitations
- [x] No file-specific hacks are required for the tested decks
- [x] Local run instructions are reproducible
- [x] Screenshots are sanitized and public-safe

## Intentionally Out of Scope

- Production-grade authentication and user management
- Database-backed review state or persistent uploaded-file storage
- Automatic visual/layout overlap scoring
- AI-assisted findings
- Hosted live demo for the public repo
