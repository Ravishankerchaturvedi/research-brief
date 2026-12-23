# Changelog

## 0.1.0 — 2026-12-23

- First release: chain youtube-research, web-radar, news-watch and site-contacts outputs into one dated, cited brief.
- Normalise every observation into a claim row with `claim`, `evidence_url`, `evidence_quote` and `checked_at`.
- Run claim-gate validation on every line and refuse a brief with missing or stale evidence.
- Redact contact values by default while keeping source URLs and channel counts.
- Add Markdown output, JSONL claim export, the Hermes Agent skill, three real public examples and a static landing page.
- Add offline tests for chaining, redaction, dropped provenance, gate failures and CLI exit codes.
