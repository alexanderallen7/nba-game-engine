"""How much of a score was shooting luck.

Over a few games, whether open threes and free throws go in is mostly luck, and it swamps everything else that happens while
a group of players is on the floor. So the on-court ratings count a free throw as the shooter's own average, and a three
as halfway between what happened and his average. His average uses only earlier days and leans on the league's until he has
taken enough of them.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

COLUMNS = ["text", "type_text", "shooting_play", "scoring_play", "score_value", "shot_distance", "points_attempted"]
FREE, THREE = 1, 2
WORTH = {FREE: 1.0, THREE: 3.0}
PART = {FREE: 1.0, THREE: 0.5}                   # how much of the difference is taken out
LEAGUE = {FREE: .76, THREE: .355}
PULL = {FREE: 40, THREE: 240}                    # tries at the league's average mixed into everybody's
LINE, HEAVE = 23, 40                             # feet
CAREER = ["kind", "who", "made", "tries"]


def shots(plays: pd.DataFrame) -> tuple[np.ndarray, np.ndarray]:
    """Which plays are free throws and threes, and which of them went in. Newer files say how many points a try was worth. In
    older ones a missed three is known by its description or its distance. Heaves are left out."""
    text, made = plays.text.fillna("").str.lower(), plays.scoring_play.eq(True).to_numpy(bool)
    free = (text.str.contains("free throw") | plays.type_text.fillna("").str.lower().str.contains("free throw")).to_numpy()
    feet = pd.to_numeric(text.str.extract(r"(\d+)-foot")[0]).fillna(plays.shot_distance).fillna(0).to_numpy(float)
    guess = np.where(made, plays.score_value == 3, text.str.contains("three point") | (~text.str.contains("two point") & (feet > LINE)))
    three = np.where(plays.points_attempted.notna(), plays.points_attempted == 3, guess).astype(bool) & plays.shooting_play.eq(True).to_numpy(bool)
    return np.where(free, FREE, np.where(three & (feet < HEAVE), THREE, 0)), made


def attempts(kind: np.ndarray, made: np.ndarray, who: np.ndarray, day: np.ndarray) -> pd.DataFrame:
    """Each player's makes and tries by day."""
    ok = (kind > 0) & (who > 0) & ~pd.isna(day)
    t = pd.DataFrame({"kind": kind[ok], "who": who[ok], "day": day[ok], "made": made[ok].astype(int)})
    return t.groupby(["kind", "who", "day"]).made.agg(made="sum", tries="size").reset_index()


def averages(by_day: pd.DataFrame, career: pd.DataFrame | None = None) -> pd.DataFrame:
    """Each shooter's average before each day he took one: his career before this season, and this season's earlier days."""
    t = by_day.sort_values("day", kind="stable")
    g = t.groupby(["kind", "who"])
    made, tries = g.made.cumsum() - t.made, g.tries.cumsum() - t.tries
    if career is not None and len(career):
        past = t[["kind", "who"]].merge(career, on=["kind", "who"], how="left").fillna(0)
        made, tries = made + past.made.to_numpy(), tries + past.tries.to_numpy()
    pull = t.kind.map(PULL)
    return t[["kind", "who", "day"]].assign(average=(made + t.kind.map(LEAGUE) * pull) / (tries + pull))


def add(career: pd.DataFrame | None, by_day: pd.DataFrame) -> pd.DataFrame:
    both = by_day[CAREER] if career is None else pd.concat([career, by_day[CAREER]])
    return both.groupby(["kind", "who"])[["made", "tries"]].sum().reset_index()


def luck(kind: np.ndarray, made: np.ndarray, who: np.ndarray, day: np.ndarray, average: pd.DataFrame) -> np.ndarray:
    """For each play, the points to add so that the shot counts as the shooter's average. Negative when he made it."""
    t = pd.DataFrame({"kind": kind, "who": who, "day": day}).merge(average, on=["kind", "who", "day"], how="left").average.to_numpy()
    scale = np.select([kind == k for k in WORTH], [WORTH[k] * PART[k] for k in WORTH], 0.0)
    return np.where((kind > 0) & ~np.isnan(t), scale * (np.nan_to_num(t) - made), 0.0)
