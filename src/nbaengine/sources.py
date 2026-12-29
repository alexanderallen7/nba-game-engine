"""The free files from sportsdataverse (CC BY 4.0): box scores, schedules, the daily injury list, play-by-play."""
from __future__ import annotations

import datetime as dt
import hashlib
import time
import urllib.error
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

from . import config

STATS = ["points", "field_goals_attempted", "field_goals_made", "three_point_field_goals_made", "free_throws_attempted",
         "free_throws_made", "offensive_rebounds", "defensive_rebounds", "assists", "steals", "blocks", "turnovers",
         "fouls", "plus_minus"]
BOX = ["game_id", "season", "season_type", "game_date", "athlete_id", "athlete_display_name", "team_id", "team_abbreviation",
       "home_away", "team_score", "minutes", *STATS]
EXTRA = ["starter", "athlete_position_abbreviation", "reason"]             # "reason" starts in 2012-13
POSITIONS = {"G": 0, "F": 1, "C": 2}
MAX_AGE, LATELY = 2, 14                           # days
OVERNIGHT = "06:45"                              # UTC, about when the day's list is saved
DOUBTFUL = "Day-To-Day"
OUT_STATUSES = ("Out", "Suspension")


def files(season: int) -> dict[str, str]:
    return {"box": f"espn_nba_player_boxscores/player_box_{season}.parquet", "schedule": f"espn_nba_schedules/nba_schedule_{season}.parquet",
            "injuries": f"espn_nba_injuries/injuries_{season}.parquet", "plays": f"espn_nba_pbp/play_by_play_{season}.parquet"}


def download(name: str, folder: Path, tries: int = 4, wait: float = 5.0, opener=urllib.request.urlopen) -> Path:
    """Fetch one release file. A file is only put in place once all of it has arrived."""
    path = Path(folder) / Path(name).name
    path.parent.mkdir(parents=True, exist_ok=True)
    for attempt in range(tries):
        try:
            with opener(config.BASE + name, timeout=60) as r:
                data = r.read()
            if data[:4] != b"PAR1" or data[-4:] != b"PAR1":
                raise OSError(f"{name} arrived cut short, or isn't a parquet file")
            part = path.with_suffix(".part")
            part.write_bytes(data)
            part.replace(path)
            return path
        except urllib.error.HTTPError as e:
            if e.code == 404 or attempt == tries - 1:
                raise
        except OSError:
            if attempt == tries - 1:
                raise
        time.sleep(wait * 2 ** attempt)
    raise AssertionError("unreachable")


