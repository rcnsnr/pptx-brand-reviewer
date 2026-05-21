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
- Rendering: capability-probed LibreOffice path; Slice 4B1 exposes only the
  thumbnail contract and safe `unavailable` fallback, not full PDF/PNG rendering
- Frontend: Next.js + TypeScript

## Safety Constraints

- Uploaded source files are not public assets
- Secrets live in env vars only
- App must remain usable without AI
- Repo must not contain internal framework-specific private surfaces
- Thumbnail generation must not make deck upload fail when rendering capability
  is unavailable
