"""Version 2: version 1 with a minutes model.

`gather` walks through the games a day at a time and writes down everyone who might play, with what was known about him.
`lineups` turns that into each team's summed stats for one kind of lineup. The game models are version 1's.
"""
from __future__ import annotations

import copy
import hashlib
import itertools
import json
from pathlib import Path
from typing import NamedTuple

import numpy as np
import pandas as pd

from . import config, v1
from .book import ELO_START, PRIOR, PRIOR_MINUTES, TEAM_MINUTES, Book, games_in, share_minutes
from .minutes import BASE, SAVED, TEAM_ROW, Habits, expect, fit, inputs, settle, team_row
from .sources import DOUBTFUL, OUT_STATUSES, STATS, News

VERSION = "2.0"
SURE = 0.98
TOLD_FROM = 2013                                 # the first season whose files say why a player sat
KINDS = ("last", "told", "played", "list")
FORECASTS = {**v1.FORECASTS, "told": (v1.TEAM + v1.diff("played"), v1.TEAM + v1.diff("told"))}
GAMES = ["game_id", "season", "day", "season_type", "home_id", "away_id", "home", "away", "home_score", "away_score", "list_day", *v1.TEAM]


class Rows(NamedTuple):
    """Everyone who might play, one row a player a game. Sides are numbered in order: home, away, home, away."""
    base: np.ndarray
    team: np.ndarray
    rates: np.ndarray
    side: np.ndarray
    player: np.ndarray
    minutes: np.ndarray          # what he then played
    kinds: dict[str, np.ndarray]             # which lineups he belongs to
    known: np.ndarray            # on the sheet before the game
    doubtful: np.ndarray         # listed day-to-day
    unseen: np.ndarray           # wasn't in the last box score, and not on a list in two weeks


class Case(NamedTuple):
    """One player going into one game."""
    player: int
    base: list[float]
    rate: np.ndarray
    last: bool                   # in the team's last box score
    known: bool                  # on the sheet before the game
    out: bool
    doubtful: bool
    unseen: bool


def rate(book: Book, p: int) -> np.ndarray:
    s = book.players.get(p)
    return PRIOR if s is None else (s[1] + PRIOR * PRIOR_MINUTES) / (s[0] + PRIOR_MINUTES)


def cases(book: Book, habits: Habits, team: int, day: np.datetime64, status: dict[int, str], lately: set[int], also=()) -> list[Case]:
    """Everyone on a team's sheet before a game. `also` adds players history knows were there and the sheet didn't."""
    sheet, listed = set(habits.around(book, team)), habits.listed.get(team, {})
    return [Case(p, habits.row(book, team, p, day), rate(book, p), p in listed and p in sheet, p in sheet, status.get(p) in OUT_STATUSES, status.get(p) == DOUBTFUL, p not in listed and p not in lately)
            for p in sorted(sheet | set(also))]


class Sheet:
    """Rows as they are collected, a side at a time. History and the live job both fill one."""

    def __init__(self):
        self.columns: list[list] = [[] for _ in range(7)]
        self.sides = 0

    def add(self, book: Book, habits: Habits, us: int, them: int, home: bool, rest: int, playoffs: bool, day: np.datetime64, news: tuple, there: dict[int, float] | None = None, told: bool = False) -> None:
        """`there` is what history knows happened: everyone who could have played, and his minutes."""
        list_day, status, lately = news
        there, about = there or {}, team_row(book, habits, us, them, home, rest, playoffs)
        for c in cases(book, habits, us, day, status, lately, there):
            m = there.get(c.player, 0.0)
            flags = (c.last, c.player in there and told, m > 0, c.known and not c.out and list_day is not None, c.known, c.doubtful, c.unseen)
            for column, value in zip(self.columns, (c.base, about, c.rate, self.sides, c.player, m, flags)):
                column.append(value)
        self.sides += 1

    def rows(self) -> Rows:
        base, team, rates, side, player, minutes, flags = self.columns
        f = np.array(flags, bool).reshape(-1, len(KINDS) + 3)
        return Rows(np.array(base, np.float32).reshape(-1, len(BASE)), np.array(team, np.float32).reshape(-1, len(TEAM_ROW)), np.array(rates, np.float32).reshape(-1, len(STATS)),
                    np.array(side, int), np.array(player, np.int64), np.array(minutes, float), dict(zip(KINDS, f.T)), *f.T[len(KINDS):])


