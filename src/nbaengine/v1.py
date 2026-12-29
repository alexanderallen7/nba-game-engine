"""Version 1: box score ratings, Elo and rest.

`replay` walks through history and writes down what was known before each game. `walk` forecasts each season with a
model fit on the seasons before it. `freeze` fits the model the live job uses and saves it with the ratings as they
stood when this season began.
"""
from __future__ import annotations

import hashlib
import itertools
import json
from pathlib import Path

import numpy as np
import pandas as pd

from . import config
from .book import PRIOR, TEAM_MINUTES, Book, Game, games_in
from .sources import STATS, list_for

KINDS = ("played", "last", "list")
TEAM = ["elo", "rest_h", "rest_a", "b2b_h", "b2b_a"]
WIN_C, RIDGE = 0.05, 300.0
STAT_COUNT = len(STATS)
VERSION = "1.0"


def diff(kind: str) -> list[str]:
    return [f"{kind}_{s}" for s in STATS]


def both(kind: str) -> list[str]:
    return [f"{kind}_sum_{s}" for s in STATS]


COLUMNS = ["game_id", "season", "day", "season_type", "home_id", "away_id", "home", "away", "home_score", "away_score", "list_day", *TEAM,
           *(c for k in KINDS for c in diff(k)), *(c for k in KINDS for c in both(k))]


def before(book: Book, game: Game, lists: dict | None, max_age: int, drop_moved: bool) -> list:
    """One row: everything known before a game, with three versions of the lineup."""
    list_day, out = list_for(lists, str(game.day), max_age) if lists else (None, None)
    sides = []
    for team, (ids, minutes, _) in ((game.home, game.home_box), (game.away, game.away_box)):
        last = book.last_lineup(team)
        v_last = book.side(last).stats if last else PRIOR * TEAM_MINUTES
        here = book.available(team, out or set(), drop_moved)
        v_list = book.side(here).stats if len(here) >= 5 else v_last
        sides.append(((book.side([int(p) for p in ids[minutes > 0]]).stats, v_last, v_list), book.rest(team, game.day)))
    (h, rest_h), (a, rest_a) = sides
    return [game.id, game.season, game.day, game.season_type, game.home, game.away, game.home_abbr, game.away_abbr, game.home_score, game.away_score,
            list_day, book.elo.get(game.home, 1500.0) - book.elo.get(game.away, 1500.0), rest_h, rest_a, int(rest_h == 1), int(rest_a == 1),
            *(x for i in range(3) for x in h[i] - a[i]), *(x for i in range(3) for x in h[i] + a[i])]


def replay(boxes, lists: dict | None = None, book: Book | None = None, max_age: int = 2, drop_moved: bool = True, teams=config.TEAMS) -> tuple[pd.DataFrame, Book]:
    """Walk through the days in order. Every game of a day is written down before any of that day's results are added, so
    an evening game never knows about an afternoon one."""
    book, rows = book or Book(), []
    for box in boxes:
        for _, today in itertools.groupby(games_in(box, teams=teams), key=lambda g: g.day):
            today = list(today)
            if today[0].season != book.season:
                book.new_season(today[0].season)
            rows += [before(book, game, lists, max_age, drop_moved) for game in today]
            for game in today:
                book.add(game)
    t = pd.DataFrame(rows, columns=COLUMNS)
    return t.assign(day=pd.to_datetime(t.day), win=(t.home_score > t.away_score).astype(int), margin=t.home_score - t.away_score, total=t.home_score + t.away_score), book


# ------------------------------------------------------------------------------------------- fitting
def _fit(x: np.ndarray, y: np.ndarray, how: str) -> dict:
    from sklearn.linear_model import LogisticRegression, Ridge
    mu, sd = x.mean(0), x.std(0, ddof=1)
    sd = np.where(sd > 0, sd, 1.0)
    m = LogisticRegression(C=WIN_C, max_iter=500) if how == "win" else Ridge(alpha=RIDGE)
    m.fit((x - mu) / sd, y)
    return {"mean": mu.tolist(), "sd": sd.tolist(), "coef": np.ravel(m.coef_).tolist(), "intercept": float(np.ravel(m.intercept_)[0])}


def apply(m: dict, x: np.ndarray, how: str) -> np.ndarray:
    """A saved model in plain numpy, so the live job doesn't need scikit-learn."""
    y = ((np.asarray(x, float) - np.array(m["mean"])) / np.array(m["sd"])) @ np.array(m["coef"]) + m["intercept"]
    return 1 / (1 + np.exp(-y)) if how == "win" else y


# What each forecast learns from, and what it is then given.
FORECASTS = {"elo": (TEAM, TEAM), "last": (TEAM + diff("last"),) * 2, "played": (TEAM + diff("played"),) * 2, "list": (TEAM + diff("played"), TEAM + diff("list"))}


def fit_one(games: pd.DataFrame, columns: list[str]) -> dict:
    x = games[columns].to_numpy(float)
    return {"win": _fit(x, games.win.to_numpy(), "win"), "margin": _fit(x, games.margin.to_numpy(float), "margin")}


