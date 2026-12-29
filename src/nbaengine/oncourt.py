"""On-court ratings: what happens to the score while a player is on the floor, given who else is out there.

Each stretch with the same ten players gives two observations, one for each team's possessions. Every player gets an
offense and a defense rating in points per 100 possessions against an average player, both from one ridge regression.
Shooting luck is taken out first (see shooting.py). Without much evidence a rating stays near what his box scores say he should be, and it moves away as possessions add up.
Only this season's stretches and the three seasons before it are used, and old ones count for less.
"""
from __future__ import annotations

import os
from concurrent.futures import ProcessPoolExecutor
from typing import NamedTuple

import numpy as np
import pandas as pd

from . import config
from .book import PRIOR, PRIOR_MINUTES, Book, games_in
from .floor import FIVE
from .sources import STATS, read_box

HALF_LIFE, PULL, WINDOW = 400.0, 1000.0, 3       # days, possessions, earlier seasons
LOOSE = 1.0                                      # how lightly the league's level and the home edge are held
LEVELS = WINDOW + 1
BLOCK = 20_000


class Obs(NamedTuple):
    """Two rows a stretch. `x` holds each row's twelve columns: five on offense, five on defense, the season, and home."""
    day: np.ndarray
    x: np.ndarray
    sign: np.ndarray
    points: np.ndarray           # per 100 possessions
    poss: np.ndarray


def observe(stints: pd.DataFrame, day: np.ndarray, season: np.ndarray, ids: np.ndarray, now: int) -> Obs:
    """`day` and `season` go with the stints. `ids` are the players, in order."""
    n, five = len(ids), np.searchsorted(ids, stints[FIVE].to_numpy(np.int64))
    level = 2 * n + season - (now - WINDOW)
    home = np.full(len(five), 2 * n + LEVELS)
    parts = []
    for off, dfn, pts, poss, at_home in ((five[:, :5], five[:, 5:], stints.home_points + stints.home_luck, stints.home_poss, 1.0), (five[:, 5:], five[:, :5], stints.away_points + stints.away_luck, stints.away_poss, -1.0)):
        ok, w = poss.to_numpy() > 0, poss.to_numpy(float)
        x = np.column_stack([off, dfn + n, level, home])[ok]
        sign = np.tile(np.r_[np.ones(5), -np.ones(5), 1.0, at_home / 2], (len(x), 1))
        parts.append((day[ok], x, sign, pts.to_numpy(float)[ok] / w[ok] * 100, w[ok]))
    return Obs(*(np.concatenate(c) for c in zip(*parts)))


class Floor:
    """The running sums behind the ratings. They fade a little every day."""

    def __init__(self, ids: np.ndarray):
        self.ids, self.k = ids, 2 * len(ids) + LEVELS + 1
        self.a, self.b, self.day = np.zeros((self.k, self.k)), np.zeros(self.k), None

    def fade(self, day: int) -> None:
        if self.day is not None and day != self.day:
            f = .5 ** ((day - self.day) / HALF_LIFE)
            self.a *= f
            self.b *= f
        self.day = day

    def add(self, o: Obs) -> None:
        """Add stretches, each faded from its own day to the day the sums stand at."""
        for i in range(0, len(o.poss), BLOCK):
            s = slice(i, i + BLOCK)
            w, x, sign = o.poss[s] * .5 ** ((self.day - o.day[s]) / HALF_LIFE), o.x[s], o.sign[s]
            pairs = (x[:, :, None] * self.k + x[:, None, :]).ravel()
            np.add.at(self.a.reshape(-1), pairs, (sign[:, :, None] * sign[:, None, :] * w[:, None, None]).ravel())
            np.add.at(self.b, x.ravel(), (sign * (w * o.points[s])[:, None]).ravel())

    def start(self, rates: np.ndarray, weights: np.ndarray) -> np.ndarray:
        """Where each rating is pulled to: his box score numbers against the league average, weighted."""
        d = rates - PRIOR
        return np.r_[d @ weights[: len(STATS)], d @ weights[len(STATS):], np.zeros(LEVELS + 1)]

    def solve(self, rates: np.ndarray, weights: np.ndarray, spread: bool = False) -> tuple[np.ndarray, np.ndarray | None]:
        pull = np.r_[np.full(2 * len(self.ids), PULL), np.full(LEVELS + 1, LOOSE)]
        m, mu = self.a.copy(), self.start(rates, weights)
        m[np.diag_indices(self.k)] += pull
        if not spread:
            return np.linalg.solve(m, self.b + pull * mu), None
        back = np.linalg.inv(m)
        return back @ (self.b + pull * mu), back

    def ratings(self, x: np.ndarray) -> np.ndarray:
        """Offense and defense for each player, against the average player of these seasons, counting recent possessions most."""
        n = len(self.ids)
        share = np.diag(self.a)[: 2 * n].reshape(2, n).T
        both = x[: 2 * n].reshape(2, n).T
        total = share.sum(0)
        return both - np.where(total > 0, (both * share).sum(0) / np.where(total > 0, total, 1), 0)


