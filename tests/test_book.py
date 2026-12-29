import numpy as np
import pandas as pd

from nbaengine import sources, v1
from nbaengine.book import Book, share_minutes
from nbaengine.sources import STATS


def test_minutes_add_up_to_five_players_for_a_whole_game():
    for usual in ([36, 34, 30, 28, 25, 20, 15, 12, 10], [40] * 5, [48, 5, 5, 5, 5], [0, 0, 0, 0, 0, 0]):
        m = share_minutes(np.array(usual, float))
        assert abs(m.sum() - 240) < 1e-9
        assert (m >= 0).all()


def test_nobody_is_given_much_more_than_forty_minutes():
    m = share_minutes(np.array([38, 36, 33, 30, 28, 22, 18, 14, 9], float))
    assert m.max() < 42


def test_nothing_after_a_game_changes_what_was_known_before_it(box, injuries):
    """Scramble every box score from a day on, that day included. Every input for games up to that day has to stay put."""
    day = pd.Timestamp("2026-11-06")
    lists = sources.out_lists(injuries)
    rng = np.random.default_rng(1)
    broken = box.copy()
    late = (broken.day >= day).to_numpy()
    for c in ("minutes", *STATS):
        broken.loc[late, c] = rng.permutation(broken.loc[late, c].to_numpy()) * 3 + 1
    broken["team_score"] += np.where(late & (broken.home_away == "home"), 90, 0)
    true, _ = v1.replay([box], lists)
    changed, _ = v1.replay([broken], lists)
    known = ["game_id", "list_day", *v1.TEAM, *v1.diff("last"), *v1.diff("list"), *v1.both("last"), *v1.both("list")]
    first = true.day <= day
    assert (true.day == day).sum() > 3 and (true.day > day).sum() > 10
    pd.testing.assert_frame_equal(true[first][known], changed[first][known])
    assert not np.allclose(true[true.day > day][v1.TEAM[0]], changed[changed.day > day][v1.TEAM[0]])


def test_the_league_average_never_includes_the_same_day(box):
    games, _ = v1.replay([box])
    a, _ = v1.add_levels(games, 100)
    day = pd.Timestamp("2026-11-05")
    other = games.copy()
    other.loc[other.day >= day, "total"] += 100
    b, _ = v1.add_levels(other, 100)
    same = a.day <= day
    pd.testing.assert_series_equal(a.level[same], b.level[same])
    assert (a.level[a.day > day] < b.level[b.day > day]).all()


def test_a_player_who_has_moved_is_dropped_from_his_old_team():
    b = Book()
    b.players = {p: [100.0, np.ones(14), 20.0, 1, 2027] for p in range(8)}
    b.lineups = {1: [list(range(8))]}
    b.players[3][3] = 2
    assert 3 not in b.available(1, set())
    assert 3 in b.available(1, set(), drop_moved=False)
    assert b.available(1, {0, 1}) == [2, 4, 5, 6, 7]


def test_all_star_sides_are_left_out(box):
    odd = box.copy()
    gid = odd.game_id.iloc[0]
    odd.loc[(odd.game_id == gid) & (odd.home_away == "home"), "team_id"] = 32
    assert gid not in set(v1.replay([odd])[0].game_id)
    assert gid in set(v1.replay([box])[0].game_id)


def test_an_evening_game_never_knows_about_an_afternoon_one(box):
    """A player leaves one team and plays for another in an earlier game on the same day. That morning nobody knew."""
    day = pd.Timestamp("2026-11-06")
    games = box[box.day == day].drop_duplicates(["game_id", "team_id"])
    first, last = games.game_id.iloc[0], games.game_id.iloc[-1]
    new_team, old_team = int(games[games.game_id == first].team_id.iloc[0]), int(games[games.game_id == last].team_id.iloc[0])
    before = box[(box.day < day) & (box.team_id == old_team) & (box.minutes > 20)]
    mover = int(before.athlete_id.iloc[-1])
    moved = box.copy()
    here = (moved.game_id == first) & (moved.team_id == new_team)
    moved.loc[moved.index[here][0], "athlete_id"] = mover
    moved = moved[~((moved.day == day) & (moved.team_id == old_team) & (moved.athlete_id == mover))]
    known = [*v1.TEAM, *v1.diff("last"), *v1.diff("list")]
    a, b = (v1.replay([x])[0].set_index("game_id").loc[last, known].astype(float) for x in (box, moved))
    pd.testing.assert_series_equal(a, b)
