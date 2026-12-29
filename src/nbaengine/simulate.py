"""The simulator. One set of simulated games gives the win probability, the margin and the total, so they always agree.

Each game is played 20,000 times. Up to two minutes left, it's possessions times points per possession for each team, with
room for luck and for the ratings and minutes to be wrong by as much as they usually are. What happens after that comes from real
games: one that stood at the same score with two minutes left is drawn, and its last two minutes are used. A tie goes to
an overtime, also drawn from real ones, until somebody wins.
"""
from __future__ import annotations

from functools import lru_cache
from statistics import NormalDist
from typing import NamedTuple

import numpy as np
import pandas as pd

NORMAL = NormalDist()
GAMES, SEED, MOST_OT = 20_000, 2027, 8
POOLS = np.array([*range(17), 18, 20, 23, 27, 200])                          # leads with two minutes left that share a pool of endings
OT_PULL, OT_SPREAD = 5 / 48, 5.2                                             # an overtime is five minutes of the same matchup


class Endings(NamedTuple):
    """Real last two minutes, by the lead they started from, and real overtimes. Points for the leader or winner come first."""
    first: np.ndarray            # where each pool starts
    size: np.ndarray
    points: np.ndarray           # ahead, behind
    overtime: np.ndarray         # winner, loser


class Spread(NamedTuple):
    """How wide the games are, measured on earlier seasons."""
    early_margin: float          # share of the final margin there with two minutes left
    early_total: float
    pace: float                  # how far off the possessions usually are
    each: float                  # variance of one team's points, for every possession: luck, and ratings and minutes being off
    shared: float                # how far off both teams' points per possession are together
    wild: float                  # how much that luck varies from game to game. Zero would mean every game is equally wide


