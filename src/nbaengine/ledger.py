"""The published forecasts, and the rules that keep them honest.

  live/forecasts.csv   every forecast ever published. Rows are only added
  live/lineups.jsonl   the lineup and minutes behind each one, filed under its hash. Lines are only added
  live/results.csv     final scores, with the day each was read. A corrected score is a new row
  live/yardsticks.csv  what my first model and the closing spread said about each graded game, worked out once it was over
  live/runs.csv        every run of the job: what it read, what it added, what hadn't changed
  live/slate.json      the day's games, for the page
  live/tonight.json    what the player page needs to work a game out again. Replaced on every run
  live/players.json    everyone's ratings. Replaced on every run
  live/start.json      when the record began

Each forecast's hash covers its own row and the hash of the row before it, so changing an old row breaks every hash
after it.
"""
from __future__ import annotations

import csv
import datetime as dt
import hashlib
import json
from pathlib import Path

CUTOFF = dt.timedelta(minutes=10)                # nothing is published this close to tip, or after it
FIRST = "0" * 64
FORECAST = ("n", "made_at", "version", "model", "game_id", "date", "tip", "away", "home", "p_home", "margin", "total", "margin_low", "margin_high", "total_low", "total_high", "p_home_elo", "margin_elo",
            "lineup_from", "list_day", "results_through", "results_missing", "lineup", "prev", "hash")
NUMBERS = ("p_home", "margin", "total")          # what a reader sees
RESULT = ("game_id", "season_type", "date", "tip", "away", "home", "away_score", "home_score", "read_at")
YARDSTICK = ("game_id", "date", "p_first", "line_margin", "p_line", "read_at")
RUN = ("run_at", "run_id", "commit", "date", "games", "added", "unchanged", "too_late", "list_day", "results_through", "results_missing", "results_added",
       "box_sha256", "schedule_sha256", "injuries_sha256", "plays_sha256", "note")


class LedgerError(Exception):
    pass


