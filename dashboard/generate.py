#!/usr/bin/env python3
"""Generate the static dashboard: Progress, Status, and one page per report."""

from __future__ import annotations

import html
import json
import re
import sys
from datetime import date, timedelta
from itertools import groupby
from math import ceil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from lib.catalog import build_catalog_view  # noqa: E402
from lib.tracking import TrackingStore, compute_progress, load_yaml  # noqa: E402

# The stylesheet and script are inlined, so a page is one file and paints without a second request.
_CSS = (ROOT / "dashboard" / "style.css").read_text(encoding="utf-8")
_SCRIPT = f'<script>\n{(ROOT / "dashboard" / "page.js").read_text(encoding="utf-8")}</script>'

_STREAM = {"historical_baseline": "cls_brazil", "remaining_internal": "internal"}
_RANK = {"CRITICAL": 0, "HIGH": 1, "MEDIUM": 2, "LOW": 3}


def _esc(value: object) -> str:
    return html.escape("" if value is None else str(value))


def _words(value: object) -> str:
    """Turn a status code such as NOT_STARTED into plain words."""
    return str(value or "unknown").replace("_", " ").capitalize()


def _day(value: object) -> str:
    """"2026-12-25" becomes "25 Dec 2026"; anything else is shown as written."""
    try:
        d = date.fromisoformat(str(value)[:10])
    except ValueError:
        return str(value or "unknown")
    return f"{d.day} {d:%b %Y}"


# Runs before the first paint, so a saved light theme does not flash dark.
_THEME_SCRIPT = (
    '<script>try{if(localStorage.getItem("theme")==="dark")'
    'document.documentElement.dataset.theme="dark"}catch(e){}</script>'
)


# The button shows the theme it switches to: sun in dark, moon in light. page.js sets its name.
_THEME_ICONS = (
    '<svg class="sun" viewBox="0 0 24 24" width="22" height="22" aria-hidden="true"><circle cx="12" cy="12" r="5"/>'
    '<path d="M12 1v3M12 20v3M1 12h3M20 12h3M4.2 4.2l2.1 2.1M17.7 17.7l2.1 2.1M4.2 19.8l2.1-2.1M17.7 6.3l2.1-2.1"/></svg>'
    '<svg class="moon" viewBox="0 0 24 24" width="22" height="22" aria-hidden="true">'
    '<path d="M20 14.5A8.5 8.5 0 0 1 9.5 4a8.5 8.5 0 1 0 10.5 10.5z"/></svg>'
)


def _stamp(iso: str) -> str:
    return f'<time data-live datetime="{_esc(iso)}">{_esc(_day(iso))} {_esc(iso[11:16])} UTC</time>'


def _current(task: dict, live: dict) -> tuple[str, dict]:
    """The year and running-day record of a task, when the collector has one."""
    ids = task.get("related_period_ids") or []
    for year, record in (live.get("current") or {}).items():
        if f"period_{year}" in ids:
            return year, record
    return "", {}


# BMKG emblem, taken from the InaCAWO training slides.
_LOGO = '<img class="logo" alt="BMKG" width="36" height="36" src="assets/bmkg.png">'


def _page(title: str, body: str, current: str, foot: str = "", base: str = "", reload: bool = False, since: str = "") -> str:
    """The shared shell: menu, theme button and script. current is the active menu page."""
    base_tag = f'<base href="{base}">\n' if base else ""
    # With a base address, "#content" would lead to another page.
    skip = "" if base else '<a class="skip" href="#content">Skip to content</a>\n'
    menu = "".join(
        f'<a href="{href}"{" aria-current=page" if href == current else ""}>{label}</a>'
        for href, label in (("index.html", "Progress"), ("technical.html", "Status"))
    )
    # since: when the data was collected. page.js shows the badge only while that is recent.
    badge = (
        f'<span class="live" data-since="{_esc(since)}" hidden'
        ' title="Updates by itself; data is collected about every 5 minutes">NEAR REALTIME</span>'
        if since else ""
    )
    return (
        '<!DOCTYPE html>\n<html lang="en" data-theme="light">\n<head>\n<meta charset="utf-8">\n'
        f'<meta name="viewport" content="width=device-width, initial-scale=1">\n{base_tag}'
        f"<title>{_esc(title)}</title>\n<style>{_CSS}</style>\n{_THEME_SCRIPT}\n</head>\n"
        f'<body{" data-reload=1" if reload else ""}>\n{skip}<header class="top"><a class="brand" href="index.html">{_LOGO}INACAWO Hindcast</a>'
        f'{badge}<nav class="menu" aria-label="Pages">{menu}</nav>'
        f'<button id="theme" type="button" hidden>{_THEME_ICONS}</button></header>\n'
        f'<main id="content">\n{body}\n</main>\n'
        f'{f"<footer class=muted>{foot}</footer>" if foot else ""}\n{_SCRIPT}\n</body>\n</html>\n'
    )


def _png_size(src: str) -> str:
    """Width and height attributes, so text does not jump while a figure loads."""
    path = ROOT / "dashboard" / "public" / src.split("?")[0]
    head = path.read_bytes()[:24] if path.is_file() else b""
    if head[:8] != b"\x89PNG\r\n\x1a\n":
        return ""
    width, height = (int.from_bytes(head[i : i + 4], "big") for i in (16, 20))
    return f' width="{width}" height="{height}"'


def _link(match: re.Match) -> str:
    label, target = match.group(1), match.group(2)
    if target.startswith(("http://", "https://")):
        return f'<a href="{target}">{label}</a>'
    path = Path(target.split("#")[0])
    published = (ROOT / "docs" / "reports" / path.name).is_file()
    if path.suffix == ".md" and published:
        return f'<a href="reports/{_slug(path.stem)}.html">{label}</a>'
    return label  # repository file with no published page


def _inline_md(text: str) -> str:
    escaped = _esc(text)
    escaped = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", _link, escaped)
    escaped = re.sub(r"`([^`]+)`", r"<code>\1</code>", escaped)
    escaped = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", escaped)
    return escaped


