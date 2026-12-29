"""How forecasts are scored, and how sure the scores are."""
from __future__ import annotations

import numpy as np
import pandas as pd

DRAWS, SEED = 10_000, 2027
COIN = 0.25                                      # the Brier score of calling every game even


def brier(p, won) -> np.ndarray:
    return (np.asarray(p, float) - np.asarray(won, float)) ** 2


def log_loss(p, won) -> np.ndarray:
    p = np.clip(np.asarray(p, float), .01, .99)
    return -np.where(np.asarray(won) == 1, np.log(p), np.log(1 - p))


def auc(p, won) -> float:
    """The chance that a game the home team won had the higher forecast. Ties count half."""
    p, won = np.asarray(p, float), np.asarray(won) == 1
    if won.all() or not won.any():
        return float("nan")
    ranks = pd.Series(p).rank().to_numpy()
    n = won.sum()
    return float((ranks[won].sum() - n * (n + 1) / 2) / (n * (len(p) - n)))


def day_range(values, days, draws: int = DRAWS, seed: int = SEED) -> tuple[float, float]:
    """A 95% range for an average, from resampling whole game days."""
    code, _ = pd.factorize(np.asarray(days))
    sums, counts = np.bincount(code, np.asarray(values, float)), np.bincount(code)
    if len(sums) < 2:
        return float("nan"), float("nan")
    rng = np.random.default_rng(seed)
    means = np.empty(draws)
    for a in range(0, draws, 500):                                     # in pieces, to stay small in memory
        n = min(500, draws - a)
        take = rng.integers(0, len(sums), (n, len(sums)))
        means[a:a + n] = sums[take].sum(1) / counts[take].sum(1)
    low, high = np.quantile(means, [.025, .975])
    return float(low), float(high)


def share_closed(first, engine, line, days, draws: int = DRAWS, seed: int = SEED) -> tuple[float, float, float]:
    """The part of the gap between a first forecast and the line that a second one closes, with a 95% range from
    resampling whole game days. All three are scores for the same games, lower being better."""
    code, _ = pd.factorize(np.asarray(days))
    a, b = np.asarray(first, float) - np.asarray(engine, float), np.asarray(first, float) - np.asarray(line, float)
    up, down = np.bincount(code, a), np.bincount(code, b)
    rng = np.random.default_rng(seed)
    out = np.empty(draws)
    for i in range(0, draws, 500):
        n = min(500, draws - i)
        take = rng.integers(0, len(up), (n, len(up)))
        out[i:i + n] = up[take].sum(1) / down[take].sum(1)
    low, high = np.quantile(out, [.025, .975])
    return float(a.sum() / b.sum()), float(low), float(high)


def no_margin(money_home, money_away) -> np.ndarray:
    """A pair of American moneylines as the home team's win probability, with the bookmaker's margin taken out in proportion."""
    def side(m):
        m = np.asarray(m, float)
        return np.where(m < 0, np.abs(m), 100.0) / (np.abs(m) + 100)
    h, a = side(money_home), side(money_away)
    return h / (h + a)


def calibration(p, won, groups: int = 10) -> pd.DataFrame:
    order = np.argsort(np.asarray(p, float), kind="stable")
    p, won = np.asarray(p, float)[order], np.asarray(won, float)[order]
    return pd.DataFrame([{"games": len(i), "forecast": p[i].mean(), "won": won[i].mean()} for i in np.array_split(np.arange(len(p)), groups)])
