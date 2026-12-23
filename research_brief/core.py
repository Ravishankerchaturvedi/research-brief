"""Chain public watch tools into one dated, cited brief and gate every line."""

from __future__ import annotations

import json
import re
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any, Iterable

DEFAULT_MAX_AGE_DAYS = 30
EMAIL_RE = re.compile(r"(?<![\w.%+-])[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}(?![\w-])")
PHONE_RE = re.compile(r"(?<!\w)\+?\d[\d .()\-]{7,}\d(?!\w)")

CONTACT_BUCKETS = (
    ("phones", "phone"),
    ("emails", "email"),
    ("whatsapp", "whatsapp"),
    ("contact_pages", "contact page"),
    ("socials", "social"),
)

SECTION_ORDER = ("youtube", "web", "news", "contact")


class GateError(ValueError):
    def __init__(self, failures: list[tuple[int, str]]):
        self.failures = failures
        detail = "; ".join("row %d: %s" % (n, reason) for n, reason in failures[:5])
        super().__init__("claim gate failed (%d): %s" % (len(failures), detail))


def parse_iso_date(value: str | None) -> date | None:
    text = str(value or "").strip()
    if not text:
        return None
    try:
        parsed = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        try:
            return date.fromisoformat(text)
        except ValueError:
            return None
    return parsed.date()


def is_http_url(value: str | None) -> bool:
    text = str(value or "").strip()
    low = text.lower()
    if not (low.startswith("http://") or low.startswith("https://")):
        return False
    rest = text.split("://", 1)[1]
    if not rest or rest.startswith("/"):
        return False
    host = rest.split("/", 1)[0].split("?", 1)[0].split("#", 1)[0]
    return bool(host)


def validate_claims(
    rows: Iterable[dict[str, Any]],
    max_age_days: int = DEFAULT_MAX_AGE_DAYS,
    today: date | None = None,
) -> list[tuple[int, str]]:
    failures: list[tuple[int, str]] = []
    today = today or date.today()
    cutoff = today - timedelta(days=max_age_days)
    rows = list(rows)
    if not rows:
        return [(0, "no claims to check")]
    for idx, row in enumerate(rows, 1):
        if not isinstance(row, dict):
            failures.append((idx, "row is not an object"))
            continue
        claim = str(row.get("claim") or "").strip()
        url = str(row.get("evidence_url") or "").strip()
        quote = str(row.get("evidence_quote") or "").strip()
        checked_raw = str(row.get("checked_at") or "").strip()
        if not claim:
            failures.append((idx, "claim is empty"))
        if not url:
            failures.append((idx, "evidence_url is empty"))
        elif not is_http_url(url):
            failures.append((idx, "evidence_url is not an http(s) URL"))
        if not quote:
            failures.append((idx, "evidence_quote is empty"))
        if not checked_raw:
            failures.append((idx, "checked_at is empty"))
        else:
            checked = parse_iso_date(checked_raw)
            if checked is None:
                failures.append((idx, "checked_at is not a valid ISO date"))
            elif checked < cutoff:
                failures.append((idx, "checked_at is older than %d days" % max_age_days))
            elif checked > today + timedelta(days=1):
                failures.append((idx, "checked_at is in the future"))
    return failures


def redact_text(value: Any) -> str:
    text = str(value if value is not None else "")
    text = EMAIL_RE.sub("[email redacted]", text)
    text = PHONE_RE.sub("[phone redacted]", text)
    return text


def redact_contact_value(kind: str, value: Any) -> str:
    if kind == "email":
        return "<email hidden>"
    if kind in ("phone", "whatsapp"):
        return "<phone hidden>"
    return redact_text(value)


def _short_date(value: Any) -> str | None:
    text = str(value or "").strip()
    if not text:
        return None
    if re.fullmatch(r"\d{8}", text):
        return "%s-%s-%s" % (text[:4], text[4:6], text[6:])
    parsed = parse_iso_date(text)
    if parsed:
        return parsed.isoformat()
    return text


def _citation_value(item: Any) -> tuple[Any, str | None]:
    if isinstance(item, dict) and "value" in item:
        return item.get("value"), str(item.get("source_url") or "")
    return item, None


def _youtube_items(raw: Any) -> list[dict[str, Any]]:
    if not raw:
        return []
    if isinstance(raw, list):
        items: list[dict[str, Any]] = []
        for entry in raw:
            items.extend(_youtube_items(entry))
        return items
    if not isinstance(raw, dict):
        return []
    if isinstance(raw.get("metadata"), dict):
        return [raw["metadata"]]
    if isinstance(raw.get("channel"), dict):
        entries = [raw["channel"]]
        for video in raw.get("videos") or []:
            if isinstance(video, dict):
                entries.append(video)
        return entries
    if any(key in raw for key in ("title", "channel", "upload_date")):
        return [raw]
    return []


def _lines_from_youtube(raw: Any, checked_at: str, add_line) -> None:
    for metadata in _youtube_items(raw):
        title, url = _citation_value(metadata.get("title"))
        if title:
            add_line(
                section="youtube",
                claim="YouTube video: %s" % redact_text(title),
                evidence_url=url,
                evidence_quote=redact_text(title),
                published_at=_short_date(_citation_value(metadata.get("upload_date"))[0]),
                source_type="youtube-video",
            )
        channel, channel_url = _citation_value(metadata.get("channel"))
        if not channel:
            channel, channel_url = _citation_value(metadata.get("uploader"))
        if channel:
            add_line(
                section="youtube",
                claim="YouTube channel: %s" % redact_text(channel),
                evidence_url=channel_url,
                evidence_quote=redact_text(channel),
                published_at=None,
                source_type="youtube-channel",
            )


