import datetime as dt
import json
import shutil

import numpy as np
import pandas as pd
import pytest
from conftest import FIXTURES, NAMES, utc

from nbaengine import live, sources
from nbaengine.ledger import Ledger


def morning(day: str) -> dt.datetime:
    return utc(f"{day}T06:45:00")


def before_tip(schedule, day):
    """The schedule as it looked that morning: nothing from the day on has been played."""
    s = schedule.copy()
    s.loc[s.day >= day, ["final"]] = False
    return s


def test_the_live_job_matches_the_history_run(box, schedule, injuries, plays, frozen, history):
    """Every game of the sample, forecast the live way, against what the season-by-season history run said."""
    seen = 0
    for day, games in history.groupby("day"):
        day = str(day)[:10]
        w = live.work_out(day, morning(day), box, before_tip(schedule, day), injuries, plays, frozen, players=False)
        got = pd.DataFrame(w.made).set_index("game_id")
        assert w.late == 0 and set(games.game_id) == set(got.index)
        for g in games.itertuples():
            f = got.loc[g.game_id]
            # History reads the win probability off a grid of simulated games, so it can differ by the luck of the draw.
            for col, want, most in (("p_home", g.p_list, .005), ("margin", g.m_list, .0051), ("total", g.t_list, .0051), ("p_home_elo", g.p_elo, .00006), ("margin_elo", g.m_elo, .0051)):
                assert abs(float(f[col]) - want) <= most, (g.game_id, col)
            seen += 1
    assert seen > 100


def test_the_days_own_results_change_nothing(box, schedule, injuries, plays, frozen):
    day = "2026-11-06"
    work = lambda b, p: live.work_out(day, morning(day), b, schedule, injuries, p, frozen)
    a = work(box, plays)
    wrong = box.copy()
    late = (wrong.day >= day).to_numpy()
    wrong.loc[late, sources.STATS] = 50.0
    stints, shapes = plays[0].copy(), plays[2].copy()
    late = stints.game_id.isin(box.game_id[box.day >= day])
    stints.loc[late, ["home_points", "away_luck"]] = 99
    shapes.loc[shapes.game_id.isin(box.game_id[box.day >= day]), "poss"] = 200
    b = work(wrong, (stints, plays[1], shapes, *plays[3:]))
    c = work(box[box.day < day], (plays[0][~late], *plays[1:]))
    assert a.made == b.made == c.made and a.players == b.players == c.players and a.games == b.games and len(a.made) > 3


def test_every_lineup_adds_up(box, schedule, injuries, plays, frozen):
    for f in live.work_out("2026-11-05", morning("2026-11-05"), box, schedule, injuries, plays, frozen, players=False).made:
        for side in f["lineup"].values():
            minutes = [m for _, _, m, _ in side["playing"]]
            assert len(minutes) >= 5 and abs(sum(minutes) - 240) < 1 and minutes == sorted(minutes, reverse=True)
            assert not {n for _, n, *_ in side["playing"]} & {n for n, _ in side["out"]}


def test_players_listed_out_are_not_in_the_lineup(box, schedule, injuries, plays, frozen):
    day = "2026-11-05"
    out = sources.out_lists(sources.known_by(injuries, day, morning(day)))[day]
    with_list = live.work_out(day, morning(day), box, schedule, injuries, plays, frozen, players=False).made
    playing = {p for f in with_list for side in f["lineup"].values() for p, *_ in side["playing"]}
    assert out and not playing & out


def test_a_later_list_is_never_used():
    lists = {"2026-11-03": {1}, "2026-11-06": {2}}
    assert sources.list_for(lists, "2026-11-05") == ("2026-11-03", {1})
    assert sources.list_for(lists, "2026-11-06") == ("2026-11-06", {2})
    assert sources.list_for(lists, "2026-11-02") == (None, None)
    assert sources.list_for({"2026-11-01": {1}}, "2026-11-04") == (None, None)


# ------------------------------------------------------------------------------- whole runs
def test_a_day_from_first_run_to_grades(raw, tmp_path):
    folder = tmp_path / "live"
    first = live.run(utc("2026-11-11T07:20:00"), raw, folder)
    assert first["added"] == first["games"] > 0 and first["results_added"] == 0
    again = live.run(utc("2026-11-11T12:50:00"), raw, folder)
    assert (again["added"], again["unchanged"]) == (0, first["games"])
    after = live.run(utc("2026-11-12T07:20:00"), raw, folder)
    assert after["results_added"] == first["games"]
    book = Ledger(folder)
    book.verify()
    assert len(book.runs) == 3 and all(g["last"] for g in book.graded())
    assert len(book.graded()) == first["games"]


