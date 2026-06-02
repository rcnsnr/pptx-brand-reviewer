# Architecture

## Target Shape

A simple modular monolith with two app surfaces:

- `apps/api/`: ingest, PPTX parsing, finding generation, optional rendering orchestration
- `apps/web/`: upload flow, review UI, password gate

## Core Flow

1. User uploads PPTX
2. Backend creates a temporary work area
3. PPTX is parsed into normalized slide data
4. Deterministic rules generate findings
5. Optional thumbnail rendering runs as a reviewer aid
6. Frontend presents per-slide review panels and accept/reject actions

## Technology Direction

- Backend: FastAPI + Python
- PPTX parsing: `python-pptx` plus direct OOXML parsing where needed
- Parser contract: flat text metadata plus conservative OOXML structure fields for text blocks, tables, charts, and source-note candidates
- Rendering: capability-probed LibreOffice/poppler path for bounded PPTX → PDF → PNG thumbnail generation
- Frontend: Next.js + TypeScript

## Safety Constraints

- Uploaded source files are not public assets
- Secrets live in env vars only
- App remains usable without AI
- Repo must not contain internal framework-specific private surfaces
- Thumbnail generation is a best-effort reviewer aid, not a visual/layout compliance signal
- Thumbnail generation must not make deck upload fail when rendering capability is unavailable, slow, or conversion fails
- Low-resource or shared-CPU hosts can make conversion slow or timeout; findings must still remain usable
- Render timeout and payload guardrails are env-tunable; invalid values fall back to safe defaults
- Supported knobs:
  - `BRAND_REVIEWER_PDF_RENDER_TIMEOUT_SECONDS`
  - `BRAND_REVIEWER_PNG_RENDER_TIMEOUT_SECONDS`
  - `BRAND_REVIEWER_MAX_RENDERED_SLIDES`
  - `BRAND_REVIEWER_MAX_TOTAL_THUMBNAIL_DATA_URL_BYTES`
  - `BRAND_REVIEWER_MAX_PNG_BYTES_PER_SLIDE`
- When the thumbnail data URL budget is tight, slides with deterministic findings are prioritized over slides with no findings