def sha256(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read_box(path: Path) -> pd.DataFrame:
    """One season of box scores, numbers as numbers, in the order the games were played.

    `ready` marks a player who could have played: he did, or the file says the coach kept him out. In seasons before the
    files give reasons it is only true of the ones who played."""
    have = set(pq.read_schema(path).names)
    box = pd.read_parquet(path, columns=[*BOX, *(c for c in EXTRA if c in have)]).dropna(subset=["athlete_id"])
    for c in ("minutes", *STATS):
        if box[c].dtype == object:                                     # plus-minus comes as "+7"
            box[c] = box[c].astype(str).str.replace("+", "", regex=False)
        box[c] = pd.to_numeric(box[c], errors="coerce").fillna(0.0)
    reason = box.pop("reason").fillna("").astype(str).str.upper() if "reason" in box else pd.Series("", index=box.index)
    box["ready"] = (box.minutes > 0) | reason.str.contains("COACH")
    box["hurt"] = (box.minutes <= 0) & (reason != "") & ~box.ready
    box["starter"] = box.starter.fillna(False).astype(bool)
    box["position"] = box.pop("athlete_position_abbreviation").astype(str).str[-1].map(POSITIONS).fillna(1).astype(int)
    box["day"] = pd.to_datetime(box.game_date).dt.normalize()
    return box.sort_values(["day", "game_id"], kind="stable").reset_index(drop=True)


def read_schedule(path: Path) -> pd.DataFrame:
    """One season's games between the league's own teams: who, when (UTC, and the Eastern date), and what happened."""
    s = pd.read_parquet(path, columns=["game_id", "season", "season_type", "date", "status_type_name", "status_type_completed", "neutral_site",
                                       "home_id", "away_id", "home_abbreviation", "away_abbreviation", "home_display_name", "away_display_name",
                                       "home_score", "away_score"])
    s = s[s.home_id.isin(config.TEAMS) & s.away_id.isin(config.TEAMS)].copy()
    s["tip"] = pd.to_datetime(s.date, utc=True)
    s["day"] = s.tip.dt.tz_convert(config.EASTERN).dt.strftime("%Y-%m-%d")
    s["off"] = s.status_type_name.isin(["STATUS_POSTPONED", "STATUS_CANCELED", "STATUS_SUSPENDED", "STATUS_FORFEIT"])
    s["final"] = s.status_type_completed.astype(bool) & ~s.off & (s.home_score != s.away_score)
    return s.drop(columns=["date", "status_type_completed"]).sort_values(["tip", "game_id"], kind="stable").reset_index(drop=True)


def read_injuries(path: Path) -> pd.DataFrame:
    """The saved lists. `told_at` is when each entry was last updated, which can be hours after midnight on the list's own day."""
    i = pd.read_parquet(path, columns=["as_of_date", "team_id", "athlete_id", "athlete_display_name", "status", "detail_type", "injury_date"])
    i["day"], i["told_at"] = i.as_of_date.astype(str).str[:10], pd.to_datetime(i.injury_date, utc=True, errors="coerce")
    return i.drop(columns=["as_of_date", "injury_date"])


def standing(injuries: pd.DataFrame, day: str, now: dt.datetime | None = None) -> pd.DataFrame:
    """A day's list as it stood at a moment, by default when the overnight copy is saved.

    Until December 2026 most lists were saved in the afternoon, after news a morning forecast couldn't have had. An entry
    updated later than the moment goes back to what the list before said, or goes away if the player wasn't on it. When a
    player came off a list isn't recorded, so he counts as off it from the start of that day."""
    now = pd.Timestamp(now or f"{day}T{OVERNIGHT}+00:00")
    today = injuries[injuries.day == day]
    late = today.told_at > now
    if not late.any():
        return today
    before = injuries[(injuries.day < day) & (injuries.day >= str(np.datetime64(day) - MAX_AGE))]
    before = before[before.day == before.day.max()]
    return pd.concat([today[~late], before[before.athlete_id.isin(today.athlete_id[late])].assign(day=day)], ignore_index=True)


def known_by(injuries: pd.DataFrame, day: str, now: dt.datetime) -> pd.DataFrame:
    """Every list before a day, and that day's as it stood at the moment. For lists read on the day itself this changes nothing."""
    return pd.concat([injuries[injuries.day < day], standing(injuries, day, now)], ignore_index=True)


def out_lists(injuries: pd.DataFrame) -> dict[str, set[int]]:
    """Each day's list as the players ruled out. A day whose list names nobody as out is still a day with a list."""
    return {day: set(g.athlete_id[g.status.isin(OUT_STATUSES)].astype(int)) for day, g in injuries.groupby("day")}


def list_for(lists: dict[str, set[int]], day: str, max_age: int = 2) -> tuple[str | None, set[int] | None]:
    """The newest list from the game's date or up to max_age days before it. Never a later one."""
    oldest = str(np.datetime64(day) - max_age)
    known = [d for d in lists if oldest <= d <= day]
    return (max(known), lists[max(known)]) if known else (None, None)


class News:
    """What the injury lists said, as of any day."""

    def __init__(self, injuries: pd.DataFrame | None, overnight: bool = False):
        self.injuries, self.overnight = injuries, overnight
        self.days = {} if injuries is None else self.said(injuries)

    @staticmethod
    def said(rows: pd.DataFrame) -> dict[str, dict[int, str]]:
        return {day: dict(zip(g.athlete_id.astype(int), g.status)) for day, g in rows.groupby("day")}

    def on(self, day: str) -> tuple[str | None, dict[int, str], set[int]]:
        """The newest list no more than two days old, and everyone on any list in the last two weeks. Never a later list. With
        `overnight`, the day's own list is cut back to what its overnight copy would have said."""
        oldest, back = str(np.datetime64(day) - MAX_AGE), str(np.datetime64(day) - LATELY)
        known = [d for d in self.days if oldest <= d <= day]
        if not known:
            return None, {}, set()
        newest = self.days[max(known)]
        if self.overnight and max(known) == day:
            newest = self.said(standing(self.injuries, day)).get(day, {})
        return max(known), newest, {p for d, who in self.days.items() if back <= d < day for p in who} | set(newest)