def gather(boxes, injuries: pd.DataFrame | None = None, book: Book | None = None, habits: Habits | None = None, teams=config.TEAMS, starts: dict | None = None) -> tuple[pd.DataFrame, Rows, Book, Habits]:
    """Every game of a day is written down before any of that day's results are added. `starts` collects the ratings as they
    stood when each season began."""
    book, habits, news, games, sheet = book or Book(), habits or Habits(), News(injuries), [], Sheet()
    for box in boxes:
        for _, today in itertools.groupby(games_in(box, teams=teams), key=lambda g: g.day):
            today = list(today)
            if today[0].season != book.season:
                if starts is not None:
                    starts[today[0].season] = copy.deepcopy(book)
                book.new_season(today[0].season)
                habits.new_season()
            known = news.on(str(today[0].day))
            for g in today:
                rest = [book.rest(t, g.day) for t in (g.home, g.away)]
                for us, them, home, (ids, minutes, _), more, r in ((g.home, g.away, True, g.home_box, g.home_more, rest[0]), (g.away, g.home, False, g.away_box, g.away_more, rest[1])):
                    there = {int(p): float(m) for p, m, ready in zip(ids, minutes, more[2]) if ready}
                    sheet.add(book, habits, us, them, home, r, g.season_type == config.PLAYOFF, g.day, known, there, g.season >= TOLD_FROM)
                games.append((g.id, g.season, g.day, g.season_type, g.home, g.away, g.home_abbr, g.away_abbr, g.home_score, g.away_score, known[0],
                              book.elo.get(g.home, ELO_START) - book.elo.get(g.away, ELO_START), *rest, int(rest[0] == 1), int(rest[1] == 1)))
            for g in today:
                book.add(g)
                habits.add(g)
    t = pd.DataFrame(games, columns=GAMES)
    t = t.assign(day=pd.to_datetime(t.day), win=(t.home_score > t.away_score).astype(int), margin=t.home_score - t.away_score, total=t.home_score + t.away_score)
    return t, sheet.rows(), book, habits


# ------------------------------------------------------------------------------------------- minutes
class Lineup(NamedTuple):
    """One kind of lineup over many games."""
    at: np.ndarray               # which rows
    side: np.ndarray             # the side each belongs to, numbered from zero without gaps
    sides: np.ndarray            # those sides' numbers in `Rows`
    x: np.ndarray


def lineup(rows: Rows, kind: str, keep: np.ndarray | None = None) -> Lineup:
    at = np.flatnonzero(rows.kinds[kind] if keep is None else rows.kinds[kind] & keep)
    sides, side = np.unique(rows.side[at], return_inverse=True)
    return Lineup(at, side, sides, inputs(rows.base[at], rows.team[at], side))


def with_list(rows: Rows, a: Lineup, told: dict, listed: dict) -> tuple[np.ndarray, np.ndarray]:
    """Chances and expected minutes for lineups that come from an injury list."""
    return expect(told, a.x, a.side, times(rows, a.at, listed), listed["most"])


def times(rows: Rows, at: np.ndarray, listed: dict) -> np.ndarray:
    """What the chance is multiplied by: 1, except for the two situations only a list reveals."""
    return np.where(rows.doubtful[at], listed["doubtful"], np.where(rows.unseen[at], listed["unseen"], 1.0))


def fit_listed(rows: Rows, told: dict, sides: np.ndarray) -> dict:
    """Three numbers from games with a list. For each of the two situations, how often such players got in over how often the
    model said they would. Then the most anyone's chance can be: how often the players given more than SURE got in, since
    the older seasons can't show a late scratch. `sides` says which team-games may be used."""
    a = lineup(rows, "list", sides[rows.side])
    chance, _ = expect(told, a.x, a.side)
    on, doubtful = rows.minutes[a.at] > 0, rows.doubtful[a.at]
    unseen = rows.unseen[a.at] & ~doubtful
    out = {"doubtful": float(on[doubtful].sum() / chance[doubtful].sum()), "doubtful_rows": int(doubtful.sum()), "unseen": float(on[unseen].sum() / chance[unseen].sum()), "unseen_rows": int(unseen.sum())}
    sure = chance * times(rows, a.at, out) > SURE
    return {**out, "most": float(on[sure].mean()), "most_rows": int(sure.sum())}


def summed(rows: Rows, a: Lineup, minutes: np.ndarray, sides: int) -> np.ndarray:
    """Each side's stats over its expected minutes. A side nobody is known on gets the league average."""
    wide = rows.rates.shape[1]
    out = np.tile(np.r_[PRIOR * TEAM_MINUTES, np.zeros(wide - len(STATS))], (sides, 1))
    for i in range(wide):
        out[a.sides, i] = np.bincount(a.side, minutes * rows.rates[a.at, i])
    return out


def fill(base: np.ndarray, new: np.ndarray, a: Lineup) -> np.ndarray:
    """The new sums where the lineup has at least five players, and the old ones everywhere else."""
    out, enough = base.copy(), a.sides[np.bincount(a.side) >= 5]
    out[enough] = new[enough]
    return out


def with_sums(games: pd.DataFrame, sums: dict[str, np.ndarray]) -> pd.DataFrame:
    new = {}
    for kind, v in sums.items():
        h, a = v[0::2], v[1::2]
        new.update({c: h[:, i] - a[:, i] for i, c in enumerate(v1.diff(kind))})
        new.update({c: h[:, i] + a[:, i] for i, c in enumerate(v1.both(kind))})
    return pd.concat([games, pd.DataFrame(new, index=games.index)], axis=1)


