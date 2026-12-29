"""Who was on the floor, rebuilt from the play-by-play.

The files say who started the game and who subbed in and out. They don't say who started each later quarter, so that is
worked out: a player who does something, or is subbed out, before he is ever subbed in must have started the quarter. If
that finds fewer than five, the rest never touched the ball all quarter, and they are the players whose box score minutes
come up short. The result is a table of stints, stretches with the same ten players, with time, points, shooting luck and
possessions. A possession belongs to the stint it ends in, so a free throw shot right after a substitution can
fall in a stint with no possession. Those are about 1.5% of points, and the ratings leave them out.
"""
from __future__ import annotations

import itertools
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

from . import config, shooting
from .sources import read_box

MOST_OFF, AVERAGE_OFF = 2.0, 0.75                # minutes. A game outside either is left out
PLAYS = ["game_id", "order_index", "period_number", "start_quarter_seconds_remaining", "home_score", "away_score", "athlete_id_1", "athlete_id_2", "athlete_id_3",
         "is_substitution", "sub_in_player_id", "sub_out_player_id", "is_technical", "offense_team_id", "possession_number"]
FIVE = [f"{s}{i}" for s in "ha" for i in range(1, 6)]
GAME = ["game_id", "poss", "poss_2", "home_2", "away_2", "home_4", "away_4", "periods"]
STINTS = ["game_id", "period", "seconds", "home_points", "away_points", "home_luck", "away_luck", "home_poss", "away_poss", *FIVE]


def length(period: int) -> int:
    return 720 if period <= 4 else 300


def starters_of(period: int, first: dict[int, tuple[int, bool]], side_of: dict[int, int], began: tuple[set[int], set[int]]) -> list[list[int]]:
    """The players known to have started a period, by side, the surest first."""
    if period == 1 and len(began[0]) == len(began[1]) == 5:
        return [sorted(began[0]), sorted(began[1])]
    out: list[list[int]] = [[], []]
    for p, (at, came_in) in sorted(first.items(), key=lambda x: x[1][0]):
        if not came_in and p in side_of:
            out[side_of[p]].append(p)
    return out


def rebuild(g: dict[str, np.ndarray], home: int, side_of: dict[int, int], minutes: dict[int, float], began: tuple[set[int], set[int]]) -> tuple[list[tuple], dict[int, float]] | None:
    """One game's stints, and the minutes they add up to. None when a side can't be brought to five."""
    period, clock, hs, vs = g["period_number"], g["start_quarter_seconds_remaining"], g["home_score"], g["away_score"]
    subs = g["is_substitution"]
    periods = sorted(set(period.tolist()))
    if not periods or periods != list(range(1, periods[-1] + 1)):
        return None
    where = {q: np.flatnonzero(period == q) for q in periods}
    first: dict[int, dict[int, tuple[int, bool]]] = {q: {} for q in periods}
    acts = np.column_stack([g["athlete_id_1"], g["athlete_id_2"], g["athlete_id_3"]])
    for q in periods:
        seen = first[q]
        for i in where[q].tolist():
            if subs[i]:
                off, on = g["sub_out_player_id"][i], g["sub_in_player_id"][i]
                if off:
                    seen.setdefault(int(off), (i, False))
                if on:
                    seen.setdefault(int(on), (i, True))
            elif not g["is_technical"][i]:
                for p in acts[i]:
                    if p:
                        seen.setdefault(int(p), (i, False))
    known = {q: starters_of(q, first[q], side_of, began) for q in periods}

    def spans(q: int, five: list[set[int]]) -> tuple[list[tuple[int, float, list[set[int]]]], dict[int, float]]:
        """Walk a period: where each new set of ten begins, and seconds played."""
        now, start, played, marks = [set(x) for x in five], float(length(q)), {}, []
        idx = where[q]
        marks.append((int(idx[0]), start, [set(x) for x in now]))
        for i in idx[subs[idx]].tolist():
            t, off, on = float(clock[i]), int(g["sub_out_player_id"][i]), int(g["sub_in_player_id"][i])
            side = side_of.get(off, side_of.get(on))
            if side is None or on == off:
                continue
            if t < start:
                for p in now[0] | now[1]:
                    played[p] = played.get(p, 0.0) + start - t
                start = t
            now[side].discard(off)
            if on:
                now[side].add(on)
            marks.append((i + 1, t, [set(x) for x in now]))
        for p in now[0] | now[1]:
            played[p] = played.get(p, 0.0) + start
        return marks, played

    # First pass with what is known, then fill the gaps by who is short of his box score minutes.
    walks = {q: spans(q, [set(x) for x in known[q]]) for q in periods}
    total: dict[int, float] = {}
    for _, played in walks.values():
        for p, s in played.items():
            total[p] = total.get(p, 0.0) + s
    for q in periods:
        changed = False
        for side in (0, 1):
            five = known[q][side]
            if len(five) > 5:                                          # someone did something from the bench: keep the five who fit their minutes
                five.sort(key=lambda p: total.get(p, 0.0) - 60 * minutes.get(p, 0.0))
                del five[5:]
                changed = True
            while len(five) < 5:
                short = [(60 * minutes[p] - total.get(p, 0.0), p) for p, s in side_of.items() if s == side and p not in first[q] and p not in five and minutes[p] > 0]
                if not short:
                    return None
                p = max(short)[1]
                five.append(p)
                total[p] = total.get(p, 0.0) + length(q)
                changed = True
        if changed:
            old = walks[q][1]
            walks[q] = spans(q, [set(x) for x in known[q]])
            for p in set(old) | set(walks[q][1]):
                total[p] = sum(w[1].get(p, 0.0) for w in walks.values())

    # Possessions belong to the stint they end in.
    poss, team = g["possession_number"], g["offense_team_id"]
    ends = np.flatnonzero((poss > 0) & np.r_[poss[1:] != poss[:-1], True])
    at_home = np.cumsum(np.bincount(ends[team[ends] == home], minlength=len(period) + 1))
    at_away = np.cumsum(np.bincount(ends[(team[ends] != home) & (team[ends] > 0)], minlength=len(period) + 1))
    before = lambda c, i: c[i - 1] if i > 0 else 0
    out = []
    for q in periods:
        marks, stop = walks[q][0], int(where[q][-1]) + 1
        for (a, t, ten), (b, t2, _) in zip(marks, [*marks[1:], (stop, 0.0, None)]):
            if a >= b and t <= t2:
                continue
            points = (int(before(hs, b) - before(hs, a)), int(before(vs, b) - before(vs, a)))
            p = (int(before(at_home, b) - before(at_home, a)), int(before(at_away, b) - before(at_away, a)))
            if t == t2 and points == (0, 0) and p == (0, 0):
                continue
            if len(ten[0]) != 5 or len(ten[1]) != 5:
                return None
            luck = (float(before(g["home_luck"], b) - before(g["home_luck"], a)), float(before(g["away_luck"], b) - before(g["away_luck"], a)))
            out.append((q, t - t2, *points, *luck, *p, *sorted(ten[0]), *sorted(ten[1])))
    return out, {p: s / 60 for p, s in total.items()}


