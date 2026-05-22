# Rule Taxonomy

## Detection Philosophy

Default to conservative, deterministic, high-confidence findings.
Heuristic or AI-assisted findings must be labeled clearly and kept secondary.

## Implemented through Slice 3B1

The current backend implements only these text-first deterministic checks:

1. Visible `DRAFT` markers in extracted slide text
2. `Percentile` wording that should use `%ile`
3. Expected confidentiality language not detected in extracted slide text
   - limited text-only check; does not verify exact legal wording, footer
     position, or overlap
4. `Incumbent` wording where `Executive` is preferred
   - text-only terminology check; does not claim table/header detection
5. Duplicate finding collapse for the same slide and rule

No layout, footer-position, semantic, AI, or parser-enrichment checks are
implemented through Slice 3B1.

## Parser contract through Slice 3B2a

The parser now exposes conservative OOXML structure fields for future rules:
text blocks, table rows/cells, chart relationships, and source-note text
candidates. Slice 3B2a does not add new findings or layout/render claims.

## Thumbnail contract through Slice 4B1

Slides may carry an optional thumbnail status contract for reviewer UI support.
Slice 4B1 only reports whether thumbnail rendering is `rendered`, `unavailable`,
or `failed`; it does not add layout/render-based rules or visual overlap claims.

## Runtime thumbnail aid through Slice 4B2d

The backend can render first-12-slide PPTX thumbnails through a Docker-hosted
LibreOffice -> PDF -> PNG path when capability is available. These thumbnails
are best-effort reviewer aids only: Render free cold starts, shared CPU, or
conversion timeouts fall back to the thumbnail status contract; findings remain
text-first and no visual/layout findings are generated. Hosting-specific
thumbnail timeouts and payload caps can be tuned through environment variables;
invalid values fall back to safe defaults and must not affect finding generation.
When the thumbnail data URL budget is tight, slides with deterministic findings
keep priority over slides with no findings; this is a reviewer-UX aid and still
does not create visual/layout findings.

## Rule Source Classification

### Guideline-backed

Rules in this group are directly supported by `ACME-brand-guidelines.md` and can
be high-confidence when the parser exposes the required signal.

- Visible draft markers
- Percentile wording should use `%ile`
- Confidentiality statement presence and exact legal language when the expected
  text is locked
- Title overflow beyond 3 lines
- Footnote marker matching
- Table header terminology for employee tables

### Sample-backed / inferred

Rules in this group are observed in annotated samples or cross-slide consistency
notes. They should not be treated as hard brand rules without additional
confirmation.

- Key / legend terminology consistency
- Key / legend item order consistency
- Client-name consistency such as `Goofy` vs longer variants
- First-column margin expectations beyond the written guideline
- Revenue scale label expectations where the guideline marks the idea as
  informative or TODO

### Unsupported / ambiguous

Rules in this group need more source evidence before implementation.

- Company-name punctuation fixes without a canonical company-name source
- Business-content judgment such as whether merged rationale cells are intended
- Visual spacing or overlap judgments are not implemented in this MVP; they need
  additional fidelity validation to avoid noisy false positives

## Initial Deterministic Rule Families

1. Visible draft markers
2. Confidentiality / privacy statement missing
3. Confidentiality / privacy statement displaced or overlapped
4. Percentile wording should use `%ile`
5. Table header terminology mismatches
6. Title overflow or excessive line count
7. Key / legend terminology inconsistency
8. Duplicate finding collapse across the same slide

## Future Heuristic Candidates

- Footer overlap heuristics
- Title position drift
- Table color / zebra-striping anomalies
- Footnote marker mismatch
- Bullet parallelism
- Visual clutter / hierarchy review

## Noise Gate

- High-confidence deterministic findings show by default
- Heuristics default to medium confidence
- Low-confidence findings stay hidden or collapsed
