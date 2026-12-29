"""Build the site, and stop at any number that can't be traced.

A number on a page has to be one of these, or the build fails:
  r('key')              a result from the registry
  f(ref, how)           one stored forecast, lineup or final score, read from the ledger
  p(id, what, how)      one player's current rating, read from live/players.json
  h(ref, how)           a point on a chart, read from results/charts.json
  c('book.CARRY', how)  a setting, read from the code
Anything else with a digit in it has to be a date, a season, a time of day or one of the few phrases in ALLOWED. After a page
is written, each number on it is looked up again in the files and compared. A chart's axis is left out of that check, because
charts.py writes it.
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

from . import charts, config, record
from .ledger import CUTOFF, Ledger, in_time, when
from .live import SHOWN_MINUTES
from .results import clean, load_all, pct, signed

NAME, URL, REPO = "NBA Game Engine", "https://alexanderallen7.github.io/nba-game-engine/", "https://github.com/alexanderallen7/nba-game-engine"
PAGES = [("index.html", "Tonight"), ("record.html", "Record"), ("worth.html", "What's he worth?"), ("players.html", "Players"), ("line.html", "Against the closing line"), ("methods.html", "Methods"), ("primer.html", "Primer")]
MONTHS = "January|February|March|April|May|June|July|August|September|October|November|December"
ALLOWED = [rf"\b(?:{MONTHS}) \d{{1,2}}(?:, \d{{4}})?\b", r"\b(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec) \d{1,2}\b", r"\b\d{1,2}:\d\d [AP]M\b", r"\b20[012]\d-\d\d\b", r"\b20[012]\d\b",
           r"\b95% ranges?\b", r"\bCC BY 4\.0\b", r"\bSHA-256\b", r"\b[Vv]ersion [123]\b", r"\bper 100 possessions\b", r"\bPhiladelphia 76ers\b"]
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
    if how.startswith("plus"):
        return signed(float(value), int(how[4:]))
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
        path = Path(folder) / "players.json"
        self.rated = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {"dates": [], "players": []}
        for p in self.rated["players"]:
            p["change"] = p["path"][-1] - p["path"][0]
        self.players = {str(p["id"]): p for p in self.rated["players"]}
        path = Path(folder) / "tonight.json"
        games = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {"games": []}
        self.game_day = games["date"] if games["games"] else ""        # the day the player page is about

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


def on_chart(charts_: dict, ref: str):
    for part in ref.split("."):
        charts_ = charts_[int(part)] if isinstance(charts_, list) else charts_[part]
    return charts_


def setting(name: str):
    module, attr = name.split(".")
    value = getattr(importlib.import_module(f"nbaengine.{module}"), attr)
    return value.total_seconds() / 60 if isinstance(value, dt.timedelta) else value


class Walker(HTMLParser):
    """Collect the text outside number spans, and each number span with its address."""

    VOID = frozenset({"br", "img", "hr", "meta", "link", "input", "source", "col", "wbr"})

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack, self.loose, self.spans = [], [], []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        self.loose += [a[k] for k in ("alt", "title", "aria-label", "content") if a.get(k) and "data-ref" not in a and a.get("name") != "viewport"]
        if tag in self.VOID:
            return
        skip = tag in ("script", "style", "svg") or "data-id" in a or "data-axis" in a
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


def check(html: str, name: str, registry: dict, facts: Facts, drawn: dict | None = None) -> int:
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
            want = None if ref not in registry else shown(registry[ref]["value"], s["how"]) if s["how"] else registry[ref]["text"]
        elif kind == "c":
            want = shown(setting(ref), s["how"])
        elif kind == "p":
            who, _, what = ref.partition(".")
            want = shown(facts.players[who][what], s["how"])
        elif kind == "h":
            want = shown(on_chart(drawn, ref), s["how"])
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
    return {"even": pct(float(f["p_home"])) == pct(.5), "p_abbr": ahead, "p_team": home if ahead == f["home"] else away, "p_how": "pct" if ahead == f["home"] else "other_pct", "m_abbr": by, "m_team": teams[by] if by else None}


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


def movers(players: list[dict], most: int = 5) -> tuple[list[dict], list[dict]]:
    """Whose ratings have gone up and down the most since the season began."""
    order = sorted(players, key=lambda p: (-p["change"], p["id"]))
    return order[:most], order[::-1][:most]


LADDER = [("elo", "Elo and rest"), ("first", "My first model: team form"), ("box", "Player ratings from box scores"), ("ratings", "Better player ratings"), ("last", "Better minutes. This is the engine"),
          ("told", "Told who was available"), ("played", "Told who actually played"), ("line", "The closing line")]
WHERE = [("opening", "A team's first game"), ("early", "Each team's next nine games"), ("middle", "The middle of the season"), ("late", "Both teams have played seventy"), ("tired", "A team played yesterday"),
         ("rested", "Neither team played yesterday"), ("trade", "A team just added a regular"), ("no_trade", "Neither team did")]
SETS = [("history", "one", "Past seasons"), ("check", "two", "Later seasons")]


def line_charts(registry: dict, drawn: dict) -> dict:
    """The charts on the closing line page and the ones that check the simulator, from the registry and results/charts.json."""
    text = lambda k: registry[k]["text"]
    value = lambda k: registry[k]["value"]
    rows = []
    for k, name in LADDER:
        marks = []
        for group, color, who in SETS:
            g = "told" if (group, k) == ("history", "told") else group
            if f"{g}.{k}.share" in registry:
                s = f"{g}.{k}.share"
                marks.append({"color": color, "value": value(s), "low": value(s + "_low"), "high": value(s + "_high"), "tip": f"{who}: {text(s)} of the gap, 95% range {text(s + '_low')} to {text(s + '_high')}"})
        if marks:
            rows.append({"name": name.replace(". This is", ","), "marks": marks})
    share = charts.Axis(-.4, 1.1, (-.25, 0, .25, .5, .75, 1), "Share of the gap closed. My first model is 0% and the closing line is 100%", "{:.0%}")
    gaps = [{"name": name, "marks": [
        {"color": c, "value": value(f"where.{k}.{m}.gap"), "low": value(f"where.{k}.{m}.low"), "high": value(f"where.{k}.{m}.high"), "tip": f"{who}: {text(f'where.{k}.{m}.gap')}, 95% range {text(f'where.{k}.{m}.low')} to {text(f'where.{k}.{m}.high')}"}
        for m, c, who in (("last", "one", "The engine"), ("played", "two", "Told who played"))]} for k, name in WHERE]
    gap = charts.Axis(-.01, .022, (-.01, -.005, 0, .005, .01, .015, .02), "Brier score behind the closing line. Right of zero, the line was better", "{:g}")
    seasons = []
    for y, s in drawn["seasons"].items():
        name = f"{int(y) - 1}-{int(y) % 100:02d}"
        seasons.append({"name": name, "marks": [{"color": c, **dict(zip(("value", "low", "high"), s[k])), "tip": f"{name}, {who}: {s[k][0]:.4f}, 95% range {s[k][1]:.4f} to {s[k][2]:.4f}, {s['games']:,} games"} for k, c, who in (("last", "one", "the engine"), ("first", "two", "my first model"))]})
    chance = charts.Axis(0, 1, (0, .25, .5, .75, 1), "Forecast chance that the home team wins", "{:.0%}")
    won = chance._replace(label="How often it won")
    dots = [{"x": said, "y": got, "tip": f"{int(n):,} games given {said:.0%} on average. The home team won {got:.0%}"} for n, said, got in drawn["calibration"]]
    out = {"ladder": charts.ranges(share, rows, "Share of the gap between my first model and the closing line that each step closes", 0),
           "where": charts.ranges(gap, gaps, "How far the forecasts were behind the closing line in different kinds of games", 0),
           "seasons": charts.ranges(gap, seasons, "How far the engine and my first model were behind the closing line in each season", 0),
           "calibration": charts.frame(chance, won, charts.path(chance, won, [(0, 0), (1, 1)], "even") + charts.points(chance, won, dots), "Forecast win probability against how often the home team won, in ten equal groups")}
    margin = charts.Axis(0, 21, (1, 5, 10, 15, 20), "Winning margin, points")
    often = charts.Axis(0, .08, (0, .02, .04, .06, .08), "Share of games", "{:.0%}")
    exact = drawn["simulator"]["exact"]
    out["margins"] = charts.frame(margin, often, charts.columns(margin, often, [(k, got, f"Won by {k}: {got:.1%} of real games, {said:.1%} of simulated ones") for k, said, got in exact], 12)
                                  + charts.path(margin, often, [(k, said) for k, said, _ in exact], "line two") + charts.points(margin, often, [{"x": k, "y": said, "tip": f"Won by {k}: {got:.1%} of real games, {said:.1%} of simulated ones"} for k, said, got in exact]).replace('class="mark"', 'class="mark two"'), "How often games end on each winning margin, real and simulated")
    if "sitting" in drawn:
        said, real = charts.Axis(-6, 6, (-6, -3, 0, 3, 6), "Change the engine expected, points"), charts.Axis(-6, 6, (-6, -3, 0, 3, 6), "Change in the real margin, points")
        dots = [{"x": x, "y": y, "low": lo, "high": hi, "tip": f"{int(n)} games. Expected {x:+.1f} points, and the margin moved {y:+.1f}, 95% range {lo:+.1f} to {hi:+.1f}"} for x, y, lo, hi, n in drawn["sitting"]["points"]]
        out["sitting"] = charts.frame(said, real, charts.path(said, real, [(-6, -6), (6, 6)], "even") + charts.points(said, real, dots), "What the engine expected to change when regulars sat, against what did")
    return {k: Markup(v) for k, v in out.items()}


WORTH_AXIS = charts.Axis(-2, 12, (0, 4, 8, 12), "points a game")
NET_AXIS = charts.Axis(-10, 20, (-10, 0, 10, 20), "points per 100 possessions")


def page_context(folder: Path, registry: dict) -> dict:
    facts = Facts(folder)
    facts.ledger.verify()
    path = Path(folder) / "slate.json"
    slate = json.loads(path.read_text(encoding="utf-8")) if path.exists() else None
    done = list(reversed(list(facts.games.values())))
    waiting = {}
    void = {tuple(k) for k in slate["void"]} if slate else set()
    for f in facts.ledger.forecasts:
        if (f["game_id"], f["date"]) not in facts.games:
            waiting[f["game_id"], f["date"]] = f
    return {"facts": facts, "slate": slate, "games": tonight(facts, slate) if slate else [], "done": done, "teams": slate["teams"] if slate else {},
            "waiting": [f for k, f in waiting.items() if k not in void], "void": [f for k, f in waiting.items() if k in void],
            "game_day": facts.game_day, "rated": facts.rated, "movers": movers(facts.rated["players"]), "graded": registry["live.graded"]["value"], "missed": registry["live.missed"]["value"], "start": facts.ledger.start}


def build(folder: Path = config.LIVE, out: Path = config.OUT, results: Path = config.RESULTS) -> dict[str, int]:
    registry = {k: v for k, v in load_all(results).items() if not k.startswith("live.")}
    registry.update(record.numbers(Ledger(folder)).entries)
    ctx = page_context(folder, registry)
    facts, used = ctx["facts"], {}
    drawn = json.loads((Path(results) / "charts.json").read_text(encoding="utf-8"))

    def r(key, how=""):
        """A registry number as registered, or rounded further for a page that needs less of it."""
        if key not in registry:
            raise SiteError(f"{key} is not in the registry")
        return span("r", key, how, shown(registry[key]["value"], how) if how else registry[key]["text"])

    env = Environment(loader=FileSystemLoader(config.SITE / "templates"), undefined=StrictUndefined, autoescape=True, trim_blocks=True, lstrip_blocks=True)
    bar = lambda axis, x, what: Markup(charts.span_bar(axis, x[what], x[f"{what}_low"], x[f"{what}_high"]))
    env.globals.update(ctx, r=r, p=lambda who, what, how="1": span("p", f"{who}.{what}", how, shown(facts.players[str(who)][what], how)), h=lambda ref, how="2": span("h", ref, how, shown(on_chart(drawn, ref), how)),
                       chart=line_charts(registry, drawn), key=charts.key, spark=charts.spark, bar=bar, worth_axis=WORTH_AXIS, net_axis=NET_AXIS, ladder=LADDER, where=WHERE, drawn=drawn, name_of=lambda k: registry[k]["note"], f=lambda ref, how="text": span("f", ref, how, shown(facts.value(ref), how)), c=lambda name, how="0": span("c", name, how, shown(setting(name), how)),
                       has=lambda key: key in registry, value=lambda key: registry[key]["value"], clock=clock, long_date=long_date, short_date=short_date, eastern_day=lambda t: eastern(t).strftime("%Y-%m-%d"),
                       leader=leader, float=float, pages=PAGES, shown_minutes=SHOWN_MINUTES, site_name=NAME, url=URL, repo=REPO)
    shutil.rmtree(out, ignore_errors=True)
    shutil.copytree(config.SITE / "assets", out / "assets")
    if (Path(folder) / "tonight.json").exists():
        (out / "data").mkdir()
        shutil.copy(Path(folder) / "tonight.json", out / "data" / "tonight.json")
    for name, title in PAGES:
        html = env.get_template(name).render(page=name, title=title)
        used[name] = check(html, name, registry, Facts(folder), drawn)
        (out / name).write_text(html, encoding="utf-8", newline="\n")
    (out / ".nojekyll").write_text("")
    return used
