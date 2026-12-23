import json
from pathlib import Path

from research_brief.cli import main

ROOT = Path(__file__).resolve().parents[1]


def test_example_returns_zero_and_prints_gated_json(capsys):
    rc = main([str(ROOT / "examples" / "open-source.json"), "--json"])
    assert rc == 0
    data = json.loads(capsys.readouterr().out)
    assert data["gate"]["status"] == "pass"
    assert data["line_count"] == len(data["lines"])
    assert data["sources"]


def test_missing_file_returns_two(capsys):
    rc = main([str(ROOT / "examples" / "__missing__.json")])
    assert rc == 2
    assert "file not found" in capsys.readouterr().err


def test_bad_json_returns_two(tmp_path, capsys):
    path = tmp_path / "bad.json"
    path.write_text("{not json", encoding="utf-8")
    assert main([str(path)]) == 2
    assert "could not read bundle" in capsys.readouterr().err


def test_gate_failure_returns_two(tmp_path, capsys):
    path = tmp_path / "bundle.json"
    path.write_text(
        json.dumps({
            "topic": "broken",
            "run_date": "2026-12-23",
            "news": {"matches": [{"title": "No provenance", "source_url": "ftp://example.org/x"}]},
        }),
        encoding="utf-8",
    )
    rc = main([str(path)])
    assert rc == 2
    out = json.loads(capsys.readouterr().out)
    assert out["status"] == "gate_failed"


def test_markdown_and_claims_output(tmp_path, capsys):
    claims = tmp_path / "claims.jsonl"
    rc = main([
        str(ROOT / "examples" / "space.json"),
        "--markdown",
        "--claims-out",
        str(claims),
    ])
    assert rc == 0
    text = capsys.readouterr().out
    assert text.startswith("# Research brief: space")
    rows = [json.loads(line) for line in claims.read_text(encoding="utf-8").splitlines()]
    assert rows
    for row in rows:
        assert set(row) == {"claim", "evidence_url", "evidence_quote", "checked_at"}
        assert row["evidence_url"].startswith("https://")


def test_help_returns_zero(capsys):
    assert main(["--help"]) == 0
    assert "research-brief" in capsys.readouterr().out


def test_missing_argument_returns_two(capsys):
    assert main([]) == 2
    assert "bundle JSON file is required" in capsys.readouterr().err
