"""My first model, `nba-winpred`, rebuilt on this project's files so it can be scored on seasons after it stopped.

Same method: ten-game form, rest, back-to-backs, its own Elo, and how many of a team's top eight sat out the game before.
Logistic regression on every earlier season, with the last fifth of them held back to calibrate it. Regular-season games
only, like the original.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from . import config
from .sources import read_box

WINDOW, TOP, MOST_REST = 10, 8, 10
K, HOME, START, BACK = 20.0, 60.0, 1500.0, 0.25
FORM = ["points", "fg", "fg3", "ft", "assists", "rebounds", "against", "diff", "won"]
SUMS = ["field_goals_made", "field_goals_attempted", "three_point_field_goals_made", "three_point_field_goals_attempted", "free_throws_made", "free_throws_attempted", "assists", "rebounds"]


def team_games(raw: Path, seasons) -> tuple[pd.DataFrame, pd.DataFrame]:
    """One row a team a game, and one row a listed player a game."""
    teams, players = [], []
    for y in seasons:
        path = Path(raw) / f"player_box_{y}.parquet"
        box = read_box(path)
        extra = pd.read_parquet(path, columns=["game_id", "athlete_id", "three_point_field_goals_attempted", "rebounds"]).dropna(subset=["athlete_id"]).drop_duplicates(["game_id", "athlete_id"])
        for c in ("three_point_field_goals_attempted", "rebounds"):
            extra[c] = pd.to_numeric(extra[c], errors="coerce").fillna(0)
        box = box.drop(columns=[c for c in ("three_point_field_goals_attempted", "rebounds") if c in box]).merge(extra, on=["game_id", "athlete_id"], how="left")
        box = box[(box.season_type == config.REGULAR) & box.team_id.isin(config.TEAMS)]
        t = box.groupby(["game_id", "team_id"], as_index=False).agg(season=("season", "first"), day=("day", "first"), home=("home_away", lambda s: s.iloc[0] == "home"), points=("team_score", "first"), **{c: (c, "sum") for c in SUMS})
        teams.append(t)
        players.append(box[["game_id", "team_id", "athlete_id", "day", "minutes"]])
    t = pd.concat(teams, ignore_index=True)
    pair = t[["game_id", "team_id", "points"]].rename(columns={"team_id": "other", "points": "against"})
    t = t.merge(pair, on="game_id")
    t = t[t.team_id != t.other].drop_duplicates(["game_id", "team_id"])
    t = t[t.points != t.against]
    for new, made, tried in (("fg", "field_goals_made", "field_goals_attempted"), ("fg3", "three_point_field_goals_made", "three_point_field_goals_attempted"), ("ft", "free_throws_made", "free_throws_attempted")):
        t[new] = t[made] / t[tried].where(t[tried] > 0)
    t["diff"], t["won"] = t.points - t.against, (t.points > t.against).astype(float)
    return t.sort_values(["day", "game_id"], kind="stable").reset_index(drop=True), pd.concat(players, ignore_index=True)


def elo(games: pd.DataFrame) -> pd.DataFrame:
    rating, season, rows = {}, {}, []
    for g in games.itertuples(index=False):
        for t in (g.home_id, g.away_id):
            if season.get(t) != g.season:
                rating[t] = (1 - BACK) * rating[t] + BACK * START if t in rating else START
                season[t] = g.season
        h, a = rating[g.home_id], rating[g.away_id]
        p = 1 / (1 + 10 ** (-(h + HOME - a) / 400))
        rows.append((h, a, p))
        rating[g.home_id], rating[g.away_id] = h + K * (g.win - p), a - K * (g.win - p)
    return pd.DataFrame(rows, columns=["elo_home", "elo_away", "p_elo"], index=games.index)


def features(raw: Path = config.RAW, seasons=range(config.FIRST_SEASON, config.SEASON + 1)) -> tuple[pd.DataFrame, list[str]]:
    t, players = team_games(raw, seasons)
    t = t.sort_values(["team_id", "day", "game_id"], kind="stable")
    by = t.groupby("team_id")
    for c in FORM:
        t[f"roll_{c}"] = by[c].transform(lambda s: s.shift(1).rolling(WINDOW, min_periods=WINDOW).mean())
    rest = by.day.diff().dt.days
    t["rest"], t["b2b"] = rest.clip(upper=MOST_REST).fillna(MOST_REST), (rest == 1).astype(float)
    p = players.sort_values(["athlete_id", "day", "game_id"], kind="stable").reset_index(drop=True)
    mine = p.groupby("athlete_id").minutes
    p["roll"] = mine.transform(lambda s: s.shift(1).rolling(WINDOW, min_periods=3).mean()).fillna(0)
    p["before"] = mine.shift(1).fillna(0)
    p["rank"] = p.groupby(["game_id", "team_id"]).roll.rank(method="first", ascending=False)
    p = p[p["rank"] <= TOP]
    p = p.assign(sat=((p.before == 0) & (p.roll > 5)).astype(float), short=(p.roll - p.before).clip(lower=0))
    t = t.merge(p.groupby(["game_id", "team_id"], as_index=False)[["sat", "short"]].sum(), on=["game_id", "team_id"], how="left").fillna({"sat": 0, "short": 0})
    mine_cols = [*(f"roll_{c}" for c in FORM), "rest", "b2b", "sat", "short"]
    h, a = t[t.home], t[~t.home]
    g = h[["game_id", "season", "day", "team_id", "won", *mine_cols]].rename(columns={"team_id": "home_id", "won": "win", **{c: f"{c}_h" for c in mine_cols}}).merge(
        a[["game_id", "team_id", *mine_cols]].rename(columns={"team_id": "away_id", **{c: f"{c}_a" for c in mine_cols}}), on="game_id")
    g = g.sort_values(["day", "game_id"], kind="stable").reset_index(drop=True)
    g = g.join(elo(g))
    for c in mine_cols:
        if c != "b2b":
            g[f"{c}_d"] = g[f"{c}_h"] - g[f"{c}_a"]
    g["elo_d"] = g.elo_home - g.elo_away
    cols = [c for c in g.columns if c not in ("game_id", "season", "day", "home_id", "away_id", "win")]
    return g.dropna(subset=cols).reset_index(drop=True), cols


def forecasts(raw: Path = config.RAW, seasons=range(config.FIRST_SEASON, config.SEASON + 1)) -> pd.DataFrame:
    """Its win probability for each regular-season game, each season from a model fit on the ones before it."""
    from sklearn.linear_model import LogisticRegression
    g, cols = features(raw, seasons)
    out = []
    for y in range(config.FIRST_SEASON + 2, config.SEASON + 1):
        learn, use = g[g.season < y], g[g.season == y]
        if not len(use):
            continue
        cut = int(len(learn) * .8)
        base, held = learn.iloc[:cut], learn.iloc[cut:]
        mu, sd = base[cols].mean(), base[cols].std(ddof=0)
        m = LogisticRegression(C=1.0, max_iter=1000).fit((base[cols] - mu) / sd, base.win)
        raw_ = lambda d: m.decision_function((d[cols] - mu) / sd).reshape(-1, 1)       # noqa: E731, B023
        fix = LogisticRegression().fit(raw_(held), held.win)
        out.append(use[["game_id", "season", "day", "win"]].assign(p_first=fix.predict_proba(raw_(use))[:, 1]))
    return pd.concat(out, ignore_index=True)
