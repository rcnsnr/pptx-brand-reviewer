# Delivery Checklist

## Repo Safety

- [ ] No `.env` or real credentials committed
- [ ] No raw private PPTX / PDF assets committed
- [ ] No home-directory paths or internal framework references leaked
- [ ] No private symlinked agent/runtime surfaces committed

## Product Baseline

- [ ] Upload flow works
- [ ] Parser returns normalized deck analysis
- [ ] Deterministic findings are explainable
- [ ] Review UI supports per-slide inspection
- [ ] Password gate protects deployed demo

## Final QA

- [ ] Findings manually spot-checked against sample decks
- [ ] README is honest about limitations
- [ ] No file-specific hacks are required for the provided decks
- [ ] Deployment instructions are reproducible
