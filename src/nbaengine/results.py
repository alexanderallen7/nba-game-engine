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

ABOUT = {"history": "forecasts made season by season, on games with a closing line", "season": "this season before the live record began",
         "live": "the live record. The scheduled job recomputes these on every run", "total": "expected totals", "minutes": "how good each version's expected minutes are", "compare": "version 2 against version 1 on the same games", "listed": "players on the injury list, or missing without being on it", "model": "what the frozen model was fit on",
         "data": "what was read"}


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
