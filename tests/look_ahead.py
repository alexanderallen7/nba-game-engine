"""Does any forecast know about its own game, or a later one? The whole history, run again on wrecked data. By hand on the
laptop, since it needs the full downloads and about six minutes.

    python tests/look_ahead.py --odds FILE --first FOLDER

Every box score and every line of play-by-play from one day on is scrambled, and the study is run on the result. No
forecast made up to that day, or on it, may move. The week after has to move, or the scrambling did nothing.

It doesn't cover the schedule, the closing lines (read only for scoring) or the injury lists. Those have their own test in
test_minutes.py: no list a forecast reads holds an entry from later than the overnight copy.
"""
import argparse
import pickle
import shutil
import sys
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd

from nbaengine import config, lines, sources, study

SEASON, DAY = 2023, pd.Timestamp("2023-01-15")
BOX = [*sources.STATS, "minutes", "starter", "reason", "three_point_field_goals_attempted", "rebounds"]
PLAYS = ["athlete_id_1", "scoring_play", "score_value", "possession_number", "offense_team_id", "text", "type_text", "shot_distance", "home_team_spread"]
BEFORE_TIP = ("elo", "box", "ratings", "last", "rebuilt")    # the forecasts that use nothing from the game's own day


class Done(Exception):
    """The study has its forecasts. Scoring them isn't needed here."""


def wreck(raw: Path) -> None:
    r = np.random.default_rng(7)
    path = config.RAW / f"player_box_{SEASON}.parquet"
    box = pd.read_parquet(path)
    late = (pd.to_datetime(box.game_date) >= DAY).to_numpy()
    for c in BOX:
        box.loc[late, c] = r.permutation(box.loc[late, c].to_numpy())
    games = set(box.game_id[late])
    score = {(g, side): int(s) for g in games for side, s in zip(("home", "away"), r.choice(np.arange(70, 150), 2, replace=False))}
    box["team_score"] = [score.get(k, s) for k, s in zip(zip(box.game_id, box.home_away), box.team_score)]
    box.to_parquet(raw / path.name, index=False)
    path = config.RAW / f"play_by_play_{SEASON}.parquet"
    plays = pd.read_parquet(path)
    late = plays.game_id.isin(games).to_numpy()
    for c in PLAYS:
        plays.loc[late, c] = r.permutation(plays.loc[late, c].to_numpy())
    for c in ("home_score", "away_score"):
        plays[c] = np.where(late, plays[c] * r.uniform(.5, 1.5) + 11, plays[c]).astype(int)
    plays.to_parquet(raw / path.name, index=False)
    print(f"scrambled {len(games)} games and {late.sum()} plays")


def kept(name: str, key: str, make):
    """Use a step the study has already worked out when its inputs are the same, and never overwrite one."""
    path = config.WORK / f"{name}.pkl"
    if path.exists():
        with open(path, "rb") as f:
            old, value = pickle.load(f)
        if old == key:
            return value
    print("working out", name, flush=True)
    return make()


def forecasts(odds: Path, first: Path, folder: Path) -> pd.DataFrame:
    raw, got = folder / "raw", []
    raw.mkdir()
    changed = {f"player_box_{SEASON}.parquet", f"play_by_play_{SEASON}.parquet"}
    for path in config.RAW.glob("*.parquet"):
        if path.name not in changed:
            shutil.copy(path, raw / path.name)
    wreck(raw)

    def stop(games, *_):
        got.append(games)
        raise Done

    study.cached, lines.matched = kept, stop
    try:
        study.run(odds, first, raw=raw, results=folder / "results", models=folder / "models")
    except Done:
        pass
    return got[0]


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--odds", type=Path, required=True)
    p.add_argument("--first", type=Path, required=True)
    a = p.parse_args()
    real = pd.read_parquet(config.WORK / "games.parquet").set_index("game_id")
    with tempfile.TemporaryDirectory(dir=config.WORK.parent) as folder:
        wrecked = forecasts(a.odds, a.first, Path(folder)).set_index("game_id").loc[real.index]
    columns = [f"{x}_{n}" for n in BEFORE_TIP for x in "pmt" if f"{x}_{n}" in real]
    gap, moved = (real[columns] - wrecked[columns]).abs().max(axis=1), {}
    assert (real[columns].isna() == wrecked[columns].isna())[real.day <= DAY].all(axis=None)
    for name, k in (("before that day", real.day < DAY), ("on that day", real.day == DAY), ("in the week after", (real.day > DAY) & (real.day <= DAY + pd.Timedelta("7D")))):
        moved[name] = (gap[k] > 1e-6).sum()
        print(f"{k.sum()} games {name}: {moved[name]} moved, the most by {gap[k].max():.1g}")
    return int(moved["before that day"] + moved["on that day"] > 0 or moved["in the week after"] == 0)


if __name__ == "__main__":
    sys.exit(main())