def walk_minutes(games: pd.DataFrame, rows: Rows, seasons, kinds=("last", "told", "played")) -> tuple[dict[str, np.ndarray], dict[str, tuple]]:
    """Expected minutes for each season from models fit on the seasons before it, or from usual minutes when there is no
    season before it. Returns each kind's sums and the expected minutes themselves."""
    season = np.repeat(games.season.to_numpy(), 2)
    sums, said = {}, {}
    for kind in kinds:
        a = lineup(rows, kind)
        s, played, minutes = season[rows.side[a.at]], rows.minutes[a.at], np.full(len(a.at), np.nan)
        for y in seasons:
            learn, use = s < y, s == y
            if use.any():
                part = np.unique(a.side[use], return_inverse=True)[1]
                minutes[use] = expect(fit(a.x[learn], played[learn]), a.x[use], part)[1] if learn.any() else settle(rows.base[a.at[use], 0].astype(float), part)
        sums[kind] = summed(rows, a, minutes, len(season))
        if kind == "told":
            sums[kind][season < TOLD_FROM] = np.nan
        said[kind] = (a, minutes)
    return sums, said


# ------------------------------------------------------------------------------------------- judging minutes
def on_the_wrong_player(rows: Rows, a: Lineup, minutes: np.ndarray, sides: int) -> np.ndarray:
    """For each side, half the sum of the differences between expected and actual minutes. Someone who played and wasn't in
    the lineup counts for all of his."""
    played = np.bincount(rows.side, rows.minutes, sides)[a.sides]
    here = rows.minutes[a.at]
    return (np.bincount(a.side, np.abs(minutes - here)) + played - np.bincount(a.side, here)) / 2


def old_minutes(rows: Rows, kind: str) -> tuple[Lineup, np.ndarray]:
    """Version 1's lineup and minutes, on the same rows: whoever played last game, or whoever played in the last five and
    is available."""
    in_five, missed = rows.base[:, BASE.index("played5")] > 0, rows.base[:, BASE.index("missed")]
    keep = rows.known & ((missed == 0) if kind == "last" else (in_five & rows.kinds[kind]))
    at = np.flatnonzero(keep)
    sides, side = np.unique(rows.side[at], return_inverse=True)
    a = Lineup(at, side, sides, np.empty((0, 0)))
    usual = rows.base[at, 0].astype(float)
    cut = np.flatnonzero(np.diff(side)) + 1
    return a, np.concatenate([share_minutes(u) for u in np.split(usual, cut)]) if len(at) else usual


# ------------------------------------------------------------------------------------------- the frozen model
def freeze(games: pd.DataFrame, rows: Rows, listed: dict, told: dict, season: int = config.SEASON) -> dict:
    """Version 1's game models on the new sums, and the three minutes models, all fit on the seasons before this one."""
    before = np.repeat(games.season.to_numpy(), 2)[rows.side] < season
    fits = {"told": told}
    for kind in ("last", "played"):
        a = lineup(rows, kind, before)
        fits[kind] = fit(a.x, rows.minutes[a.at])
    return {**v1.freeze(games, season=season), "version": VERSION, "minutes": fits, "listed": listed}


def save_model(model: dict, book: Book, habits: Habits, folder: Path = config.MODELS) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    start = {"elo": {str(k): v for k, v in sorted(book.elo.items())}, "last_day": {str(k): str(v) for k, v in sorted(book.last_day.items())}}
    (folder / f"v{model['version']}_{model['season']}.json").write_text(json.dumps({**model, "start": start}, indent=1) + "\n", encoding="utf-8", newline="\n")
    players = habits.save().rename(columns={c: f"habit_{c}" for c in SAVED}).merge(book.save_players(), on="athlete_id", how="left")
    players.to_parquet(folder / f"v{model['version']}_{model['season']}_players.parquet", index=False)


def load_model(folder: Path = config.MODELS, version: str = VERSION, season: int = config.SEASON) -> tuple[dict, Book, Habits]:
    """The frozen model, with the ratings and habits as they stood after the last game of the season before."""
    files = folder / f"v{version}_{season}.json", folder / f"v{version}_{season}_players.parquet"
    model, players = json.loads(files[0].read_text(encoding="utf-8")), pd.read_parquet(files[1])
    model["sha256"] = hashlib.sha256(files[0].read_text(encoding="utf-8").encode() + files[1].read_bytes()).hexdigest()
    rated = players[players.weight.notna()].reset_index(drop=True)
    return model, Book.from_saved(rated, model["start"]["elo"], model["start"]["last_day"], season - 1), Habits.from_saved(players.rename(columns={f"habit_{c}": c for c in SAVED}))
