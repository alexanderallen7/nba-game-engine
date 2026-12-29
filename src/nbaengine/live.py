"""The scheduled job: read the day's files, forecast the games that haven't started, and grade the ones that have ended."""
from __future__ import annotations

import copy
import datetime as dt
import json
import os
from pathlib import Path
from typing import NamedTuple

import numpy as np
import pandas as pd

from . import config, first_model, floor, lines, oncourt, sources, v2, v3, worth
from . import simulate as sim
from .book import ELO_START, PRIOR, RECENT, TEAM_MINUTES, Book, games_in
from .ledger import CUTOFF, Ledger, stamp
from .minutes import Habits, expect

FORECAST_TYPES = (config.REGULAR, config.PLAYOFF, config.PLAY_IN)
SHOWN_MINUTES = 3                                # the page leaves out players expected for less
SHOWN_OUT = 10.0                                 # a player listed out is named when he usually plays this many minutes
RATED_MINUTES = 15                               # the players page has everyone expected for at least this many
INSIDE = 80                                      # the published ranges hold this share of the simulated games


class State(NamedTuple):
    """Everything known on the morning of a day."""
    model: dict
    book: Book
    habits: Habits
    level: np.ndarray            # the league's recent average total, then the 14 summed stats
    pace: v3.Pace
    now: oncourt.Now             # the on-court ratings
    names: dict[int, str]
    results_through: str         # the latest day with box scores
    seen: set[int]               # games whose box scores are in


def weeks(first: str, day: str) -> list[str]:
    """The season's first day, every seventh day after it, and today."""
    a, b = dt.date.fromisoformat(first), dt.date.fromisoformat(day)
    return [str(a + dt.timedelta(days=i)) for i in range(0, max((b - a).days, 0), 7)] + [day]


def state_on(day: str, box: pd.DataFrame, plays: tuple | None, model: dict) -> State:
    """The frozen ratings, moved on through this season's games before a day. Nothing from the day itself gets in. `plays` is
    what the season's play-by-play gave (`floor.season`)."""
    box = box[box.day < pd.Timestamp(day)]
    book, habits = v3.fresh(model)
    book.new_season(model["season"])
    habits.new_season()
    start = copy.deepcopy(book)
    games, rows, book, habits = v2.gather([box], None, book, habits)
    a = v2.lineup(rows, "played")
    sums = v2.summed(rows, a, expect(model["minutes"]["played"], a.x, a.side)[1], 2 * len(games)) if len(games) else np.empty((0, len(sources.STATS)))
    level, pace = v3.v1.Level(v3.v1.HALF_LIFE, model["level"]["weight"], np.array(model["level"]["sums"])), v3.Pace.from_saved(model["pace"])
    for i, j in v3.by_day(games) if len(games) else ():
        level.add(np.column_stack([games.total.to_numpy(float)[i:j], sums[2 * i:2 * j:2] + sums[2 * i + 1:2 * j:2]]))
    stints = model["stints"]
    if plays is not None and len(games):
        v3.add_pace(games.merge(plays[2][["game_id", "poss"]], on="game_id", how="left"), pace)
        stints = pd.concat([stints, v3.dated(plays[0], games)[stints.columns]], ignore_index=True)
    sheets = {p for t in config.TEAMS for p in habits.around(book, t)}
    dates = weeks(str(games.day.min())[:10] if len(games) else day, day)
    now = oncourt.track(stints, start, list(games_in(box, teams=config.TEAMS)), np.array(model["oncourt"]), dates, model["season"], sheets)
    names = dict(zip(box.athlete_id.astype(int), box.athlete_display_name))
    return State(model, book, habits, level.now(), pace, now, names, str(box.day.max())[:10] if len(box) else "", set(box.game_id.astype(int)))


def last_played(schedule: pd.DataFrame, day: str) -> dict[int, np.datetime64]:
    """Each team's latest game before a day by the schedule, for when last night's box scores aren't in yet."""
    past = schedule[(schedule.day < day) & ~schedule.off]
    both = pd.concat([past[["home_id", "day"]].set_axis(["team", "day"], axis=1), past[["away_id", "day"]].set_axis(["team", "day"], axis=1)])
    return {int(t): np.datetime64(d) for t, d in both.groupby("team").day.max().items()}


