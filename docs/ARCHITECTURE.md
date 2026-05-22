# Architecture

## Target Shape

A simple modular monolith with two app surfaces:

- `apps/api/`: ingest, PPTX parsing, finding generation, optional rendering orchestration
- `apps/web/`: upload flow, review UI, password gate

## Core Flow

1. User uploads PPTX
2. Backend creates temporary work area
3. PPTX is parsed into normalized slide data
4. Deterministic rules generate findings
5. Optional thumbnail rendering runs as reviewer aid
6. Frontend presents per-slide review panels and accept / reject actions

## Technology Direction

- Backend: FastAPI + Python
- PPTX parsing: `python-pptx` plus direct OOXML parsing where needed
- Parser contract: preserves flat text metadata and adds conservative OOXML
  structure fields for text blocks, tables, charts, and source-note candidates
- Rendering: Docker-hosted, capability-probed LibreOffice/poppler path; Slice
  4B2b adds first-12-slide PPTX -> PDF -> PNG thumbnail generation as a
  reviewer aid, and Slice 4B2d makes thumbnail timeouts/caps env-tunable
- Frontend: Next.js + TypeScript

## Safety Constraints

- Uploaded source files are not public assets
- Secrets live in env vars only
- App must remain usable without AI
- Repo must not contain internal framework-specific private surfaces
- Thumbnail generation is a best-effort reviewer aid, not a visual/layout
  compliance signal
- Thumbnail generation must not make deck upload fail when rendering capability
  is unavailable, slow, or conversion fails
- Render free cold starts and shared CPU can make LibreOffice conversion slow or
  timeout; this degrades to the thumbnail fallback while findings remain usable
- Render thumbnail timeout and payload guardrails can be tuned with environment
  variables for the hosting tier; invalid values fall back to safe defaults.
  Supported knobs: `ZAIGO_PDF_RENDER_TIMEOUT_SECONDS`,
  `ZAIGO_PNG_RENDER_TIMEOUT_SECONDS`, `ZAIGO_MAX_RENDERED_SLIDES`,
  `ZAIGO_MAX_TOTAL_THUMBNAIL_DATA_URL_BYTES`, and
  `ZAIGO_MAX_PNG_BYTES_PER_SLIDE`.
- When the data URL payload budget is tight, thumbnail assignment prefers
  slides with deterministic findings before slides with no findings; every
  slide still receives a controlled thumbnail status.
