"""What is known about every player and team before a game, and how one result changes it.

The history run and the live job both go through this file, so a live forecast is worked out exactly the way the
tested ones were.
"""
from __future__ import annotations

from typing import NamedTuple

import numpy as np
import pandas as pd

from .sources import STATS

# League averages per minute, set by hand in the rough model. A player nobody has seen starts here.
PRIOR = np.array([.42, .36, .16, .035, .1, .075, .045, .135, .09, .032, .02, .06, .09, -.02])
PRIOR_MINUTES, DECAY, CARRY = 600.0, 0.985, 0.6
KEEP_MINUTES, FIRST_MINUTES, UNSEEN_MINUTES = 0.88, 0.6, 6.0
MOST_MINUTES, TEAM_MINUTES = 40.0, 240.0
RECENT, MOST_REST = 5, 5
HOME_ELO, ELO_START, ELO_MEAN, ELO_KEEP, ELO_K = 80.0, 1500.0, 1505.0, 0.75, 20.0


class Side(NamedTuple):
    """One team going into a game."""
    stats: np.ndarray            # the 14 stats, summed over the lineup's expected minutes
    minutes: np.ndarray          # expected minutes, in the lineup's order. They add up to 240


def share_minutes(minutes: np.ndarray) -> np.ndarray:
    """Scale a lineup's usual minutes to one game's 240, with nobody much above 40."""
    m = minutes if minutes.sum() > 0 else np.ones(len(minutes))
    m = np.minimum(m * TEAM_MINUTES / m.sum(), MOST_MINUTES)
    return m * TEAM_MINUTES / m.sum()


class Book:
    """Ratings as of one moment. Read it before a game, then add the game."""

    def __init__(self):
        self.players: dict[int, list] = {}       # id: [weighted minutes, weighted stats, expected minutes, latest team, latest season]
        self.elo: dict[int, float] = {}
        self.last_day: dict[int, np.datetime64] = {}
        self.lineups: dict[int, list[list[int]]] = {}        # this season's lineups, oldest first
        self.season: int | None = None

    # ------------------------------------------------------------------------------- reading
    def side(self, lineup: list[int]) -> Side:
        rates, minutes = [], []
        for p in lineup:
            s = self.players.get(p)
            rates.append(PRIOR if s is None else (s[1] + PRIOR * PRIOR_MINUTES) / (s[0] + PRIOR_MINUTES))
            minutes.append(UNSEEN_MINUTES if s is None else s[2])
        m = share_minutes(np.array(minutes))
        return Side((np.array(rates) * m[:, None]).sum(0), m)

    def last_lineup(self, team: int) -> list[int]:
        return self.lineups.get(team, [[]])[-1]

    def available(self, team: int, out: set[int], drop_moved: bool = True) -> list[int]:
        """Everyone who played in the team's last five games, less the players listed out and the ones who have since
        played for someone else. In a fixed order, so the same news always gives the same forecast."""
        pool = {p for lineup in self.lineups.get(team, [])[-RECENT:] for p in lineup}
        return sorted(p for p in pool if p not in out and not (drop_moved and self.players[p][3] != team))

    def rest(self, team: int, day: np.datetime64, last: np.datetime64 | None = None) -> int:
        """Days since the team last played, five at most. `last` is for a game the box scores don't have yet."""
        days = [d for d in (self.last_day.get(team), last) if d is not None]
        return min(int((day - max(days)).astype(int)), MOST_REST) if days else MOST_REST

    # ------------------------------------------------------------------------------- moving on
    def new_season(self, season: int) -> None:
        self.elo = {t: ELO_MEAN + ELO_KEEP * (e - ELO_MEAN) for t, e in self.elo.items()}
        for s in self.players.values():
            s[0] *= CARRY
            s[1] = s[1] * CARRY
        self.lineups, self.season = {}, season

    def add(self, game: Game) -> None:
        eh, ea = self.elo.get(game.home, ELO_START), self.elo.get(game.away, ELO_START)
        margin = game.home_score - game.away_score
        ahead = eh - ea + HOME_ELO
        p_home = 1 / (1 + 10 ** (-ahead / 400))
        step = ELO_K * ((abs(margin) + 3) ** .8) / (7.5 + .006 * (ahead if margin > 0 else -ahead)) * ((margin > 0) - p_home)
        self.elo[game.home], self.elo[game.away] = eh + step, ea - step
        for team, ids, minutes, stats in ((game.home, *game.home_box), (game.away, *game.away_box)):
            self.last_day[team] = game.day
            on = minutes > 0
            self.lineups.setdefault(team, []).append([int(p) for p in ids[on]])
            for p, m, v in zip(ids[on], minutes[on], stats[on]):
                s = self.players.get(int(p))
                if s is None:
                    self.players[int(p)] = [m, v.copy(), m * FIRST_MINUTES + UNSEEN_MINUTES * (1 - FIRST_MINUTES), team, game.season]
                else:
                    s[0], s[1], s[2] = s[0] * DECAY + m, s[1] * DECAY + v, s[2] * KEEP_MINUTES + m * (1 - KEEP_MINUTES)
                    s[3], s[4] = team, game.season

    # ------------------------------------------------------------------------------- saving
    def save_players(self) -> pd.DataFrame:
        rows = [(p, s[4], s[3], s[0], s[2], *s[1]) for p, s in sorted(self.players.items())]
        return pd.DataFrame(rows, columns=["athlete_id", "season", "team_id", "weight", "minutes", *STATS])

    @classmethod
    def from_saved(cls, players: pd.DataFrame, elo: dict[int, float], last_day: dict[int, str], season: int) -> Book:
        b = cls()
        stats = players[STATS].to_numpy(float)
        b.players = {int(r.athlete_id): [float(r.weight), stats[i].copy(), float(r.minutes), int(r.team_id), int(r.season)]
                     for i, r in enumerate(players[["athlete_id", "weight", "minutes", "team_id", "season"]].itertuples(index=False))}
        b.elo = {int(t): float(e) for t, e in elo.items()}
        b.last_day = {int(t): np.datetime64(d) for t, d in last_day.items()}
        b.season = season
        return b


