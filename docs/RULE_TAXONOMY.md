# Rule Taxonomy

## Detection Philosophy

Default to conservative, deterministic, high-confidence findings.
Heuristic or AI-assisted findings must be labeled clearly and kept secondary.

## Implemented through the current vertical slice

The backend currently implements only these text-first deterministic checks:

1. Visible `DRAFT` markers in extracted slide text
2. `Percentile` wording that should use `%ile`
3. Expected confidentiality language not detected in extracted slide text
   - limited text-only check; does not verify exact legal wording, footer position, or overlap
4. `Incumbent` wording where `Executive` is preferred
   - text-only terminology check; does not claim table/header detection
5. Duplicate finding collapse for the same slide and rule

No layout, footer-position, semantic, AI, or parser-enrichment checks are implemented in this slice.

## Parser contract

The parser exposes conservative OOXML structure fields for future rules:

- text blocks
- table rows/cells
- chart relationships
- source-note text candidates

This contract does not add visual/layout findings by itself.

## Thumbnail contract

Slides may carry an optional thumbnail status contract for reviewer UI support.
Thumbnail rendering is a best-effort reviewer aid only and does not create visual/layout findings.

## Rule Source Classification

### Guideline-backed

Rules in this group are supported by a sample ACME brand-guideline packet and can be treated as high-confidence when the parser exposes the required signal.

- Visible draft markers
- Percentile wording should use `%ile`
- Confidentiality statement presence and exact legal language when the expected text is locked
- Title overflow beyond 3 lines
- Footnote marker matching
- Table header terminology for employee tables

### Sample-backed / inferred

Rules in this group are observed in annotated examples or cross-slide consistency notes. They should not be treated as hard brand rules without additional confirmation.

- Key / legend terminology consistency
- Key / legend item order consistency
- Client-name consistency such as `Goofy` vs longer variants
- First-column margin expectations beyond written guidance
- Revenue scale label expectations where the guideline marks the idea as informative or TODO

### Unsupported / ambiguous

Rules in this group need more source evidence before implementation.

- Company-name punctuation fixes without a canonical company-name source
- Business-content judgment such as whether merged rationale cells are intended
- Visual spacing or overlap judgments without additional fidelity validation

## Future heuristic candidates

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