def walk(games: pd.DataFrame, seasons=range(config.FIRST_SCORED, config.SEASON + 1), names=tuple(FORECASTS), forecasts: dict | None = None) -> pd.DataFrame:
    """Forecast each season with a model fit on the seasons before it."""
    games, fits = games.copy(), {}
    for season in seasons:
        train, test = games[(games.season < season) & (games.season > config.FIRST_SEASON)], games.season == season
        if not test.any():
            continue
        for name in names:
            learn, use = (forecasts or FORECASTS)[name]
            key = (season, tuple(learn))
            m = fits.setdefault(key, None) or fit_one(train, learn)
            fits[key] = m
            x = games.loc[test, use].to_numpy(float)
            games.loc[test, f"p_{name}"], games.loc[test, f"m_{name}"] = apply(m["win"], x, "win"), apply(m["margin"], x, "margin")
    return games


# ------------------------------------------------------------------------------------------- the total
HALF_LIVES = (100, 200, 400, 800)
HALF_LIFE = 100                                  # had the lowest average miss on the settings seasons
TOTAL_REST = ["rest_sum", "b2b_sum"]


class Level:
    """The league's recent average, giving half weight to a game a set number of games back. Games on one day are
    added together after the last of them, so none of them sees another."""

    def __init__(self, half_life: float, weight: float = 0.0, sums=0.0):
        self.keep, self.weight, self.sums = 0.5 ** (1 / half_life), weight, sums

    def now(self):
        return self.sums / self.weight if self.weight > 0 else None

    def add(self, values: np.ndarray) -> None:
        for v in values:
            self.weight, self.sums = self.weight * self.keep + 1, self.sums * self.keep + v


def level_columns(kind: str) -> list[str]:
    return ["total", *both(kind)]


def add_levels(games: pd.DataFrame, half_life: float) -> tuple[pd.DataFrame, Level]:
    """The recent average total before each day, and each lineup kind's sums measured from the recent average of
    what the teams that played added up to."""
    games = games.assign(rest_sum=games.rest_h + games.rest_a, b2b_sum=games.b2b_h + games.b2b_a)
    level = Level(half_life)
    seen = games[level_columns("played")].to_numpy(float)
    day = games.day.to_numpy()
    cut = np.r_[0, np.flatnonzero(day[1:] != day[:-1]) + 1, len(day)]
    before_ = np.full(seen.shape, np.nan)
    for a, b in itertools.pairwise(cut):
        if level.weight > 0:
            before_[a:b] = level.now()
        level.add(seen[a:b])
    new = {"level": before_[:, 0]}
    for k in KINDS:
        off = games[both(k)].to_numpy(float) - before_[:, 1:]
        new.update({f"{c}_off": off[:, i] for i, c in enumerate(both(k))})
    return games.assign(**new), level


def total_inputs(kind: str) -> list[str]:
    return [f"{c}_off" for c in both(kind)] + TOTAL_REST


def fit_total(games: pd.DataFrame, kind: str) -> dict:
    known = games[games.level.notna()]
    return _fit(known[total_inputs(kind)].to_numpy(float), (known.total - known.level).to_numpy(float), "margin")


def walk_total(games: pd.DataFrame, seasons=range(config.FIRST_SCORED, config.SEASON + 1)) -> pd.DataFrame:
    games = games.copy()
    for season in seasons:
        train, test = games[(games.season < season) & (games.season > config.FIRST_SEASON)], games.season == season
        if not test.any():
            continue
        fits = {k: fit_total(train, k) for k in ("last", "played")}
        for name, (learn, use) in {"last": ("last", "last"), "played": ("played", "played"), "list": ("played", "list")}.items():
            games.loc[test, f"t_{name}"] = games.loc[test, "level"] + apply(fits[learn], games.loc[test, total_inputs(use)].to_numpy(float), "margin")
    return games


# ------------------------------------------------------------------------------------------- the frozen model
def freeze(games: pd.DataFrame, half_life: int = HALF_LIFE, season: int = config.SEASON) -> dict:
    """The model for a season, fit on every season before it, along with the league's recent averages at its start."""
    train = games[(games.season < season) & (games.season > config.FIRST_SEASON)]
    earlier, level = add_levels(games[games.season < season], half_life)
    earlier = earlier[earlier.season > config.FIRST_SEASON]
    return {"version": VERSION, "season": season, "fit_on": [int(train.season.min()), int(train.season.max())], "games": len(train), "half_life": half_life,
            "elo": fit_one(train, TEAM), **{k: {**fit_one(train, TEAM + diff(k)), "total": fit_total(earlier, k)} for k in ("last", "played")},
            "level": {"weight": level.weight, "sums": list(level.sums)}}


def save_model(model: dict, book: Book, folder: Path = config.MODELS) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    start = {"elo": {str(k): v for k, v in sorted(book.elo.items())}, "last_day": {str(k): str(v) for k, v in sorted(book.last_day.items())}}
    (folder / f"v{model['version']}_{model['season']}.json").write_text(json.dumps({**model, "start": start}, indent=1) + "\n", encoding="utf-8", newline="\n")
    book.save_players().to_parquet(folder / f"v{model['version']}_{model['season']}_players.parquet", index=False)


def load_model(folder: Path = config.MODELS, version: str = VERSION, season: int = config.SEASON) -> tuple[dict, Book]:
    """The frozen model, and the ratings as they stood after the last game of the season before."""
    files = folder / f"v{version}_{season}.json", folder / f"v{version}_{season}_players.parquet"
    model, players = json.loads(files[0].read_text(encoding="utf-8")), pd.read_parquet(files[1])
    model["sha256"] = hashlib.sha256(files[0].read_text(encoding="utf-8").encode() + files[1].read_bytes()).hexdigest()
    return model, Book.from_saved(players, model["start"]["elo"], model["start"]["last_day"], season - 1)
