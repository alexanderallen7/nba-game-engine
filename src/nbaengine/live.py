"""The scheduled job: read the day's files, forecast the games that haven't started, and grade the ones that have ended."""
from __future__ import annotations

import datetime as dt
import json
import os
from pathlib import Path
from typing import NamedTuple

import numpy as np
import pandas as pd

from . import config, sources, v1, v2
from .book import ELO_START, RECENT, Book
from .ledger import CUTOFF, Ledger, stamp
from .minutes import Habits, expect

FORECAST_TYPES = (config.REGULAR, config.PLAYOFF, config.PLAY_IN)
SHOWN_MINUTES = 3                                # the page leaves out players expected for less
SHOWN_OUT = 10.0                                 # a player listed out is named when he usually plays this many minutes


class State(NamedTuple):
    """Everything known on the morning of a day."""
    model: dict
    book: Book
    habits: Habits
    level: np.ndarray            # the league's recent average total, then the 14 summed stats
    names: dict[int, str]
    results_through: str         # the latest day with box scores
    seen: set[int]               # games whose box scores are in


def state_on(day: str, box: pd.DataFrame, model: dict, book: Book, habits: Habits) -> State:
    """The frozen ratings, moved on through this season's games before a day. Nothing from the day itself gets in."""
    box = box[box.day < pd.Timestamp(day)]
    book.new_season(model["season"])
    habits.new_season()
    games, rows, book, habits = v2.gather([box], None, book, habits)
    a = v2.lineup(rows, "played")
    games = v2.with_sums(games, {"played": v2.summed(rows, a, expect(model["minutes"]["played"], a.x, a.side)[1], 2 * len(games))})
    level = v1.Level(model["half_life"], model["level"]["weight"], np.array(model["level"]["sums"]))
    level.add(games[v1.level_columns("played")].to_numpy(float))
    names = dict(zip(box.athlete_id.astype(int), box.athlete_display_name))
    return State(model, book, habits, level.now(), names, str(box.day.max())[:10] if len(box) else "", set(box.game_id.astype(int)))


def last_played(schedule: pd.DataFrame, day: str) -> dict[int, np.datetime64]:
    """Each team's latest game before a day by the schedule, for when last night's box scores aren't in yet."""
    past = schedule[(schedule.day < day) & ~schedule.off]
    both = pd.concat([past[["home_id", "day"]].set_axis(["team", "day"], axis=1), past[["away_id", "day"]].set_axis(["team", "day"], axis=1)])
    return {int(t): np.datetime64(d) for t, d in both.groupby("team").day.max().items()}


def lineup_of(state: State, players: np.ndarray, minutes: np.ndarray, chance: np.ndarray, out: list[tuple[str, str]]) -> dict:
    """Each player's expected minutes, and the chance he gets in, most minutes first."""
    who = sorted(zip(players.tolist(), minutes, chance), key=lambda x: (-x[1], x[0]))
    return {"playing": [[p, state.names.get(p, str(p)), round(float(m), 1), round(float(c), 2)] for p, m, c in who], "out": [list(x) for x in out]}


def side_of(state: State, us: int, them: int, home: bool, rest: int, playoffs: bool, day: np.datetime64, news: tuple) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """One team's summed stats, players, expected minutes and chances. Without a list, or with fewer than five players
    left on one, it works from the team's last box score."""
    sheet = v2.Sheet()
    sheet.add(state.book, state.habits, us, them, home, rest, playoffs, day, news)
    rows, fits = sheet.rows(), state.model["minutes"]
    a = v2.lineup(rows, "list")
    if len(a.at) >= 5:
        chance, minutes = v2.with_list(rows, a, fits["told"], state.model["listed"])
    else:
        a = v2.lineup(rows, "last")
        chance, minutes = expect(fits["last"], a.x, a.side)
    return v2.summed(rows, a, minutes, 1)[0], rows.player[a.at], minutes, chance