def stamp(t: dt.datetime) -> str:
    return t.astimezone(dt.UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def when(text: str) -> dt.datetime:
    return dt.datetime.strptime(text, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=dt.UTC)


def in_time(made_at: str, tip: str) -> bool:
    return when(made_at) <= when(tip) - CUTOFF


def digest(value) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()


def row_hash(row: dict) -> str:
    return digest({k: str(row[k]) for k in FORECAST if k != "hash"})


def read_rows(path: Path) -> list[dict]:
    if not Path(path).exists():
        return []
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def add_rows(path: Path, columns: tuple[str, ...], rows: list[dict]) -> None:
    """Add to the end of a file. What is already there is never opened for writing."""
    if not rows:
        return
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    new = not path.exists()
    with open(path, "a", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, columns, lineterminator="\n")
        if new:
            w.writeheader()
        w.writerows(rows)


class Ledger:
    def __init__(self, folder: Path):
        self.folder = Path(folder)
        self.forecasts = read_rows(self.folder / "forecasts.csv")
        self.results = read_rows(self.folder / "results.csv")
        self.runs = read_rows(self.folder / "runs.csv")
        self.yardsticks = {(r["game_id"], r["date"]): r for r in read_rows(self.folder / "yardsticks.csv")}
        path = self.folder / "lineups.jsonl"
        lines = path.read_text(encoding="utf-8").splitlines() if path.exists() else []
        self.lineups = {}
        for line in lines:
            entry = json.loads(line)
            self.lineups[entry["hash"]] = entry["lineup"]
        start = self.folder / "start.json"
        self.start = json.loads(start.read_text(encoding="utf-8"))["first_run_at"] if start.exists() else None

    # ------------------------------------------------------------------------------- checking
    def verify(self) -> None:
        """Stop if any stored forecast was changed, removed, reordered, or stamped too late."""
        prev = FIRST
        for i, row in enumerate(self.forecasts, 1):
            if row["n"] != str(i):
                raise LedgerError(f"forecast {row['n']} is out of place")
            if row["prev"] != prev or row_hash(row) != row["hash"]:
                raise LedgerError(f"forecast {i} doesn't match its hash")
            if not in_time(row["made_at"], row["tip"]):
                raise LedgerError(f"forecast {i} is stamped within 10 minutes of tip, or after it")
            if self.start and row["made_at"] < self.start:
                raise LedgerError(f"forecast {i} is older than the record")
            if row["lineup"] not in self.lineups or digest(self.lineups[row["lineup"]]) != row["lineup"]:
                raise LedgerError(f"the lineup behind forecast {i} is missing or was changed")
            prev = row["hash"]

    # ------------------------------------------------------------------------------- adding
    def begin(self, now: dt.datetime) -> None:
        if self.start is None:
            if self.forecasts:
                raise LedgerError("there are forecasts but no start date")
            self.start = stamp(now)
            self.folder.mkdir(parents=True, exist_ok=True)
            (self.folder / "start.json").write_text(json.dumps({"first_run_at": self.start}) + "\n", encoding="utf-8", newline="\n")

    def latest(self, game_id, date: str) -> dict | None:
        rows = [r for r in self.forecasts if r["game_id"] == str(game_id) and r["date"] == date]
        return rows[-1] if rows else None

    def publish(self, now: dt.datetime, new: list[dict]) -> tuple[int, int]:
        """Add the forecasts that say something new. Returns how many were added, and how many hadn't changed."""
        rows, lineups, same = [], [], 0
        for f in new:
            made = stamp(now)
            if not in_time(made, f["tip"]):
                raise LedgerError(f"game {f['game_id']} is too close to tip, or under way")
            lineup = digest(f["lineup"])
            last = self.latest(f["game_id"], f["date"])
            if last and last["lineup"] == lineup and all(last[k] == str(f[k]) for k in NUMBERS) and last["version"] == f["version"] and last["tip"] == f["tip"]:
                same += 1
                continue
            prev = self.forecasts[-1]["hash"] if self.forecasts else FIRST
            row = {k: str(v) for k, v in {**f, "n": len(self.forecasts) + 1, "made_at": made, "lineup": lineup, "prev": prev}.items() if k in FORECAST}
            row["hash"] = row_hash(row)
            if lineup not in self.lineups:
                self.lineups[lineup] = f["lineup"]
                lineups.append({"hash": lineup, "lineup": f["lineup"]})
            self.forecasts.append(row)
            rows.append(row)
        if lineups:
            self.folder.mkdir(parents=True, exist_ok=True)
            with open(self.folder / "lineups.jsonl", "a", encoding="utf-8", newline="\n") as out:
                out.writelines(json.dumps(x, separators=(",", ":"), ensure_ascii=False) + "\n" for x in lineups)
        add_rows(self.folder / "forecasts.csv", FORECAST, rows)
        return len(rows), same

    def add_results(self, now: dt.datetime, finals: list[dict]) -> int:
        """Keep each final score of a game that tipped after the record began. A score that changes later gets a new row."""
        known, rows = {(r["game_id"], r["date"]): r for r in self.results}, []
        for f in finals:
            if self.start is None or not in_time(self.start, f["tip"]):
                continue
            row = {k: str(v) for k, v in {**f, "read_at": stamp(now)}.items()}
            old = known.get((row["game_id"], row["date"]))
            if old is None or any(old[k] != row[k] for k in ("away_score", "home_score", "tip")):
                rows.append(row)
        self.results += rows
        add_rows(self.folder / "results.csv", RESULT, rows)
        return len(rows)

    def add_yardsticks(self, now: dt.datetime, known: dict[int, dict]) -> int:
        """What the first model and the line said about each finished game. Written once, and never part of a forecast."""
        rows = [{"game_id": g, "date": d, **known[int(g)], "read_at": stamp(now)} for g, d in dict.fromkeys((r["game_id"], r["date"]) for r in self.results) if (g, d) not in self.yardsticks and int(g) in known]
        self.yardsticks |= {(r["game_id"], r["date"]): r for r in rows}
        add_rows(self.folder / "yardsticks.csv", YARDSTICK, rows)
        return len(rows)

    def add_run(self, row: dict) -> None:
        row = {k: str(row.get(k, "")) for k in RUN}
        self.runs.append(row)
        add_rows(self.folder / "runs.csv", RUN, [row])

    # ------------------------------------------------------------------------------- grading
    def graded(self) -> list[dict]:
        """Every finished game since the record began, with its first forecast and its last one before tip.

        A forecast counts when the game was played on the date it was made for, and when it was in time for both the
        tip it was made for and the tip the final schedule shows. A game with none that count was missed."""
        final = {(r["game_id"], r["date"]): r for r in self.results}
        by_game: dict[tuple, list[dict]] = {}
        for f in self.forecasts:
            by_game.setdefault((f["game_id"], f["date"]), []).append(f)
        out = []
        for key, r in final.items():
            good = [f for f in by_game.get(key, []) if in_time(f["made_at"], f["tip"]) and in_time(f["made_at"], r["tip"])]
            out.append({**r, "home_won": int(r["home_score"]) > int(r["away_score"]), "margin": int(r["home_score"]) - int(r["away_score"]),
                        "total": int(r["home_score"]) + int(r["away_score"]), "first": good[0] if good else None, "last": good[-1] if good else None, "yardstick": self.yardsticks.get(key)})
        return sorted(out, key=lambda r: (r["tip"], r["game_id"]))

    def void(self, dates: dict[str, str | None]) -> list[tuple[str, str]]:
        """Forecasts with no score whose game was called off or moved. `dates` has each game's date on the schedule now, and
        None for one that's off. A game the schedule still has on that date is waiting for its score, however long it takes."""
        final = {(r["game_id"], r["date"]) for r in self.results}
        return [k for k in dict.fromkeys((f["game_id"], f["date"]) for f in self.forecasts) if k not in final and dates.get(k[0]) != k[1]]