def lineup_of(state: State, players: np.ndarray, minutes: np.ndarray, chance: np.ndarray, out: list[tuple[str, str]]) -> dict:
    """Each player's expected minutes, and the chance he gets in, most minutes first."""
    who = sorted(zip(players.tolist(), minutes, chance), key=lambda x: (-x[1], x[0]))
    return {"playing": [[p, state.names.get(p, str(p)), round(float(m), 1), round(float(c), 2)] for p, m, c in who], "out": [list(x) for x in out]}


def sheet_of(state: State, us: int, them: int, home: bool, rest: int, playoffs: bool, day: np.datetime64, news: tuple) -> worth.Team:
    """One team's sheet. Without a list, or with fewer than five players left on one, its lineup is the team's last box score."""
    sheet = v2.Sheet()
    sheet.add(state.book, state.habits, us, them, home, rest, playoffs, day, news)
    rows = sheet.rows()
    at = np.searchsorted(state.now.ids, rows.player)
    rates = np.hstack([rows.rates, (state.now.ratings[at] / 48).astype(np.float32)])
    told = rows.kinds["list"].sum() >= 5
    every = np.arange(len(rows.player))
    return worth.Team(v2.team_row(state.book, state.habits, us, them, home, rest, playoffs), rows.base, rates, v2.times(rows, every, state.model["listed"]) if told else np.ones(len(every)),
                      rows.kinds["list" if told else "last"], "told" if told else "last", rows.player)


def sums_of(team: worth.Team, minutes: np.ndarray) -> np.ndarray:
    """The team's 16 numbers over its expected minutes. A team nobody is known on gets the league average."""
    return minutes @ team.rates if team.playing.any() else np.r_[PRIOR * TEAM_MINUTES, 0, 0]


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


def forecast(state: State, game, day: str, rest_from: dict, injuries: pd.DataFrame | None, news: tuple) -> tuple[dict, dict]:
    """One game's forecast, from the ratings on the morning of the day and the injury list. Also returns what the player page
    needs to work the game out again without somebody."""
    b, model, date, sides, list_day = state.book, state.model, np.datetime64(day), [], news[0]
    kind = "list" if list_day else "last"
    home, away = int(game.home_id), int(game.away_id)
    for us, them in ((home, away), (away, home)):
        rest = b.rest(us, date, rest_from.get(us))
        team = sheet_of(state, us, them, us == home, rest, game.season_type == config.PLAYOFF, date, news)
        chance, minutes = worth.minutes_of(team, team.playing, team.times, model)
        on = team.playing
        out = outs(state, injuries, list_day, us)
        sides.append((sums_of(team, minutes), rest, lineup_of(state, team.players[on], minutes[on], chance[on], out), team))
    (h, rest_h, lineup_h, team_h), (a, rest_a, lineup_a, team_a) = sides
    team_inputs = np.array([b.elo.get(home, ELO_START) - b.elo.get(away, ELO_START), rest_h, rest_a, int(rest_h == 1), int(rest_a == 1)], float)
    pace = np.array([state.pace.now(), state.pace.team(home), state.pace.team(away)])
    part, known = model[kind], team_h.playing.any() and team_a.playing.any()
    margin, total, poss = v3.means(part, model["elo"], team_inputs, h, a, state.level, pace, known)
    home_points, away_points = sim.play(margin, total, poss, part["spread"], model["endings"])
    ends = [(100 - INSIDE) / 2, (100 + INSIDE) / 2]
    margins, totals = np.percentile(home_points - away_points, ends), np.percentile(home_points + away_points, ends)
    p = float((home_points > away_points).mean())
    made = {"version": model["version"], "model": model["sha256"][:12], "game_id": int(game.game_id), "date": day, "tip": stamp(game.tip.to_pydatetime()),
            "away": game.away_abbreviation, "home": game.home_abbreviation, "p_home": f"{p:.4f}", "margin": f"{margin + 0.0:.2f}", "total": f"{total:.2f}",
            "margin_low": f"{margins[0]:.0f}", "margin_high": f"{margins[1]:.0f}", "total_low": f"{totals[0]:.0f}", "total_high": f"{totals[1]:.0f}",
            "p_home_elo": f"{float(v3.v1.apply(model['elo']['win'], team_inputs, 'win')):.4f}", "margin_elo": f"{float(v3.v1.apply(model['elo']['margin'], team_inputs, 'margin')) + 0.0:.2f}",
            "lineup_from": kind, "list_day": list_day or "", "results_through": state.results_through, "lineup": {"home": lineup_h, "away": lineup_a}}
    game_ = {"game_id": int(game.game_id), "tip": made["tip"], "home": made["home"], "away": made["away"], "kind": kind, "p_home": p, "margin": margin, "team": tidy(team_inputs, 3), "level": tidy(state.level, 4), "pace": tidy(pace, 4),
             "sides": [side_data(state, t, x) for t, x in ((team_h, lineup_h), (team_a, lineup_a))]} if known else {}
    return made, game_


