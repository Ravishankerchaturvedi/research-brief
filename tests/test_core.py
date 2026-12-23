import json
from datetime import date
from pathlib import Path

import pytest

from research_brief import (
    GateError,
    build_brief,
    claims_rows,
    render_markdown,
    validate_claims,
)

TODAY = date(2026, 12, 23)
EXAMPLES = Path(__file__).resolve().parents[1] / "examples"


def sample_bundle():
    email = "hello" + "@" + "example.org"
    return {
        "topic": "sample topic",
        "run_date": "2026-12-23",
        "youtube": {
            "kind": "video",
            "metadata": {
                "title": {
                    "value": "Public Test Video",
                    "source_url": "https://www.youtube.com/watch?v=abc123",
                    "field": "title",
                },
                "channel": {
                    "value": "Example Channel",
                    "source_url": "https://www.youtube.com/watch?v=abc123",
                    "field": "channel",
                },
                "upload_date": {
                    "value": "20260102",
                    "source_url": "https://www.youtube.com/watch?v=abc123",
                    "field": "upload_date",
                },
            },
        },
        "web": {
            "items": [
                {
                    "title": "Public Page",
                    "source_url": "https://example.org/page",
                    "source_type": "web",
                    "published_at": "2026-01-02",
                }
            ]
        },
        "news": {
            "matches": [
                {
                    "title": "Public News",
                    "source_url": "https://example.org/news",
                    "published": "2026-01-03T10:00:00Z",
                }
            ]
        },
        "contacts": {
            "emails": [
                {
                    "value": email,
                    "source_url": "https://example.org/contact",
                    "how": "mailto-link",
                }
            ],
            "phones": [
                {
                    "value": "+1 555 0100",
                    "source_url": "https://example.org/contact",
                    "how": "text",
                }
            ],
        },
    }


def test_chains_all_four_tools_into_cited_lines():
    brief = build_brief(sample_bundle(), today=TODAY)
    assert brief["topic"] == "sample topic"
    assert brief["run_date"] == "2026-12-23"
    assert brief["line_count"] == 6
    assert brief["sections"] == {"youtube": 2, "web": 1, "news": 1, "contact": 2}
    assert brief["gate"]["status"] == "pass"
    assert validate_claims(brief["lines"], today=TODAY) == []
    for line in brief["lines"]:
        assert line["evidence_url"].startswith("https://")
        assert line["evidence_quote"]
        assert line["claim"]
        assert line["checked_at"] == "2026-12-23"
    assert brief["lines"][0]["published_at"] == "2026-01-02"


def test_redacts_contact_values_by_default():
    bundle = sample_bundle()
    raw_email = bundle["contacts"]["emails"][0]["value"]
    raw_phone = bundle["contacts"]["phones"][0]["value"]
    brief = build_brief(bundle, today=TODAY)
    blob = json.dumps(brief)
    assert raw_email not in blob
    assert raw_phone not in blob
    quotes = [line["evidence_quote"] for line in brief["lines"] if line["section"] == "contact"]
    assert "<email hidden>" in quotes
    assert "<phone hidden>" in quotes


def test_drops_lines_without_provenance():
    bundle = sample_bundle()
    bundle["web"]["items"].append({"title": "No URL item", "source_url": ""})
    brief = build_brief(bundle, today=TODAY)
    assert brief["line_count"] == 6
    assert brief["dropped_count"] == 1


def test_gate_rejects_bad_url_and_stale_date():
    rows = [
        {
            "claim": "bad url",
            "evidence_url": "ftp://example.org/x",
            "evidence_quote": "x",
            "checked_at": "2020-01-01",
        }
    ]
    failures = validate_claims(rows, today=TODAY)
    reasons = " ".join(reason for _, reason in failures)
    assert "not an http(s) URL" in reasons
    assert "older than" in reasons


def test_gate_rejects_empty_and_malformed_rows():
    failures = validate_claims([], today=TODAY)
    assert failures == [(0, "no claims to check")]
    failures = validate_claims(
        [{"claim": "", "evidence_url": "https://example.org", "evidence_quote": "", "checked_at": "not-a-date"}],
        today=TODAY,
    )
    reasons = " ".join(reason for _, reason in failures)
    assert "claim is empty" in reasons
    assert "evidence_quote is empty" in reasons
    assert "not a valid ISO date" in reasons


def test_build_raises_gate_error_for_invalid_provenance():
    bundle = sample_bundle()
    bundle["news"]["matches"][0]["source_url"] = "not-a-url"
    with pytest.raises(GateError):
        build_brief(bundle, today=TODAY)


def test_claims_rows_are_claim_gate_shaped():
    brief = build_brief(sample_bundle(), today=TODAY)
    rows = claims_rows(brief)
    assert len(rows) == brief["line_count"]
    assert set(rows[0]) == {"claim", "evidence_url", "evidence_quote", "checked_at"}


def test_markdown_keeps_citations_and_dates():
    brief = build_brief(sample_bundle(), today=TODAY)
    text = render_markdown(brief)
    assert text.startswith("# Research brief: sample topic")
    assert "2026-12-23" in text
    assert "https://example.org/page" in text
    assert "checked 2026-12-23" in text


@pytest.mark.parametrize("name", ["open-source.json", "space.json", "science.json"])
def test_public_examples_pass_gate(name):
    bundle = json.loads((EXAMPLES / name).read_text(encoding="utf-8"))
    brief = build_brief(bundle, today=TODAY)
    assert brief["line_count"] >= 4
    assert brief["gate"]["status"] == "pass"
    assert validate_claims(brief["lines"], today=TODAY) == []
    assert set(brief["sections"]) == {"youtube", "web", "news", "contact"}
    assert all(brief["sections"][key] > 0 for key in brief["sections"])