def test_a_late_run_leaves_started_games_alone(raw, tmp_path, schedule):
    day = "2026-11-11"
    tips = schedule[schedule.day == day].tip.sort_values()
    now = (tips.iloc[0] + pd.Timedelta(minutes=5)).to_pydatetime()
    row = live.run(now, raw, tmp_path / "live")
    assert row["too_late"] >= 1 and row["added"] == (tips >= pd.Timestamp(now) + pd.Timedelta(minutes=10)).sum()
    after = live.run(utc("2026-11-12T12:00:00"), raw, tmp_path / "live")
    missed = [g for g in Ledger(tmp_path / "live").graded() if g["last"] is None]
    # The first of them tipped before the record began, so only later ones can be missed.
    assert after["results_added"] == len(tips[tips >= pd.Timestamp(now) + pd.Timedelta(minutes=10)]) and missed == []


def test_a_run_after_every_tip_marks_the_day_missed(raw, tmp_path):
    folder = tmp_path / "live"
    live.run(utc("2026-11-10T08:00:00"), raw, folder)
    live.run(utc("2026-11-12T04:30:00"), raw, folder)                   # 11:30 at night on the 11th
    live.run(utc("2026-11-12T12:00:00"), raw, folder)
    done = Ledger(folder).graded()
    by_day = {d: [g["last"] is None for g in done if g["date"] == d] for d in ("2026-11-10", "2026-11-11")}
    assert by_day["2026-11-10"] and not any(by_day["2026-11-10"])
    assert by_day["2026-11-11"] and all(by_day["2026-11-11"])


def test_a_score_for_a_game_that_has_not_tipped_is_ignored(raw, tmp_path):
    """The sample schedule already has every score in it, so a run on the 11th sees results from its own future."""
    assert live.run(utc("2026-11-11T07:20:00"), raw, tmp_path / "live")["results_added"] == 0
    assert Ledger(tmp_path / "live").results == []


def test_a_day_with_no_games(raw, tmp_path):
    s = pd.read_parquet(raw / NAMES["schedule"])
    s[~s.date.str.startswith(("2026-11-11", "2026-11-12"))].to_parquet(raw / NAMES["schedule"])
    row = live.run(utc("2026-11-11T12:00:00"), raw, tmp_path / "live")
    assert (row["games"], row["added"]) == (0, 0)
    assert not (tmp_path / "live" / "forecasts.csv").exists() and (tmp_path / "live" / "slate.json").exists()


def test_a_postponed_game_gets_no_forecast(raw, tmp_path, schedule):
    gid = int(schedule[schedule.day == "2026-11-11"].game_id.iloc[0])
    s = pd.read_parquet(raw / NAMES["schedule"])
    s.loc[s.game_id == gid, ["status_type_name", "status_type_completed", "home_score", "away_score"]] = ["STATUS_POSTPONED", True, 0, 0]
    s.to_parquet(raw / NAMES["schedule"])
    live.run(utc("2026-11-11T12:00:00"), raw, tmp_path / "live")
    live.run(utc("2026-11-12T12:00:00"), raw, tmp_path / "live")
    book = Ledger(tmp_path / "live")
    assert str(gid) not in {f["game_id"] for f in book.forecasts} | {r["game_id"] for r in book.results}


def test_a_missing_injury_file_falls_back_to_the_last_lineup(raw, tmp_path, box):
    (raw / NAMES["injuries"]).unlink()
    row = live.run(utc("2026-11-11T12:00:00"), raw, tmp_path / "live")
    book = Ledger(tmp_path / "live")
    assert row["note"] == "no injury file" and row["added"] == row["games"] > 0
    assert {f["lineup_from"] for f in book.forecasts} == {"last"} and {f["list_day"] for f in book.forecasts} == {""}
    f = book.forecasts[0]
    prior = box[(box.day < "2026-11-11") & (box.team_abbreviation == f["home"])]
    last = prior[prior.day == prior.day.max()]
    assert {p for p, *_ in book.lineups[f["lineup"]]["home"]["playing"]} == set(last.athlete_id) > set(last[last.minutes > 0].athlete_id)


def test_without_play_by_play_only_games_with_no_forecast_get_one(raw, tmp_path):
    folder, late = tmp_path / "live", utc("2026-11-11T23:35:00")
    (raw / NAMES["plays"]).rename(raw / "away")
    first = live.run(utc("2026-11-11T07:20:00"), raw, folder)
    assert first["added"] == first["games"] > 0 and "no play-by-play" in first["note"] and not (folder / "players.json").exists()
    (raw / "away").rename(raw / NAMES["plays"])
    second = live.run(utc("2026-11-11T12:20:00"), raw, folder)
    assert second["added"] == first["games"] and (folder / "players.json").exists()
    (raw / NAMES["plays"]).unlink()
    assert live.run(late, raw, folder)["added"] == 0


