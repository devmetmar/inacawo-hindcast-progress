#!/usr/bin/env python3
"""Generate the static progress dashboard (index page plus one page per report)."""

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

_CSS = """
:root{color-scheme:light dark;--bg:#fff;--ink:#142033;--muted:#5c6775;--line:#d9e0e8;
  --soft:#f4f7fb;--link:#0b6e99;--all:#1f8a62;--some:#c98500;--none:#e3e8ee;
  --done-bg:#dff3e8;--done:#0f6b4c;--run-bg:#dff0f8;--run:#0b6488;--part-bg:#fff0c2;--part:#754c00;
  --bad-bg:#fde4e8;--bad:#8a1c2e;--tag-bg:#eef2f6}
@media(prefers-color-scheme:dark){:root{--bg:#12161c;--ink:#e6ebf2;--muted:#9aa6b5;--line:#2b333f;
  --soft:#1a2029;--link:#6cc4ea;--all:#2fae7d;--some:#d99a1c;--none:#2a323d;
  --done-bg:#143a2b;--done:#7fdcb2;--run-bg:#12344a;--run:#8fd2f2;--part-bg:#40300a;--part:#f4cd6a;
  --bad-bg:#48202a;--bad:#ffaab6;--tag-bg:#252d38}}
*{box-sizing:border-box}
body{margin:0 auto;max-width:56rem;padding:1.25rem 1rem 3rem;background:var(--bg);color:var(--ink);
  font:15px/1.5 "IBM Plex Sans","Segoe UI",system-ui,sans-serif;font-variant-numeric:tabular-nums}
h1{font-size:1.45rem;margin:0;line-height:1.25}
h2{font-size:1.05rem;margin:2rem 0 .6rem;padding-bottom:.35rem;border-bottom:1px solid var(--line)}
a{color:var(--link)}
:focus-visible{outline:2px solid var(--link);outline-offset:2px}
.muted{color:var(--muted);font-size:.86rem}
.warn{color:var(--part);font-weight:600}
.cards{display:grid;gap:.6rem;grid-template-columns:repeat(4,1fr);margin-top:1rem}
.card{display:block;border:1px solid var(--line);border-radius:.5rem;padding:.7rem .85rem;
  color:inherit;text-decoration:none}
a.card:hover{background:var(--soft)}
.card.half{grid-column:span 2}
.stat{display:block;font-size:1.6rem;font-weight:700;line-height:1.3}
.stat small{font-size:.9rem;font-weight:400;color:var(--muted)}
.card .muted{display:block}
.meter{display:block;height:.5rem;border-radius:.25rem;background:var(--none);overflow:hidden;margin:.3rem 0}
.meter i{display:block;height:100%;background:var(--all)}
.meter.run i{background:var(--run)}
.schedule{display:flex;gap:.6rem;align-items:flex-start;border:1px solid var(--line);border-radius:.5rem;
  padding:.7rem .85rem;margin-top:.6rem}
table.inputs td,table.inputs th{text-align:right;white-space:nowrap}
table.inputs tbody th{text-align:left}
td.full{background:var(--done-bg);color:var(--done)}
td.some{background:var(--part-bg);color:var(--part)}
td.none{color:var(--muted)}
pre.log{background:var(--soft);border-radius:.4rem;padding:.6rem;font-size:.75rem;overflow-x:auto;margin:.4rem 0 .8rem}
ul.items{list-style:none;padding:0;margin:0}
ul.items li{display:grid;grid-template-columns:6rem 1fr;gap:.6rem;align-items:baseline;
  padding:.5rem 0;border-bottom:1px solid var(--line)}
ul.items.plain li{display:block}
.tag{justify-self:start;display:inline-block;padding:0 .45rem;border-radius:1rem;background:var(--tag-bg);
  font-size:.75rem;font-weight:600;white-space:nowrap}
.tag.done{background:var(--done-bg);color:var(--done)}
.tag.run{background:var(--run-bg);color:var(--run)}
.tag.part{background:var(--part-bg);color:var(--part)}
.tag.bad{background:var(--bad-bg);color:var(--bad)}
summary{cursor:pointer}
.row{display:grid;grid-template-columns:.8rem 6rem 7rem 4.5rem 1fr;gap:.6rem;align-items:center}
details.year,details.group{border-bottom:1px solid var(--line)}
details.year>summary,details.group>summary{list-style:none;padding:.5rem 0}
.row strong{white-space:nowrap}
.row::-webkit-details-marker{display:none}
.row::before{content:"\\25B8";color:var(--muted)}
details[open]>.row::before{content:"\\25BE"}
.row:hover{background:var(--soft)}
.group>.members{border-left:2px solid var(--line);padding-left:.6rem;margin-bottom:.5rem}
.strip{display:block;height:.8rem;border-radius:.2rem;background:var(--none)}
.months{display:grid;grid-template-columns:repeat(12,1fr);color:var(--muted);font-size:.7rem}
.months span{min-width:0;overflow:hidden;border-left:1px solid var(--line);padding-left:2px}
.head{padding:0}
.head::before{content:""}
.head .months{grid-column:5}
.detail{padding:.2rem 0 .8rem 1.4rem;font-size:.86rem}
.product{display:grid;grid-template-columns:4.5rem 5rem 1fr;gap:.6rem;align-items:center;margin-top:.35rem}
.gaps{grid-column:3;color:var(--muted);font-size:.8rem}
.key{display:inline-block;width:.8rem;height:.8rem;border-radius:.15rem;margin:0 .25rem 0 .7rem;vertical-align:-.1rem}
footer{margin-top:2rem}
.table-wrap{overflow-x:auto}
table{width:100%;border-collapse:collapse;font-size:.85rem}
th,td{text-align:left;vertical-align:top;padding:.3rem;border-bottom:1px solid var(--line)}
code{overflow-wrap:anywhere}
pre{overflow-x:auto;background:var(--soft);border:1px solid var(--line);padding:.5rem}
pre code{overflow-wrap:normal}
img{max-width:100%;height:auto;background:#fff}
dl{display:grid;grid-template-columns:7rem 1fr;gap:.2rem .6rem}
dd{margin:0}
@media(max-width:40rem){
  .cards{grid-template-columns:1fr 1fr}
  .schedule{flex-direction:column;gap:.4rem}
  .card.half.count{grid-column:span 1}
  .row{grid-template-columns:.8rem 6rem 1fr auto;row-gap:.3rem}
  .row>.strip,.row>.months{grid-column:2/-1}
  .detail{padding-left:0}
  .product{grid-template-columns:1fr auto;row-gap:.2rem}
  .product>.strip,.product>.months,.gaps{grid-column:1/-1}
  .product>span:empty:not([class]){display:none}
  ul.items li{grid-template-columns:1fr;gap:.2rem}}
"""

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


