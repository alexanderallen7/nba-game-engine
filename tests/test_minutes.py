import numpy as np
import pandas as pd
import pytest
from conftest import utc
from test_live import morning

from nbaengine import live, sources, v2, v3
from nbaengine.minutes import BASE
from nbaengine.sources import STATS


@pytest.fixture(scope="module")
def walked(box, injuries, frozen):
    """The sample season with every player who might play, and the live model."""
    games, rows, _, _ = v2.gather([box], injuries, *v3.fresh(frozen))
    return frozen, games, rows


def chances(model, rows):
    a = v2.lineup(rows, "list")
    return a, *v2.with_list(rows, a, model["minutes"]["told"], model["listed"])


def test_stars_get_about_the_minutes_they_play(walked):
    """The reason version 2 exists. Version 1 gave them three minutes too few."""
    model, _, rows = walked
    a, _, said = chances(model, rows)
    star = (rows.base[a.at, 0] >= 32) & (rows.minutes[a.at] > 0)
    got = rows.minutes[a.at][star].mean()
    b, before = v2.old_minutes(rows, "list")
    old = before[(rows.base[b.at, 0] >= 32) & (rows.minutes[b.at] > 0)].mean()
    assert star.sum() > 300 and abs(said[star].mean() - got) < 1 and old < got - 2


def test_fewer_minutes_go_to_the_wrong_player_than_before(walked):
    model, games, rows = walked
    a, _, said = chances(model, rows)
    b, before = v2.old_minutes(rows, "list")
    new, old = v2.on_the_wrong_player(rows, a, said, 2 * len(games)), v2.on_the_wrong_player(rows, b, before, 2 * len(games))
    assert new.mean() < old.mean() - 4


def test_minutes_on_the_wrong_player_by_hand():
    """One team. Thirty expected and forty played, ten expected and none played, and one nobody expected who played ten."""
    f = np.array([True, True, False])
    rows = v2.Rows(np.zeros((3, 13)), np.zeros((3, 7)), np.zeros((3, 14)), np.zeros(3, int), np.arange(3), np.array([40.0, 0.0, 10.0]), {"list": f}, f, ~f, ~f)
    a = v2.Lineup(np.array([0, 1]), np.array([0, 0]), np.array([0]), np.empty((2, 0)))
    assert v2.on_the_wrong_player(rows, a, np.array([30.0, 10.0]), 1).tolist() == [15.0]


def test_every_chance_is_a_chance_and_every_team_adds_up(walked):
    model, _, rows = walked
    a, chance, said = chances(model, rows)
    assert ((chance > 0) & (chance <= model["listed"]["most"])).all() and model["listed"]["most"] < .99 and (said > 0).all() and said.max() < 48
    assert np.allclose(np.bincount(a.side, said), 240)


def test_when_a_star_is_out_his_minutes_go_to_the_others(box, schedule, injuries, plays, frozen):
    day = "2026-11-05"
    made = live.work_out(day, morning(day), box, schedule, injuries, plays, frozen, players=False).made
    side = made[0]["lineup"]["home"]["playing"]
    star, team = side[0][0], int(schedule[schedule.game_id == made[0]["game_id"]].home_id.iloc[0])
    newest = injuries[injuries.day == day].iloc[:1].assign(athlete_id=star, team_id=team, status="Out", told_at=pd.NaT)
    without = live.work_out(day, morning(day), box, schedule, pd.concat([injuries, newest]), plays, frozen, players=False).made
    after = {p: m for p, _, m, _ in without[0]["lineup"]["home"]["playing"]}
    assert star not in after and abs(sum(after.values()) - 240) < 1
    assert all(after[p] >= m for p, _, m, _ in side[1:]) and sum(after[p] - m for p, _, m, _ in side[1:]) > 20


def test_day_to_day_lowers_a_players_chance_and_minutes(box, schedule, injuries, plays, frozen):
    day = "2026-11-05"
    made = live.work_out(day, morning(day), box, schedule, injuries, plays, frozen, players=False).made
    p, _, m, c = made[0]["lineup"]["home"]["playing"][0]
    team = int(schedule[schedule.game_id == made[0]["game_id"]].home_id.iloc[0])
    line = injuries[injuries.day == day].iloc[:1].assign(athlete_id=p, team_id=team, status="Day-To-Day", told_at=pd.NaT)
    doubt = live.work_out(day, morning(day), box, schedule, pd.concat([injuries, line]), plays, frozen, players=False).made
    m2, c2 = next((m, c) for q, _, m, c in doubt[0]["lineup"]["home"]["playing"] if q == p)
    assert c > .9 and c2 < .7 and m2 < m - 5


