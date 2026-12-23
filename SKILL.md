---
name: research-brief
description: Turn outputs from youtube-research, web-radar, news-watch and site-contacts into one dated, cited brief whose every line passes claim-gate. Use before drafting or reviewing research when an agent needs a single sourced brief.
---

# research-brief

Run `research-brief <bundle.json> --json` on a bundle of outputs from the four public watch tools. Every returned line carries `claim`, `evidence_url`, `evidence_quote` and `checked_at`, and the brief is refused if any line fails the claim gate. Contact values are masked by default and `--claims-out claims.jsonl` writes rows ready for claim-gate.
