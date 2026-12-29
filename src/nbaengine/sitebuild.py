"""Build the site, and stop at any number that can't be traced.

A number on a page has to be one of these, or the build fails:
  r('key')              a result from the registry
  f(ref, how)           one stored forecast, lineup or final score, read from the ledger
  c('book.CARRY', how)  a setting, read from the code
Anything else with a digit in it has to be a date, a season, a time of day or one of the few phrases in ALLOWED. After a page
is written, each number on it is looked up again in the files and compared.
"""
from __future__ import annotations

import datetime as dt
import importlib
import json
import re
import shutil
from html.parser import HTMLParser
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, StrictUndefined
from markupsafe import Markup, escape

from . import config, record
from .ledger import CUTOFF, Ledger, in_time, when
from .live import SHOWN_MINUTES
from .results import clean, load_all

NAME, URL, REPO = "NBA Game Engine", "https://alexanderallen7.github.io/nba-game-engine/", "https://github.com/alexanderallen7/nba-game-engine"
PAGES = [("index.html", "Tonight"), ("record.html", "Record"), ("line.html", "Against the closing line"), ("methods.html", "Methods")]
MONTHS = "January|February|March|April|May|June|July|August|September|October|November|December"
ALLOWED = [rf"\b(?:{MONTHS}) \d{{1,2}}(?:, \d{{4}})?\b", r"\b(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec) \d{1,2}\b", r"\b\d{1,2}:\d\d [AP]M\b", r"\b20[012]\d-\d\d\b", r"\b20[012]\d\b",
           r"\b95% range\b", r"\bCC BY 4\.0\b", r"\bSHA-256\b", r"\b[Vv]ersion [12]\b", r"\bPhiladelphia 76ers\b"]
BANNED = re.compile("[\u2014\u2013]|" + r"\b(?:beats? (?:vegas|the market|the line)|edge|edges|locks?|winning bets?|best bets?|wagers?)\b", re.IGNORECASE)


class SiteError(Exception):
    pass


# ------------------------------------------------------------------------------- looking numbers up
def shown(value, how: str) -> str:
    """A stored value the way a page prints it."""
    if how == "text":
        return str(value)
    if how in ("pct", "other_pct"):                                    # the two teams' chances always add up to 100
        home = int(clean(float(value) * 100, 0))
        return f"{home if how == 'pct' else 100 - home}%"
    if how.startswith("abs"):
        return f"{clean(abs(float(value)), int(how[3:])):.{int(how[3:])}f}"
    return f"{clean(float(value), int(how)):,.{int(how)}f}"


class Facts:
    """Values read straight from the ledger files, by a short address:

      f.12.p_home            forecast 12's column
      l.12.home.0.minutes    expected minutes of the first player in forecast 12's home lineup, or .chance, that he gets in
      g.401910211.2026-12-29.home_score, .margin_miss, .total_miss, .margin, .total      a finished game
    """

    def __init__(self, folder: Path):
        self.ledger = Ledger(folder)
        self.games = {(g["game_id"], g["date"]): g for g in self.ledger.graded()}

    def value(self, ref: str):
        kind, *rest = ref.split(".", 1)[0], *ref.split(".")[1:]
        if kind == "f":
            return self.ledger.forecasts[int(rest[0]) - 1][rest[1]]
        if kind == "l":
            return self.ledger.lineups[self.ledger.forecasts[int(rest[0]) - 1]["lineup"]][rest[1]]["playing"][int(rest[2])][{"minutes": 2, "chance": 3}[rest[3]]]
        g = self.games[rest[0], rest[1]]
        if rest[2] in ("margin_miss", "total_miss"):
            what = rest[2].split("_")[0]
            return abs(float(g["last"][what]) - g[what])
        return g[rest[2]]


def setting(name: str):
    module, attr = name.split(".")
    value = getattr(importlib.import_module(f"nbaengine.{module}"), attr)
    return value.total_seconds() / 60 if isinstance(value, dt.timedelta) else value