def outs(state: State, injuries: pd.DataFrame | None, list_day: str | None, team: int) -> list[tuple[str, str]]:
    """The players a reader would ask about: listed out, and either regulars or in the team's last five games."""
    if injuries is None or list_day is None:
        return []
    i = injuries[(injuries.day == list_day) & (injuries.team_id == team) & injuries.status.isin(sources.OUT_STATUSES)]
    recent = {p for lineup in state.book.lineups.get(team, [])[-RECENT:] for p in lineup}
    usual = {int(p): state.book.players[int(p)][2] for p in i.athlete_id if int(p) in state.book.players}
    named = [r for r in i.itertuples() if int(r.athlete_id) in recent or usual.get(int(r.athlete_id), 0) >= SHOWN_OUT]
    named.sort(key=lambda r: (-usual.get(int(r.athlete_id), 0), r.athlete_display_name))
    return [(r.athlete_display_name, "Suspended" if r.status == "Suspension" else str(r.detail_type or "Out")) for r in named]


def forecast(state: State, game, day: str, rest_from: dict, injuries: pd.DataFrame | None, news: tuple) -> dict:
    """One game's forecast, from the ratings on the morning of the day and the injury list."""
    b, date, sides, list_day = state.book, np.datetime64(day), [], news[0]
    kind = "list" if list_day else "last"
    home, away = int(game.home_id), int(game.away_id)
    for us, them in ((home, away), (away, home)):
        rest = b.rest(us, date, rest_from.get(us))
        stats, *who = side_of(state, us, them, us == home, rest, game.season_type == config.PLAYOFF, date, news)
        sides.append((stats, rest, lineup_of(state, *who, outs(state, injuries, list_day, us))))
    (h, rest_h, lineup_h), (a, rest_a, lineup_a) = sides
    team_inputs = [b.elo.get(home, ELO_START) - b.elo.get(away, ELO_START), rest_h, rest_a, int(rest_h == 1), int(rest_a == 1)]
    m = state.model["played" if kind == "list" else "last"]
    x = np.array([*team_inputs, *(h - a)])
    total = state.level[0] + float(v1.apply(m["total"], np.array([*(h + a - state.level[1:]), rest_h + rest_a, team_inputs[3] + team_inputs[4]]), "margin"))
    return {"version": state.model["version"], "model": state.model["sha256"][:12], "game_id": int(game.game_id), "date": day, "tip": stamp(game.tip.to_pydatetime()),
            "away": game.away_abbreviation, "home": game.home_abbreviation,
            "p_home": f"{float(v1.apply(m['win'], x, 'win')):.4f}", "margin": f"{float(v1.apply(m['margin'], x, 'margin')) + 0.0:.2f}", "total": f"{total:.2f}",
            "p_home_elo": f"{float(v1.apply(state.model['elo']['win'], np.array(team_inputs), 'win')):.4f}",
            "margin_elo": f"{float(v1.apply(state.model['elo']['margin'], np.array(team_inputs), 'margin')) + 0.0:.2f}",
            "lineup_from": kind, "list_day": list_day or "", "results_through": state.results_through, "lineup": {"home": lineup_h, "away": lineup_a}}


def finals(schedule: pd.DataFrame, box: pd.DataFrame, now: dt.datetime) -> tuple[list[dict], list[str]]:
    """Final scores from the schedule, for games that have tipped. One that doesn't match its box score waits until they agree."""
    sides = box.drop_duplicates(["game_id", "team_id"]).set_index(["game_id", "team_id"]).team_score.to_dict()
    out, notes = [], []
    for g in schedule[schedule.final & (schedule.tip < pd.Timestamp(now)) & schedule.season_type.isin(FORECAST_TYPES)].itertuples():
        seen = (sides.get((g.game_id, g.home_id)), sides.get((g.game_id, g.away_id)))
        if None not in seen and seen != (g.home_score, g.away_score):
            notes.append(f"game {g.game_id}: the schedule and the box score disagree")
            continue
        out.append({"game_id": int(g.game_id), "season_type": int(g.season_type), "date": g.day, "tip": stamp(g.tip.to_pydatetime()), "away": g.away_abbreviation, "home": g.home_abbreviation,
                    "away_score": int(g.away_score), "home_score": int(g.home_score)})
    return out, notes


def slate(schedule: pd.DataFrame, day: str) -> pd.DataFrame:
    return schedule[(schedule.day == day) & schedule.season_type.isin(FORECAST_TYPES) & ~schedule.off]


