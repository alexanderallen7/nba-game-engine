"""The live record's numbers, worked out from the ledger and nothing else."""
from __future__ import annotations

from pathlib import Path

import numpy as np

from . import config, score
from .ledger import Ledger
from .results import Results, fmt, pct, write_markdown

SRC = "record.numbers"
ENOUGH = 200                                     # graded games before the live share of the gap is shown


def numbers(ledger: Ledger, path: Path = config.RESULTS / "live.json") -> Results:
    res = Results(path)
    after(res, [g for g in ledger.graded() if g["season_type"] != str(config.REGULAR)])
    games = [g for g in ledger.graded() if g["season_type"] == str(config.REGULAR)]
    done = [g for g in games if g["last"]]
    res.add("live.published", len(ledger.forecasts), fmt(len(ledger.forecasts)), SRC, "forecasts published, later ones for the same game included")
    res.add("live.graded", len(done), fmt(len(done)), SRC, "regular-season games graded")
    res.add("live.missed", len(games) - len(done), fmt(len(games) - len(done)), SRC, "regular-season games with no forecast before tip")
    if not done:
        return res
    won, margin, total = (np.array([g[k] for g in done], float) for k in ("home_won", "margin", "total"))
    of = lambda which, field: np.array([float(g[which][field]) for g in done])
    sides = {"last": ("last", "p_home", "margin", "last forecast before tip"), "first": ("first", "p_home", "margin", "first forecast of the day"), "elo": ("last", "p_home_elo", "margin_elo", "Elo and rest alone")}
    for name, (which, p, m, note) in sides.items():
        b, miss = score.brier(of(which, p), won).mean(), np.abs(of(which, m) - margin).mean()
        res.add(f"live.{name}.brier", b, fmt(b, 4), SRC, f"Brier score, {note}")
        res.add(f"live.{name}.margin", miss, fmt(miss, 1), SRC, f"average miss on the margin in points, {note}")
        if name != "elo":
            off = np.abs(of(which, "total") - total).mean()
            res.add(f"live.{name}.total", off, fmt(off, 1), SRC, f"average miss on the total in points, {note}")
    p = of("last", "p_home")
    leads = np.array([pct(x) != pct(.5) for x in p])                   # a game shown as 50% has no favorite
    right = int(((p > .5) == (won == 1))[leads].sum())
    res.add("live.favored", int(leads.sum()), fmt(leads.sum()), SRC, "graded games with a favorite, which leaves out those at 50%")
    res.add("live.right", right, fmt(right), SRC, "graded games the favorite won")
    for what in ("margin", "total"):
        inside = np.mean([float(g["last"][f"{what}_low"]) <= g[what] <= float(g["last"][f"{what}_high"]) for g in done])
        res.add(f"live.{what}_inside", inside, pct(inside), SRC, f"graded games whose {what} landed inside the published range, which is meant to hold 80%")
    against_the_line(res, [g for g in done if g["yardstick"]])
    days = len({g["date"] for g in done})
    res.add("live.days", days, fmt(days), SRC, "game days graded")
    return res


def after(res: Results, games: list[dict]) -> None:
    """The playoffs and the play-in games, kept apart from the regular season."""
    done = [g for g in games if g["last"]]
    if not games:
        return
    res.add("live.after.games", len(done), fmt(len(done)), SRC, "playoff and play-in games graded")
    res.add("live.after.missed", len(games) - len(done), fmt(len(games) - len(done)), SRC, "playoff and play-in games with no forecast before tip")
    if done:
        b = np.mean([score.brier(float(g["last"]["p_home"]), g["home_won"]) for g in done])
        res.add("live.after.brier", b, fmt(b, 4), SRC, "Brier score, last forecast before tip, playoffs and play-in")
        for what in ("margin", "total"):
            miss = np.mean([abs(float(g["last"][what]) - g[what]) for g in done])
            res.add(f"live.after.{what}", miss, fmt(miss, 1), SRC, f"average miss on the {what} in points, last forecast before tip, playoffs and play-in")


def against_the_line(res: Results, games: list[dict]) -> None:
    """The same measures the history has, on graded games whose closing spread is in."""
    res.add("live.lined.games", len(games), fmt(len(games)), SRC, "graded games with a closing spread")
    if not games:
        return
    won, margin = np.array([g["home_won"] for g in games], float), np.array([g["margin"] for g in games], float)
    line = lambda k: np.array([float(g["yardstick"][k]) for g in games])
    ours = lambda k: np.array([float(g["last"][k]) for g in games])
    scores = {}
    for name, p, m, note in (("first", line("p_first"), None, "my first model"), ("elo", ours("p_home_elo"), ours("margin_elo"), "Elo and rest"), ("engine", ours("p_home"), ours("margin"), "the last forecast before tip"), ("line", line("p_line"), line("line_margin"), "the closing spread")):
        scores[name] = score.brier(p, won)
        res.add(f"live.lined.{name}.brier", scores[name].mean(), fmt(scores[name].mean(), 4), SRC, f"Brier score, {note}, on graded games with a closing spread")
        if m is not None:
            miss = np.abs(m - margin).mean()
            res.add(f"live.lined.{name}.margin", miss, fmt(miss, 2), SRC, f"average miss on the margin in points, {note}, on graded games with a closing spread")
    if len(games) >= ENOUGH and scores["first"].mean() > scores["line"].mean():
        value, low, high = score.share_closed(scores["first"], scores["engine"], scores["line"], [g["date"] for g in games])
        for k, v, note in (("share", value, "share of the gap between my first model and the line that the live forecasts close"), ("share_low", low, "low end of its 95% range"), ("share_high", high, "high end of its 95% range")):
            res.add(f"live.lined.{k}", v, pct(v), SRC, note)


def save(folder: Path = config.LIVE, results: Path = config.RESULTS) -> Results:
    res = numbers(Ledger(folder), results / "live.json")
    res.save()
    write_markdown(results)
    return res