def join_halves(g: dict[str, np.ndarray], side_of: dict[int, int]) -> list[tuple[int, str, int]]:
    """Some substitutions are split over two lines, one naming who came in and one naming who left. Put each pair back on
    one line. Returns the halves with no partner: the line, which player is missing, and the side."""
    halves: dict[tuple, dict[str, list[int]]] = {}
    on, off, subs = g["sub_in_player_id"], g["sub_out_player_id"], g["is_substitution"]
    for i in np.flatnonzero(subs & ((on == 0) != (off == 0))).tolist():
        side = side_of.get(int(on[i] or off[i]))
        if side is not None:
            key = (int(g["period_number"][i]), float(g["start_quarter_seconds_remaining"][i]), side)
            halves.setdefault(key, {"in": [], "out": []})["in" if on[i] else "out"].append(i)
    alone = []
    for (_, _, side), h in halves.items():
        n = min(len(h["in"]), len(h["out"]))
        for i, j in zip(h["in"][:n], h["out"][:n]):
            a, b = min(i, j), max(i, j)
            on[a], off[a] = on[i], off[j]
            subs[b], on[b], off[b] = False, 0, 0
            for c in ("athlete_id_1", "athlete_id_2", "athlete_id_3"):
                g[c][a] = g[c][b] = 0
        alone += [(i, "sub_out_player_id", side) for i in h["in"][n:]] + [(i, "sub_in_player_id", side) for i in h["out"][n:]]
    return alone


def miss(mine: dict[int, float], minutes: dict[int, float]) -> np.ndarray:
    """How far off each player's rebuilt minutes are."""
    return np.array([abs(mine.get(p, 0.0) - m) for p, m in minutes.items() if m > 0 or mine.get(p, 0.0) > 0])


def solve(g: dict[str, np.ndarray], home: int, side_of: dict[int, int], minutes: dict[int, float], began: tuple[set[int], set[int]]) -> tuple[list[tuple], dict[int, float]] | None:
    """Rebuild a game. For up to two halves with no partner, try each player and keep the one that fits the minutes best."""
    alone = join_halves(g, side_of)
    if len(alone) > 2:
        return None
    best, fits = None, np.inf
    choices = [[p for p, s in side_of.items() if s == side and minutes[p] > 0] for _, _, side in alone]
    for pick in itertools.product(*choices):
        for (i, column, _), p in zip(alone, pick):
            g[column][i] = p
        got = rebuild(g, home, side_of, minutes, began)
        if got is not None and (off := miss(got[1], minutes).sum()) < fits:
            best, fits = got, off
    return best