def test_nothing_after_a_game_changes_what_was_known_before_it(box, injuries, frozen):
    """Scramble every box score from a day on: minutes, stats, who started and who could have played."""
    day = pd.Timestamp("2026-11-06")
    rng, broken = np.random.default_rng(1), box.copy()
    late = (broken.day >= day).to_numpy()
    for c in ("minutes", "starter", "ready", "hurt", *STATS):
        broken.loc[late, c] = rng.permutation(broken.loc[late, c].to_numpy())
    broken["ready"] |= broken.minutes > 0
    sheets = []
    for b in (box, broken):
        games, rows, _, _ = v2.gather([b], injuries, *v3.fresh(frozen))
        keep = rows.known & (np.repeat(games.day.to_numpy(), 2)[rows.side] <= day)
        sheets.append((rows.side[keep], rows.player[keep], rows.base[keep], rows.team[keep], rows.rates[keep], rows.kinds["list"][keep], rows.kinds["last"][keep], rows.unseen[keep]))
    assert len(sheets[0][0]) > 2000
    for a, b in zip(*sheets):
        assert np.array_equal(a, b)


def test_a_list_from_after_the_game_day_is_never_read():
    t = pd.DataFrame({"day": ["2026-11-01", "2026-11-10", "2026-11-12"], "athlete_id": [1, 2, 3], "status": ["Out", "Day-To-Day", "Out"]})
    news = sources.News(t)
    assert news.on("2026-11-11") == ("2026-11-10", {2: "Day-To-Day"}, {1, 2})
    assert news.on("2026-11-16") == (None, {}, set())
    assert news.on("2026-11-12") == ("2026-11-12", {3: "Out"}, {1, 2, 3})
    assert news.on("2026-11-14")[2] == {1, 2, 3}                        # the 1st is thirteen days back
    assert sources.News(None).on("2026-11-12") == (None, {}, set())


def test_an_old_list_is_put_back_to_how_it_stood_overnight():
    """Saved in the afternoon: one player ruled out before the overnight copy, one after it, and one upgraded after it."""
    at = lambda *text: pd.to_datetime(list(text), utc=True)
    t = pd.DataFrame({"day": ["2026-11-10"] * 3 + ["2026-11-11"] * 3, "athlete_id": [1, 2, 4, 1, 3, 2], "status": ["Out", "Out", "Out", "Out", "Out", "Day-To-Day"],
                      "told_at": at("2026-11-09T22:00Z", "2026-11-09T22:00Z", "2026-11-09T22:00Z", "2026-11-11T02:00Z", "2026-11-11T21:00Z", "2026-11-11T18:00Z")})
    assert sources.News(t, overnight=True).on("2026-11-11") == ("2026-11-11", {1: "Out", 2: "Out"}, {1, 2, 4})
    assert sources.News(t).on("2026-11-11")[1] == {1: "Out", 3: "Out", 2: "Day-To-Day"}
    assert sources.News(t, overnight=True).on("2026-11-12")[1] == {1: "Out", 3: "Out", 2: "Day-To-Day"}      # a day later all of it is known
    noon = sources.known_by(t, "2026-11-11", utc("2026-11-11T19:00:00"))
    assert sources.News(noon).on("2026-11-11")[1] == {1: "Out", 2: "Day-To-Day"}
    assert len(sources.known_by(t, "2026-11-11", utc("2026-11-11T22:00:00"))) == 6


def test_no_overnight_list_holds_an_entry_from_later_that_day(injuries):
    late = 0
    for day in sorted(set(injuries.day)):
        limit = pd.Timestamp(f"{day}T{sources.OVERNIGHT}+00:00")
        assert not (sources.standing(injuries, day).told_at > limit).any(), day
        late += int((injuries.told_at[injuries.day == day] > limit).sum())
    assert late > 50                                                   # the files as saved are full of them


def test_the_columns_line_up(walked):
    model, _, rows = walked
    assert rows.base.shape[1] == len(BASE)
    for kind, fitted in model["minutes"].items():
        assert v2.lineup(rows, kind).x.shape[1] == len(fitted["mean"]) == len(fitted["minutes"]["coef"])