def rates_of(book: Book, ids) -> np.ndarray:
    out = np.tile(PRIOR, (len(ids), 1))
    for i, p in enumerate(ids):
        s = book.players.get(int(p))
        if s is not None:
            out[i] = (s[1] + PRIOR * PRIOR_MINUTES) / (s[0] + PRIOR_MINUTES)
    return out


def number(days) -> np.ndarray:
    return np.asarray(days, "datetime64[D]").astype(int)


class Now(NamedTuple):
    """Where the ratings stand on a morning."""
    ids: np.ndarray
    ratings: np.ndarray          # offense and defense, in the order of `ids`
    cover: np.ndarray            # how unsure each one is, and how their errors move together: all the offense, then all the defense
    path: list[tuple[str, np.ndarray]]       # the same ratings on earlier dates


def track(stints: pd.DataFrame, book: Book, games: list, weights: np.ndarray, dates: list[str], season: int, also=()) -> Now:
    """The live job's way in: ratings on each date, from the stints before it. The last date is today. `stints` has a day number
    and a season, `book` stands at the start of the season and moves on through `games`, and `also` has players who might
    play tonight and haven't been on the floor in these seasons. The sums are the same as history's."""
    stints = stints[(stints.season >= season - WINDOW) & (stints.season <= season)]
    ids = np.unique(np.concatenate([stints[FIVE].to_numpy(np.int64).ravel(), np.array(sorted(also), np.int64)]))
    o, floor, path, seen, x, back = observe(stints, stints.day.to_numpy(), stints.season.to_numpy(), ids, season), Floor(ids), [], 0, None, None
    before = -np.inf
    for date in dates:
        d = int(number(date))
        floor.fade(d)
        new = (o.day >= before) & (o.day < d)
        floor.add(Obs(*(c[new] for c in o)))
        while seen < len(games) and number(games[seen].day) < d:
            book.add(games[seen])
            seen += 1
        x, back = floor.solve(rates_of(book, ids), weights, spread=date == dates[-1])
        path.append((date, floor.ratings(x)))
        before = d
    used, n = o.day < before, 2 * len(ids)
    miss = (o.points - (x[o.x] * o.sign).sum(1))[used]
    return Now(ids, path[-1][1], back[:n, :n] * float(np.mean(o.poss[used] * miss ** 2)), path[:-1])


# ------------------------------------------------------------------------------------------- history
def lessons(games: pd.DataFrame, side: np.ndarray, player: np.ndarray, rates: np.ndarray, stints: pd.DataFrame) -> dict[int, tuple[np.ndarray, np.ndarray]]:
    """What each season teaches about turning box score numbers into points: sums for a regression of each stretch's scoring
    on the ten players' numbers before that game."""
    k = len(STATS)
    where = pd.Series(np.arange(len(games)), index=games.game_id).reindex(stints.game_id).to_numpy()
    ok = ~np.isnan(where)
    stints, where = stints[ok], where[ok].astype(int)
    wide = 10 ** 8
    key = side.astype(np.int64) * wide + player
    order = np.argsort(key, kind="stable")
    key = key[order]
    sums = []
    for z in (0, 1):
        out = np.zeros((len(stints), k))
        for c in FIVE[5 * z: 5 * z + 5]:
            want = (2 * where + z).astype(np.int64) * wide + stints[c].to_numpy(np.int64)
            at = np.searchsorted(key, want).clip(max=len(key) - 1)
            hit = key[at] == want
            out[hit] += rates[order[at[hit]]] - PRIOR
        sums.append(out)
    season, out = games.season.to_numpy()[where], {}
    for y in np.unique(season):
        s = season == y
        xx, xy = np.zeros((2 * k + 2, 2 * k + 2)), np.zeros(2 * k + 2)
        for off, dfn, pts, poss, h in ((sums[0], sums[1], stints.home_points + stints.home_luck, stints.home_poss, .5), (sums[1], sums[0], stints.away_points + stints.away_luck, stints.away_poss, -.5)):
            w, p = poss.to_numpy(float)[s], pts.to_numpy(float)[s]
            x = np.column_stack([off[s], -dfn[s], np.ones(s.sum()), np.full(s.sum(), h)])
            xx += (x * w[:, None]).T @ x
            xy += x.T @ (p * 100)
        # take out this season's level and home edge, so seasons with different scoring can be added together
        a, b = xx[: 2 * k, 2 * k:], np.linalg.inv(xx[2 * k:, 2 * k:])
        out[int(y)] = (xx[: 2 * k, : 2 * k] - a @ b @ a.T, xy[: 2 * k] - a @ b @ xy[2 * k:])
    return out


