"""My first model, `nba-winpred`, rebuilt on this project's files so it can be scored on seasons after it stopped.

Same method: ten-game form, rest, back-to-backs, its own Elo, and how many of a team's top eight sat out the game before.
Logistic regression on every earlier season, with the last fifth of them held back to calibrate it. Regular-season games
only, like the original.

`freeze` saves what the daily job needs to work out its forecast for this season's games once they're over.
"""
from __future__ import annotations

import json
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


def elo(games: pd.DataFrame, start: dict[int, float] | None = None) -> tuple[pd.DataFrame, dict[int, float]]:
    """Ratings before each game, and where every team ended up. `start` holds the ratings a season begins from."""
    rating, rows = dict(start or {}), []
    season = {t: int(games.season.iloc[0]) for t in rating}
    for g in games.itertuples(index=False):
        for t in (g.home_id, g.away_id):
            if season.get(t) != g.season:
                rating[t] = (1 - BACK) * rating[t] + BACK * START if t in rating else START
                season[t] = g.season
        h, a = rating[g.home_id], rating[g.away_id]
        p = 1 / (1 + 10 ** (-(h + HOME - a) / 400))
        rows.append((h, a, p))
        rating[g.home_id], rating[g.away_id] = h + K * (g.win - p), a - K * (g.win - p)
    return pd.DataFrame(rows, columns=["elo_home", "elo_away", "p_elo"], index=games.index), rating


def features(t: pd.DataFrame, players: pd.DataFrame, start: dict[int, float] | None = None, season: int | None = None) -> tuple[pd.DataFrame, list[str], dict[int, float]]:
    """Each game's inputs. With a `season`, earlier games only fill in form, and Elo begins from `start`."""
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
    g = g[g.season >= (season or 0)].sort_values(["day", "game_id"], kind="stable").reset_index(drop=True)
    ratings, ended = elo(g, start)
    g = g.join(ratings)
    for c in mine_cols:
        if c != "b2b":
            g[f"{c}_d"] = g[f"{c}_h"] - g[f"{c}_a"]
    g["elo_d"] = g.elo_home - g.elo_away
    cols = [c for c in g.columns if c not in ("game_id", "season", "day", "home_id", "away_id", "win")]
    return g.dropna(subset=cols).reset_index(drop=True), cols, ended


def fit(learn: pd.DataFrame, cols: list[str]) -> dict:
    from sklearn.linear_model import LogisticRegression
    cut = int(len(learn) * .8)
    base, held = learn.iloc[:cut], learn.iloc[cut:]
    mu, sd = base[cols].mean(), base[cols].std(ddof=0)
    m = LogisticRegression(C=1.0, max_iter=1000).fit((base[cols] - mu) / sd, base.win)
    fix = LogisticRegression().fit(m.decision_function((held[cols] - mu) / sd).reshape(-1, 1), held.win)
    return {"columns": cols, "mean": mu.tolist(), "sd": sd.tolist(), "coef": m.coef_[0].tolist(), "intercept": float(m.intercept_[0]), "fix": [float(fix.coef_[0][0]), float(fix.intercept_[0])]}


def apply(m: dict, g: pd.DataFrame) -> np.ndarray:
    z = (g[m["columns"]].to_numpy(float) - np.array(m["mean"])) / np.array(m["sd"]) @ np.array(m["coef"]) + m["intercept"]
    return 1 / (1 + np.exp(-(m["fix"][0] * z + m["fix"][1])))


def forecasts(raw: Path = config.RAW, seasons=range(config.FIRST_SEASON, config.SEASON + 1)) -> pd.DataFrame:
    """Its win probability for each regular-season game, each season from a model fit on the ones before it."""
    g, cols, _ = features(*team_games(raw, seasons))
    out = []
    for y in range(config.FIRST_SEASON + 2, config.SEASON + 1):
        use = g[g.season == y]
        if len(use):
            out.append(use[["game_id", "season", "day", "win"]].assign(p_first=apply(fit(g[g.season < y], cols), use)))
    return pd.concat(out, ignore_index=True)


def freeze(folder: Path, line: tuple[float, float], raw: Path = config.RAW, season: int = config.SEASON) -> None:
    """Save the model for one season: its weights, each team's Elo and last ten games, and each player's last ten.
    `line` is the curve that turns a point spread into a win probability."""
    t, players = team_games(raw, range(config.FIRST_SEASON, season))
    g, cols, ended = features(t, players)
    start = {int(k): (1 - BACK) * v + BACK * START for k, v in sorted(ended.items())}
    recent = players[players.athlete_id.isin(players.athlete_id[players.day >= f"{season - 8}-10-01"])].sort_values(["athlete_id", "day", "game_id"], kind="stable")
    t.sort_values(["team_id", "day", "game_id"], kind="stable").groupby("team_id").tail(WINDOW).to_parquet(Path(folder) / f"first_{season}_teams.parquet", index=False)
    recent.groupby("athlete_id").tail(WINDOW).to_parquet(Path(folder) / f"first_{season}_players.parquet", index=False)
    (Path(folder) / f"first_{season}.json").write_text(json.dumps({"season": season, "line": list(line), "elo": start, **fit(g, cols)}, indent=1) + "\n", encoding="utf-8", newline="\n")


def yardsticks(raw: Path, spreads: pd.Series, folder: Path = config.MODELS, season: int = config.SEASON) -> dict[int, dict]:
    """For each of the season's games so far: my first model's win probability, the closing spread and the win probability it stands for."""
    saved = json.loads((Path(folder) / f"first_{season}.json").read_text(encoding="utf-8"))
    t, players = team_games(raw, [season])
    before = [pd.read_parquet(Path(folder) / f"first_{season}_{k}.parquet") for k in ("teams", "players")]
    g, _, _ = features(pd.concat([before[0], t], ignore_index=True), pd.concat([before[1], players], ignore_index=True), {int(k): v for k, v in saved["elo"].items()}, season)
    g = g.assign(p_first=apply(saved, g), line=g.game_id.map(spreads))
    g = g[g.line.notna()]
    p_line = 1 / (1 + np.exp(-(saved["line"][0] * g.line + saved["line"][1])))
    return {int(i): {"p_first": f"{a:.4f}", "line_margin": f"{b:.1f}", "p_line": f"{c:.4f}"} for i, a, b, c in zip(g.game_id, g.p_first, g.line, p_line)}
