---
name: research-brief
description: Turn outputs from youtube-research, web-radar, news-watch and site-contacts into one dated, cited brief whose every line passes claim-gate. Use before drafting or reviewing research when an agent needs a single sourced brief.
version: 0.1.0
author: Ravi Shanker Chaturvedi
license: MIT
platforms: [linux, macos, windows]
tags: [research, influence-engine, citations, provenance, ai-agents]
metadata:
  hermes:
    tags: [Research, Influence-Engine, Citations, Provenance, AI-Agents]
---

# research-brief

Chain the public outputs of `youtube-research`, `web-radar`, `news-watch` and `site-contacts` into one dated, cited brief. Each line contains the claim, the source URL, a quote and the date it was checked, and the whole brief is gated with the same rules as `claim-gate`.

## When to Use

Use this skill when an agent needs one reviewable research brief built from already-collected public YouTube, web, news-feed and contact-channel outputs. It is the Think step before drafting, briefing or outreach. Do not use it to invent facts, to scrape private data or to add claims that are not present in the input bundle.

## Prerequisites

The CLI must be installed:

```bash
pip install git+https://github.com/Ravishankerchaturvedi/research-brief
```

Install the skill for Hermes Agent:

```bash
hermes skills install https://raw.githubusercontent.com/Ravishankerchaturvedi/research-brief/main/skills/research-brief/SKILL.md
```

## Procedure

1. Collect public outputs into one JSON bundle with these optional keys: `youtube` (youtube-research output), `web` (web-radar report), `news` (news-watch output) and `contacts` (site-contacts output). Add `topic` and `run_date` (YYYY-MM-DD).

2. Run the tool:

```bash
research-brief bundle.json --json --claims-out claims.jsonl
```

3. Read the returned JSON. `lines` is the brief; every line has `id`, `section`, `claim`, `evidence_url`, `evidence_quote`, `checked_at`, `published_at` and `source_type`. `gate` must be `pass`, and `dropped_count` records items skipped for missing provenance.

4. Cite `evidence_url` for every claim you quote. Never present a line without its source URL and check date.

5. For a public Markdown copy use `--markdown`. Contact values (phones, emails and WhatsApp numbers) are masked by default; `--claims-out` writes claim-gate-shaped JSONL.

6. Branch on the exit code: `0` means the brief was built and every line passed the gate; `2` means the input could not be read, was malformed, or at least one line failed the claim gate.

## Rules

- Public sources only. Never add a claim that is not in the supplied public outputs.
- Keep every `evidence_url` and `checked_at`; do not rewrite a line without its source.
- Keep contact values masked in public briefs.
- If a line fails the gate, fix the input or drop the item; do not bypass the gate.

## Verification

Confirm `gate.status` is `pass` and `gate.rows` equals `line_count`, and that every line has an http(s) `evidence_url`, a non-empty `evidence_quote` and a fresh `checked_at`. Optionally run the exported `claims.jsonl` through `claim-gate check`.