def test_a_change_in_the_spread_columns_costs_a_note_and_not_the_forecasts(raw, tmp_path):
    """The forecasts are saved after the run ends, so nothing that comes later in it may stop it."""
    folder, path = tmp_path / "live", raw / NAMES["plays"]
    live.run(utc("2026-11-10T12:20:00"), raw, folder)
    pd.read_parquet(path).drop(columns="home_team_spread").to_parquet(path)
    row = live.run(utc("2026-11-11T13:20:00"), raw, folder)
    book = Ledger(folder)
    assert row["added"] > 0 and row["results_added"] > 0 and "the closing spreads didn't work" in row["note"] and not book.yardsticks
    shutil.copy(FIXTURES / NAMES["plays"], path)
    live.run(utc("2026-11-11T15:20:00"), raw, folder)
    assert set(Ledger(folder).yardsticks) == {(r["game_id"], r["date"]) for r in book.results}


def test_a_games_ranges_hold_its_forecast(raw, tmp_path):
    live.run(utc("2026-11-11T07:20:00"), raw, tmp_path / "live")
    for f in Ledger(tmp_path / "live").forecasts:
        assert float(f["margin_low"]) < float(f["margin"]) < float(f["margin_high"]) and float(f["total_low"]) < float(f["total"]) < float(f["total_high"])
        assert (float(f["p_home"]) > .5) == (float(f["margin"]) > 0) or abs(float(f["margin"])) < .3


def test_a_game_under_way_keeps_its_numbers_for_the_player_page(raw, tmp_path):
    folder = tmp_path / "live"
    live.run(utc("2026-11-11T12:20:00"), raw, folder)
    before = json.loads((folder / "tonight.json").read_text(encoding="utf-8"))
    live.run(utc("2026-11-12T04:00:00"), raw, folder)                  # 11 at night, every game has started
    assert json.loads((folder / "tonight.json").read_text(encoding="utf-8"))["games"] == before["games"] != []


def test_rest_counts_a_game_whose_box_score_is_not_in_yet(box, schedule, injuries, plays, frozen):
    """At seven in the morning last night's box scores haven't arrived, and the teams still played."""
    day = "2026-11-05"
    played = schedule[schedule.day == "2026-11-04"]
    tonight = schedule[(schedule.day == day)]
    tired = set(played.home_id) | set(played.away_id)
    on_back_to_back = [g for g in tonight.itertuples() if {g.home_id, g.away_id} & tired]
    assert on_back_to_back
    early = box[box.day < "2026-11-04"]
    made, _, _, waiting, state, *_ = live.work_out(day, morning(day), early, schedule, injuries, plays, frozen, players=False)
    assert waiting == len(played) and state.results_through < "2026-11-04"
    rest = live.last_played(schedule, day)
    g = on_back_to_back[0]
    team = g.home_id if g.home_id in tired else g.away_id
    assert state.book.rest(int(team), np.datetime64(day), rest[int(team)]) == 1
    assert state.book.rest(int(team), np.datetime64(day)) > 1
    assert all(f["results_missing"] == waiting for f in made)


def test_a_score_that_disagrees_with_the_box_score_waits(raw, tmp_path, schedule):
    live.run(utc("2026-11-11T06:45:00"), raw, tmp_path / "live")
    gid = int(schedule[schedule.day == "2026-11-11"].game_id.iloc[0])
    s = pd.read_parquet(raw / NAMES["schedule"])
    s.loc[s.game_id == gid, "home_score"] += 1
    s.to_parquet(raw / NAMES["schedule"])
    row = live.run(utc("2026-11-12T12:00:00"), raw, tmp_path / "live")
    assert "disagree" in row["note"] and str(gid) not in {r["game_id"] for r in Ledger(tmp_path / "live").results}


# ------------------------------------------------------------------------------- downloads
class Answer:
    def __init__(self, data):
        self.data = data

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def read(self):
        return self.data


def test_a_download_that_arrives_cut_short_is_tried_again(tmp_path):
    answers = iter([b"PAR1 half a fi", b"<html>busy</html>", b"PAR1 whole PAR1"])
    path = sources.download("tag/x.parquet", tmp_path, wait=0, opener=lambda *a, **k: Answer(next(answers)))
    assert path.read_bytes() == b"PAR1 whole PAR1"


def test_a_bad_download_never_replaces_a_good_file(tmp_path):
    (tmp_path / "x.parquet").write_bytes(b"PAR1 good PAR1")
    with pytest.raises(OSError):
        sources.download("tag/x.parquet", tmp_path, tries=2, wait=0, opener=lambda *a, **k: Answer(b"nope"))
    assert (tmp_path / "x.parquet").read_bytes() == b"PAR1 good PAR1"
