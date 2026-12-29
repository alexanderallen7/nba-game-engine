"""Who plays, and how much. Used from version 2 on.

`Habits` keeps what the ratings don't: starts, recent games, games missed. `sheet` turns that into one row a player for a
team about to play. Two models read the row: the chance he gets in, and his minutes if he does. The two are multiplied
and the team is scaled to 240.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .book import ELO_START, HOME_ELO, TEAM_MINUTES, UNSEEN_MINUTES, Book, Game

LOOK_BACK = 10                                   # team games a player can miss and still be on the sheet
FAST, START_KEEP, SIT_KEEP, SPOT_KEEP = 0.6, 0.8, 0.7, 0.9
RIDGE, RANGE = 10.0, (0.5, 46.0)
BASE = ["usual", "fast", "last", "recent", "played5", "started", "start_rate", "missed", "sat_rate", "hurt", "days", "seen", "position"]
SAVED = ["fast", "last", "start_rate", "started", "last_played", "games", "sat_rate", "position"]
TEAM_ROW = ["tired", "lopsided", "playoffs", "home", "spot0", "spot1", "spot2"]


class Habits:
    """Each player's recent use, and each team's recent games. Moves on game by game, like the ratings."""

    def __init__(self):
        self.players: dict[int, list] = {}       # id: [fast average, last minutes, start rate, started last, last day, games, coach-sat rate, position]
        self.games: dict[int, list[dict]] = {}   # team: its games this season, each {player: minutes}
        self.listed: dict[int, dict[int, bool]] = {}         # team: everyone in its last box score, and whether he was listed as hurt
        self.spots: dict[int, np.ndarray] = {}   # team: usual minutes by position

    def new_season(self) -> None:
        self.games, self.listed, self.spots = {}, {}, {}

    def add(self, game: Game) -> None:
        for team, (ids, minutes, _), more in ((game.home, game.home_box, game.home_more), (game.away, game.away_box, game.away_more)):
            started, position, ready, hurt = more
            spot = np.bincount(position, minutes, 3)
            self.spots[team] = spot if team not in self.spots else self.spots[team] * SPOT_KEEP + spot * (1 - SPOT_KEEP)
            self.games.setdefault(team, []).append({int(p): float(m) for p, m in zip(ids, minutes) if m > 0})
            self.listed[team] = {int(p): bool(x) for p, x in zip(ids, hurt)}
            for p, m, st, pos, ok in zip(ids, minutes, started, position, ready):
                h = self.players.get(int(p))
                if h is None:
                    h = self.players[int(p)] = [UNSEEN_MINUTES, 0.0, 0.0, 0.0, None, 0, 0.0, int(pos)]
                if m > 0:
                    h[0] = h[0] * FAST + m * (1 - FAST)
                    h[1], h[2], h[3], h[4], h[5] = float(m), h[2] * START_KEEP + st * (1 - START_KEEP), float(st), game.day, h[5] + 1
                if ok:
                    h[6] = h[6] * SIT_KEEP + (m <= 0) * (1 - SIT_KEEP)
                h[7] = int(pos)

    def around(self, book: Book, team: int) -> list[int]:
        """Everyone on the sheet: played in the team's last ten games or listed in its last box score, and hasn't played
        for anyone else since."""
        pool = {p for g in self.games.get(team, [])[-LOOK_BACK:] for p in g} | set(self.listed.get(team, ()))
        return sorted(p for p in pool if p not in book.players or book.players[p][3] == team)

    def save(self) -> pd.DataFrame:
        """What carries over from one season to the next."""
        return pd.DataFrame([(p, h[0], h[1], h[2], h[3], str(h[4]) if h[4] is not None else "", h[5], h[6], h[7]) for p, h in sorted(self.players.items())], columns=["athlete_id", *SAVED])

    @classmethod
    def from_saved(cls, t: pd.DataFrame) -> Habits:
        h = cls()
        h.players = {int(r.athlete_id): [float(r.fast), float(r.last), float(r.start_rate), float(r.started), np.datetime64(r.last_played) if r.last_played else None, int(r.games), float(r.sat_rate), int(r.position)]
                     for r in t[["athlete_id", *SAVED]].itertuples(index=False)}
        return h

    def row(self, book: Book, team: int, p: int, day: np.datetime64) -> list[float]:
        s, h = book.players.get(p), self.players.get(p)
        if h is None:
            return [UNSEEN_MINUTES, UNSEEN_MINUTES, 0, 0, 0, 0, 0, LOOK_BACK, 0, 0, 30, 0, 1]
        last = [g.get(p, 0.0) for g in self.games.get(team, [])[-LOOK_BACK:]]
        five = last[-5:]
        on = [m for m in five if m > 0]
        missed = next((i for i, m in enumerate(reversed(last)) if m > 0), len(last))
        days = min(int((day - h[4]).astype(int)), 30) if h[4] is not None else 30
        return [s[2] if s else UNSEEN_MINUTES, h[0], h[1], sum(on) / len(on) if on else 0.0, len(on) / len(five) if five else 0.0, h[3], h[2], missed, h[6],
                float(self.listed.get(team, {}).get(p, False)), days, min(h[5], 100) / 100, h[7]]


def team_row(book: Book, habits: Habits, team: int, other: int, home: bool, rest: int, playoffs: bool) -> list[float]:
    ahead = book.elo.get(team, ELO_START) - book.elo.get(other, ELO_START) + (HOME_ELO if home else -HOME_ELO)
    spots = habits.spots.get(team, np.array([96.0, 96.0, 48.0]))
    return [float(rest == 1), abs(ahead) / 100, float(playoffs), float(home), *spots]


# ------------------------------------------------------------------------------- the two models' inputs
def inputs(base: np.ndarray, team: np.ndarray, side: np.ndarray) -> np.ndarray:
    """One row a player, for any number of lineups at once. `side` says which lineup each row belongs to."""
    c = {n: base[:, i] for i, n in enumerate(BASE)}
    t = {n: team[:, i] for i, n in enumerate(TEAM_ROW)}
    n = int(side.max()) + 1 if len(side) else 0
    pos = c["position"].astype(int)
    here = np.where(c["missed"] == 0, 1.0, 0.0)
    total = np.bincount(side, c["usual"], n)[side]                     # what this lineup usually adds up to
    slack = (TEAM_MINUTES - total) / 100
    at_spot = np.bincount(side * 3 + pos, c["usual"], n * 3).reshape(n, 3)[side, pos]
    spot = np.stack([t["spot0"], t["spot1"], t["spot2"]], 1)[np.arange(len(pos)), pos]
    open_ = (spot - at_spot) / 50
    size = np.bincount(side, minlength=n)[side].astype(float)
    centered = (c["usual"] - 20) / 10
    order = np.lexsort((-c["fast"], side))
    rank = np.empty(len(side))
    starts = np.r_[0, np.cumsum(np.bincount(side, minlength=n))][:-1] if n else np.array([])
    rank[order] = np.arange(len(side)) - starts[side[order]]
    return np.column_stack([
        c["usual"], c["fast"], c["last"], c["recent"], c["played5"], c["started"], c["start_rate"], here, np.log1p(c["missed"]), c["sat_rate"], c["hurt"], np.log1p(c["days"]), c["seen"],
        slack, open_, slack * centered, open_ * centered, slack * c["start_rate"], size - 12, np.minimum(rank, 15), (rank < 5) * 1.0, (rank < 8) * 1.0, (rank < 10) * 1.0,
        t["tired"], t["tired"] * centered, t["lopsided"] * centered, t["playoffs"], t["playoffs"] * centered, t["home"],
        np.maximum(c["usual"] - 32, 0), np.maximum(12 - c["usual"], 0), (pos == 0) * 1.0, (pos == 2) * 1.0, here * c["last"], np.minimum(c["missed"], 1) * centered])


def settle(minutes: np.ndarray, side: np.ndarray, total: float = TEAM_MINUTES) -> np.ndarray:
    """Scale each lineup's minutes to one game's 240."""
    return minutes * (total / np.bincount(side, minutes))[side]


# ------------------------------------------------------------------------------------------- the two models
def fit(x: np.ndarray, played: np.ndarray) -> dict:
    """The chance of getting in from everyone in the lineup, and minutes from the ones who did."""
    from sklearn.linear_model import LogisticRegression, Ridge
    mu, sd, on = x.mean(0), x.std(0), played > 0
    sd = np.where(sd > 1e-9, sd, 1.0)
    z = (x - mu) / sd
    m = {"mean": mu.tolist(), "sd": sd.tolist(), "rows": len(x)}
    r = Ridge(alpha=RIDGE).fit(z[on], played[on])
    m["minutes"] = {"coef": r.coef_.tolist(), "intercept": float(r.intercept_)}
    if not on.all():
        c = LogisticRegression(C=1.0, solver="newton-cholesky", max_iter=100).fit(z, on)
        m["chance"] = {"coef": c.coef_[0].tolist(), "intercept": float(c.intercept_[0])}
    return m


def expect(model: dict, x: np.ndarray, side: np.ndarray, times: np.ndarray | float = 1.0, most: float = 1.0) -> tuple[np.ndarray, np.ndarray]:
    """Each player's chance of getting in and his expected minutes. `times` multiplies the chance,
    and `most` is the highest it can be. Plain numpy, so the live job doesn't need scikit-learn. A model fit only on players who played has no chance part, and everyone is in."""
    z = (x - np.array(model["mean"])) / np.array(model["sd"])
    minutes = np.clip(z @ np.array(model["minutes"]["coef"]) + model["minutes"]["intercept"], *RANGE)
    chance = np.ones(len(x))
    if "chance" in model:
        chance = np.minimum(times / (1 + np.exp(-(z @ np.array(model["chance"]["coef"]) + model["chance"]["intercept"]))), most)
    return chance, settle(chance * minutes, side)