def tidy(v, digits: int) -> list[float]:
    return [round(float(x), digits) for x in v]


def side_data(state: State, team: worth.Team, lineup: dict) -> dict:
    """One side of a game for the player page: everyone on its sheet, with what the minutes model and the game model read."""
    why = {name: reason for name, reason in lineup["out"]}
    names = [state.names.get(int(p), str(p)) for p in team.players]
    return {"fit": team.fit, "about": tidy(team.about, 4), "players": [
        {"id": int(p), "name": n, "in": bool(on), "times": round(float(t), 4), "out": "" if on else why.get(n, "Not in the lineup"), "base": tidy(b, 3), "rates": [float(f"{x:.5g}") for x in r]}
        for p, n, on, t, b, r in zip(team.players, names, team.playing, team.times, team.base, team.rates)]}


def rated(state: State, day: str, news: tuple, injuries: pd.DataFrame | None, teams: dict[int, str]) -> dict:
    """Everyone with a real part on his team: his ratings, what the team loses without him in an even game, and how his rating has
    moved this season. A player listed out is measured as if he came back."""
    model, now, out, date = state.model, state.now, [], np.datetime64(day)
    b, n = worth.weights(model["list"]), len(now.ids)
    status = {}
    if injuries is not None and news[0]:
        i = injuries[injuries.day == news[0]]
        status = dict(zip(i.athlete_id.astype(int), i.status))
    for t in config.TEAMS:
        team = sheet_of(state, t, -1, True, 2, False, date, news)
        if not team.playing.any():
            continue
        at = np.searchsorted(now.ids, team.players)
        seen = np.array([state.book.players[int(p)][0] if int(p) in state.book.players else 0.0 for p in team.players])
        both = np.r_[at, at + n]
        cover = now.cover[np.ix_(both, both)]
        for k, p in enumerate(team.players.tolist()):
            if team.base[k, 0] < RATED_MINUTES / 2:
                continue
            _, with_him = worth.change(team, model, back=[k])
            if with_him[k] < RATED_MINUTES:
                continue
            _, without = worth.change(team, model, out=[k])
            delta = with_him - without
            sd = [float(np.sqrt(v)) for v in (now.cover[at[k], at[k]], now.cover[at[k] + n, at[k] + n], now.cover[at[k], at[k]] + now.cover[at[k] + n, at[k] + n] + 2 * now.cover[at[k], at[k] + n])]
            value, wide = float(delta @ team.rates @ b), worth.spread_of(delta, team.rates, seen, cover, model)
            o, d = now.ratings[at[k]]
            out.append({"id": p, "name": state.names.get(p, str(p)), "team": teams[t], "status": status.get(p, ""), "minutes": round(float(with_him[k]), 1), "offense": round(float(o), 2), "defense": round(float(d), 2), "net": round(float(o + d), 2),
                        "net_low": round(float(o + d) - worth.RANGE * sd[2], 2), "net_high": round(float(o + d) + worth.RANGE * sd[2], 2), "worth": round(value, 2), "worth_low": round(value - worth.RANGE * wide, 2), "worth_high": round(value + worth.RANGE * wide, 2),
                        "path": [round(float(r[at[k]].sum()), 1) for _, r in now.path] + [round(float(o + d), 1)]})
    out.sort(key=lambda r: (-r["worth"], r["id"]))
    return {"date": day, "results_through": state.results_through, "list_day": news[0] or "", "dates": [d for d, _ in now.path] + [day], "players": out}