class Game(NamedTuple):
    id: int
    season: int
    season_type: int
    day: np.datetime64
    home: int
    away: int
    home_abbr: str
    away_abbr: str
    home_score: int
    away_score: int
    home_box: tuple              # player ids, minutes, stats
    away_box: tuple
    home_more: tuple = ()        # started, position, could have played, listed as hurt
    away_more: tuple = ()


def games_in(box: pd.DataFrame, types=(2, 3), teams=None):
    """The games in a table of box scores, in order. A game needs five listed players a side and a winner."""
    box = box[box.season_type.isin(types)]
    if teams is not None:
        box = box[box.team_id.isin(teams)]
    day, gid = box.day.to_numpy("datetime64[D]"), box.game_id.to_numpy()
    if not len(box):
        return
    cut = np.flatnonzero(gid[1:] != gid[:-1]) + 1
    home = (box.home_away == "home").to_numpy()
    ids, minutes, stats = box.athlete_id.to_numpy(np.int64), box.minutes.to_numpy(float), box[STATS].to_numpy(float)
    team, abbr, score = box.team_id.to_numpy(np.int64), box.team_abbreviation.to_numpy(), box.team_score.to_numpy(float)
    season, kind = box.season.to_numpy(), box.season_type.to_numpy()
    more = [box[c].to_numpy() for c in ("starter", "position", "ready", "hurt")] if "ready" in box else []
    for a, b in zip(np.r_[0, cut], np.r_[cut, len(gid)]):
        h, v = a + np.flatnonzero(home[a:b]), a + np.flatnonzero(~home[a:b])
        if len(h) < 5 or len(v) < 5 or score[h[0]] == score[v[0]]:
            continue
        yield Game(int(gid[a]), int(season[a]), int(kind[a]), day[a], int(team[h[0]]), int(team[v[0]]), abbr[h[0]], abbr[v[0]],
                   int(score[h[0]]), int(score[v[0]]), (ids[h], minutes[h], stats[h]), (ids[v], minutes[v], stats[v]),
                   tuple(x[h] for x in more), tuple(x[v] for x in more))
