# Rule Taxonomy

## Detection Philosophy

Default to conservative, deterministic, high-confidence findings.
Heuristic or AI-assisted findings must be labeled clearly and kept secondary.

## Implemented in Slice 3A

The current backend implements only these text-first deterministic checks:

1. Visible `DRAFT` markers in extracted slide text
2. `Percentile` wording that should use `%ile`
3. Duplicate finding collapse for the same slide and rule

No layout, footer, semantic, AI, or parser-enrichment checks are implemented in
Slice 3A.

## Rule Source Classification

### Guideline-backed

Rules in this group are directly supported by `ACME-brand-guidelines.md` and can
be high-confidence when the parser exposes the required signal.

- Visible draft markers
- Percentile wording should use `%ile`
- Confidentiality / privacy statement presence and exact legal language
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
- Visual spacing or overlap judgments without rendering or layout support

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