def weights_before(taught: dict[int, tuple[np.ndarray, np.ndarray]], season: int) -> np.ndarray:
    k = 2 * len(STATS)
    past = [v for y, v in taught.items() if y < season]
    if not past:
        return np.zeros(k)
    xx, xy = sum(v[0] for v in past), sum(v[1] for v in past)
    scale = np.sqrt(np.diag(xx)) + 1e-9
    return np.linalg.solve(xx / np.outer(scale, scale) + 1e-3 * np.eye(k), xy / scale) / scale


def one_season(job: dict) -> tuple[int, np.ndarray, dict]:
    """Ratings for every row of one season, each day's from the days before it."""
    y, book, stints, player, weights = job["season"], job["book"], job["stints"], job["player"], job["weights"]
    s_day, s_season, row_day = job["s_day"], job["s_season"], job["row_day"]
    ids = np.unique(np.concatenate([stints[FIVE].to_numpy(np.int64).ravel(), player]))
    o, floor = observe(stints, s_day, s_season, ids, y), Floor(ids)
    days = np.unique(row_day)
    floor.day = int(days[0])
    before = o.day < days[0]
    floor.add(Obs(*(c[before] for c in o)))
    order = np.argsort(o.day, kind="stable")
    o = Obs(*(c[order] for c in o))
    book.new_season(y)
    rates, out, at = rates_of(book, ids), np.full((len(player), 2), np.nan), np.searchsorted(ids, player)
    by_day = {}
    for g in games_in(read_box(job["box"]), teams=config.TEAMS):
        by_day.setdefault(int(number(g.day)), []).append(g)
    level = {}
    for d in days.tolist():
        floor.fade(d)
        x, _ = floor.solve(rates, weights)
        mine = np.flatnonzero(row_day == d)
        out[mine] = floor.ratings(x)[at[mine]]
        level[d] = (float(x[2 * len(ids) + WINDOW]), float(x[-1]))
        a, b = np.searchsorted(o.day, [d, d + 1])
        if b > a:
            floor.add(Obs(*(c[a:b] for c in o)))
        moved = []
        for g in by_day.get(d, []):
            book.add(g)
            moved += [*g.home_box[0].tolist(), *g.away_box[0].tolist()]
        i = np.searchsorted(ids, np.array(moved, np.int64)).clip(max=len(ids) - 1)
        i = np.unique(i[ids[i] == moved]) if len(moved) else i
        rates[i] = rates_of(book, ids[i])
    return y, out, level


def quiet() -> None:
    for v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
        os.environ[v] = "2"


def walk(games: pd.DataFrame, side: np.ndarray, player: np.ndarray, rates: np.ndarray, stints: pd.DataFrame, books: dict[int, Book], seasons, raw, workers: int = 3) -> tuple[np.ndarray, pd.DataFrame, dict[int, np.ndarray]]:
    """Offense and defense ratings for every row, the league's level and home edge each day, and the box score weights."""
    taught = lessons(games, side, player, rates, stints)
    info = games.set_index("game_id")[["day", "season"]].reindex(stints.game_id)
    ok = info.day.notna().to_numpy()
    stints, s_day, s_season = stints[ok], number(info.day[ok]), info.season[ok].to_numpy(int)
    row_season, row_day = games.season.to_numpy()[side // 2], number(games.day)[side // 2]
    jobs, weights = [], {}
    for y in seasons:
        k, r = (s_season >= y - WINDOW) & (s_season <= y), row_season == y
        weights[y] = weights_before(taught, y)
        jobs.append({"season": y, "book": books[y], "stints": stints[k], "s_day": s_day[k], "s_season": s_season[k], "player": player[r], "row_day": row_day[r], "weights": weights[y], "box": raw / f"player_box_{y}.parquet"})
    out, levels = np.full((len(side), 2), np.nan), []
    quiet()
    with ProcessPoolExecutor(workers) as pool:
        for y, v, level in pool.map(one_season, jobs):
            out[row_season == y] = v
            levels += [(y, d, *x) for d, x in level.items()]
    return out, pd.DataFrame(levels, columns=["season", "day", "level", "home_edge"]), weights
