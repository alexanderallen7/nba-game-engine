"""Registry of every number the site and the README quote.

The code that works out a number registers it with a key, its exact value, the text a reader sees and where it came
from. RESULTS.md is written from the registry, and the site build stops at any number that isn't in it.
"""
from __future__ import annotations

import json
import math
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

from . import config

ABOUT = {
    "history": "every step from my first model to the line, on past games with a closing moneyline. Each season was forecast by models that saw only earlier seasons",
    "told": "the same measures on the later part of history, where the box scores say who was available",
    "check": "the same measures on three later seasons that no setting was picked on. The plan logs each look at them. The line is the point spread",
    "seasons": "one season at a time, against the line",
    "season": "the same measures on this season, worked out before the live record began",
    "live": "the live record. The scheduled job recomputes these on every run",
    "total": "expected totals, on past games with a closing total",
    "minutes": "how good each version's expected minutes are",
    "compare": "one version against another on the same games. A gain above zero means the second one was better",
    "where": "how far the forecasts were from the line in different kinds of games. The gap is in Brier score, and above zero means the line was better",
    "simulator": "the simulated games against real ones",
    "sitting": "games where at least one regular sat out",
    "listed": "players on the injury list, or missing without being on it",
    "floor": "working out who was on the court from the play-by-play",
    "tried": "how many ideas were tried and kept",
    "first": "my first model, rebuilt on this project's files, against its own stored forecasts",
    "model": "what the frozen model was fit on",
    "data": "what was read",
}


def clean(value: float, digits: int) -> float:
    """Round halves away from zero, the way a reader would, and never show a negative zero."""
    return float(Decimal(repr(float(value))).quantize(Decimal(1).scaleb(-digits), rounding=ROUND_HALF_UP)) + 0.0


def fmt(value: float, digits: int = 0) -> str:
    return f"{clean(value, digits):,.{digits}f}"


def pct(value: float, digits: int = 0) -> str:
    return f"{clean(value * 100, digits):.{digits}f}%"


def signed(value: float, digits: int = 1) -> str:
    v = clean(value, digits)
    return f"{v:+,.{digits}f}" if v else f"{0:.{digits}f}"


class Results:
    def __init__(self, path: Path):
        self.path, self.entries = Path(path), {}

    @classmethod
    def load(cls, path: Path) -> Results:
        r = cls(path)
        if r.path.exists():
            r.entries = json.loads(r.path.read_text(encoding="utf-8"))
        return r

    def add(self, key: str, value, text: str, source: str, note: str) -> None:
        if value is None or (isinstance(value, float) and not math.isfinite(value)):
            raise ValueError(f"{key}: no value to register")
        value = value if isinstance(value, (int, str)) else float(value)
        old = self.entries.get(key)
        if old and (old["value"], old["text"]) != (value, text):
            raise ValueError(f"{key} registered twice: {old['text']} and {text}")
        self.entries[key] = {"value": value, "text": text, "source": source, "note": note}

    def get(self, key: str) -> dict:
        if key not in self.entries:
            raise KeyError(f"{key} is not in the registry")
        return self.entries[key]

    def drop(self, prefix: str) -> None:
        self.entries = {k: v for k, v in self.entries.items() if not k.startswith(prefix)}

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(self.entries, indent=1, sort_keys=True) + "\n", encoding="utf-8", newline="\n")


def markdown(entries: dict) -> str:
    out = ["# Results", "", "Every number quoted on the site and in the README, and the function that worked it out. Written by the code, so don't edit it by hand.",
           "Exact values are in [results/study.json](results/study.json) and [results/live.json](results/live.json).", ""]
    for top in sorted({k.split(".")[0] for k in entries}):
        about = ABOUT.get(top, "other numbers")
        out += [f"## {top}", "", f"{about[0].upper()}{about[1:]}.", "", "| Key | Shown as | What it is | From |", "|---|---|---|---|"]
        out += [f"| `{k}` | {e['text']} | {e['note']} | `{e['source']}` |" for k, e in sorted(entries.items()) if k.split(".")[0] == top] + [""]
    return "\n".join(out)


def load_all(folder: Path = config.RESULTS) -> dict:
    study, live = Results.load(folder / "study.json").entries, Results.load(folder / "live.json").entries
    both = set(study) & set(live)
    if both:
        raise ValueError(f"in both registries: {sorted(both)[:5]}")
    return {**study, **live}


def write_markdown(folder: Path = config.RESULTS, path: Path = config.ROOT / "RESULTS.md") -> None:
    path.write_text(markdown(load_all(folder)), encoding="utf-8", newline="\n")