def for_browser(model: dict) -> dict:
    """The parts of the model the player page needs, small enough to send."""
    digits = lambda m: {k: [float(f"{x:.8g}") for x in v] if isinstance(v, list) else v for k, v in m.items()}
    part = lambda m: {**{k: digits(m[k]) for k in ("win", "margin", "total", "pace")}, "sd": m["sd"], "lean": m["lean"], "by_two": m["by_two"], "curve": np.round(m["curve"], 4).tolist()}
    fit = lambda m: {"mean": digits(m)["mean"], "sd": digits(m)["sd"], "minutes": digits(m["minutes"]), **({"chance": digits(m["chance"])} if "chance" in m else {})}
    return {"version": model["version"], "last": part(model["last"]), "list": part(model["list"]), "minutes": {k: fit(model["minutes"][k]) for k in ("told", "last")}, "most": model["listed"]["most"],
            "grid": [sim.MARGINS.tolist(), sim.TOTALS.tolist(), sim.POSSESSIONS.tolist()]}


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


class Work(NamedTuple):
    made: list[dict]             # the forecasts
    late: int                    # games it's too late for
    list_day: str | None
    waiting: int                 # recent games with no box score yet
    state: State
    games: list[dict]            # for the player page
    players: dict


def work_out(day: str, now: dt.datetime, box: pd.DataFrame, schedule: pd.DataFrame, injuries: pd.DataFrame | None, plays: tuple | None, model: dict, players: bool = True) -> Work:
    """The day's forecasts, without storing anything."""
    state = state_on(day, box, plays, model)
    if injuries is not None:
        injuries = sources.known_by(injuries, day, now)
    news = sources.News(injuries).on(day)
    rest_from = last_played(schedule, day)
    near = str(np.datetime64(day) - 3)
    waiting = schedule[(schedule.day < day) & (schedule.day >= near) & ~schedule.off & schedule.season_type.isin((config.REGULAR, config.PLAYOFF)) & ~schedule.game_id.isin(state.seen)]
    games = slate(schedule, day)
    open_ = games[games.tip >= pd.Timestamp(now + CUTOFF)]
    done = [forecast(state, g, day, rest_from, injuries, news) for g in open_.itertuples()]
    teams = {int(k): v for k, v in zip(schedule.home_id, schedule.home_abbreviation)}
    return Work([{**f, "results_missing": len(waiting)} for f, _ in done], len(games) - len(open_), news[0], len(waiting), state, [g for _, g in done if g], rated(state, day, news, injuries, teams) if players else {})


def run(now: dt.datetime, raw: Path, folder: Path = config.LIVE, models: Path = config.MODELS, note: str = "") -> dict:
    """One run of the job, on files already downloaded. Returns the line it wrote in the run log."""
    book_ = Ledger(folder)
    book_.verify()
    day = now.astimezone(config.EASTERN).strftime("%Y-%m-%d")
    paths = {k: Path(raw) / Path(v).name for k, v in sources.files(config.SEASON).items()}
    box, schedule = sources.read_box(paths["box"]), sources.read_schedule(paths["schedule"])
    notes = [note] if note else []
    model = v3.load_model(models)
    injuries = optional(paths["injuries"], "injury file", lambda: sources.read_injuries(paths["injuries"]), notes)
    plays = optional(paths["plays"], "play-by-play file", lambda: floor.season(config.SEASON, raw, model["career"]), notes)
    w = work_out(day, now, box, schedule, injuries, plays, model)
    made = w.made
    if plays is None:                                                  # last season's on-court ratings are better than no forecast, and worse than one already up
        made = [f for f in made if book_.latest(f["game_id"], day) is None]
    book_.begin(now)
    added, same = book_.publish(now, made)
    ends, odd = finals(schedule, box, now)
    notes += odd
    results = book_.add_results(now, ends)
    if plays is not None and any((r["game_id"], r["date"]) not in book_.yardsticks for r in book_.results):
        notes += extra("the closing spreads", lambda: book_.add_yardsticks(now, first_model.yardsticks(raw, lines.from_plays(paths["plays"]), models)))
    if plays is not None:
        notes += extra("the player pages", lambda: write_players(folder, day, w, model))
    row = {"run_at": stamp(now), "run_id": os.environ.get("GITHUB_RUN_ID", ""), "commit": os.environ.get("NBAENGINE_COMMIT", "")[:12], "date": day, "games": len(w.made) + w.late, "added": added,
           "unchanged": same, "too_late": w.late, "list_day": w.list_day or "", "results_through": w.state.results_through, "results_missing": w.waiting, "results_added": results,
           **{f"{k}_sha256": sources.sha256(p)[:16] if p.exists() else "" for k, p in paths.items()}, "note": "; ".join(notes)}
    book_.add_run(row)
    write_slate(folder, schedule, day, now, book_)
    book_.verify()
    return row