@lru_cache(maxsize=2)
def draws(games: int = GAMES) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """The same random numbers for every game, so a small change in a lineup is never lost in noise. Half are the
    mirror image of the other half."""
    r = np.random.default_rng(SEED)
    z, wild = r.standard_normal((4, games // 2)), r.standard_normal(games // 2)
    return np.concatenate([z, -z], axis=1), r.random((2 + 2 * MOST_OT, games)), np.concatenate([wild, wild])


def endings(games: pd.DataFrame, overtimes: pd.DataFrame) -> Endings:
    """From games with the score at two minutes left and at the end of regulation."""
    lead = (games.home_2 - games.away_2).to_numpy()
    h, a = (games.home_4 - games.home_2).to_numpy(), (games.away_4 - games.away_2).to_numpy()
    ahead, behind = np.where(lead >= 0, h, a), np.where(lead >= 0, a, h)
    pool = np.searchsorted(POOLS, np.abs(lead), side="left")
    order = np.argsort(pool, kind="stable")
    size = np.bincount(pool, minlength=len(POOLS))
    x, y = overtimes.home.to_numpy(), overtimes.away.to_numpy()
    return Endings(np.r_[0, np.cumsum(size)][:-1].astype(int), size, np.column_stack([ahead, behind])[order].astype(int), np.column_stack([np.maximum(x, y), np.minimum(x, y)]).astype(int))


def below(x: np.ndarray) -> np.ndarray:
    """The normal curve's share below each value. From the standard library, so the live job doesn't need scipy."""
    return np.array([NORMAL.cdf(v) for v in np.ravel(x).tolist()]).reshape(np.shape(x))


def value(p: np.ndarray) -> np.ndarray:
    """The other way around: the value with that share below it."""
    return np.array([NORMAL.inv_cdf(v) for v in np.clip(np.ravel(p), 1e-6, 1 - 1e-6).tolist()]).reshape(np.shape(p))


def once(margin: np.ndarray, total: np.ndarray, strength: np.ndarray, poss: np.ndarray, s: Spread, e: Endings, games: int) -> tuple[np.ndarray, np.ndarray]:
    """Final scores for several games at once. `margin` and `total` are the averages with two minutes left, and `poss` the possessions by then."""
    z, u, w = draws(games)
    n = poss[:, None] + s.pace * z[0]
    each = np.sqrt(np.maximum(n, 1) * s.each * np.exp(s.wild * w - s.wild ** 2 / 2))
    both = n * s.shared * z[3]
    rate = np.stack([total + margin, total - margin]) / 2 / poss
    h = np.maximum(np.rint(n * rate[0][:, None] + each * z[1] + both), 0).astype(int)
    a = np.maximum(np.rint(n * rate[1][:, None] + each * z[2] + both), 0).astype(int)
    lead = h - a
    pool = np.searchsorted(POOLS, np.abs(lead), side="left").clip(max=len(POOLS) - 1)
    pick = e.points[e.first[pool] + (u[0] * e.size[pool]).astype(int)]
    home_leads = np.where(lead == 0, u[1] < .5, lead > 0)
    h, a = h + np.where(home_leads, pick[..., 0], pick[..., 1]), a + np.where(home_leads, pick[..., 1], pick[..., 0])
    q = below(strength * OT_PULL / OT_SPREAD)[:, None]
    for k in range(MOST_OT):
        tied = h == a
        if not tied.any():
            break
        ot = e.overtime[(u[2 + 2 * k] * len(e.overtime)).astype(int)]
        wins = u[3 + 2 * k] < q
        h, a = np.where(tied, h + np.where(wins, ot[:, 0], ot[:, 1]), h), np.where(tied, a + np.where(wins, ot[:, 1], ot[:, 0]), a)
    tied = h == a
    return h + (tied & (u[1] < .5)), a + (tied & (u[1] >= .5))              # eight overtimes and still tied: one free throw


def play(margin, total, poss, s: Spread, e: Endings, games: int = GAMES) -> tuple[np.ndarray, np.ndarray]:
    """Play each game `games` times so that the averages come out at the forecast margin and total."""
    margin, total, poss = (np.atleast_1d(np.asarray(v, float)) for v in (margin, total, poss))
    m, t = margin * s.early_margin, total * s.early_total
    for _ in range(2):
        h, a = once(m, t, margin, poss, s, e, games)
        m, t = m + margin - (h - a).mean(1), t + total - (h + a).mean(1)
    return once(m, t, margin, poss, s, e, games)


def measure(games: pd.DataFrame) -> Spread:
    """The spread, from earlier games' misses. `games` has the forecasts, the score with two minutes left, the possessions
    by then, and a weight. If possessions were independent, games would be wider than they are: teams that fall behind catch
    up more than luck explains. So the spread comes from how far off forecasts have been, all causes together."""
    mean = lambda v: float(np.average(v, weights=games.w))                                                              # noqa: E731
    m2, t2 = (games.home_2 - games.away_2).to_numpy(float), (games.home_2 + games.away_2).to_numpy(float)
    early = mean(m2 * games.m) / mean(games.m ** 2), mean(t2 * games.t) / mean(games.t ** 2)
    n, miss = games.n.to_numpy(float), m2 - early[0] * games.m
    pace, wide, tall = np.sqrt(mean((games.poss_2 - n) ** 2)), mean(miss ** 2), mean((t2 - early[1] * games.t) ** 2)
    shared = (tall - mean((t2 / games.poss_2) ** 2) * pace ** 2 - wide) / 4 / (mean(n ** 2) + pace ** 2)
    peak = mean(miss ** 4) / wide ** 2 / 3
    return Spread(*early, float(pace), wide / 2 / mean(n), float(np.sqrt(max(shared, 0))), float(np.sqrt(np.log(max(peak, 1)))))


MARGINS, TOTALS, POSSESSIONS = np.arange(-36.0, 36.5, 1.5), np.array([185.0, 210.0, 235.0, 260.0]), np.array([80.0, 90.0, 100.0])


def curve(s: Spread, e: Endings, games: int = GAMES) -> np.ndarray:
    """The win probability at a grid of forecasts, for scoring thousands of past games without playing each one."""
    grid = np.stack(np.meshgrid(MARGINS, TOTALS, POSSESSIONS, indexing="ij"), -1).reshape(-1, 3)
    out = []
    for i in range(0, len(grid), 100):
        h, a = play(*grid[i: i + 100].T, s, e, games)
        out.append((h > a).mean(1))
    return np.concatenate(out).reshape(len(MARGINS), len(TOTALS), len(POSSESSIONS))


def look_up(table: np.ndarray, margin, total, poss) -> np.ndarray:
    """Straight lines between the grid's points."""
    at, part = [], []
    for v, grid in ((margin, MARGINS), (total, TOTALS), (poss, POSSESSIONS)):
        v = np.clip(np.asarray(v, float), grid[0], grid[-1])
        i = np.clip(np.searchsorted(grid, v, side="right") - 1, 0, len(grid) - 2)
        at.append(i)
        part.append((v - grid[i]) / (grid[i + 1] - grid[i]))
    out = 0.0
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1):
                w = np.where(a, part[0], 1 - part[0]) * np.where(b, part[1], 1 - part[1]) * np.where(c, part[2], 1 - part[2])
                out = out + w * table[at[0] + a, at[1] + b, at[2] + c]
    return out