def work_out(day: str, now: dt.datetime, box: pd.DataFrame, schedule: pd.DataFrame, injuries: pd.DataFrame | None, model: dict, book: Book, habits: Habits) -> tuple[list[dict], int, str | None, int, State]:
    """The day's forecasts, without storing anything: the forecasts, how many games it's too late for, the list used, and
    how many of the last few days' games have no box score yet."""
    state = state_on(day, box, model, book, habits)
    news = sources.News(injuries).on(day)
    rest_from = last_played(schedule, day)
    near = str(np.datetime64(day) - 3)
    waiting = schedule[(schedule.day < day) & (schedule.day >= near) & ~schedule.off & schedule.season_type.isin((config.REGULAR, config.PLAYOFF)) & ~schedule.game_id.isin(state.seen)]
    games = slate(schedule, day)
    open_ = games[games.tip >= pd.Timestamp(now + CUTOFF)]
    made = [{**forecast(state, g, day, rest_from, injuries, news), "results_missing": len(waiting)} for g in open_.itertuples()]
    return made, len(games) - len(open_), news[0], len(waiting), state


def run(now: dt.datetime, raw: Path, folder: Path = config.LIVE, models: Path = config.MODELS, note: str = "") -> dict:
    """One run of the job, on files already downloaded. Returns the line it wrote in the run log."""
    book_ = Ledger(folder)
    book_.verify()
    day = now.astimezone(config.EASTERN).strftime("%Y-%m-%d")
    paths = {k: Path(raw) / Path(v).name for k, v in sources.files(config.SEASON).items()}
    box, schedule = sources.read_box(paths["box"]), sources.read_schedule(paths["schedule"])
    notes = [note] if note else []
    injuries = None
    if paths["injuries"].exists():
        injuries = sources.read_injuries(paths["injuries"])
    else:
        notes.append("no injury file")
    model, book, habits = v2.load_model(models)
    made, late, list_day, waiting, state = work_out(day, now, box, schedule, injuries, model, book, habits)
    book_.begin(now)
    added, same = book_.publish(now, made)
    ends, odd = finals(schedule, box, now)
    notes += odd
    results = book_.add_results(now, ends)
    row = {"run_at": stamp(now), "run_id": os.environ.get("GITHUB_RUN_ID", ""), "commit": os.environ.get("NBAENGINE_COMMIT", "")[:12], "date": day, "games": len(made) + late, "added": added,
           "unchanged": same, "too_late": late, "list_day": list_day or "", "results_through": state.results_through, "results_missing": waiting, "results_added": results,
           **{f"{k}_sha256": sources.sha256(p)[:16] if p.exists() else "" for k, p in paths.items() if k != "plays"}, "note": "; ".join(notes)}
    book_.add_run(row)
    write_slate(folder, schedule, day, now)
    book_.verify()
    return row


def write_slate(folder: Path, schedule: pd.DataFrame, day: str, now: dt.datetime) -> None:
    """The day's games for the page, and the next day with games."""
    today = schedule[(schedule.day == day) & schedule.season_type.isin(FORECAST_TYPES)]
    later = schedule[(schedule.day > day) & schedule.season_type.isin(FORECAST_TYPES) & ~schedule.off]
    games = [{"game_id": int(g.game_id), "tip": stamp(g.tip.to_pydatetime()), "away": g.away_abbreviation, "home": g.home_abbreviation, "off": bool(g.off), "neutral": bool(g.neutral_site)} for g in today.itertuples()]
    nxt = {"date": later.day.min(), "games": int((later.day == later.day.min()).sum())} if len(later) else None
    names = {**dict(zip(schedule.home_abbreviation, schedule.home_display_name)), **dict(zip(schedule.away_abbreviation, schedule.away_display_name))}
    text = json.dumps({"date": day, "updated_at": stamp(now), "games": games, "next": nxt, "teams": dict(sorted(names.items()))}, indent=1, ensure_ascii=False)
    Path(folder, "slate.json").write_text(text + "\n", encoding="utf-8", newline="\n")


def fetch(raw: Path) -> str:
    """Download the day's three files. The job can go on without an injury list, and not without the other two."""
    names, note = sources.files(config.SEASON), ""
    for k in ("box", "schedule"):
        sources.download(names[k], raw)
    try:
        sources.download(names["injuries"], raw)
    except OSError as e:                                               # urllib's errors are OSErrors too
        (Path(raw) / Path(names["injuries"]).name).unlink(missing_ok=True)
        note = f"injury file didn't download ({type(e).__name__})"
    return note
