# research-brief

[![tests](https://github.com/Ravishankerchaturvedi/research-brief/actions/workflows/tests.yml/badge.svg)](https://github.com/Ravishankerchaturvedi/research-brief/actions/workflows/tests.yml)
![python](https://img.shields.io/badge/python-3.10%2B-blue)
![license](https://img.shields.io/badge/license-MIT-green)
![dependencies](https://img.shields.io/badge/dependencies-none-brightgreen)

**Chain public YouTube, web, news-feed and contact-channel research into one dated, cited brief where every line passes claim-gate.**

Part #09 of the Influence Engine parts series (Think step).

## Problem

Research from several public tools arrives as different JSON shapes, each with its own idea of provenance. Merging them by hand loses the source URL, the quote and the check date, and an agent can then quote a line that cannot be verified. `research-brief` normalises the outputs of `youtube-research`, `web-radar`, `news-watch` and `site-contacts` into one brief where every line carries `claim`, `evidence_url`, `evidence_quote` and `checked_at`, and refuses the brief if any line fails the claim gate.

## Install

```bash
pip install git+https://github.com/Ravishankerchaturvedi/research-brief
```

Use it as a Hermes Agent skill:

```bash
hermes skills install https://raw.githubusercontent.com/Ravishankerchaturvedi/research-brief/main/skills/research-brief/SKILL.md
```

## Quickstart

A bundle is one JSON object with a `topic`, a `run_date`, and the outputs of the public tools under `youtube`, `web`, `news` and `contacts`. Three real public bundles are in `examples/`.

```bash
research-brief examples/open-source.json --json
```

Real output (run on 2026-12-23; trimmed to the summary, the first three lines and one contact line):

```json
{
  "topic": "open source",
  "run_date": "2026-12-23",
  "line_count": 22,
  "sections": {
    "contact": 16,
    "news": 2,
    "web": 2,
    "youtube": 2
  },
  "gate": {
    "max_age_days": 30,
    "rows": 22,
    "status": "pass"
  },
  "dropped_count": 0,
  "lines": [
    {
      "checked_at": "2026-12-23",
      "claim": "YouTube video: Big Buck Bunny 60fps 4K - Official Blender Foundation Short Film",
      "evidence_quote": "Big Buck Bunny 60fps 4K - Official Blender Foundation Short Film",
      "evidence_url": "https://www.youtube.com/watch?v=aqz-KE-bpKQ",
      "id": "L001",
      "published_at": "2014-11-10",
      "section": "youtube",
      "source_type": "youtube-video"
    },
    {
      "checked_at": "2026-12-23",
      "claim": "YouTube channel: Blender",
      "evidence_quote": "Blender",
      "evidence_url": "https://www.youtube.com/watch?v=aqz-KE-bpKQ",
      "id": "L002",
      "published_at": null,
      "section": "youtube",
      "source_type": "youtube-channel"
    },
    {
      "checked_at": "2026-12-23",
      "claim": "Web source: The Open Source Definition – Open Source Initiative",
      "evidence_quote": "The Open Source Definition – Open Source Initiative",
      "evidence_url": "https://opensource.org/osd",
      "id": "L003",
      "published_at": "2006-07-07",
      "section": "web",
      "source_type": "web"
    },
    {
      "checked_at": "2026-12-23",
      "claim": "Published phone channel (text): <phone hidden>",
      "evidence_quote": "<phone hidden>",
      "evidence_url": "https://wikimediafoundation.org/contact/",
      "id": "L007",
      "published_at": null,
      "section": "contact",
      "source_type": "contact-phone"
    }
  ]
}
```

A missing or unreadable bundle is the documented bad-input check:

```bash
research-brief examples/missing.json --json
```

That command returns status `2`. For a public Markdown copy or a claim-gate-ready export:

```bash
research-brief examples/open-source.json --markdown --claims-out claims.jsonl
```

## Three real public examples

All four tools were run against public sources on 2026-12-23; contact values are masked by `site-contacts --redact` and by the brief's own default redaction. No private or client data is included.

- `examples/open-source.json` — `opensource.org/osd` web page, the Blender Foundation public short film, the `opensource.org/feed` news item and Wikimedia Foundation contact channels (values masked).
- `examples/space.json` — `nasa.gov`, a NASA public video, BBC News and NASA feed matches, and `nasa.gov` contact pages.
- `examples/science.json` — `science.nasa.gov`, a NASA Roman Space Telescope video, BBC News and NASA feed matches, and `science.nasa.gov` contact pages.

## How it works

- The bundle is read as JSON; `topic` and `run_date` (default today) set the brief header and the `checked_at` date.
- `youtube` citations become video lines (title, channel, upload date) with the citation's `source_url`.
- `web` items become web lines; `news` matches become news lines; both keep their published date when the tool supplied one.
- `contacts` channels become contact lines. Phones, emails and WhatsApp values are replaced with `<email hidden>` or `<phone hidden>` by default; source URLs, channel kinds and counts stay intact.
- Any item missing a claim, quote or URL is counted in `dropped_count` instead of being invented.
- Every remaining line is validated with the claim-gate contract: non-empty claim, http(s) `evidence_url`, non-empty `evidence_quote`, valid ISO `checked_at` within `--max-age-days` (default 30) and not in the future. If any line fails, the CLI prints `gate_failed` and returns `2`.
- `--claims-out` writes the lines as JSONL with exactly the four claim-gate columns, so `claim-gate check claims.jsonl --max-age-days 30` can record a pass over the same rows.

## Use it with AI agents

`research-brief` is the Think step before drafting or briefing. It prints one JSON object on stdout and uses a stable exit code:

- Exit code `0` means the brief was built, every line passed the gate, and the JSON or Markdown was printed.
- Exit code `2` means the bundle was missing, unreadable or malformed, or at least one line failed the claim gate.

When a gate check fails, the JSON carries `status: "gate_failed"` and the failing rows with reasons. Contact values are masked by default, so a public copy does not leak phone numbers or email addresses. The exported `claims.jsonl` can be handed straight to `claim-gate`.

```python
from research_brief import build_brief

brief = build_brief({"topic": "example", "news": {"matches": []}})
for line in brief["lines"]:
    print(line["claim"], line["evidence_url"], line["checked_at"])
```

## Limits

- This is a bundler and gate, not a scraper. It reads the JSON outputs you supply from the four public tools; it does not fetch URLs, call a model or discover new sources itself.
- The gate validates provenance fields offline. Use `claim-gate check --live` on the exported claims when you also need each quote confirmed on the live page.
- Contact redaction masks phones, emails and WhatsApp values; it does not decide whether a source is appropriate to publish.
- Lines are extracted from titles, citations and match fields. Transcript segments, long summaries and arbitrary page body text are not turned into claims.
- A brief with every input empty fails the gate rather than returning a successful empty brief.

## About

Built by Ravi Shanker Chaturvedi at RAD Media, Mumbai. research-brief comes from the public-source Think step we run before drafting briefs and outreach; we build AI systems for growing businesses. Questions, bugs or a custom build: open an issue.