def _page(title: str, body: str, base: str = "") -> str:
    base_tag = f'<base href="{base}">' if base else ""
    return (
        '<!DOCTYPE html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n'
        f'<meta name="viewport" content="width=device-width, initial-scale=1">\n{base_tag}'
        f"<title>{_esc(title)}</title>\n<style>{_CSS}</style>\n</head>\n"
        f"<body>\n{body}\n</body>\n</html>\n"
    )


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
            title = line[2:].strip()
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
                f'<img src="{_esc(src)}" alt="{_esc(alt)}" '
                'style="max-width:100%;height:auto"/>'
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
                    f"<summary>Comparison table, {len(rows)} rows. Show or hide.</summary>"
                    f"{table_html}</details>"
                )
            parts.append(table_html)
            continue
        if stripped.startswith("## "):
            flush_paragraph()
            flush_lists()
            parts.append(f"<h4>{_inline_md(stripped[3:])}</h4>")
            index += 1
            continue
        if stripped.startswith("### "):
            flush_paragraph()
            flush_lists()
            parts.append(f"<h5>{_inline_md(stripped[4:])}</h5>")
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
        '<p><a href="index.html">Back to progress</a></p>'
        f"<h1>{_inline_md(meta['title'])}</h1><dl>{facts}</dl>"
        f"{_markdown_to_html(meta['text'])}"
    )
    # Pages sit in public/reports/; base "../" keeps "reports/x.png" paths valid.
    return _page(meta["title"], body, base="../")