def _slug(name: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    return slug or "report"


def _is_table_sep(line: str) -> bool:
    cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
    return bool(cells) and all(re.fullmatch(r":?-{3,}:?", cell) for cell in cells)


def _report_meta(text: str) -> dict[str, str]:
    title = "Report"
    fields = {"date": "", "audience": "", "claim": "", "status": ""}
    labels = {
        "**Date:**": "date",
        "**Audience:**": "audience",
        "**Claim level:**": "claim",
        "**Status:**": "status",
    }
    for line in text.splitlines():
        if line.startswith("# "):
            # The dashboard uses no em dashes; the source document keeps its own.
            title = line[2:].strip().replace(" \u2014 ", ": ")
            break
    for line in text.splitlines():
        stripped = line.strip()
        for prefix, key in labels.items():
            if stripped.startswith(prefix):
                fields[key] = stripped.split(prefix, 1)[1].strip()
    fields["title"] = title
    return fields


def _markdown_to_html(text: str) -> str:
    lines = text.splitlines()
    parts: list[str] = []
    index = 0
    while index < len(lines) and not lines[index].startswith("# "):
        index += 1
    if index < len(lines) and lines[index].startswith("# "):
        index += 1
    paragraph: list[str] = []
    bullets: list[str] = []
    numbers: list[str] = []
    meta_prefixes = ("**Date:**", "**Audience:**", "**Claim level:**", "**Status:**")

    def flush_paragraph() -> None:
        nonlocal paragraph
        if paragraph:
            parts.append(f"<p>{_inline_md(' '.join(paragraph))}</p>")
            paragraph = []

    def flush_bullets() -> None:
        nonlocal bullets
        if bullets:
            items = "".join(f"<li>{_inline_md(item)}</li>" for item in bullets)
            parts.append(f"<ul>{items}</ul>")
            bullets = []

    def flush_numbers() -> None:
        nonlocal numbers
        if numbers:
            items = "".join(f"<li>{_inline_md(item)}</li>" for item in numbers)
            parts.append(f"<ol>{items}</ol>")
            numbers = []

    def flush_lists() -> None:
        flush_bullets()
        flush_numbers()

    while index < len(lines):
        line = lines[index]
        stripped = line.strip()
        if stripped.startswith(meta_prefixes) or stripped == "---":
            flush_paragraph()
            flush_lists()
            index += 1
            continue
        if stripped.startswith("```"):
            flush_paragraph()
            flush_lists()
            fence: list[str] = []
            index += 1
            while index < len(lines) and not lines[index].strip().startswith("```"):
                fence.append(lines[index])
                index += 1
            if index < len(lines):
                index += 1
            parts.append(f"<pre><code>{_esc(chr(10).join(fence))}</code></pre>")
            continue
        image = re.fullmatch(r"!\[([^\]]*)\]\(([^)]+)\)", stripped)
        if image:
            flush_paragraph()
            flush_lists()
            alt, src = image.group(1), image.group(2)
            parts.append(
                f'<img src="{_esc(src)}" alt="{_esc(alt)}"{_png_size(src)}>'
            )
            index += 1
            continue
        if stripped.startswith("|") and index + 1 < len(lines) and _is_table_sep(lines[index + 1]):
            flush_paragraph()
            flush_lists()
            header = [cell.strip() for cell in stripped.strip("|").split("|")]
            index += 2
            rows: list[list[str]] = []
            while index < len(lines) and lines[index].strip().startswith("|"):
                rows.append(
                    [cell.strip() for cell in lines[index].strip().strip("|").split("|")]
                )
                index += 1
            head_html = "".join(
                f'<th scope="col">{_inline_md(cell)}</th>' for cell in header
            )
            body_rows = []
            for row in rows:
                cells = "".join(f"<td>{_inline_md(cell)}</td>" for cell in row)
                body_rows.append(f"<tr>{cells}</tr>")
            table_html = (
                '<div class="table-wrap"><table>'
                f"<thead><tr>{head_html}</tr></thead>"
                f"<tbody>{''.join(body_rows)}</tbody></table></div>"
            )
            header_key = " ".join(header).lower()
            if "bias" in header_key and len(rows) > 8:
                table_html = (
                    '<details class="report-compare">'
                    f"<summary>Comparison table, {len(rows)} rows</summary>"
                    f"{table_html}</details>"
                )
            parts.append(table_html)
            continue
        if stripped.startswith("## "):
            flush_paragraph()
            flush_lists()
            parts.append(f"<h2>{_inline_md(stripped[3:])}</h2>")
            index += 1
            continue
        if stripped.startswith("### "):
            flush_paragraph()
            flush_lists()
            parts.append(f"<h3>{_inline_md(stripped[4:])}</h3>")
            index += 1
            continue
        if stripped.startswith("- "):
            flush_paragraph()
            flush_numbers()
            bullets.append(stripped[2:])
            index += 1
            continue
        numbered = re.fullmatch(r"\d+\.\s+(.*)", stripped)
        if numbered:
            flush_paragraph()
            flush_bullets()
            numbers.append(numbered.group(1))
            index += 1
            continue
        if not stripped:
            flush_paragraph()
            flush_lists()
            index += 1
            continue
        flush_lists()
        paragraph.append(stripped)
        index += 1
    flush_paragraph()
    flush_lists()
    return "\n".join(parts)


def _report_records() -> list[dict[str, str]]:
    paths = sorted((ROOT / "docs" / "reports").glob("*.md"))
    spec = ROOT / "docs" / "postprocessed_product_specification.md"
    if spec.exists():
        paths.append(spec)
    records = []
    for path in paths:
        text = path.read_text(encoding="utf-8")
        records.append({**_report_meta(text), "slug": _slug(path.stem), "text": text})
    records.sort(key=lambda item: item["date"], reverse=True)
    return records


def render_report(meta: dict[str, str]) -> str:
    facts = "".join(
        f"<dt>{label}</dt><dd>{_inline_md(meta[key])}</dd>"
        for key, label in (
            ("date", "Date"),
            ("audience", "Audience"),
            ("claim", "Claim level"),
            ("status", "Status"),
        )
        if meta.get(key)
    )
    body = (
        '<p><a href="technical.html#reports">All reports</a></p>'
        f"<h1>{_inline_md(meta['title'])}</h1><dl>{facts}</dl>"
        f"{_markdown_to_html(meta['text'])}"
    )
    # Pages sit in public/reports/; base "../" keeps "reports/x.png" paths valid.
    return _page(meta["title"], body, "technical.html", base="../")


def _strip(states: str, label: str) -> str:
    """A year of day states as one bar, drawn with a CSS gradient. No label: hidden from screen readers."""
    colors = {"P": "var(--sea)", "A": "var(--sand)"}
    total, start, stops = len(states) or 1, 0, []
    for color, run in groupby(states, key=lambda c: colors.get(c, "var(--empty)")):
        end = start + len(list(run))
        stops.append(f"{color} {100 * start / total:.2f}% {100 * end / total:.2f}%")
        start = end
    style = f' style="background:linear-gradient(90deg,{",".join(stops)})"' if len(stops) > 1 else (
        f' style="background:{stops[0].split(" ")[0]}"' if stops else ""
    )
    name = f'role="img" aria-label="{_esc(label)}"' if label else 'aria-hidden="true"'
    return f'<span class="strip" {name}{style}></span>'


def _gaps(states: str, year: int) -> str:
    """Date ranges without complete files, for example "8-12 Jan, 14-31 Jan"."""
    if not states or set(states) == {"P"}:
        return ""
    if "P" not in states:
        return "all year"
    first = date(year, 1, 1)
    ranges, start = [], 0
    for complete, run in groupby(states, key=lambda c: c == "P"):
        end = start + len(list(run))
        if not complete:
            a = first + timedelta(days=start)
            b = first + timedelta(days=end - 1)
            if a == b:
                ranges.append(f"{a.day} {a:%b}")
            elif a.month == b.month:
                ranges.append(f"{a.day}\u2013{b.day} {b:%b}")
            else:
                ranges.append(f"{a.day} {a:%b} \u2013 {b.day} {b:%b}")
        start = end
    return ", ".join(ranges)


def _with_historical(block: dict, historical: dict) -> tuple[dict, int]:
    """Add days that the historical (CLS) output covers to a hindcast year.

    Returns the merged block and the number of complete days it added.
    """
    own = block.get("products") or {}
    other = historical.get("products") or {}
    products = {}
    for name, info in own.items():
        states = info.get("states") or ""
        extra = (other.get(name) or {}).get("states") or ""
        merged = "".join(
            "P" if i < len(extra) and extra[i] == "P" else c for i, c in enumerate(states)
        )
        products[name] = {**info, "states": merged, "present_count": merged.count("P")}
    states = "".join(
        "P" if set(day) == {"P"} else "A" if set(day) & {"P", "A"} else "M"
        for day in zip(*(info["states"] for info in products.values()))
    )
    before = (block.get("all_required") or {}).get("present_count", 0)
    every = {
        **(block.get("all_required") or {}),
        "states": states,
        "present_count": states.count("P"),
    }
    return {"products": products, "all_required": every}, states.count("P") - before


def _year_status(period: dict, present: int, expected: int) -> tuple[str, str]:
    """(label, css class). Verified/Accepted only when the period record says so."""
    science = period.get("scientific_status")
    execution = period.get("execution_status")
    if science in {"ACCEPTED", "VERIFIED"}:
        return _words(science), "done"
    if execution == "RUNNING":
        return "Running", "run"
    if execution in {"BLOCKED", "FAILED", "CANCELLED"}:
        return _words(execution), "bad"
    if expected and present >= expected:
        return "Files present", "done"
    if present:
        return "Partial", "part"
    if period.get("stream") == "remaining_internal" and execution != "COMPLETED":
        return "Not started", ""
    return "No files", "bad"


def _months() -> str:
    return '<span class="months" aria-hidden="true">' + "".join(
        f"<span>{date(2001, month, 1):%b}</span>" for month in range(1, 13)
    ) + "</span>"


def _group_rows(rows: list[dict]) -> str:
    """Fold three or more consecutive finished (or untouched) years into one row."""
    out = []
    for key, run in groupby(rows, key=lambda r: r["fold"]):
        run = list(run)
        members = "".join(r["html"] for r in run)
        if key is None or len(run) < 3:
            out.append(members)
            continue
        present = sum(r["present"] for r in run)
        expected = sum(r["expected"] for r in run)
        years = f'{run[0]["year"]}\u2013{run[-1]["year"]}'
        label, css = key
        states = "".join(r["states"] or "O" * r["expected"] for r in run)
        out.append(
            f'<details class="group"><summary class="row"><strong>{years}</strong>'
            f'<span><span class="tag {css}">{label}</span></span>'
            f"<span>{len(run)} years</span>"
            f'{_strip(states, f"{years}: {present} of {expected} days with all products")}'
            f'</summary><div class="members">{members}</div></details>'
        )
    return "".join(out)


def _year_rows(periods: list[dict], coverage: dict) -> tuple[str, dict, set, dict]:
    totals = {stream: [0, 0] for stream in _STREAM.values()}
    scans: set[str] = set()
    years: dict[int, dict] = {}
    rows = []
    for period in sorted(periods, key=lambda p: p["calendar_year"]):
        year = period["calendar_year"]
        stream = _STREAM.get(period.get("stream"))
        if stream is None:
            continue
        cov = (coverage.get("by_year") or {}).get(str(year)) or {}
        block = (cov.get("streams") or {}).get(stream) or {}
        added = 0
        if stream == "internal":
            historical = (cov.get("streams") or {}).get("cls_brazil") or {}
            block, added = _with_historical(block, historical)
        every = block.get("all_required") or {}
        states = every.get("states") or ""
        present = every.get("present_count", 0)
        expected = every.get("expected_count") or (date(year, 12, 31)).timetuple().tm_yday
        totals[stream][0] += present
        totals[stream][1] += expected
        if cov.get("scan_date"):
            scans.add(str(cov["scan_date"]))
        label, css = _year_status(period, present, expected)
        years[year] = {
            "stream": stream, "present": present, "expected": expected, "label": label, "states": states,
        }
        products = []
        for name, info in (block.get("products") or {}).items():
            product_states = info.get("states") or ""
            count = f'{info.get("present_count", 0)}/{info.get("expected_count", expected)}'
            gaps = _gaps(product_states, year)
            gap_html = f'<span class="gaps">Missing: {_esc(gaps)}</span>' if gaps else ""
            products.append(
                f'<div class="product"><span>{_esc(name)}</span><span>{count}</span>'
                f'{_strip(product_states, f"{year} {name}: {count} days")}{gap_html}</div>'
            )
        gaps = _gaps(states, year)
        # Do not repeat the same missing dates under every product.
        products = [
            row.replace(f'<span class="gaps">Missing: {_esc(gaps)}</span>', "")
            if gaps
            else row
            for row in products
        ]
        summary = f"Missing or incomplete: {gaps}" if gaps else "All days have all products."
        source = "historical (CLS)" if stream == "cls_brazil" else "internal hindcast"
        shared = (
            f" {added} days come from the historical (cawohdcst) output." if added else ""
        )
        html_row = (
            f'<details class="year" id="year-{year}"><summary class="row">'
            f'<strong>{year}</strong><span><span class="tag {css}">{label}</span></span>'
            f"<span>{present}/{expected}</span>"
            f'{_strip(states, f"{year}: {present} of {expected} days with all products")}'
            f'</summary><div class="detail"><div>{source.capitalize()}. {_esc(summary)}{_esc(shared)}</div>'
            f'<div class="product"><span></span><span></span>{_months()}</div>'
            f'{"".join(products)}</div></details>'
        )
        foldable = label in {"Files present", "Verified", "Accepted", "Not started"}
        rows.append(
            {
                "year": year,
                "present": present,
                "expected": expected,
                "states": states,
                "fold": (label, css) if foldable else None,
                "html": html_row,
            }
        )
    return _group_rows(rows), totals, scans, years


def _schedule(metadata: dict, remaining: int) -> dict:
    """Required pace against the measured one. Empty when either is not recorded."""
    target, pace = metadata.get("target"), metadata.get("pace")
    if not target or not pace or remaining <= 0:
        return {}
    measured = date.fromisoformat(str(pace["measured"]))
    finish_by = date.fromisoformat(str(target["finish_by"]))
    left = (finish_by - measured).days
    eta = measured + timedelta(days=ceil(remaining / pace["days_per_day"]))
    return {
        "finish_by": finish_by,
        "eta": eta,
        "late": (eta - finish_by).days,
        "rate": pace["days_per_day"],
        "need": ceil(remaining / left) if left > 0 else None,
    }


def _forecast(present: int, expected: int, plan: dict) -> str:
    """The page title as an answer: when it finishes, then how far it is."""
    if expected and present >= expected:
        return f"<h1>All {expected:,} days are simulated</h1>"
    counted = f"{present:,} of {expected:,} days are simulated."
    if not plan:
        return f'<h1>Hindcast progress</h1><p class="lead">{counted}</p>'
    late = plan["late"]
    unit = "day" if abs(late) == 1 else "days"
    if late > 0:
        against = f'<span class="late">{late} {unit} after the target</span>'
    elif late < 0:
        against = f"{-late} {unit} before the target"
    else:
        against = "on the target date"
    return (
        f'<h1>The hindcast should finish on <span class="date">{_day(plan["eta"])}</span>, {against}</h1>'
        f'<p class="lead">{counted} The forecast assumes the current pace holds and input data arrives in time.</p>'
    )


def _input_share(counts: dict) -> int:
    """Percent of input days ready, rounded down so 100 means complete."""
    ready = [min(n, counts["days"]) for name, n in counts.items() if name != "days"]
    return 100 * sum(ready) // (counts["days"] * len(ready)) if ready else 0


def _year_note(info: dict, counts: dict | None) -> str:
    """A hindcast year in a few plain words."""
    label = info["label"]
    if label == "Files present":
        return f'all {info["expected"]} days'
    if label == "Not started":
        share = _input_share(counts) if counts else 0
        if share == 100:
            return "ready to run"
        # A few days of padding from the year before do not count as a start.
        return f"input {share}% ready" if share >= 5 else "not started"
    days = f'{info["present"]} of {info["expected"]} days'
    return days if label in {"Running", "Partial"} else f"{label.lower()}, {days}"


def _day_short(day: date) -> str:
    return f"{day.day} {day:%b}"


def _day_mark(year: int, expected: int, record: dict) -> str:
    """The coral mark on the day now being simulated."""
    day = date.fromisoformat(record["day"])
    left = 100 * ((day - date(year, 1, 1)).days + 0.5) / expected
    verb = "stopped at" if record["state"] == "not running" else "simulating"
    flip = " flip" if left > 60 else ""
    return f'<span class="mark{flip}" style="left:{left:.2f}%"><span>{verb} {day.day} {day:%b}</span></span>'


def _day_map(years: dict, running: list[dict], live: dict, delivery: str | None) -> str:
    """One row per hindcast year, one step along the row per day."""
    now = dict(_current(task, live) for task in running)
    rows, old = "", []
    for year, info in years.items():
        if info["stream"] == "cls_brazil":
            old.append((year, info))
            continue
        record = now.get(str(year))
        mark = _day_mark(year, info["expected"], record) if record else ""
        note = _year_note(info, (live.get("inputs") or {}).get(str(year)))
        rows += (
            f'<li><a class="year-row{" now" if record else ""}" href="technical.html#year-{year}"><b>{year}</b>'
            f'<span class="track">{_strip(info["states"], "")}{mark}</span><span class="note">{_esc(note)}</span></a></li>'
        )
    legend = "".join(
        f'<li><span class="key" style="background:var(--{color})"></span>{text}</li>'
        for color, text in (("sea", "simulated"), ("sand", "partly simulated"), ("empty", "still to do"))
    )
    history = ""
    if old:
        present, expected = (sum(info[key] for _, info in old) for key in ("present", "expected"))
        labels = {info["label"].lower() for _, info in old}
        status = f", {labels.pop()}" if len(labels) == 1 else ""
        note = re.sub(r"\d{4}-\d\d-\d\d", lambda m: _day(m.group()), delivery or "")
        history = (
            f"<p>The earlier period, {old[0][0]}\u2013{old[-1][0]}, has {present:,} of {expected:,} days{status}. "
            f"{_esc(note)}</p>"
        )
    return (
        f'<div class="scale">{_months()}</div><ul class="years">{rows}</ul>'
        f'<ul class="legend muted">{legend}</ul>{history}'
    )


def _live_status() -> dict:
    """Automatic counts written by scripts/live/collect.py; empty without them."""
    path = ROOT / "data" / "live" / "status.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}


_STAGES = (("download", "Download"), ("prep", "Prep"), ("model", "Model run"), ("post", "Post-process"))


def _job_stage(name: str) -> str:
    """The pipeline stage a Slurm job works on; empty for orchestrators."""
    if name.startswith("HDCST"):
        return "model"
    if name.startswith("post"):
        return "post"
    return "prep" if name.startswith(("forcing", "run_", "swan")) else ""


def _percent(states: str) -> int:
    """Rounded down, so 100 means every day is complete."""
    return 100 * states.count("P") // len(states) if states else 0


def _ring(share: int, label: str, extra: str = "") -> str:
    done = " done" if share == 100 else ""
    return (
        f'<span class="ring{done}{extra}" style="--p:{share}" role="img" aria-label="{_esc(label)}: {share}%">'
        f"<span>{share}%</span></span>"
    )


def _supply(live: dict) -> dict:
    """Days prepared ahead of the model, and model days still waiting for post-processing."""
    stages = live.get("stages")
    if not stages:
        return {}
    lanes = {key: "".join(stages[y][key] for y in sorted(stages)) for key, _ in _STAGES}
    frontier = len(lanes["model"]) - len(lanes["model"].lstrip("P"))
    ahead = lanes["prep"][frontier:]
    return {
        "ahead": len(ahead) - len(ahead.lstrip("P")),
        "lag": max(0, lanes["model"].count("P") - lanes["post"].count("P")),
    }


def _tiles(items: list[tuple]) -> str:
    """Key numbers in one ruled line: (label, value, note, mark as a problem)."""
    cells = "".join(
        f'<li{" class=alert" if alert else ""}><span class="muted">{_esc(label)}</span>'
        f'<strong>{_esc(value)}</strong><span class="muted">{_esc(note)}</span></li>'
        for label, value, note, alert in items
    )
    return f'<ul class="facts">{cells}</ul>' if cells else ""


def _ahead_note(ahead: int, rate: float) -> str:
    return f"about {ahead / rate:.1f} days of model running" if rate else "no pace measured yet"


def _progress_facts(live: dict, plan: dict, running: list[dict], years: dict, left: int) -> str:
    """Key numbers for managers, beside what the headline and the day map say."""
    items = []
    rate = live.get("days_last_24h") or 0
    if plan:
        need = f'finishing by {_day(plan["finish_by"])} takes {plan["need"]}' if plan["need"] else "the target date has passed"
        slow = bool(plan["need"]) and plan["rate"] < plan["need"]
        value = f'{plan["rate"]}'
        if slow:
            value, need = f'{value} of {plan["need"]}', f'needed to finish by {_day(plan["finish_by"])}'
        items.append(("Days simulated per 24 hours", value, need, slow))
    supply = _supply(live)
    if supply:
        items.append(("Days prepared ahead of the model", f'{supply["ahead"]}', _ahead_note(supply["ahead"], rate), supply["ahead"] < rate))
    items.append(("Days left to simulate", f"{left:,}", "until the end of the hindcast", False))
    for task in running:
        year, record = _current(task, live)
        info = years.get(int(year)) if year else None
        if not info:
            continue
        day = date.fromisoformat(record["day"])
        stopped = record["state"] == "not running"
        items.append(("Simulating now", f"{_day_short(day)} {day.year}", record["state"], stopped))
        remaining = info["expected"] - info["present"]
        if rate and remaining > 0:
            done_by = date.fromisoformat(live["checked_at"][:10]) + timedelta(days=ceil(remaining / rate))
            items.append((f"{year} finishes around", _day(done_by), f"{remaining} days of that year left", False))
    inputs = live.get("inputs") or {}
    ready = [str(y) for y, info in years.items()
             if info["stream"] == "internal" and _year_note(info, inputs.get(str(y))) == "ready to run"]
    if ready:
        items.append(("Years ready to run", f"{len(ready)}", ", ".join(ready), False))
    return _tiles(items)


def _status_tiles(live: dict, running: list[dict]) -> str:
    if not live:
        return ""
    active, waiting = (sum(s.get(k, 0) for s in live["queue"].values()) for k in ("running", "pending"))
    rate, supply = live.get("days_last_24h") or 0, _supply(live)
    items = []
    for task in running:
        _, record = _current(task, live)
        if record.get("state") == "not running":
            day = date.fromisoformat(record["day"])
            items.append(("Model stopped at", f"{_day_short(day)} {day.year}", "not running", True))
    items.append(("Jobs running", f"{active}", f"{waiting} waiting", not active))
    if supply:
        items += [
            ("Model pace", f"{rate} days", "finished in the last 24 hours", not rate),
            ("Ready ahead of model", f'{supply["ahead"]} days', _ahead_note(supply["ahead"], rate), supply["ahead"] < rate),
            ("Waiting for post", f'{supply["lag"]} day{"" if supply["lag"] == 1 else "s"}', "simulated, not yet post-processed", supply["lag"] > 5),
        ]
    scratch = live["scratch_use_percent"]
    items.append(("Scratch used", f"{scratch}%", "downloads stop at 95%", scratch >= 85))
    return _tiles(items)


def _pipeline_section(live: dict) -> str:
    """Where every year stands in download, prep, model run and post-processing."""
    stages = live.get("stages")
    if not stages:
        return ""
    jobs = {key: 0 for key, _ in _STAGES}
    for name, states in live["queue"].items():
        stage = _job_stage(name)
        if stage:
            jobs[stage] += states.get("running", 0)
    total = ""
    for key, title in _STAGES:
        every = "".join(year[key] for year in stages.values())
        busy = jobs[key]
        note = f'{busy} job{"" if busy == 1 else "s"} running' if busy else "no jobs running"
        if key == "download":
            note = "runs outside the queue"
        total += (
            f'<li{" class=busy" if busy else ""}>{_ring(_percent(every), title)}<b>{title}</b>'
            f'<span class="muted">{every.count("P"):,} of {len(every):,} days<br>{note}</span></li>'
        )
    years = sorted(stages)
    html = (
        f'<section id="pipeline" class="panel"><h2>Pipeline</h2><p class="muted">Each day passes four steps. '
        f'Totals for {years[0]}\u2013{years[-1]}.</p><ol class="flow">{total}</ol>'
    )
    now = [y for y in years if y in (live.get("current") or {})]
    for year in now:
        lanes = ""  # Prep jobs may belong to a later year, so that lane gets no marker.
        for key, title in _STAGES:
            states = stages[year][key]
            last = states.rfind("P")
            upto = f"to {_day_short(date(int(year), 1, 1) + timedelta(days=last))}" if last >= 0 else "not started"
            lanes += (
                f'<li{" class=busy" if jobs[key] and key != "prep" else ""}><b>{title}</b>'
                f'{_strip(states, f"{year} {title}: {states.count(chr(80))} of {len(states)} days")}'
                f'<span class="muted">{_percent(states)}%, {upto}</span></li>'
            )
        html += (
            f'<h3>{year}, running now</h3><ul class="lanes">{lanes}</ul>'
            f'<div class="lanes-scale">{_months()}</div>'
        )
    head = "".join(f'<th scope="col">{title}</th>' for _, title in _STAGES)
    rows = ""
    for year in years:
        if year in now:
            continue
        cells = "".join(
            f'<td class="{"full" if share == 100 else "" if share else "none"}" style="--ready:{share}%">{share}%</td>'
            for share in (_percent(stages[year][key]) for key, _ in _STAGES)
        )
        rows += f'<tr><th scope="row">{year}</th>{cells}</tr>'
    return html + (
        f'<h3>Other years</h3><div class="table-wrap others" tabindex="0" role="region" aria-label="Progress of the other years"><table class="heat"><thead><tr><th scope="col">Year</th>{head}'
        f"</tr></thead><tbody>{rows}</tbody></table></div></section>"
    )


def _live_section(live: dict) -> str:
    if not live:
        return (
            '<section id="inputs"><h2>Input data</h2><p>No automatic counts yet. '
            "They appear after <code>scripts/live/collect.py</code> has run.</p></section>"
        )
    names = [n for n in next(iter(live["inputs"].values())) if n != "days"]
    head = "".join(f'<th scope="col">{_esc(n)}</th>' for n in names)
    rows = ""
    for year, counts in live["inputs"].items():
        cells = "".join(
            f'<td style="--ready:{100 * min(counts[n], counts["days"]) / counts["days"]:.1f}%">{counts[n]}</td>'
            if counts[n]
            else '<td class="none">0</td>'
            for n in names
        )
        rows += f'<tr><th scope="row">{year} <small>/{counts["days"]}</small></th>{cells}</tr>'
    return (
        '<section id="inputs"><h2>Input data</h2>'
        '<details><summary>Days ready per input and year</summary>'
        f'<div class="table-wrap"><table class="inputs"><thead><tr><th scope="col">Year</th>{head}</tr></thead>'
        f"<tbody>{rows}</tbody></table></div></details></section>"
    )


_JOBS = {
    "HDCST-FT": "Coupled model run",
    "y2016": "Hindcast 2016 orchestrator",
    "y2016pre": "Forcing 2016 orchestrator",
    "prep_2016": "Forcing 2016 orchestrator",
    "forcing_days": "ROMS forcing",
    "forcing_parallel": "Ocean boundary forcing",
    "run_ungrib": "WPS ungrib",
    "run_metgrid": "WPS metgrid",
    "run_real": "WPS real",
    "swan_bc": "SWAN boundary",
    "postR2d_days": "Post-process ocean2d",
    "postR3d_days": "Post-process ocean3d",
    "post2d_days": "Post-process wrf2d",
    "post3d_days": "Post-process wrf3d",
}


def _job_step(name: str) -> str:
    """Orchestrators are resubmitted with a suffix, for example y2016pre-year."""
    return _JOBS.get(name) or _JOBS.get(name.split("-")[0]) or "Other"


def _other_states(states: dict) -> str:
    """Rare states such as completing, for example " (1 completing)"."""
    other = ", ".join(f"{n} {s}" for s, n in states.items() if s not in ("running", "pending"))
    return f" ({other})" if other else ""


# What each step does, in a sentence. Keys follow _JOBS.
_DOES = {
    "HDCST-FT": "WRF atmosphere, ROMS ocean and SWAN waves run together for one day.",
    "y2016": "Submits the 2016 model days one after another.",
    "y2016pre": "Keeps the 2016 inputs prepared ahead of the model.",
    "prep_2016": "Keeps the 2016 inputs prepared ahead of the model.",
    "forcing_parallel": "Builds initial and boundary ocean files from the GLORYS reanalysis.",
    "forcing_days": "Builds ocean forcing files for the model grid.",
    "run_ungrib": "Unpacks ERA5 GRIB files for the weather preprocessor.",
    "run_metgrid": "Interpolates ERA5 onto the atmosphere model grid.",
    "run_real": "Builds the atmosphere initial and boundary files.",
    "swan_bc": "Builds wave boundary files from ERA5 waves.",
    "postR2d_days": "Writes hourly surface ocean files from the model output.",
    "postR3d_days": "Writes three-dimensional ocean files from the model output.",
    "post2d_days": "Writes surface atmosphere files from the model output.",
    "post3d_days": "Writes three-dimensional atmosphere files from the model output.",
}


def _duration(seconds: float) -> str:
    minutes = round(seconds / 60)
    if minutes < 60:
        return f"{minutes} min"
    hours, minutes = divmod(minutes, 60)
    return f"{hours} h {minutes} min" if hours < 48 else f"{hours // 24} days {hours % 24} h"


def _task_line(name: str, task: dict) -> str:
    day = _day(task["day"]) if task.get("day") else "just started"
    done, total = task.get("done"), task.get("total")
    facts = [_duration(task["elapsed"])]
    bar = ""
    if total:
        unit = "model hours" if name.startswith("HDCST") else "days of the year" if total > 300 else "files"
        facts.insert(0, f"{done:g} of {total} {unit}")
        bar = f'<span class="bar" style="--p:{100 * done / total:.1f}%" aria-hidden="true"></span>'
        # A rough guess from the speed so far; too early to tell below a tenth.
        if name.startswith("HDCST") and 0.1 < done / total < 1:
            facts.append(f'about {_duration(task["elapsed"] * (total - done) / done)} left')
    if task.get("nodes", 1) > 1:
        facts.append(f'{task["nodes"]} nodes')
    return f'<li><b>{_esc(day)}</b>{bar}<span class="muted">{_esc(", ".join(facts))}</span></li>'


def _job_row(name: str, tasks: list[dict], waiting: int) -> str:
    """One step: what it does, which days it is on and how far it is."""
    # A task with no day and no counter has nothing to list beyond how long it has run.
    shown = [t for t in tasks if t.get("day") or t.get("total")]
    if not shown:
        detail = ""
    elif len(shown) > 1 and not any(t.get("total") for t in shown):
        # Array tasks without a counter: one line for the whole span of days.
        days = sorted(t["day"] for t in shown)
        span = f"{_day(days[0])} to {_day(days[-1])}"
        longest = _duration(max(t["elapsed"] for t in shown))
        detail = f'<li><b class="span">{_esc(span)}</b><span class="muted">longest {longest}</span></li>'
    else:
        detail = "".join(_task_line(name, task) for task in shown)
    queued = f", {waiting} waiting" if waiting else ""
    count = f"{len(tasks)} running{queued}" if tasks else f"{waiting} waiting"
    if tasks and not shown:
        count += f", {_duration(max(t['elapsed'] for t in tasks))}"
    does = _DOES.get(name) or _DOES.get(name.split("-")[0], "")
    tasks_html = f'<ul class="tasks">{detail}</ul>' if detail else ""
    return (
        f'<li><div class="job-head"><h3>{_esc(_job_step(name))}</h3><span class="muted">{count}</span></div>'
        f'<p class="muted">{_esc(does)}</p>{tasks_html}</li>'
    )


def _jobs_section(live: dict) -> str:
    """Running work, step by step, in the order of the pipeline."""
    if "jobs" not in live:
        return ""
    by_name: dict = {}
    helpers = []
    for job in live["jobs"]:
        if job["name"].startswith(("y2016", "prep_2016")):  # they only submit other jobs
            helpers.append(f'{_job_step(job["name"])} ({_duration(job["elapsed"])})')
        else:
            by_name.setdefault(job["name"], []).append(job)
    for name, states in live["queue"].items():
        if states.get("pending"):
            by_name.setdefault(name, [])

    def order(name: str) -> tuple:
        return {"model": 0, "post": 1, "prep": 2}.get(_job_stage(name), 3), name

    rows = "".join(
        _job_row(name, by_name[name], live["queue"].get(name, {}).get("pending", 0))
        for name in sorted(by_name, key=order)
    )
    year = live.get("downloading")
    counts = live["inputs"].get(str(year))
    if counts:
        share = _input_share(counts)
        rows += (
            f'<li><div class="job-head"><h3>Input download</h3><span class="muted">outside the queue</span></div>'
            '<p class="muted">Downloads ERA5 weather and waves and the GLORYS ocean reanalysis.</p>'
            f'<ul class="tasks"><li><b>{year}</b><span class="bar" style="--p:{share}%" aria-hidden="true"></span>'
            f'<span class="muted">{share}% of the input days</span></li></ul></li>'
        )
    body = f'<ul class="jobs">{rows}</ul>' if rows else "<p>Nothing is running.</p>"
    if helpers:
        body += f'<p class="muted">Also running, to submit these jobs: {_esc("; ".join(helpers))}.</p>'
    return f'<section id="jobs" class="panel"><h2>What is running</h2>{body}</section>'


def _queue_section(live: dict) -> str:
    if not live:
        return ""
    rows = "".join(
        f'<tr><td>{_esc(_job_step(name))}{_esc(_other_states(states))} <code>{_esc(name)}</code></td>'
        f'<td>{states.get("running", 0)}</td><td>{states.get("pending", 0)}</td></tr>'
        for name, states in live["queue"].items()
    ) or '<tr><td colspan="3">No jobs listed. The queue is empty or could not be read.</td></tr>'
    return (
        '<section id="queue"><h2>Job queue</h2><details><summary>Slurm names and counts</summary><div class="table-wrap"><table class="queue"><thead><tr>'
        '<th scope="col">Step and Slurm name</th><th scope="col">Running</th>'
        f'<th scope="col">Pending</th></tr></thead><tbody>{rows}</tbody></table></div></details></section>'
    )


def _log_line(line: str) -> str:
    return re.sub(r"\b(ERROR|WARN(?:ING)?)\b", r"<b>\1</b>", _esc(line))


def _log_section(live: dict) -> str:
    logs = live.get("logs") or {}
    if not live:
        return ""
    blocks = "".join(
        f"<details{' open' if i == 0 else ''}><summary>{_esc(label)}</summary>"
        f'<pre class="log">{chr(10).join(_log_line(line) for line in lines)}</pre></details>'
        for i, (label, lines) in enumerate(logs.items())
    ) or "<p>No progress lines found in the log files.</p>"
    return (
        '<section id="logs"><h2>Running logs</h2>'
        '<p class="muted">Latest progress lines, newest at the bottom. Times are UTC. '
        f"Paths and machine names are hidden.</p>{blocks}</section>"
    )


def _running_items(tasks: list[dict], today: str, live: dict) -> str:
    items = []
    for task in tasks:
        detail = " ".join(
            str(task[key]).strip() for key in ("description", "notes") if task.get(key)
        )
        more = (
            f'<details class="muted"><summary>Task notes</summary>{_esc(detail)}</details>'
            if detail
            else ""
        )
        updated = str(task.get("last_updated") or "")
        try:
            age = (date.fromisoformat(today[:10]) - date.fromisoformat(updated[:10])).days
        except ValueError:
            age = None
        stale = f' <span class="warn">{age} days before this page update</span>' if age and age > 1 else ""
        _, record = _current(task, live)
        stopped = record.get("state") == "not running"
        tag = f'<span class="tag {"bad" if stopped else "run"}">{"Stopped" if stopped else "Running"}</span>'
        if record:
            status = (
                f'<div>Model day {_esc(_day(record["day"]))}, {_esc(record["state"])}</div>'
                f'<div class="muted">Last updated {_stamp(live["checked_at"])}</div>'
            )
        else:
            status = f'<div class="muted">Last updated {_esc(_day(updated))}{stale}</div>'
        items.append(
            f'<li id="{_esc(task["id"])}"><strong>{_esc(task["title"])}</strong> {tag}{status}{more}</li>'
        )
    return "".join(items) or '<li class="muted">Nothing is recorded as running.</li>'


def _context(item: dict) -> str:
    """Since when, impact and next step, for entries that record them."""
    parts = [f'Since {_day(item["opened_date"])}.'] if item.get("opened_date") else []
    if item.get("impact"):
        parts.append(str(item["impact"]).strip())
    if item.get("next_step"):
        parts.append(f'Next: {item["next_step"]}')
    return f'<div class="muted">{_esc(" ".join(parts))}</div>' if parts else ""


def _open_items(tasks: list[dict], issues: list[dict]) -> str:
    entries = [
        (t.get("priority"), "Task", t, t.get("status")) for t in tasks
    ] + [(i.get("severity"), "Issue", i, i.get("status")) for i in issues]
    entries.sort(key=lambda entry: _RANK.get(entry[0], 9))
    urgent = {r: f'<span class="tag bad">{_words(r)}</span>' for r in ("CRITICAL", "HIGH")}
    return "".join(
        f'<li id="{_esc(item["id"])}"><strong>{_esc(item["title"])}</strong> '
        f'{urgent.get(rank, "")}'
        f'<div class="muted">{_esc(_words(rank))} {kind.lower()}, {_esc(_words(status).lower())}</div>'
        f"{_context(item)}</li>"
        for rank, kind, item, status in entries
    ) or "<li>No open issues.</li>"


def _troubleshooting() -> str:
    path = ROOT / "data" / "troubleshooting.yaml"
    entries = (load_yaml(path) or {}).get("entries", []) if path.is_file() else []
    entries = sorted(entries, key=lambda e: str(e["date"]), reverse=True)
    items = "".join(
        f'<li><strong>{_esc(e["problem"])}</strong> <span class="tag {"bad" if e["status"] == "Open" else "part" if e["status"] == "Workaround" else "done"}">'
        f'{_esc(e["status"])}</span><div class="muted">{_esc(e["area"])}, {_esc(_day(e["date"]))}. '
        f'{_esc(e["fix"])}</div></li>'
        for e in entries
    )
    still_open = sum(1 for e in entries if e["status"] == "Open")
    return (
        f'<section id="troubleshooting"><h2>Troubleshooting record</h2><details>'
        f"<summary>{len(entries)} records, {still_open} still open</summary>"
        f'<ul class="items">{items}</ul></details></section>'
    )


def _report_links(reports: list[dict], newest: int = 5) -> str:
    items = [
        f'<li id="report-{_esc(r["slug"])}"><a href="reports/{_esc(r["slug"])}.html">'
        f'{_inline_md(r["title"])}</a> <span class="muted">{_esc(_day(r["date"])) if r["date"] else ""}</span></li>'
        for r in reports
    ]
    older = (
        f"<details><summary>{len(items) - newest} older reports</summary>"
        f'<ul class="items reports">{"".join(items[newest:])}</ul></details>'
        if len(items) > newest
        else ""
    )
    return f'<ul class="items reports">{"".join(items[:newest])}</ul>{older}'


_RUNTIME = ROOT / "data" / "live" / "runtime.json"


def _runtime_section(live: dict) -> str:
    """Run time of every step per day. Open by default; runtime.js loads the numbers when opened."""
    if not _RUNTIME.is_file():
        return ""
    # The model month being simulated now, which the section opens on.
    month = max((c.get("day", "")[:7] for c in (live.get("current") or {}).values()), default="")
    return """<section id="runtime"><h2>Runtime history</h2>
<details open id="runtime-history" data-month=\"""" + _esc(month) + """\"><summary>Run time per day and step</summary>
<div class="picks" id="rt-picks" hidden>
<select id="rt-process" aria-label="Process"></select>
<select id="rt-mode" aria-label="Period type"></select>
<span class="step" id="rt-step"><button type="button" id="rt-back" aria-label="Earlier">\u2039</button>
<select id="rt-when" aria-label="Period"></select><button type="button" id="rt-on" aria-label="Later">\u203a</button></span>
<span class="step" id="rt-range"><input type="date" id="rt-from" aria-label="From date"><span class="muted">to</span>
<input type="date" id="rt-to" aria-label="To date"><select id="rt-last" aria-label="Recent days"></select></span></div>
<p class="muted" id="rt-note" role="status">Loading needs JavaScript. The numbers are also in <a href="runtime.json">runtime.json</a>.</p>
<ul class="facts" id="rt-tiles"></ul>
<ul class="rt-cards" id="rt-cards"></ul>
<p class="muted">One bar per day; click one for that day. Each chart has its own scale. The line is the median; <span class="key" style="background:var(--sand)"></span>marks
a day more than 25% above it.</p>
<details><summary>Daily table</summary>
<div class="table-wrap" tabindex="0" role="region" aria-label="Run time table"><table class="runtime" id="rt-table"></table></div></details>
<p class="muted">Job run time, without waiting in the queue. Steps run side by side, so a total is more than the time on the clock.
Download is the time spent writing the input files. Prep jobs of a few seconds may have found their files already there.
A sum is given only when all its steps have a record. Job records start in late November 2026.</p></details>
<dialog id="rt-day" aria-labelledby="rt-day-title"><h3 id="rt-day-title"></h3>
<table class="runtime"><thead><tr><th scope="col">Step</th><th scope="col">This day</th><th scope="col">Median</th>
<th scope="col">Diff.</th></tr></thead><tbody id="rt-day-body"></tbody></table>
<div class="seg"><button type="button" id="rt-prev">Previous day</button><button type="button" id="rt-next">Next day</button>
<button type="button" id="rt-close">Close</button></div></dialog></section>
<script src="runtime.js" defer></script>"""


def _open_summary(items: str) -> str:
    """What the closed list holds, so that a high priority item is not missed."""
    total, high = items.count("<li"), items.count(">High<")
    return f'{total} {"item" if total == 1 else "items"}' + (f", {high} high priority" if high else "")


def render(store: TrackingStore, progress: dict, catalog: dict | None = None) -> dict[str, str]:
    """Page name to HTML: Progress for everyone, Status (technical.html) for the team."""
    catalog = catalog or build_catalog_view(store)
    rows, totals, scans, years = _year_rows(store.periods, catalog.get("day_coverage") or {})
    running = [t for t in store.tasks if t.get("status") == "RUNNING"]
    todo = [
        t
        for t in store.tasks
        if t.get("status") not in {"RUNNING", "COMPLETED", "CANCELLED"}
    ]
    open_items = _open_items(todo, progress["open_issues"])
    metadata = store.project.get("metadata") or {}
    live = _live_status()
    if live.get("days_last_24h"):
        measured = live["checked_at"][:10]
        metadata = {**metadata, "pace": {"days_per_day": live["days_last_24h"], "measured": measured}}
    updated = _stamp(live["checked_at"]) if live else _esc(_day(progress["generated_at"]))
    since = live["checked_at"] if live else ""
    present, expected = totals["internal"]
    hindcast = [y for y, info in years.items() if info["stream"] == "internal"]
    period = f"{min(hindcast)}\u2013{max(hindcast)}" if hindcast else ""
    scope = "" if progress.get("scope_confirmed") else " The hindcast period is provisional and not yet confirmed."

    plan = _schedule(metadata, expected - present)
    overview = f"""{_forecast(present, expected, plan)}
<p class="muted">Updated {updated}.{scope}</p>
{_progress_facts(live, plan, running, years, expected - present)}
<section id="map" aria-label="Days simulated per year">{_day_map(years, running, live, metadata.get("historical_delivery"))}</section>"""
    overview_foot = """<p>The hindcast simulates past atmosphere, wave and ocean conditions one day at a time.
Simulated means the output files exist. It does not mean they are verified or accepted.</p>
<p>Select a year to see its missing dates. Issues, logs, input data and reports are on the <a href="technical.html">Status page</a>.</p>"""

    sections = (
        ("pipeline", "Pipeline"), ("jobs", "Jobs"), ("running", "Tasks"), ("runtime", "Runtime"), ("open", "Issues"),
        ("troubleshooting", "Troubleshooting"), ("queue", "Queue"), ("logs", "Logs"), ("inputs", "Inputs"),
        ("years", "Output"), ("reports", "Reports"),
    )
    pipeline = _pipeline_section(live)
    technical = f"""<div class="title"><h1>Pipeline status</h1>
<p class="muted">Updated {updated}. Counts and jobs are collected about every 5 minutes; tasks, issues and reports are kept by hand.</p></div>
{_status_tiles(live, running)}
<nav class="jump" aria-label="Sections">{{jump}}</nav>
<div class="{"cols level" if pipeline else "one"}"><div>{pipeline}</div><div class="side"><div tabindex="0" role="region" aria-label="Running jobs and tasks">
{_jobs_section(live)}
<section id="running" class="panel"><h2>Tasks in progress</h2><ul class="items">{_running_items(running, str(progress["generated_at"]), live)}</ul></section></div></div></div>
{_runtime_section(live)}
<div class="cols even"><section id="open"><h2>To do and issues</h2><details><summary>{_open_summary(open_items)}</summary><ul class="items">{open_items}</ul></details></section>
{_troubleshooting()}</div>
{_queue_section(live)}
{_log_section(live)}
{_live_section(live)}
<section id="years"><h2>Output by year</h2>
<p class="muted">Days that have all four products (ocean2d, ocean3d, wrf2d, wrf3d). Select a year for counts per product and missing dates.</p>
<ul class="legend muted"><li><span class="key" style="background:var(--sea)"></span>all four</li>
<li><span class="key" style="background:var(--sand)"></span>some</li>
<li><span class="key" style="background:var(--empty)"></span>none</li></ul>
<div class="row head">{_months()}</div>
{rows}</section>
<section id="reports"><h2>Reports</h2>{_report_links(_report_records())}</section>"""
    technical_foot = f"""<p>Day counts come from directory listings dated {_esc(", ".join(_day(s) for s in sorted(scans)) or "unknown")}.
Files present does not mean verified or accepted.</p>"""
    jump = "".join(f'<a href="#{i}">{label}</a>' for i, label in sections if f'<section id="{i}"' in technical)
    technical = technical.replace("{jump}", jump, 1)
    return {
        "index.html": _page("INACAWO hindcast progress", overview, "index.html", foot=overview_foot, reload=True, since=since),
        "technical.html": _page(
            "INACAWO hindcast pipeline status", technical, "technical.html", foot=technical_foot, reload=True, since=since
        ),
    }


def main() -> int:
    store = TrackingStore.load(ROOT)
    progress = compute_progress(store)
    out_dir = ROOT / "dashboard" / "public"
    report_dir = out_dir / "reports"
    report_dir.mkdir(parents=True, exist_ok=True)
    pages = render(store, progress)
    for name, page in pages.items():
        (out_dir / name).write_text(page, encoding="utf-8")
    if _RUNTIME.is_file():
        (out_dir / "runtime.json").write_bytes(_RUNTIME.read_bytes())
        (out_dir / "runtime.js").write_bytes((ROOT / "dashboard" / "runtime.js").read_bytes())
    # Report pages are generated output: drop ones whose source was removed.
    for stale in report_dir.glob("*.html"):
        stale.unlink()
    records = _report_records()
    for meta in records:
        page = report_dir / f"{meta['slug']}.html"
        page.write_text(render_report(meta), encoding="utf-8")
    print(f"Wrote {len(pages)} pages in {out_dir} and {len(records)} report pages")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
