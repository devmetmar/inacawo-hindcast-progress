"""Text and status colours in dashboard/style.css meet WCAG AA in both themes."""
import re
from pathlib import Path

import pytest

CSS = (Path(__file__).resolve().parents[1] / "dashboard" / "style.css").read_text(encoding="utf-8")
TEXT = [(ink, bg) for ink in ("ink", "muted", "link", "coral") for bg in ("bg", "soft")] + [
    ("ink", tint) for tint in ("sea-tint", "sand-tint", "coral-tint")
] + [("bg", "ink")]
SHAPES = [("sea", "bg"), ("sea", "empty"), ("sand", "bg"), ("sand", "empty"), ("coral", "bg"), ("coral", "empty")]


def _theme(selector: str) -> dict[str, str]:
    block = CSS.split(selector + "{", 1)[1].split("}", 1)[0]
    return dict(re.findall(r"--([\w-]+):(#[0-9a-f]{6})", block))


def _luminance(color: str) -> float:
    parts = [int(color[i : i + 2], 16) / 255 for i in (1, 3, 5)]
    r, g, b = (c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in parts)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def _ratio(a: str, b: str) -> float:
    low, high = sorted((_luminance(a), _luminance(b)))
    return (high + 0.05) / (low + 0.05)


@pytest.mark.parametrize("selector", [":root", ":root[data-theme=light]"])
def test_contrast(selector: str) -> None:
    colors = _theme(selector)
    low = [(a, b, round(_ratio(colors[a], colors[b]), 2)) for a, b in TEXT if _ratio(colors[a], colors[b]) < 4.5]
    low += [(a, b, round(_ratio(colors[a], colors[b]), 2)) for a, b in SHAPES if _ratio(colors[a], colors[b]) < 3]
    assert low == []