def _strip(states: str, label: str) -> str:
    """One thin bar for a year of day states, drawn with a CSS gradient."""
    colors = {"P": "var(--all)", "A": "var(--some)"}
    total, start, stops = len(states) or 1, 0, []
    for color, run in groupby(states, key=lambda c: colors.get(c, "var(--none)")):
        end = start + len(list(run))
        stops.append(f"{color} {100 * start / total:.2f}% {100 * end / total:.2f}%")
        start = end
    style = f' style="background:linear-gradient(90deg,{",".join(stops)})"' if stops else ""
    return f'<span class="strip" role="img" aria-label="{_esc(label)}" title="{_esc(label)}"{style}></span>'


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
    years: dict[int, tuple[int, int]] = {}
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
        years[year] = (present, expected)
        if cov.get("scan_date"):
            scans.add(str(cov["scan_date"]))
        label, css = _year_status(period, present, expected)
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


def _schedule(metadata: dict, remaining: int) -> str:
    """Required pace against the measured one. Empty when either is not recorded."""
    target, pace = metadata.get("target"), metadata.get("pace")
    if not target or not pace or remaining <= 0:
        return ""
    measured = date.fromisoformat(str(pace["measured"]))
    rate = pace["days_per_day"]
    left = (date.fromisoformat(str(target["finish_by"])) - measured).days
    eta = measured + timedelta(days=ceil(remaining / rate))
    late = left <= 0 or eta > date.fromisoformat(str(target["finish_by"]))
    tag = '<span class="tag bad">Behind target</span>' if late else '<span class="tag done">On track</span>'
    need = f", need about {ceil(remaining / left)}" if left > 0 else ""
    return (
        f'<div class="schedule">{tag}<div>About <strong>{rate}</strong> model days per day{need} '
        f'to finish by {_day(target["finish_by"])}. At this pace: <strong>{_day(eta)}</strong>.'
        f'<div class="muted">{remaining:,} days left, pace measured {_day(measured)}. '
        "Assumes inputs are ready in time.</div></div></div>"
    )


def _running_card(running: list[dict], years: dict) -> str:
    """The running year's day count; falls back to a task count."""
    year = None
    if len(running) == 1:
        ids = running[0].get("related_period_ids") or []
        year = next((y for y in years if f"period_{y}" in ids), None)
    if year is None:
        note = "task" if len(running) == 1 else "tasks"
        inner = f'<span class="stat">{len(running)} <small>{note}</small></span>'
    else:
        present, expected = years[year]
        inner = (
            f'<span class="stat">{present:,} <small>of {expected:,} days of {year}</small></span>'
            f'<span class="meter run" aria-hidden="true"><i style="width:{100 * present / expected:.1f}%"></i></span>'
        )
    return f'<a class="card half count" href="#running"><span class="muted">Running now</span>{inner}</a>'


def _live_status() -> dict:
    """Automatic counts written by scripts/live/collect.py; empty without them."""
    path = ROOT / "data" / "live" / "status.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}


def _live_section(live: dict) -> str:
    if not live:
        return ""
    names = [n for n in next(iter(live["inputs"].values())) if n != "days"]
    head = "".join(f'<th scope="col">{_esc(n)}</th>' for n in names)
    rows = ""
    for year, counts in live["inputs"].items():
        cells = "".join(
            f'<td class="{"full" if counts[n] >= counts["days"] else "some" if counts[n] else "none"}">'
            f"{counts[n]}</td>"
            for n in names
        )
        rows += f'<tr><th scope="row">{year} <small>/{counts["days"]}</small></th>{cells}</tr>'
    jobs = ", ".join(
        f"{_esc(name)} ({', '.join(f'{n} {state}' for state, n in states.items())})"
        for name, states in live["queue"].items()
    ) or "none"
    stamp = live["checked_at"]
    return (
        f'<section id="inputs"><h2>Input data</h2>'
        f'<p class="muted">Days ready per year. Collected automatically, last change '
        f"{_day(stamp)} {stamp[11:16]} UTC. Scratch {live['scratch_use_percent']}% full.</p>"
        f'<div class="table-wrap"><table class="inputs"><thead><tr><th scope="col">Year</th>{head}</tr></thead>'
        f"<tbody>{rows}</tbody></table></div>"
        f'<p class="muted">Jobs in the queue: {jobs}.</p></section>'
    )


