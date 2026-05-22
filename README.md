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

## Frontend Development

From the frontend app directory:

```bash
cd apps/web
corepack pnpm install
npm run dev
```

The web app calls the backend through its same-origin proxy route. Configure the
backend target with server-only env var `ZAIGO_API_BASE_URL`; no browser-exposed
API secret is required.

Render builds use pnpm with dependency build scripts ignored for deterministic
free-tier deploys; the repo explicitly suppresses known optional native build
script prompts for Next.js transitive dependencies via pnpm build-script policy.

## Backend Development

From the backend app directory:

```bash
cd apps/api
uv sync --extra dev
uv run uvicorn zaigo_api.main:app --reload --host 127.0.0.1 --port ${API_PORT:-8000}
```

Run the current backend checks:

```bash
cd apps/api
uv run pytest -q
PYTHONPATH=src uv run python -m compileall -q src tests
```

Current backend scope is contract and parser scaffold only: upload, health,
normalized response models, temporary workdir handling, slide count, text
fragments, shape/table counts, and a notes-present hook. Rule logic, AI,
frontend, password gate, and deployment are intentionally out of this slice.
