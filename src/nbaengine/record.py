"""The live record's numbers, worked out from the ledger and nothing else."""
from __future__ import annotations

from pathlib import Path

import numpy as np

from . import config, score
from .ledger import Ledger
from .results import Results, fmt, write_markdown

SRC = "record.numbers"


def numbers(ledger: Ledger, path: Path = config.RESULTS / "live.json") -> Results:
    res = Results(path)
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
    right = int(((of("last", "p_home") > .5) == (won == 1)).sum())
    res.add("live.right", right, fmt(right), SRC, "graded games won by the team with the higher forecast")
    days = len({g["date"] for g in done})
    res.add("live.days", days, fmt(days), SRC, "game days graded")
    return res


def save(folder: Path = config.LIVE, results: Path = config.RESULTS) -> Results:
    res = numbers(Ledger(folder), results / "live.json")
    res.save()
    write_markdown(results)
    return res
