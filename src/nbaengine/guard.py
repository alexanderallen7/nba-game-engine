"""Checks the record against what git already holds: files that only grow, and forecasts that go public before tip."""
from __future__ import annotations

import datetime as dt
import json
import subprocess
from pathlib import Path

from . import config
from .ledger import LedgerError, read_rows, when

GROWS = ("forecasts.csv", "lineups.jsonl", "results.csv", "yardsticks.csv", "runs.csv", "start.json")
SPARE = dt.timedelta(minutes=1)                  # what a push may take
NOTHING = "0" * 40                               # what GitHub calls the commit before a branch's first push


def git(root: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", str(root), *args], capture_output=True, check=False)


def stored(commit: str, name: str, root: Path = config.ROOT) -> bytes:
    """A live file as a commit has it, or nothing if it wasn't there yet."""
    return git(root, "show", f"{commit}:live/{name}").stdout


def only_added(commit: str, root: Path = config.ROOT) -> int:
    """Stop unless each file in the record starts with everything an earlier commit had in it."""
    if commit == NOTHING:
        return 0
    if git(root, "cat-file", "-e", f"{commit}^{{commit}}").returncode:
        raise LedgerError(f"the commit before this one, {commit[:10]}, isn't in the history any more")
    had = 0
    for name in GROWS:
        old, path = stored(commit, name, root), root / "live" / name
        if old and not (path.exists() and path.read_bytes().startswith(old)):
            raise LedgerError(f"live/{name} doesn't start with what {commit[:10]} had in it, so something was changed or removed")
        had += bool(old)
    return had


def before_tip(commit: str, now: dt.datetime, root: Path = config.ROOT) -> int:
    """Stop if a forecast added since a commit is for a game about to start. It would go public after tip."""
    had = max(stored(commit, "forecasts.csv", root).count(b"\n") - 1, 0)
    new = read_rows(root / "live" / "forecasts.csv")[had:]
    late = [f for f in new if when(f["tip"]) < now + SPARE]
    if late:
        raise LedgerError(f"{late[0]['away']} at {late[0]['home']} is about to start, or has. The forecasts from this run stay out, and the next run starts over")
    return len(new)


def newest(root: Path = config.ROOT) -> str:
    """The last forecast's hash, which covers every one before it. Each run prints it, so the run logs hold a copy the repository can't change."""
    rows = read_rows(root / "live" / "forecasts.csv")
    return json.dumps({"forecasts": len(rows), "newest_hash": rows[-1]["hash"] if rows else None})