def _lines_from_web(raw: Any, add_line) -> None:
    if not isinstance(raw, dict):
        return
    for item in raw.get("items") or []:
        if not isinstance(item, dict):
            continue
        title = item.get("title") or item.get("summary") or ""
        if not title:
            continue
        source_type = str(item.get("source_type") or "web")
        label = {"youtube": "YouTube", "web": "Web"}.get(source_type.lower(), source_type.title())
        add_line(
            section="web",
            claim="%s source: %s" % (label, redact_text(title)),
            evidence_url=item.get("source_url"),
            evidence_quote=redact_text(title),
            published_at=_short_date(item.get("published_at")),
            source_type=source_type,
        )


def _lines_from_news(raw: Any, add_line) -> None:
    if not isinstance(raw, dict):
        return
    for item in raw.get("matches") or []:
        if not isinstance(item, dict):
            continue
        title = item.get("title") or ""
        if not title:
            continue
        add_line(
            section="news",
            claim="News: %s" % redact_text(title),
            evidence_url=item.get("source_url"),
            evidence_quote=redact_text(title),
            published_at=_short_date(item.get("published")),
            source_type="news-feed",
        )


def _lines_from_contacts(raw: Any, add_line) -> None:
    if not isinstance(raw, dict):
        return
    for bucket, kind in CONTACT_BUCKETS:
        for item in raw.get(bucket) or []:
            if not isinstance(item, dict):
                continue
            value = item.get("value")
            if value is None or str(value).strip() == "":
                continue
            masked = redact_contact_value(kind, value)
            how = str(item.get("how") or "published")
            add_line(
                section="contact",
                claim="Published %s channel (%s): %s" % (kind, how, masked),
                evidence_url=item.get("source_url"),
                evidence_quote=masked,
                published_at=None,
                source_type="contact-%s" % kind.replace(" ", "-"),
            )


def build_brief(
    bundle: dict[str, Any],
    *,
    run_date: str | None = None,
    max_age_days: int = DEFAULT_MAX_AGE_DAYS,
    today: date | None = None,
) -> dict[str, Any]:
    if not isinstance(bundle, dict):
        raise ValueError("bundle must be a JSON object")
    today = today or date.today()
    checked_at = str(run_date or bundle.get("run_date") or today.isoformat()).strip()
    checked = parse_iso_date(checked_at)
    if checked is None:
        raise ValueError("run_date must be an ISO date (YYYY-MM-DD)")
    checked_at = checked.isoformat()
    topic = str(bundle.get("topic") or "").strip() or "untitled topic"

    lines: list[dict[str, Any]] = []
    dropped: list[dict[str, str]] = []

    def add_line(
        *,
        section: str,
        claim: str,
        evidence_url: Any,
        evidence_quote: Any,
        published_at: str | None,
        source_type: str,
    ) -> None:
        url = str(evidence_url or "").strip()
        quote = str(evidence_quote or "").strip()
        text = str(claim or "").strip()
        if not text or not quote or not url:
            dropped.append({"section": section, "reason": "missing claim, quote or URL"})
            return
        lines.append({
            "id": "L%03d" % (len(lines) + 1),
            "section": section,
            "claim": text,
            "evidence_url": url,
            "evidence_quote": quote,
            "checked_at": checked_at,
            "published_at": published_at,
            "source_type": source_type,
        })

    _lines_from_youtube(bundle.get("youtube"), checked_at, add_line)
    _lines_from_web(bundle.get("web"), add_line)
    _lines_from_news(bundle.get("news"), add_line)
    _lines_from_contacts(bundle.get("contacts"), add_line)

    failures = validate_claims(lines, max_age_days=max_age_days, today=today)
    if failures:
        raise GateError(failures)

    sections = {name: 0 for name in SECTION_ORDER}
    for line in lines:
        sections[line["section"]] = sections.get(line["section"], 0) + 1
    sources = sorted({line["evidence_url"] for line in lines})
    return {
        "topic": topic,
        "run_date": checked_at,
        "line_count": len(lines),
        "sections": sections,
        "gate": {"status": "pass", "rows": len(lines), "max_age_days": max_age_days},
        "sources": sources,
        "dropped_count": len(dropped),
        "lines": lines,
    }


def claims_rows(brief: dict[str, Any]) -> list[dict[str, str]]:
    return [
        {
            "claim": line["claim"],
            "evidence_url": line["evidence_url"],
            "evidence_quote": line["evidence_quote"],
            "checked_at": line["checked_at"],
        }
        for line in brief.get("lines", [])
    ]


def write_claims_jsonl(path: str | Path, brief: dict[str, Any]) -> int:
    rows = claims_rows(brief)
    out = Path(path)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", encoding="utf-8") as fh:
        for row in rows:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
    return len(rows)


def render_markdown(brief: dict[str, Any]) -> str:
    lines = [
        "# Research brief: %s" % brief.get("topic", "untitled topic"),
        "",
        "Run date: %s. Every line carries its source URL and the date it was checked." % brief.get("run_date", ""),
        "",
    ]
    for section in SECTION_ORDER:
        section_lines = [line for line in brief.get("lines", []) if line.get("section") == section]
        if not section_lines:
            continue
        lines.append("## %s" % section.title())
        lines.append("")
        for line in section_lines:
            published = " (published %s)" % line["published_at"] if line.get("published_at") else ""
            lines.append(
                "- %s — [source](%s)%s, checked %s"
                % (line["claim"], line["evidence_url"], published, line["checked_at"])
            )
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"
