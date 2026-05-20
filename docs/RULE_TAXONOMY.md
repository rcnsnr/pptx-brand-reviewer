# Rule Taxonomy

## Detection Philosophy

Default to conservative, deterministic, high-confidence findings.
Heuristic or AI-assisted findings must be labeled clearly and kept secondary.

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
