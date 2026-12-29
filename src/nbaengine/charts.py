"""The charts, drawn as plain HTML and SVG so they work without scripts and stay readable on a phone.

Numbers a reader is meant to quote sit in the page's own tables, where the build checks them. A chart's axis, and the text
that shows when you point at a mark, come from the same values the marks are drawn from.
"""
from __future__ import annotations

from collections.abc import Sequence
from typing import NamedTuple

from markupsafe import Markup, escape


class Axis(NamedTuple):
    low: float
    high: float
    ticks: Sequence[float]
    label: str
    show: str = "{:g}"           # how a tick is written

    def at(self, v: float) -> float:
        """Where a value sits, as a share of the axis. One past the end stops at the end."""
        return min(max((v - self.low) / (self.high - self.low), 0.0), 1.0)


def pc(x: float) -> str:
    return f"{100 * x:.2f}%"


def ends(axis: Axis, low: float, high: float) -> str:
    """A range that runs off the axis is drawn without its end on that side."""
    return (" off-low" if low < axis.low else "") + (" off-high" if high > axis.high else "")


def span_bar(axis: Axis, value: float, low: float, high: float, color: str = "one") -> str:
    a, b = axis.at(low), axis.at(high)
    return f'<span class="bar {color}{ends(axis, low, high)}" style="left:{pc(a)};width:{pc(b - a)}"></span><span class="dot {color}" style="left:{pc(axis.at(value))}"></span>'


def key(names: Sequence[tuple[str, str]]) -> Markup:
    return Markup('<ul class="legend">' + "".join(f'<li><span class="swatch {c}"></span>{escape(n)}</li>' for c, n in names) + "</ul>")


def ranges(axis: Axis, rows: Sequence[dict], label: str, zero: float | None = None) -> Markup:
    """Dots with ranges, one row a name. Each row is {name, marks: [{color, value, low, high, tip}]}."""
    grid = "".join(f'<i style="left:{pc(axis.at(t))}"{" class=zero" if t == zero else ""}></i>' for t in axis.ticks)
    out = [f'<div class="ranges" role="group" aria-label="{escape(label)}">']
    for r in rows:
        lanes = "".join(f'<span class="lane" tabindex="0" data-tip="{escape(m["tip"])}">{span_bar(axis, m["value"], m["low"], m["high"], m["color"])}</span>' for m in r["marks"])
        out.append(f'<div class="name">{escape(r["name"])}</div><div class="plot">{grid}{lanes}</div>')
    ticks = "".join(f'<span style="left:{pc(axis.at(t))}">{escape(axis.show.format(t))}</span>' for t in axis.ticks)
    out.append(f'<div class="name"></div><div class="axis" data-axis>{ticks}</div><div class="name"></div><div class="unit" data-axis>{escape(axis.label)}</div></div>')
    return Markup("".join(out))


W, H, LEFT, BOTTOM, TOP, RIGHT = 460, 330, 52, 48, 12, 14


def frame(x: Axis, y: Axis, inside: str, label: str) -> Markup:
    """An x-y chart. `inside` is drawn over the grid."""
    px, py = (lambda v: LEFT + x.at(v) * (W - LEFT - RIGHT)), (lambda v: H - BOTTOM - y.at(v) * (H - BOTTOM - TOP))
    grid = "".join(f'<path class="grid" d="M{LEFT} {py(t):.1f}H{W - RIGHT}"/><text class="tick" x="{LEFT - 8}" y="{py(t) + 4:.1f}" text-anchor="end">{escape(y.show.format(t))}</text>' for t in y.ticks)
    grid += "".join(f'<text class="tick" x="{px(t):.1f}" y="{H - BOTTOM + 18}" text-anchor="middle">{escape(x.show.format(t))}</text>' for t in x.ticks)
    names = f'<text class="unit" x="{(LEFT + W - RIGHT) / 2:.0f}" y="{H - 8}" text-anchor="middle">{escape(x.label)}</text><text class="unit" transform="translate(13 {(TOP + H - BOTTOM) / 2:.0f}) rotate(-90)" text-anchor="middle">{escape(y.label)}</text>'
    return Markup(f'<svg class="xy" viewBox="0 0 {W} {H}" role="img" aria-label="{escape(label)}">{grid}<path class="base" d="M{LEFT} {H - BOTTOM}H{W - RIGHT}"/>{inside}{names}</svg>')


def place(x: Axis, y: Axis, vx: float, vy: float) -> tuple[float, float]:
    return LEFT + x.at(vx) * (W - LEFT - RIGHT), H - BOTTOM - y.at(vy) * (H - BOTTOM - TOP)


def path(x: Axis, y: Axis, points: Sequence[tuple[float, float]], css: str) -> str:
    return f'<path class="{css}" d="M' + "L".join("{:.1f} {:.1f}".format(*place(x, y, *p)) for p in points) + '"/>'


def points(x: Axis, y: Axis, marks: Sequence[dict]) -> str:
    """Dots, each {x, y, tip} and maybe {low, high} for a range up and down."""
    out = []
    for m in marks:
        cx, cy = place(x, y, m["x"], m["y"])
        bar = ""
        if "low" in m:
            bar = f'<path class="whisker" d="M{cx:.1f} {place(x, y, m["x"], m["low"])[1]:.1f}V{place(x, y, m["x"], m["high"])[1]:.1f}"/>'
        out.append(f'<g tabindex="0" data-tip="{escape(m["tip"])}">{bar}<circle class="hit" cx="{cx:.1f}" cy="{cy:.1f}" r="13"/><circle class="mark" cx="{cx:.1f}" cy="{cy:.1f}" r="4.5"/></g>')
    return "".join(out)


def columns(x: Axis, y: Axis, bars: Sequence[tuple[float, float, str]], width: float) -> str:
    """Columns from the base line, each (x, height, tip), with rounded tops."""
    out, floor = [], H - BOTTOM
    for v, h, tip in bars:
        cx, top = place(x, y, v, h)
        r = min(4.0, width / 2, max(floor - top, 0.0))
        a, b = cx - width / 2, cx + width / 2
        out.append(f'<g tabindex="0" data-tip="{escape(tip)}"><path class="column" d="M{a:.1f} {floor}V{top + r:.1f}Q{a:.1f} {top:.1f} {a + r:.1f} {top:.1f}H{b - r:.1f}Q{b:.1f} {top:.1f} {b:.1f} {top + r:.1f}V{floor}Z"/></g>')
    return "".join(out)


def spark(values: Sequence[float], tall: float, w: int = 96, h: int = 26) -> Markup:
    """A small line of one player's rating by week. Every one covers the same number of points from top to bottom, around its own middle."""
    mid = (max(values) + min(values)) / 2
    at = lambda i, v: f"{3 + (w - 8) * i / max(len(values) - 1, 1):.1f} {min(max(h / 2 - (v - mid) / tall * (h - 6), 2), h - 2):.1f}"
    end = at(len(values) - 1, values[-1]).split()
    return Markup(f'<svg class="spark" viewBox="0 0 {w} {h}" width="{w}" height="{h}" aria-hidden="true"><path d="M{"L".join(at(i, v) for i, v in enumerate(values))}"/><circle cx="{end[0]}" cy="{end[1]}" r="2.6"/></svg>')
