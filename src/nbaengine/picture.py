"""The README's chart, in a light and a dark version. Same numbers and same shape as the first chart on the closing line page.

GitHub shows a picture without the page's own font or scripts, so this one writes each number beside its bar.
"""
from __future__ import annotations

from pathlib import Path

from markupsafe import escape

from . import config
from .charts import Axis
from .results import load_all

FOLDER = config.ROOT / "docs" / "images"
THEMES = {"light": {"page": "#ffffff", "ink": "#2a1a4a", "soft": "#665b80", "rule": "#dcd7e6", "one": "#6a45c4", "two": "#d9660a"},
          "dark": {"page": "#0d1117", "ink": "#e8e4f2", "soft": "#a59dba", "rule": "#322d42", "one": "#9a7cf0", "two": "#e07b26"}}
STEPS = [("elo", "Elo and rest"), ("box", "Player ratings from box scores"), ("ratings", "Better player ratings"), ("last", "Better minutes, the engine"), ("told", "Told who was available"), ("played", "Told who actually played")]
SHARE = Axis(-.4, 1.1, (-.25, 0, .25, .5, .75, 1), "", "{:.0%}")
W, LEFT, RIGHT, TOP, ROW = 760, 236, 60, 92, 46


def draw(registry: dict, theme: str) -> str:
    t = THEMES[theme]
    x = lambda v: f"{LEFT + SHARE.at(v) * (W - LEFT - RIGHT):.1f}"
    bottom = TOP + ROW * len(STEPS)
    out = [f'<circle cx="7" cy="14" r="6" fill="{t["one"]}"/><text x="20" y="19">Past seasons, 2009-10 to 2022-23</text>', f'<circle cx="287" cy="14" r="6" fill="{t["two"]}"/><text x="300" y="19">Later seasons, 2023-24 to 2025-26</text>',
           f'<text x="{x(0)}" y="{TOP - 24}" class="soft" text-anchor="middle">My first model</text><text x="{x(1)}" y="{TOP - 24}" class="soft" text-anchor="middle">The closing line</text>']
    for v in SHARE.ticks:
        main = v in (0, 1)
        out.append(f'<path d="M{x(v)} {TOP - 14 if main else TOP}V{bottom}" stroke="{t["soft"] if main else t["rule"]}"/><text x="{x(v)}" y="{bottom + 20}" class="soft" text-anchor="middle">{SHARE.show.format(v)}</text>')
    for i, (k, name) in enumerate(STEPS):
        middle = TOP + ROW * i + ROW / 2
        out.append(f'<text x="0" y="{middle + 5:g}"{" class=" + chr(34) + "ours" + chr(34) if k == "last" else ""}>{escape(name)}</text>')
        for color, y, group in (("one", middle - 9, "told" if k == "told" else "history"), ("two", middle + 9, "check")):
            share, low, high = (registry[f"{group}.{k}.share{end}"] for end in ("", "_low", "_high"))
            out.append(f'<path d="M{x(low["value"])} {y:g}H{x(high["value"])}" stroke="{t[color]}" stroke-width="4" stroke-opacity=".5" stroke-linecap="round"/>'
                       f'<circle cx="{x(share["value"])}" cy="{y:g}" r="6" fill="{t[color]}" stroke="{t["page"]}" stroke-width="2"/><text x="{W}" y="{y + 5:g}" text-anchor="end">{share["text"]}</text>')
    out.append(f'<text x="{x(.35)}" y="{bottom + 44}" class="soft" text-anchor="middle">Share of the gap closed</text>')
    out.append(f'<text x="0" y="{bottom + 74}" class="small">Brier score, regular-season games. The bars are 95% ranges. "Told who was available" starts in 2013-14.</text>'
               f'<text x="0" y="{bottom + 92}" class="small">Box scores and play-by-play: SportsDataverse. Older lines: a public domain file on Kaggle.</text>')
    style = (f'text{{font:15px -apple-system,"Segoe UI",Roboto,"Helvetica Neue",Arial,sans-serif;fill:{t["ink"]}}}.soft{{fill:{t["soft"]};font-size:14px}}.small{{fill:{t["soft"]};font-size:12.5px}}.ours{{font-weight:700}}')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {bottom + 100}" width="{W}" height="{bottom + 100}" role="img" aria-label="How far each step gets from my first model to the closing line">'
            f"<style>{style}</style>\n" + "\n".join(out) + "\n</svg>\n")


def save(folder: Path = FOLDER) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    registry = load_all()
    for theme in THEMES:
        (folder / f"steps-{theme}.svg").write_text(draw(registry, theme), encoding="utf-8", newline="\n")
