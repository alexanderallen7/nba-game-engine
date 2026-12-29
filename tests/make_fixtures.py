"""Cut the small sample files the tests run on from the full downloads. Run by hand on the laptop.

    python tests/make_fixtures.py
"""
from pathlib import Path

import pandas as pd

from nbaengine import config, floor, shooting, sources

HERE = Path(__file__).parent / "fixtures"
LAST = "2026-11-12"                              # box scores and lists through this day
SCHEDULED = "2026-11-20"                         # schedule through this one


def main() -> None:
    HERE.mkdir(exist_ok=True)
    names = {k: Path(v).name for k, v in sources.files(config.SEASON).items()}
    box = pd.read_parquet(config.RAW / names["box"], columns=[*sources.BOX, *sources.EXTRA, "three_point_field_goals_attempted", "rebounds"])
    box[pd.to_datetime(box.game_date) <= LAST].to_parquet(HERE / names["box"], index=False)
    s = pd.read_parquet(config.RAW / names["schedule"])
    keep = ["game_id", "season", "season_type", "date", "status_type_name", "status_type_completed", "neutral_site", "home_id", "away_id", "home_abbreviation", "away_abbreviation",
            "home_display_name", "away_display_name", "home_score", "away_score"]
    s[s.game_date.astype(str) <= SCHEDULED][keep].to_parquet(HERE / names["schedule"], index=False)
    i = pd.read_parquet(config.RAW / names["injuries"], columns=["as_of_date", "team_id", "athlete_id", "athlete_display_name", "status", "detail_type", "injury_date"])
    i[i.as_of_date.astype(str).between("2026-10-01", LAST)].to_parquet(HERE / names["injuries"], index=False)
    p = pd.read_parquet(config.RAW / names["plays"], columns=[*floor.PLAYS, *shooting.COLUMNS, "home_team_id", "away_team_id", "home_team_spread", "game_spread_available"])
    p[p.game_id.isin(box.game_id[pd.to_datetime(box.game_date) <= LAST])].to_parquet(HERE / names["plays"], index=False, compression="zstd")
    g = pd.read_parquet(config.WORK / "games.parquet")
    g = g[(g.season == config.SEASON) & (g.day <= LAST)]
    g[["game_id", "day", "p_elo", "m_elo", "p_list", "m_list", "t_list", "level", "elo", "rest_h", "rest_a", "p_rebuilt"]].to_csv(HERE / "from_history.csv", index=False, lineterminator="\n")


if __name__ == "__main__":
    main()