def optional(path: Path, what: str, read, notes: list[str]):
    """A file the job can do without. A missing one, or one whose layout has changed, costs a note and not the day's forecasts."""
    if not path.exists():
        notes.append(f"no {what}")
        return None
    try:
        return read()
    except Exception as e:  # noqa: BLE001
        notes.append(f"the {what} couldn't be read ({type(e).__name__})")
        return None


def extra(what: str, do) -> list[str]:
    """Something the run can finish without. The forecasts are already stored, and a crash here would keep them from being saved."""
    try:
        do()
    except Exception as e:  # noqa: BLE001                             # whatever it is, the note says so and the next run tries again
        return [f"{what} didn't work ({type(e).__name__}: {str(e).splitlines()[0][:80] if str(e) else ''})"]
    return []


def write_players(folder: Path, day: str, w: Work, model: dict) -> None:
    """What the two player pages read. A game that has started keeps the numbers it had before tip, and a day without games
    leaves the last day's up."""
    path = Path(folder, "tonight.json")
    old = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {"date": "", "games": []}
    games = {g["game_id"]: g for g in (old["games"] if old["date"] == day else [])} | {g["game_id"]: g for g in w.games}
    if games or not old["games"]:
        data = {"date": day, "games": sorted(games.values(), key=lambda g: (g["tip"], g["game_id"])), "model": for_browser(model)}
        path.write_text(json.dumps(data, separators=(",", ":"), ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    rows = ",\n".join(json.dumps(p, separators=(",", ":"), ensure_ascii=False) for p in w.players["players"])
    top = json.dumps({k: v for k, v in w.players.items() if k != "players"}, separators=(",", ":"))
    Path(folder, "players.json").write_text(f'{top[:-1]},"players":[\n{rows}\n]}}\n', encoding="utf-8", newline="\n")


def write_slate(folder: Path, schedule: pd.DataFrame, day: str, now: dt.datetime, book_: Ledger) -> None:
    """The day's games for the page, the next day with games, and forecasts for games that were called off or moved."""
    today = schedule[(schedule.day == day) & schedule.season_type.isin(FORECAST_TYPES)]
    later = schedule[(schedule.day > day) & schedule.season_type.isin(FORECAST_TYPES) & ~schedule.off]
    games = [{"game_id": int(g.game_id), "tip": stamp(g.tip.to_pydatetime()), "away": g.away_abbreviation, "home": g.home_abbreviation, "off": bool(g.off), "neutral": bool(g.neutral_site)} for g in today.itertuples()]
    nxt = {"date": later.day.min(), "games": int((later.day == later.day.min()).sum())} if len(later) else None
    names = {**dict(zip(schedule.home_abbreviation, schedule.home_display_name)), **dict(zip(schedule.away_abbreviation, schedule.away_display_name))}
    void = book_.void({str(g.game_id): None if g.off else g.day for g in schedule.itertuples()})
    text = json.dumps({"date": day, "updated_at": stamp(now), "games": games, "next": nxt, "void": void, "teams": dict(sorted(names.items()))}, indent=1, ensure_ascii=False)
    Path(folder, "slate.json").write_text(text + "\n", encoding="utf-8", newline="\n")


def fetch(raw: Path) -> str:
    """Download the day's files. The job can go on without an injury list or the play-by-play, and not without the other two."""
    names, notes = sources.files(config.SEASON), []
    for k in ("box", "schedule"):
        sources.download(names[k], raw)
    for k, what in (("injuries", "injury file"), ("plays", "play-by-play file")):
        try:
            sources.download(names[k], raw)
        except OSError as e:                                           # urllib's errors are OSErrors too
            (Path(raw) / Path(names[k]).name).unlink(missing_ok=True)
            notes.append(f"{what} didn't download ({type(e).__name__})")
    return "; ".join(notes)
