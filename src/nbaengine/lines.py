"""The closing line, used as a yardstick. The file with the older lines stays on the laptop."""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from . import config
from .score import no_margin

RENAMED = {"nj": "bkn"}                          # the older file and the box scores name one moved team differently


def closing(path: Path) -> pd.DataFrame:
    """Closing lines by day and teams. The margin is the home team's, so a favored home team is above zero."""
    o = pd.read_csv(path)
    o = o[o.regular == True].copy()  # noqa: E712
    return pd.DataFrame({"day": pd.to_datetime(o.date), "home": o.home.replace(RENAMED), "away": o.away.replace(RENAMED),
                         "line_margin": np.where(o.whos_favored == "home", o.spread, -o.spread), "line_total": o.total,
                         "line_p": no_margin(o.moneyline_home, o.moneyline_away)})


def matched(games: pd.DataFrame, path: Path) -> pd.DataFrame:
    g = games[(games.season_type == config.REGULAR) & games.home_id.isin(config.TEAMS) & games.away_id.isin(config.TEAMS)].copy()
    g["home"], g["away"] = g.home.str.lower().replace(RENAMED), g.away.str.lower().replace(RENAMED)
    return g.merge(closing(path), on=["day", "home", "away"], validate="one_to_one")


def from_plays(path: Path) -> pd.Series:
    """The point spread the free play-by-play files carry for each game, where the file says it is there."""
    p = pd.read_parquet(path, columns=["game_id", "home_team_spread", "game_spread_available"]).drop_duplicates("game_id")
    return p[p.game_spread_available.astype(bool)].set_index("game_id").home_team_spread