def _log_section(live: dict) -> str:
    logs = live.get("logs") or {}
    if not logs:
        return ""
    blocks = "".join(
        f"<details{' open' if i == 0 else ''}><summary>{_esc(label)}</summary>"
        f'<pre class="log">{_esc(chr(10).join(lines))}</pre></details>'
        for i, (label, lines) in enumerate(logs.items())
    )
    return (
        '<section id="logs"><h2>Running logs</h2>'
        '<p class="muted">Latest progress lines, newest at the bottom. Times are UTC. '
        f"Paths and machine names are hidden.</p>{blocks}</section>"
    )


def _running_items(tasks: list[dict], today: str) -> str:
    items = []
    for task in tasks:
        detail = " ".join(
            str(task[key]).strip() for key in ("description", "notes") if task.get(key)
        )
        more = (
            f'<details class="muted"><summary>Technical details</summary>{_esc(detail)}</details>'
            if detail
            else ""
        )
        updated = str(task.get("last_updated") or "")
        try:
            age = (date.fromisoformat(today[:10]) - date.fromisoformat(updated[:10])).days
        except ValueError:
            age = None
        stale = f' <span class="warn">{age} days before this page update</span>' if age and age > 1 else ""
        items.append(
            f'<li id="{_esc(task["id"])}"><span class="tag run">Running</span><div>'
            f'{_esc(task["title"])}<div class="muted">Last updated '
            f"{_esc(_day(updated))}{stale}</div>{more}</div></li>"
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
    return "".join(
        f'<li id="{_esc(item["id"])}">'
        f'<span class="tag {"bad" if rank == "CRITICAL" else "part" if rank == "HIGH" else ""}">'
        f"{_esc(_words(rank))}</span><div>{_esc(item['title'])} "
        f'<span class="muted">{kind}, {_esc(_words(status).lower())}</span>{_context(item)}</div></li>'
        for rank, kind, item, status in entries
    ) or '<li class="muted">Nothing open.</li>'


def _troubleshooting() -> str:
    path = ROOT / "data" / "troubleshooting.yaml"
    entries = (load_yaml(path) or {}).get("entries", []) if path.is_file() else []
    entries = sorted(entries, key=lambda e: str(e["date"]), reverse=True)
    items = "".join(
        f'<li><span class="tag {"bad" if e["status"] == "Open" else "part" if e["status"] == "Workaround" else "done"}">'
        f'{_esc(e["status"])}</span><div>{_esc(e["problem"])} <span class="muted">{_esc(e["area"])}, '
        f'{_esc(_day(e["date"]))}</span><div class="muted">{_esc(e["fix"])}</div></div></li>'
        for e in entries
    )
    still_open = sum(1 for e in entries if e["status"] == "Open")
    return (
        f'<section id="troubleshooting"><h2>Troubleshooting record</h2><details>'
        f"<summary>{len(entries)} records, {still_open} still open</summary>"
        f'<ul class="items">{items}</ul></details></section>'
    )


def render(store: TrackingStore, progress: dict, catalog: dict | None = None) -> str:
    catalog = catalog or build_catalog_view(store)
    rows, totals, scans, years = _year_rows(store.periods, catalog.get("day_coverage") or {})
    running = [t for t in store.tasks if t.get("status") == "RUNNING"]
    todo = [
        t
        for t in store.tasks
        if t.get("status") not in {"RUNNING", "COMPLETED", "CANCELLED"}
    ]
    issues = progress["open_issues"]

    def span(stream_name: str) -> str:
        years = [p["calendar_year"] for p in store.periods if p.get("stream") == stream_name]
        return f"{min(years)}\u2013{max(years)}" if years else "no years"

    cards = ""
    as_of = max(scans) if scans else None
    for name, stream_name, key in (
        ("Historical", "historical_baseline", "cls_brazil"),
        ("Hindcast", "remaining_internal", "internal"),
    ):
        present, expected = totals[key]
        share = 100 * present / expected if expected else 0
        cards += (
            f'<a class="card half" href="#years"><span class="muted">{name} {span(stream_name)}</span>'
            f'<span class="stat">{present:,} <small>of {expected:,} days have files</small></span>'
            f'<span class="meter" aria-hidden="true"><i style="width:{share:.1f}%"></i></span>'
            f'<span class="muted">As of {_esc(_day(as_of))}</span></a>'
        )
    cards += _running_card(running, years)
    cards += (
        '<a class="card half count" href="#open"><span class="muted">Open issues</span>'
        f'<span class="stat">{len(issues)} <small>to resolve</small></span></a>'
    )
    reports = _report_records()
    links = "".join(
        f'<li id="report-{_esc(r["slug"])}"><a href="reports/{_esc(r["slug"])}.html">'
        f'{_inline_md(r["title"])}</a> <span class="muted">{_esc(_day(r["date"])) if r["date"] else ""}</span></li>'
        for r in reports
    )
    metadata = store.project.get("metadata") or {}
    live = _live_status()
    if live.get("days_last_24h"):
        measured = live["checked_at"][:10]
        metadata = {**metadata, "pace": {"days_per_day": live["days_last_24h"], "measured": measured}}
    target = metadata.get("target")
    if not progress.get("scope_confirmed"):
        scope = " The hindcast period is provisional and not yet confirmed."
    elif target:
        scope = (
            f' Target: run through {_day(target["run_through"])}, '
            f'finished by {_day(target["finish_by"])}.'
        )
    else:
        scope = ""
    delivery = metadata.get("historical_delivery")
    body = f"""<header>
<h1>INACAWO Hindcast Progress</h1>
<div class="muted">Updated {_esc(_day(progress["generated_at"]))}.{scope}</div>
</header>
<main>
<div class="cards">{cards}</div>
{_schedule(metadata, totals["internal"][1] - totals["internal"][0])}
{f'<p class="muted">Historical data: {_esc(delivery)}</p>' if delivery else ""}
<section id="running"><h2>Running now</h2><ul class="items">{_running_items(running, str(progress["generated_at"]))}</ul>
<p class="muted">Day counts are refreshed automatically; task status is updated by hand.</p></section>
{_live_section(live)}
{_log_section(live)}
<section id="years"><h2>Progress by year</h2>
<p class="muted">Days that have all four products (ocean2d, ocean3d, wrf2d, wrf3d). Select a year for details.
<span class="key" style="background:var(--all)"></span>all
<span class="key" style="background:var(--some)"></span>some
<span class="key" style="background:var(--none)"></span>none</p>
<div class="row head">{_months()}</div>
{rows}</section>
<section id="open"><h2>To do and issues</h2><ul class="items">{_open_items(todo, issues)}</ul></section>
{_troubleshooting()}
<section id="reports"><h2>Reports</h2>
<details><summary>{len(reports)} reports, newest first</summary><ul class="items plain">{links}</ul></details></section>
</main>
<footer class="muted">
<p>Day counts come from directory listings dated {_esc(", ".join(sorted(scans)) or "unknown")}.
"Files present" does not mean verified or accepted.</p>
</footer>"""
    return _page("INACAWO Hindcast Progress", body)


def main() -> int:
    store = TrackingStore.load(ROOT)
    progress = compute_progress(store)
    out_dir = ROOT / "dashboard" / "public"
    report_dir = out_dir / "reports"
    report_dir.mkdir(parents=True, exist_ok=True)
    index = out_dir / "index.html"
    index.write_text(render(store, progress), encoding="utf-8")
    # Report pages are generated output: drop ones whose source was removed.
    for stale in report_dir.glob("*.html"):
        stale.unlink()
    records = _report_records()
    for meta in records:
        page = report_dir / f"{meta['slug']}.html"
        page.write_text(render_report(meta), encoding="utf-8")
    print(f"Wrote {index} and {len(records)} report pages")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
