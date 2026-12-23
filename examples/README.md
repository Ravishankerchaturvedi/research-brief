# Real public runs

These bundles were assembled on 2026-12-23 from live public runs of the four tools the brief chains. Contact values are masked by `site-contacts --redact` and by `research-brief`'s default contact redaction; no private or client data is included.

| File | Topic | YouTube | Web radar | News watch | Site contacts |
| --- | --- | --- | --- | --- | --- |
| `open-source.json` | open source | Blender Foundation public short film | `opensource.org/osd` | `opensource.org/feed` | Wikimedia Foundation (contact values masked) |
| `space.json` | space | NASA public video | `nasa.gov` | BBC News and NASA feeds | `nasa.gov` |
| `science.json` | science | NASA Roman Space Telescope video | `science.nasa.gov` | BBC News and NASA feeds | `science.nasa.gov` |

Each bundle carries the unedited outputs from `youtube-research`, `web-radar`, `news-watch` and `site-contacts` (with the public video description kept as produced). Run the tool on any of them:

```bash
research-brief examples/open-source.json --json
```

To reproduce the contact redaction, run `site-contacts <domain> --redact`; to reproduce the claim gate, pass `--claims-out claims.jsonl` and run `claim-gate check claims.jsonl --max-age-days 30`.