def shape(g: dict[str, np.ndarray]) -> tuple | None:
    """How a game went: possessions a team, in all and by two minutes left in the fourth, and the score then and at the end
    of regulation."""
    period, clock, poss = g["period_number"], g["start_quarter_seconds_remaining"], g["possession_number"]
    ends = (poss > 0) & np.r_[poss[1:] != poss[:-1], True] & (g["offense_team_id"] > 0)
    early, regular = (period < 4) | ((period == 4) & (clock >= 120)), period <= 4
    if not early.any() or period.max() < 4:
        return None
    top = lambda c, k: int(g[c][k].max())
    return (ends.sum() / 2, (ends & early).sum() / 2, top("home_score", early), top("away_score", early), top("home_score", regular), top("away_score", regular), int(period.max()))


def overtimes(g: dict[str, np.ndarray]) -> list[tuple[int, int]]:
    """Each overtime's points, home and away."""
    period, out = g["period_number"], []
    for q in range(5, int(period.max()) + 1):
        a, b = period < q, period <= q
        out.append((int(g["home_score"][b].max() - g["home_score"][a].max()), int(g["away_score"][b].max() - g["away_score"][a].max())))
    return out


def season(year: int, raw: Path = config.RAW, career: pd.DataFrame | None = None) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Every game of a season: the stints of the games that pass, how each rebuild went, how each game went, every overtime,
    and every shooter's tries by day. `career` has the shooters' makes and tries before this season."""
    path = Path(raw) / f"play_by_play_{year}.parquet"
    have = set(pq.read_schema(path).names)
    plays = pd.read_parquet(path, columns=[*PLAYS, "home_team_id", "away_team_id", *(c for c in shooting.COLUMNS if c in have)])
    plays = plays.assign(**{c: np.nan for c in shooting.COLUMNS if c not in have})
    plays = plays[plays.home_team_id.isin(config.TEAMS) & plays.away_team_id.isin(config.TEAMS)].sort_values(["game_id", "order_index"], kind="stable")
    box = read_box(Path(raw) / f"player_box_{year}.parquet")
    box = box[box.team_id.isin(config.TEAMS)]
    sheets = {int(k): v for k, v in box.groupby("game_id")}
    ids = plays.game_id.to_numpy(np.int64)
    cols = {}
    for c in PLAYS[2:]:
        v = plays[c]
        cols[c] = v.eq(True).to_numpy(bool) if c.startswith("is_") else v.fillna(0).to_numpy(float) if c == "start_quarter_seconds_remaining" else v.fillna(0).to_numpy(np.int64)
    homes = plays.home_team_id.to_numpy(np.int64)
    kind, made = shooting.shots(plays)
    by, day = cols["athlete_id_1"], plays.game_id.map(box.drop_duplicates("game_id").set_index("game_id").day).to_numpy()
    tries = shooting.attempts(kind, made, by, day)
    luck = shooting.luck(kind, made, by, day, shooting.averages(tries, career))
    del plays
    cut = np.r_[0, np.flatnonzero(ids[1:] != ids[:-1]) + 1, len(ids)]
    rows, log, games, extra = [], [], [], []
    for a, b in itertools.pairwise(cut):
        gid, g = int(ids[a]), {c: v[a:b].copy() for c, v in cols.items()}
        if (how := shape(g)) is not None:
            games.append((gid, *how))
            extra += [(gid, *p) for p in overtimes(g)]
        sheet = sheets.get(gid)
        if sheet is None:
            log.append((gid, "no box score", np.nan, np.nan, 0))
            continue
        home = int(homes[a])
        side = np.where(sheet.team_id.to_numpy() == home, 0, 1)
        who, mins, start = sheet.athlete_id.to_numpy(np.int64).tolist(), sheet.minutes.to_numpy(float).tolist(), sheet.starter.to_numpy(bool)
        side_of, minutes = dict(zip(who, side.tolist())), dict(zip(who, mins))
        shooter = np.array([side_of.get(p, 2) for p in g["athlete_id_1"].tolist()])
        g["home_luck"], g["away_luck"] = (np.cumsum(luck[a:b] * (shooter == z)) for z in (0, 1))
        began = tuple({p for p, s, k in zip(who, start, side) if s and k == z} for z in (0, 1))
        got = solve(g, home, side_of, minutes, began)
        if got is None:
            log.append((gid, "a side never came to five", np.nan, np.nan, 0))
            continue
        stints, mine = got
        off = miss(mine, minutes)
        score = (sum(s[2] for s in stints), sum(s[3] for s in stints))
        final = tuple(int(sheet.team_score[side == z].iloc[0]) for z in (0, 1))
        why = "minutes don't match" if off.max() > MOST_OFF or off.mean() > AVERAGE_OFF else "score doesn't match" if score != final else ""
        log.append((gid, why, off.max(), off.mean(), len(stints)))
        if not why:
            rows += [(gid, *s) for s in stints]
    return pd.DataFrame(rows, columns=STINTS), pd.DataFrame(log, columns=["game_id", "why", "most_off", "average_off", "stints"]), pd.DataFrame(games, columns=GAME), pd.DataFrame(extra, columns=["game_id", "home", "away"]), tries
