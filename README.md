# Zaigo ACME Brand Reviewer

Private case-study repository for a low-noise PPTX brand-compliance reviewer.

## Current Status

The current vertical slice supports:

1. PPTX upload
2. Slide parsing
3. Deterministic high-confidence findings
4. Reviewer-friendly per-slide review UI
5. Password-protected demo deployment
6. Best-effort slide thumbnails as reviewer aids

## Principles

- Deterministic checks first
- Low false-positive rate
- Explainable findings
- No hardcoding to the provided decks
- No private case assets committed to git
- Uploaded PPTX files are processed transiently, not exposed as public assets

## Structure

- `apps/api/` - FastAPI parsing, findings, and thumbnail pipeline
- `apps/web/` - Next.js reviewer UI and same-origin API proxy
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

Frontend auth/env names:

- `APP_PASSWORD` - demo password used by the frontend login route
- `APP_AUTH_SECRET` - server-only HMAC signing secret for the session cookie
- `ZAIGO_BACKEND_PROXY_SECRET` - server-only secret forwarded by the web proxy
  to the backend `/decks` endpoint

Render builds use pnpm with dependency build scripts ignored for deterministic
free-tier deploys; the repo explicitly suppresses known optional native build
script prompts for Next.js transitive dependencies via pnpm build-script policy.

## Backend Development

From the backend app directory:

```bash
cd apps/api
uv sync --extra dev
uv run uvicorn --app-dir src zaigo_api.main:app \
  --reload \
  --host 127.0.0.1 \
  --port ${API_PORT:-8000}
```

Backend env names:

- `ZAIGO_PROXY_SHARED_SECRET` - if set, backend `/decks` requires matching
  `X-Zaigo-Proxy-Secret` from the frontend proxy
- `ZAIGO_PDF_RENDER_TIMEOUT_SECONDS` - best-effort thumbnail PDF conversion timeout
- `ZAIGO_PNG_RENDER_TIMEOUT_SECONDS` - best-effort thumbnail PNG conversion timeout
- `ZAIGO_MAX_RENDERED_SLIDES` - max slides rendered as thumbnails
- `ZAIGO_MAX_TOTAL_THUMBNAIL_DATA_URL_BYTES` - total thumbnail payload budget
- `ZAIGO_MAX_PNG_BYTES_PER_SLIDE` - per-slide PNG payload budget

Run the current backend checks:

```bash
cd apps/api
uv run pytest -q
PYTHONPATH=src uv run python -m compileall -q src tests
```

## Demo Deployment Notes

Final reviewer app URL:

- <https://zaigo-acme-brand-reviewer-web.onrender.com>

The deployed app is password protected at the frontend. The backend health check
remains public, while direct backend `/decks` access is blocked when
`ZAIGO_PROXY_SHARED_SECRET` is configured. The backend URL is an internal support
target for the frontend proxy, not the primary reviewer entry point.

Render free-tier trade-offs are intentional for this case study:

- services can sleep when idle, so first access may have cold-start latency;
- real deck analysis can take around 1-2+ minutes when thumbnails are rendered;
- thumbnail rendering is a best-effort reviewer aid and does not change finding
  logic;
- thumbnails are not a visual/layout compliance verdict;
- thumbnail failure should not block slide-level findings;
- uploaded PPTX files are processed transiently with no database, persistent
  storage, or public asset URL.
