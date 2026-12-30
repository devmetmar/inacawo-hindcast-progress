#!/usr/bin/env python3
"""Generate the static dashboard: Progress, Technical, and one page per report."""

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
:root{color-scheme:dark;--bg:#12161c;--ink:#e6ebf2;--muted:#9aa6b5;--line:#2b333f;
  --soft:#1a2029;--link:#6cc4ea;--all:#2fae7d;--some:#d99a1c;--none:#2a323d;
  --done-bg:#143a2b;--done:#7fdcb2;--run-bg:#12344a;--run:#8fd2f2;--part-bg:#40300a;--part:#f4cd6a;
  --bad-bg:#48202a;--bad:#ffaab6;--tag-bg:#252d38}
:root[data-theme=light]{color-scheme:light;--bg:#fff;--ink:#142033;--muted:#5c6775;--line:#d9e0e8;
  --soft:#f4f7fb;--link:#0b6e99;--all:#1f8a62;--some:#c98500;--none:#e3e8ee;
  --done-bg:#dff3e8;--done:#0f6b4c;--run-bg:#dff0f8;--run:#0b6488;--part-bg:#fff0c2;--part:#754c00;
  --bad-bg:#fde4e8;--bad:#8a1c2e;--tag-bg:#eef2f6}
*{box-sizing:border-box;scrollbar-width:thin;scrollbar-color:var(--line) transparent}
body{margin:0 auto;max-width:60rem;padding:0 1rem 3rem;background:var(--bg);color:var(--ink);
  font:15px/1.5 "IBM Plex Sans","Segoe UI",system-ui,sans-serif;font-variant-numeric:tabular-nums}
h1{font-size:1.45rem;margin:0;line-height:1.25}
h2{font-size:1.05rem;margin:2rem 0 .6rem;padding-bottom:.35rem;border-bottom:1px solid var(--line)}
a{color:var(--link)}
:focus-visible{outline:2px solid var(--link);outline-offset:2px}
.muted{color:var(--muted);font-size:.86rem}
.warn{color:var(--part);font-weight:600}
.top{display:flex;align-items:center;gap:.4rem 1.2rem;flex-wrap:wrap;padding:.7rem 0;margin-bottom:1.2rem;
  border-bottom:1px solid var(--line)}
.brand{font-weight:700;margin-right:auto}
.menu{display:flex;gap:.3rem}
.menu a{padding:.35rem .8rem;border-radius:.4rem;color:var(--muted);text-decoration:none;font-weight:600}
.menu a:hover{background:var(--soft);color:var(--ink)}
.menu a[aria-current]{background:var(--run-bg);color:var(--run)}
#theme{font:inherit;font-size:.86rem;color:var(--ink);background:none;border:1px solid var(--line);
  border-radius:.4rem;padding:.35rem .7rem;cursor:pointer}
#theme:hover{background:var(--soft)}
.jump{position:sticky;top:0;z-index:1;display:flex;gap:1.1rem;overflow-x:auto;background:var(--bg);
  padding:.6rem 0;margin-top:.8rem;border-bottom:1px solid var(--line);white-space:nowrap;font-size:.9rem}
section{scroll-margin-top:2.6rem}
section>h2{scroll-margin-top:2.6rem}
.lead{font-size:1.1rem;margin:.9rem 0 .3rem;text-wrap:pretty}
.big{font-size:2.6rem;font-weight:700;line-height:1.15;margin-top:1.2rem}
.big small{font-size:1rem;font-weight:400;color:var(--muted)}
.facts{display:grid;grid-template-columns:repeat(4,auto);justify-content:space-between;gap:.8rem 1.5rem;margin:1.2rem 0 0}
.facts dt{color:var(--muted);font-size:.86rem}
.facts dd{font-size:1.15rem;font-weight:600}
.stat{display:block;font-size:1.6rem;font-weight:700;line-height:1.3}
.stat small{font-size:.9rem;font-weight:400;color:var(--muted)}
.yr{display:grid;grid-template-columns:6rem 9rem 1fr 11rem;gap:.8rem;align-items:center;
  padding:.5rem 0;border-bottom:1px solid var(--line)}
.yr .meter{margin:0}
.yr strong,.yr>.muted,.queue code{white-space:nowrap}
.yr>:last-child{text-align:right}
.meter{display:block;height:.5rem;border-radius:.25rem;background:var(--none);overflow:hidden;margin:.3rem 0}
.meter i{display:block;height:100%;background:var(--all)}
.meter.run i{background:var(--run)}
.meter.big-bar{height:.9rem;border-radius:.45rem;margin:.6rem 0}
table.inputs td,table.inputs th{text-align:right;white-space:nowrap}
table.inputs th:first-child{text-align:left;position:sticky;left:0;background:var(--bg)}
.log b{color:var(--bad)}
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
  .facts{grid-template-columns:1fr 1fr;justify-content:stretch}
  .brand{flex-basis:100%}
  #theme{margin-left:auto}
  .big small{display:block}
  .yr{grid-template-columns:5.6rem 1fr auto;row-gap:.35rem}
  .yr>.meter{grid-column:1/-1;grid-row:2}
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


# Runs before the first paint, so a saved light theme does not flash dark.
_THEME_SCRIPT = (
    '<script>try{if(localStorage.getItem("theme")==="light")'
    'document.documentElement.dataset.theme="light"}catch(e){}</script>'
)
# Theme button, "12 min ago" beside timestamps, and a reload that keeps open sections open.
# Without JavaScript the page is dark, shows UTC times, and does not reload.
_SCRIPT = """<script>
(function () {
  var root = document.documentElement, button = document.getElementById("theme"), loaded = Date.now();
  function label() { button.textContent = root.dataset.theme === "light" ? "Dark theme" : "Light theme"; }
  button.hidden = false;
  label();
  button.addEventListener("click", function () {
    var next = root.dataset.theme === "light" ? "dark" : "light";
    root.dataset.theme = next;
    try { localStorage.setItem("theme", next); } catch (e) {}
    label();
  });

  function key(d) { return d.id || d.querySelector("summary").textContent; }
  var all = Array.from(document.querySelectorAll("details"));
  try {
    var saved = JSON.parse(sessionStorage.getItem("open"));
    sessionStorage.removeItem("open");
    if (saved && saved.page === location.pathname)
      all.forEach(function (d) { d.open = saved.open.indexOf(key(d)) >= 0; });
  } catch (e) {}

  function reveal() {
    var el = location.hash && document.getElementById(location.hash.slice(1));
    if (!el) return;
    for (var d = el; d; d = d.parentElement) if (d.tagName === "DETAILS") d.open = true;
    el.scrollIntoView();
  }
  if (!saved) reveal();
  addEventListener("hashchange", reveal);

  function reload() {
    loaded = Date.now();
    fetch(location.href, {cache: "no-store"}).then(function (r) {
      if (!r.ok) return;
      try {
        sessionStorage.setItem("open", JSON.stringify({page: location.pathname,
          open: all.filter(function (d) { return d.open; }).map(key)}));
      } catch (e) {}
      location.reload();
    }).catch(function () {});
  }
  function tick() {
    document.querySelectorAll("time[data-live]").forEach(function (t) {
      if (!t.dataset.at) t.dataset.at = t.textContent;
      var m = Math.max(0, Math.round((Date.now() - new Date(t.dateTime)) / 60000));
      var age = m < 1 ? "just now" : m < 60 ? m + " min ago"
        : m < 2880 ? Math.round(m / 60) + " h ago" : Math.round(m / 1440) + " days ago";
      var stale = m > 90;
      t.textContent = age + " (" + t.dataset.at + ")" + (stale ? " - auto-update may have stopped" : "");
      t.classList.toggle("warn", stale);
    });
    // Not while the tab is hidden or text is selected for copying.
    if (document.body.dataset.reload && !document.hidden && getSelection().isCollapsed
        && Date.now() - loaded > 300000) reload();
  }
  tick();
  setInterval(tick, 30000);
})();
</script>"""


def _stamp(iso: str) -> str:
    return f'<time data-live datetime="{_esc(iso)}">{_esc(_day(iso))} {_esc(iso[11:16])} UTC</time>'


def _current(task: dict, live: dict) -> tuple[str, dict]:
    """The year and running-day record of a task, when the collector has one."""
    ids = task.get("related_period_ids") or []
    for year, record in (live.get("current") or {}).items():
        if f"period_{year}" in ids:
            return year, record
    return "", {}


def _page(title: str, body: str, current: str, base: str = "", reload: bool = False) -> str:
    """The shared shell: menu, theme button and script. current is the active menu page."""
    base_tag = f'<base href="{base}">' if base else ""
    menu = "".join(
        f'<a href="{href}"{" aria-current=page" if href == current else ""}>{label}</a>'
        for href, label in (("index.html", "Progress"), ("technical.html", "Technical"))
    )
    return (
        '<!DOCTYPE html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n'
        f'<meta name="viewport" content="width=device-width, initial-scale=1">\n{base_tag}'
        f"<title>{_esc(title)}</title>\n<style>{_CSS}</style>\n{_THEME_SCRIPT}\n</head>\n"
        f'<body{" data-reload=1" if reload else ""}>\n<div class="top"><span class="brand">INACAWO Hindcast</span>'
        f'<nav class="menu" aria-label="Pages">{menu}</nav>'
        f'<button id="theme" type="button" hidden>Light theme</button></div>\n'
        f"{body}\n{_SCRIPT}\n</body>\n</html>\n"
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
        '<p><a href="technical.html#reports">All reports</a></p>'
        f"<h1>{_inline_md(meta['title'])}</h1><dl>{facts}</dl>"
        f"{_markdown_to_html(meta['text'])}"
    )
    # Pages sit in public/reports/; base "../" keeps "reports/x.png" paths valid.
    return _page(meta["title"], body, "technical.html", base="../")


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
            "stream": stream, "present": present, "expected": expected, "label": label, "css": css,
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


def _summary(present: int, expected: int, plan: dict) -> str:
    """Headline for readers who want one answer: how far, and is it on time."""
    share = 100 * present / expected if expected else 0
    lead = facts = ""
    if plan:
        late, unit = plan["late"], "day" if abs(plan["late"]) == 1 else "days"
        if late > 0:
            tag, text = "bad", f"{late} {unit} later than the target"
        elif late < 0:
            tag, text = "done", f"{-late} {unit} earlier than the target"
        else:
            tag, text = "done", "on the target date"
        label = "Behind target" if late > 0 else "On track"
        lead = (
            f'<p class="lead"><span class="tag {tag}">{label}</span> At the current pace the hindcast '
            f'finishes on <strong>{_day(plan["eta"])}</strong>, {text}.</p>'
        )
        need = f'{plan["need"]} a day' if plan["need"] else "Target date has passed"
        facts = (
            '<dl class="facts">'
            f'<div><dt>Target finish</dt><dd>{_day(plan["finish_by"])}</dd></div>'
            f'<div><dt>Estimated finish</dt><dd>{_day(plan["eta"])}</dd></div>'
            f'<div><dt>Simulated in the last 24 h</dt><dd>{plan["rate"]} days</dd></div>'
            f"<div><dt>Needed to meet the target</dt><dd>{need}</dd></div></dl>"
            '<p class="muted">The estimate assumes the current pace holds and input data is ready in time.</p>'
        )
    return (
        f'{lead}<div class="big">{share:.1f}% <small>{present:,} of {expected:,} days simulated</small></div>'
        f'<span class="meter big-bar" aria-hidden="true"><i style="width:{share:.1f}%"></i></span>{facts}'
    )


def _now(running: list[dict], years: dict, live: dict) -> str:
    """The day being simulated, in plain words."""
    items = []
    for task in running:
        year, record = _current(task, live)
        info = years.get(int(year)) if year else None
        if not info:
            items.append(f'<p>{_esc(task["title"])}</p>')
            continue
        present, expected = info["present"], info["expected"]
        if record["state"] == "not running":
            head = f'<span class="tag bad">Stopped</span> Last day started: {_day(record["day"])}'
        else:
            head = f'Simulating <strong>{_day(record["day"])}</strong>'
        items.append(
            f'<p class="lead">{head}</p>'
            f'<span class="meter run" aria-hidden="true"><i style="width:{100 * present / expected:.1f}%"></i></span>'
            f'<p class="muted">{present} of {expected} days of {year} are done.</p>'
        )
    return "".join(items) or '<p class="muted">Nothing is recorded as running.</p>'


def _input_share(counts: dict) -> int:
    """Percent of input days ready, rounded down so 100 means complete."""
    ready = [min(n, counts["days"]) for name, n in counts.items() if name != "days"]
    return 100 * sum(ready) // (counts["days"] * len(ready)) if ready else 0


def _plain_years(years: dict, live: dict, delivery: str | None) -> str:
    """One line per hindcast year; the historical years share one line."""
    def line(name: str, label: str, css: str, present: int, expected: int, note: str) -> str:
        return (
            f'<div class="yr"><strong>{name}</strong><span><span class="tag {css}">{label}</span></span>'
            f'<span class="meter{" run" if css == "run" else ""}" aria-hidden="true">'
            f'<i style="width:{100 * present / expected:.1f}%"></i></span>'
            f'<span class="muted">{note}</span></div>'
        )

    out = ""
    old = {y: i for y, i in years.items() if i["stream"] == "cls_brazil"}
    if old:
        present, expected = (sum(i[k] for i in old.values()) for k in ("present", "expected"))
        labels = {(i["label"], i["css"]) for i in old.values()}
        label, css = labels.pop() if len(labels) == 1 else ("Mixed", "part")
        out += line(f"{min(old)}\u2013{max(old)}", label, css, present, expected, f"{present:,} of {expected:,} days")
    waiting: list[int] = []

    def flush() -> str:
        """Consecutive years without any work, as one line."""
        if not waiting:
            return ""
        name = str(waiting[0]) if len(waiting) == 1 else f"{waiting[0]}\u2013{waiting[-1]}"
        days = sum(years[y]["expected"] for y in waiting)
        waiting.clear()
        return line(name, "Not started", "", 0, days, f"{days:,} days")

    for year, info in years.items():
        if year in old:
            continue
        label, css, note = info["label"], info["css"], f'{info["present"]} of {info["expected"]} days'
        counts = (live.get("inputs") or {}).get(str(year))
        if label == "Files present":
            label = "Simulated"
        elif label == "Not started" and counts:
            share = _input_share(counts)
            note = f"Input {share}% ready"
            # A few days of padding from the year before do not count as a start.
            if share == 100:
                label, css = "Ready to run", "done"
            elif share >= 5:
                label, css = "Preparing input", "part"
            else:
                waiting.append(year)
                continue
        out += flush()
        out += line(str(year), label, css, info["present"], info["expected"], note)
    out += flush()
    note = re.sub(r"\d{4}-\d\d-\d\d", lambda m: _day(m.group()), delivery or "")
    return out + (f'<p class="muted">1995\u20132014 data: {_esc(note)}</p>' if note else "")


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
    stamp = live["checked_at"]
    return (
        f'<section id="inputs"><h2>Input data</h2>'
        f'<p class="muted">Days ready per year. Collected automatically, last change '
        f"{_day(stamp)} {stamp[11:16]} UTC. Scratch {live['scratch_use_percent']}% full.</p>"
        f'<div class="table-wrap"><table class="inputs"><thead><tr><th scope="col">Year</th>{head}</tr></thead>'
        f"<tbody>{rows}</tbody></table></div>"
        "</section>"
    )


_JOBS = {
    "HDCST-FT": "Coupled model run",
    "y2016": "Hindcast 2016 orchestrator",
    "y2016pre": "Forcing 2016 orchestrator",
    "forcing_days": "ROMS forcing",
    "run_ungrib": "WPS ungrib",
    "run_metgrid": "WPS metgrid",
    "run_real": "WPS real",
    "swan_bc": "SWAN boundary",
    "postR2d_days": "Post-process ocean2d",
    "postR3d_days": "Post-process ocean3d",
    "post2d_days": "Post-process wrf2d",
    "post3d_days": "Post-process wrf3d",
}


def _other_states(states: dict) -> str:
    """Rare states such as completing, for example " (1 completing)"."""
    other = ", ".join(f"{n} {s}" for s, n in states.items() if s not in ("running", "pending"))
    return f" ({other})" if other else ""


def _queue_section(live: dict) -> str:
    if not live:
        return ""
    rows = "".join(
        f'<tr><td>{_esc(_JOBS.get(name, "Other"))}{_esc(_other_states(states))}</td><td><code>{_esc(name)}</code></td>'
        f'<td>{states.get("running", 0)}</td><td>{states.get("pending", 0)}</td></tr>'
        for name, states in live["queue"].items()
    ) or '<tr><td colspan="4">No jobs in the queue.</td></tr>'
    return (
        '<section id="queue"><h2>Job queue</h2><div class="table-wrap"><table class="queue"><thead><tr>'
        '<th scope="col">Step</th><th scope="col">Slurm name</th><th scope="col">Running</th>'
        f'<th scope="col">Pending</th></tr></thead><tbody>{rows}</tbody></table></div></section>'
    )


def _log_line(line: str) -> str:
    return re.sub(r"\b(ERROR|WARN(?:ING)?)\b", r"<b>\1</b>", _esc(line))


def _log_section(live: dict) -> str:
    logs = live.get("logs") or {}
    if not logs:
        return ""
    blocks = "".join(
        f"<details{' open' if i == 0 else ''}><summary>{_esc(label)}</summary>"
        f'<pre class="log">{chr(10).join(_log_line(line) for line in lines)}</pre></details>'
        for i, (label, lines) in enumerate(logs.items())
    )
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
        _, record = _current(task, live)
        stopped = record.get("state") == "not running"
        tag = f'<span class="tag {"bad" if stopped else "run"}">{"Stopped" if stopped else "Running"}</span>'
        if record:
            status = (
                f'<div><strong>Model day {_esc(_day(record["day"]))}</strong>, {_esc(record["state"])}</div>'
                f'<div class="muted">Last updated {_stamp(live["checked_at"])}</div>'
            )
        else:
            status = f'<div class="muted">Last updated {_esc(_day(updated))}{stale}</div>'
        items.append(
            f'<li id="{_esc(task["id"])}">{tag}<div>'
            f'{_esc(task["title"])}{status}{more}</div></li>'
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


def _report_links(reports: list[dict], newest: int = 5) -> str:
    items = [
        f'<li id="report-{_esc(r["slug"])}"><a href="reports/{_esc(r["slug"])}.html">'
        f'{_inline_md(r["title"])}</a> <span class="muted">{_esc(_day(r["date"])) if r["date"] else ""}</span></li>'
        for r in reports
    ]
    older = (
        f"<details><summary>{len(items) - newest} older reports</summary>"
        f'<ul class="items plain">{"".join(items[newest:])}</ul></details>'
        if len(items) > newest
        else ""
    )
    return f'<ul class="items plain">{"".join(items[:newest])}</ul>{older}'


def render(store: TrackingStore, progress: dict, catalog: dict | None = None) -> dict[str, str]:
    """Page name to HTML: Progress for everyone, Technical for the team."""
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
    present, expected = totals["internal"]
    hindcast = [y for y, info in years.items() if info["stream"] == "internal"]
    period = f"{min(hindcast)}\u2013{max(hindcast)}" if hindcast else ""
    scope = "" if progress.get("scope_confirmed") else " The hindcast period is provisional and not yet confirmed."

    overview = f"""<header>
<h1>Hindcast progress {period}</h1>
<div class="muted">Updated {updated}.{scope}</div>
</header>
<main>
<section id="summary">{_summary(present, expected, _schedule(metadata, expected - present))}</section>
<section id="now"><h2>Running now</h2>{_now(running, years, live)}</section>
<section id="progress"><h2>Progress by year</h2>{_plain_years(years, live, metadata.get("historical_delivery"))}</section>
<section id="attention"><h2>Open issues</h2><ul class="items">{open_items}</ul></section>
</main>
<footer class="muted">
<p>The hindcast simulates past atmosphere, wave and ocean conditions one day at a time.
"Simulated" means the output files exist. It does not mean they are verified or accepted.</p>
<p>Logs, input data and reports are on the <a href="technical.html">Technical page</a>.</p>
</footer>"""

    sections = (
        ("running", "Running"), ("inputs", "Inputs"), ("queue", "Queue"), ("logs", "Logs"),
        ("years", "Output"), ("open", "Issues"), ("troubleshooting", "Troubleshooting"), ("reports", "Reports"),
    )
    technical = f"""<header>
<h1>Technical details</h1>
<div class="muted">Updated {updated}. Collected about every 15 minutes; task status, issues and reports are updated by hand.</div>
</header>
<nav class="jump" aria-label="Sections">{{jump}}</nav>
<main>
<section id="running"><h2>Running now</h2><ul class="items">{_running_items(running, str(progress["generated_at"]), live)}</ul></section>
{_live_section(live)}
{_queue_section(live)}
{_log_section(live)}
<section id="years"><h2>Output by year</h2>
<p class="muted">Days that have all four products (ocean2d, ocean3d, wrf2d, wrf3d). Select a year for details.
<span class="key" style="background:var(--all)"></span>all
<span class="key" style="background:var(--some)"></span>some
<span class="key" style="background:var(--none)"></span>none</p>
<div class="row head">{_months()}</div>
{rows}</section>
<section id="open"><h2>To do and issues</h2><ul class="items">{open_items}</ul></section>
{_troubleshooting()}
<section id="reports"><h2>Reports</h2>{_report_links(_report_records())}</section>
</main>
<footer class="muted">
<p>Day counts come from directory listings dated {_esc(", ".join(_day(s) for s in sorted(scans)) or "unknown")}.
"Files present" does not mean verified or accepted.</p>
</footer>"""
    jump = "".join(f'<a href="#{i}">{label}</a>' for i, label in sections if f'<section id="{i}"' in technical)
    technical = technical.replace("{jump}", jump, 1)
    return {
        "index.html": _page("INACAWO Hindcast Progress", overview, "index.html", reload=True),
        "technical.html": _page("INACAWO Hindcast Technical", technical, "technical.html", reload=True),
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
