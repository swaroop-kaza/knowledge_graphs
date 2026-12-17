"""SVG charts for the Markdown copy of the atlas's Findings page.

GitHub shows a Markdown image as a still picture: no hover, no page styles, and a dark page
around it in dark mode. So each chart is a white card that carries its own title, names its
marks directly, and leaves every value to the table printed under it. The scales, the number
formats and the light-mode palette are those of ``atlas/app.js`` and ``atlas/styles.css``, so
a chart reads the same on GitHub as in the atlas.

Like the atlas's charts, each one fills the width of the page it is on (``width="100%"``, no
fixed height): a picture with a fixed width leaves the rest of the column empty. It is drawn
for a 900px column, so on GitHub's (861–1012px wide) its 12px labels show at 11.5–13.5px.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Sequence
from html import escape

FONT = "ui-sans-serif, -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif"
SURFACE, BORDER, GRID = "#ffffff", "#e3e0da", "#ebe8e3"
TEXT, TEXT_SECONDARY, TEXT_TERTIARY = "#191919", "#5f5f5f", "#8a8a8a"
# The atlas's categorical order and diverging pair (light mode), checked for colour-blind separation.
SERIES = ("#257de0", "#f47230", "#00b894", "#f2a600")
DIVERGING_POSITIVE, DIVERGING_NEGATIVE = "#257de0", "#ec4647"

CARD_WIDTH = 900  # the column a chart is drawn for; it is scaled to the page's own
PAD, HEADER = 16, 64  # the card's side padding, and room for its title and subtitle
WIDTH = CARD_WIDTH - 2 * PAD  # the plot
FONT_SIZE = 12  # labels and ticks; the title is 16px and the subtitle 13px
CAP = 7  # a log₂ ratio beyond ±7 (×128) is drawn at the cap; its label still gives the value


# ───────────────────────── number formats (as in atlas/app.js) ─────────────────────────
def fmt_int(n: float | None) -> str:
    return "—" if n is None else f"{n:,}"


def fmt_pct(x: float | None, digits: int | None = None) -> str:
    if x is None:
        return "—"
    places = (2 if x < 0.01 else 1) if digits is None else digits
    return f"{x * 100:.{places}f}%"


def fmt_x(x: float | None) -> str:
    if x is None:
        return "—"
    return "×" + (str(math.floor(x + 0.5)) if x >= 10 else f"{x:.{1 if x >= 1 else 2}f}")


def share_label(v: float) -> str:
    """A share on the paradigm chart: one decimal only below 10% and when it is not a whole percent."""
    return fmt_pct(v, 1 if v and v < 0.1 and round(v * 1000) % 10 else 0)


def nice_ticks(v: float, n: int = 4) -> tuple[float, list[float]]:
    raw = max(v, 1e-9) / n
    power = 10 ** math.floor(math.log10(raw))
    m = raw / power
    step = (1 if m <= 1 else 2 if m <= 2 else 2.5 if m <= 2.5 else 5 if m <= 5 else 10) * power
    top = math.ceil(v / step - 1e-9) * step
    ticks, t = [], 0.0
    while t <= top + step / 2:
        ticks.append(float(f"{t:.12g}"))
        t += step
    return top, ticks


# ───────────────────────── drawing ─────────────────────────
def _n(v: float) -> str:
    """A coordinate, short and identical on every run."""
    text = f"{v:.1f}"
    return text[:-2] if text.endswith(".0") else text


def _text(x: float, y: float, content: str, *, anchor: str = "start", strong: bool = False) -> str:
    style = f' fill="{TEXT}" font-weight="600"' if strong else ""
    return f'<text x="{_n(x)}" y="{_n(y)}" text-anchor="{anchor}"{style}>{escape(content, quote=False)}</text>'


def text_width(content: str) -> float:
    """Roughly how wide a label is, in semibold: no fonts are measured, so this errs wide."""
    return 0.58 * FONT_SIZE * len(content)


def _rounded_bar(x0: float, x1: float, y0: float, y1: float, *, end: str) -> str:
    """A bar with a 4px rounded data end (``top``, ``right`` or ``left``) and a square baseline."""
    w, h = x1 - x0, y1 - y0
    if end == "top":
        r = min(4.0, w / 2, h)
        return (f"M{_n(x0)},{_n(y1)} V{_n(y0 + r)} Q{_n(x0)},{_n(y0)} {_n(x0 + r)},{_n(y0)} "
                f"H{_n(x1 - r)} Q{_n(x1)},{_n(y0)} {_n(x1)},{_n(y0 + r)} V{_n(y1)} Z")
    r = min(4.0, w / 2)
    if end == "right":
        return (f"M{_n(x0)},{_n(y0)} H{_n(x1 - r)} Q{_n(x1)},{_n(y0)} {_n(x1)},{_n(y0 + r)} "
                f"V{_n(y1 - r)} Q{_n(x1)},{_n(y1)} {_n(x1 - r)},{_n(y1)} H{_n(x0)} Z")
    return (f"M{_n(x1)},{_n(y0)} H{_n(x0 + r)} Q{_n(x0)},{_n(y0)} {_n(x0)},{_n(y0 + r)} "
            f"V{_n(y1 - r)} Q{_n(x0)},{_n(y1)} {_n(x0 + r)},{_n(y1)} H{_n(x1)} Z")


def _card(title: str, subtitle: str, description: str, plot: str, height: float) -> str:
    total_w, total_h = WIDTH + 2 * PAD, HEADER + height + PAD
    return "\n".join([
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {_n(total_w)} {_n(total_h)}" width="100%" '
        f'role="img" aria-labelledby="title desc">',
        f'<title id="title">{escape(title, quote=False)}</title>',
        f'<desc id="desc">{escape(description, quote=False)}</desc>',
        f'<rect x="0.5" y="0.5" width="{_n(total_w - 1)}" height="{_n(total_h - 1)}" rx="12" fill="{SURFACE}" stroke="{BORDER}"/>',
        f'<g font-family="{escape(FONT)}">',
        f'<text x="{PAD}" y="29" font-size="16" font-weight="650" fill="{TEXT}">{escape(title, quote=False)}</text>',
        f'<text x="{PAD}" y="50" font-size="13" fill="{TEXT_SECONDARY}">{escape(subtitle, quote=False)}</text>',
        f'<g transform="translate({PAD},{HEADER})" font-size="{FONT_SIZE}" fill="{TEXT_SECONDARY}">',
        plot,
        "</g>",
        "</g>",
        "</svg>",
        "",
    ])


def bar_chart(data: Sequence[tuple[int, int]], *, title: str, subtitle: str, description: str,
              height: float = 270, color: str = SERIES[0]) -> str:
    """Vertical bars, one series: a count per year."""
    left, right, top_m, bottom = 50, 8, 10, 28
    iw, ih = WIDTH - left - right, height - top_m - bottom
    top, ticks = nice_ticks(max((v for _, v in data), default=1))
    out = []
    for t in ticks:
        y = top_m + ih - (t / top) * ih
        out.append(f'<line x1="{left}" x2="{WIDTH - right}" y1="{_n(y)}" y2="{_n(y)}" stroke="{GRID}"/>')
        out.append(_text(left - 6, y + 3, fmt_int(int(t)), anchor="end"))
    bw = iw / max(1, len(data))
    every = 4 if len(data) > 24 else 2 if len(data) > 12 else 1
    for i, (k, v) in enumerate(data):
        h = max((v / top) * ih, 1 if v > 0 else 0)
        x = left + i * bw + max(1, bw * 0.12)
        w = max(1, bw - max(2, bw * 0.24))
        if h:
            out.append(f'<path d="{_rounded_bar(x, x + w, top_m + ih - h, top_m + ih, end="top")}" fill="{color}"/>')
        if i % every == 0 or i == len(data) - 1:
            out.append(_text(left + i * bw + bw / 2, height - 9, str(k), anchor="middle"))
    out.append(f'<line x1="{left}" x2="{WIDTH - right}" y1="{top_m + ih}" y2="{top_m + ih}" stroke="{BORDER}"/>')
    return _card(title, subtitle, description, "\n".join(out), height)


def line_chart(series: Sequence[tuple[str, str, Sequence[tuple[int, float]]]], *, title: str, subtitle: str,
               description: str, height: float = 300, fmt: Callable[[float], str] = share_label) -> str:
    """Up to four lines over the same years, each named at its end (``name``, ``color``, points)."""
    left, right, top_m, bottom = 50, 136, 12, 28
    iw, ih = WIDTH - left - right, height - top_m - bottom
    xs = sorted({x for _, _, points in series for x, _ in points})
    top, ticks = nice_ticks(max((y for _, _, points in series for _, y in points), default=1))

    def X(x: float) -> float:
        return left + ((x - xs[0]) / max(1, xs[-1] - xs[0])) * iw

    def Y(y: float) -> float:
        return top_m + ih - (y / top) * ih

    out = []
    for t in ticks:
        out.append(f'<line x1="{left}" x2="{left + iw}" y1="{_n(Y(t))}" y2="{_n(Y(t))}" stroke="{GRID}"/>')
        out.append(_text(left - 6, Y(t) + 3, fmt(t), anchor="end"))
    for i, x in enumerate(xs):
        if i % 2 == 0 or i == len(xs) - 1:
            out.append(_text(X(x), height - 9, str(x), anchor="middle"))
    drawn = [(name, color, points) for name, color, points in series if points]
    for _, color, points in drawn:
        d = " ".join(f"{'L' if i else 'M'}{_n(X(x))},{_n(Y(y))}" for i, (x, y) in enumerate(points))
        out.append(f'<path d="{d}" fill="none" stroke="{color}" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"/>')
    # Name each line at its end. Labels closer than 15px are moved apart, and a leader line keeps
    # a moved label attached to its line.
    ends: list[tuple[str, float, tuple[int, float]]] = sorted(
        ((name, Y(points[-1][1]), points[-1]) for name, _, points in drawn), key=lambda end: end[1]
    )
    label_y = [dot_y for _, dot_y, _ in ends]
    for i in range(1, len(label_y)):
        label_y[i] = max(label_y[i], label_y[i - 1] + 15)
    for (name, dot_y, (x, y)), ly in zip(ends, label_y, strict=True):
        if abs(ly - dot_y) > 2:
            out.append(f'<line x1="{_n(X(x) + 6)}" y1="{_n(dot_y)}" x2="{_n(left + iw + 8)}" y2="{_n(ly)}" '
                       f'stroke="{TEXT_TERTIARY}" stroke-width="1"/>')
        out.append(_text(left + iw + 10, ly + 4, f"{name} {fmt(y)}", strong=True))
    for _, color, points in drawn:
        x, y = points[-1]
        out.append(f'<circle cx="{_n(X(x))}" cy="{_n(Y(y))}" r="4" fill="{color}" stroke="{SURFACE}" stroke-width="2"/>')
    out.append(f'<line x1="{left}" x2="{left + iw}" y1="{top_m + ih}" y2="{top_m + ih}" stroke="{BORDER}"/>')
    return _card(title, subtitle, description, "\n".join(out), height)


def diverging_bars(rows: Sequence[tuple[str, float]], *, title: str, subtitle: str, description: str,
                   positive: str, negative: str, positive_color: str = DIVERGING_POSITIVE,
                   negative_color: str = DIVERGING_NEGATIVE, row_height: float = 21) -> str:
    """Horizontal bars on a log₂ scale around ×1: a ratio above 1 grows right, below 1 left.

    The scale runs from the smallest ratio to the largest (at least ×0.5 to ×2), so the ×1 line
    sits where the data puts it and neither side of it is drawn empty; ×2 and ×0.5 still get
    bars of the same length.
    """
    left = min(360, math.ceil(max([120.0, *(text_width(name) for name, _ in rows)]) + 16))
    right, room, top_m, bottom = 60, 48, 24, 8  # room: left of the longest shrinking bar, for its label
    height = top_m + len(rows) * row_height + bottom
    logs = [max(-CAP, min(CAP, math.log2(max(v, 1e-3)))) for _, v in rows]
    low, high = min([-1.0, *logs]), max([1.0, *logs])
    x_low, x_high = left + room, WIDTH - right

    def X(v: float) -> float:
        return x_low + (max(-CAP, min(CAP, math.log2(max(v, 1e-3)))) - low) / (high - low) * (x_high - x_low)

    mid = X(1)

    out = [_text(mid - 8, 12, f"◀ {negative}", anchor="end"), _text(mid + 8, 12, f"{positive} ▶")]
    for i, (name, v) in enumerate(rows):
        y = top_m + i * row_height
        x0, x1 = min(mid, X(v)), max(mid, X(v))
        w = max(1.5, x1 - x0)
        grows = v >= 1
        out.append(_text(left - 8, y + row_height / 2 + 4, name, anchor="end", strong=True))
        bar_y0, bar_y1 = y + 3.5, y + row_height - 3.5
        d = (_rounded_bar(x0, x0 + w, bar_y0, bar_y1, end="right") if grows
             else _rounded_bar(x1 - w, x1, bar_y0, bar_y1, end="left"))
        out.append(f'<path d="{d}" fill="{positive_color if grows else negative_color}"/>')
        out.append(_text(x1 + 6 if grows else x0 - 6, y + row_height / 2 + 4, fmt_x(v), anchor="start" if grows else "end"))
    out.append(f'<line x1="{_n(mid)}" x2="{_n(mid)}" y1="{top_m - 4}" y2="{_n(height - bottom)}" '
               f'stroke="{TEXT_TERTIARY}" stroke-width="1.5" stroke-dasharray="6 4"/>')
    return _card(title, subtitle, description, "\n".join(out), height)