class Walker(HTMLParser):
    """Collect the text outside number spans, and each number span with its address."""

    VOID = {"br", "img", "hr", "meta", "link", "input", "source", "col", "wbr"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack, self.loose, self.spans = [], [], []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        self.loose += [a[k] for k in ("alt", "title", "aria-label", "content") if a.get(k) and "data-ref" not in a and a.get("name") != "viewport"]
        if tag in self.VOID:
            return
        skip = tag in ("script", "style", "svg") or "data-id" in a
        span = "data-ref" in a
        if span:
            self.spans.append({"ref": a["data-ref"], "how": a.get("data-how", ""), "text": ""})
        self.stack.append((tag, "skip" if skip else "span" if span else "text"))

    def handle_endtag(self, tag):
        while self.stack and self.stack.pop()[0] != tag:
            pass

    def handle_data(self, data):
        modes = [m for _, m in self.stack]
        if "skip" in modes:
            return
        if "span" in modes:
            self.spans[-1]["text"] += data
        else:
            self.loose.append(data)


def check(html: str, name: str, registry: dict, facts: Facts) -> int:
    """Look every number on a page up again. Returns how many there were."""
    w = Walker()
    w.feed(html)
    text = " ".join(" ".join(w.loose).split())
    said = BANNED.search(text)
    if said:
        raise SiteError(f"{name}: the page says {said.group(0)!r}")
    left = text
    for pattern in ALLOWED:
        left = re.sub(pattern, " ", left)
    stray = re.search(r".{0,40}\d.{0,40}", left)
    if stray:
        raise SiteError(f"{name}: a number with no source, near {stray.group(0)!r}")
    for s in w.spans:
        kind, _, ref = s["ref"].partition(":")
        if kind == "r":
            want = registry[ref]["text"] if ref in registry else None
        elif kind == "c":
            want = shown(setting(ref), s["how"])
        else:
            want = shown(facts.value(ref), s["how"])
        if s["text"] != want:
            raise SiteError(f"{name}: {s['ref']} is {want!r} in the files and {s['text']!r} on the page")
    return len(w.spans)


# ------------------------------------------------------------------------------- what the pages show
def span(kind: str, ref: str, how: str, text: str) -> Markup:
    return Markup(f'<span class="n" data-ref="{kind}:{escape(ref)}" data-how="{how}">{escape(text)}</span>')


def eastern(text: str) -> dt.datetime:
    return when(text).astimezone(config.EASTERN)


def clock(text: str) -> str:
    t = eastern(text)
    return f"{t.hour % 12 or 12}:{t.minute:02d} {'AM' if t.hour < 12 else 'PM'}"


def long_date(day: str, weekday: bool = True) -> str:
    d = dt.date.fromisoformat(day)
    return f"{d.strftime('%A, ') if weekday else ''}{d.strftime('%B')} {d.day}" + ("" if weekday else f", {d.year}")


def short_date(day: str) -> str:
    d = dt.date.fromisoformat(day)
    return f"{d.strftime('%b')} {d.day}"


def leader(f: dict, teams: dict) -> dict:
    """Who a stored forecast favors, by win probability and by margin."""
    home, away = teams[f["home"]], teams[f["away"]]
    margin = clean(float(f["margin"]), 1)
    ahead, by = f["home"] if float(f["p_home"]) >= .5 else f["away"], f["home"] if margin > 0 else f["away"] if margin < 0 else None
    return {"p_abbr": ahead, "p_team": home if ahead == f["home"] else away, "p_how": "pct" if ahead == f["home"] else "other_pct", "m_abbr": by, "m_team": teams[by] if by else None}


def tonight(facts: Facts, slate: dict) -> list[dict]:
    """The day's games, each with its forecasts so far."""
    out = []
    for g in slate["games"]:
        mine = [f for f in facts.ledger.forecasts if f["game_id"] == str(g["game_id"]) and f["date"] == slate["date"] and in_time(f["made_at"], g["tip"])]
        tipped = when(slate["updated_at"]) >= when(g["tip"])
        too_late = when(slate["updated_at"]) > when(g["tip"]) - CUTOFF
        started_before = facts.ledger.start is None or not in_time(facts.ledger.start, g["tip"])
        last = mine[-1] if mine else None
        out.append({**g, "forecasts": mine, "last": last, "lineup": facts.ledger.lineups[last["lineup"]] if last else None, "tipped": tipped,
                    "status": "off" if g["off"] else "ok" if last else "before" if too_late and started_before else "missed" if too_late else "waiting"})
    return out


def page_context(folder: Path, registry: dict) -> dict:
    facts = Facts(folder)
    facts.ledger.verify()
    path = Path(folder) / "slate.json"
    slate = json.loads(path.read_text(encoding="utf-8")) if path.exists() else None
    done = list(reversed(list(facts.games.values())))
    waiting = {}
    void = {(f["game_id"], f["date"]) for f in facts.ledger.void(slate["date"])} if slate else set()
    for f in facts.ledger.forecasts:
        if (f["game_id"], f["date"]) not in facts.games:
            waiting[f["game_id"], f["date"]] = f
    return {"facts": facts, "slate": slate, "games": tonight(facts, slate) if slate else [], "done": done, "teams": slate["teams"] if slate else {},
            "waiting": [f for k, f in waiting.items() if k not in void], "void": [f for k, f in waiting.items() if k in void],
            "graded": registry["live.graded"]["value"], "missed": registry["live.missed"]["value"], "start": facts.ledger.start}


def build(folder: Path = config.LIVE, out: Path = config.OUT, results: Path = config.RESULTS) -> dict[str, int]:
    registry = {k: v for k, v in load_all(results).items() if not k.startswith("live.")}
    registry.update(record.numbers(Ledger(folder)).entries)
    ctx = page_context(folder, registry)
    facts, used = ctx["facts"], {}

    def r(key):
        if key not in registry:
            raise SiteError(f"{key} is not in the registry")
        return span("r", key, "", registry[key]["text"])

    env = Environment(loader=FileSystemLoader(config.SITE / "templates"), undefined=StrictUndefined, autoescape=True, trim_blocks=True, lstrip_blocks=True)
    env.globals.update(ctx, r=r, f=lambda ref, how="text": span("f", ref, how, shown(facts.value(ref), how)), c=lambda name, how="0": span("c", name, how, shown(setting(name), how)),
                       has=lambda key: key in registry, value=lambda key: registry[key]["value"], clock=clock, long_date=long_date, short_date=short_date, eastern_day=lambda t: eastern(t).strftime("%Y-%m-%d"),
                       leader=leader, float=float, pages=PAGES, shown_minutes=SHOWN_MINUTES, site_name=NAME, url=URL, repo=REPO)
    shutil.rmtree(out, ignore_errors=True)
    shutil.copytree(config.SITE / "assets", out / "assets")
    for name, title in PAGES:
        html = env.get_template(name).render(page=name, title=title)
        used[name] = check(html, name, registry, Facts(folder))
        (out / name).write_text(html, encoding="utf-8", newline="\n")
    (out / ".nojekyll").write_text("")
    return used
