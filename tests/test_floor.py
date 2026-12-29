"""Who was on the floor. One small game worked out by hand, and the real sample season against its box scores."""
import numpy as np

from nbaengine import floor

HOME, AWAY = [1, 2, 3, 4, 5], [11, 12, 13, 14, 15]
SIDE = {**dict.fromkeys([*HOME, 6], 0), **dict.fromkeys(AWAY, 1)}


def game(lines):
    """Lines of (period, seconds left, home score, away score, who, comes in, goes out)."""
    p, t, h, a, who, on, off = (np.array(c) for c in zip(*lines))
    return {"period_number": p, "start_quarter_seconds_remaining": t.astype(float), "home_score": h, "away_score": a, "athlete_id_1": who, "athlete_id_2": who * 0, "athlete_id_3": who * 0, "is_substitution": (on > 0) | (off > 0),
            "sub_in_player_id": on, "sub_out_player_id": off, "is_technical": np.zeros(len(p), bool), "offense_team_id": np.where(who > 10, 20, 10), "possession_number": np.arange(1, len(p) + 1), "home_luck": np.zeros(len(p)), "away_luck": np.zeros(len(p))}


def test_a_small_game_by_hand():
    """Player 6 comes in for player 5 halfway through the first quarter. In the second, player 5 never does a thing, and only his
    box score minutes show that he started it."""
    g = game([(1, 700, 2, 0, 1, 0, 0), (1, 360, 2, 0, 0, 6, 5), (1, 100, 2, 3, 11, 0, 0),
              *((2, 700 - 10 * i, 2, 3, p, 0, 0) for i, p in enumerate([1, 2, 3, 4, *AWAY])), (2, 5, 5, 3, 1, 0, 0)])
    minutes = {1: 24, 2: 24, 3: 24, 4: 24, 5: 18, 6: 6, **dict.fromkeys(AWAY, 24)}
    stints, mine = floor.rebuild(g, 10, SIDE, minutes, (set(HOME), set(AWAY)))
    assert [s[:4] for s in stints] == [(1, 360.0, 2, 0), (1, 360.0, 0, 3), (2, 720.0, 3, 0)]
    assert [s[8:13] for s in stints] == [(1, 2, 3, 4, 5), (1, 2, 3, 4, 6), (1, 2, 3, 4, 5)]
    assert mine == {p: float(m) for p, m in minutes.items()}


def test_a_substitution_split_over_two_lines_is_put_back_together():
    g = game([(1, 700, 2, 0, 1, 0, 0), (1, 360, 2, 0, 0, 0, 5), (1, 360, 2, 0, 0, 6, 0), (1, 100, 2, 3, 11, 0, 0)])
    assert floor.join_halves(g, SIDE) == []
    assert g["is_substitution"].tolist() == [False, True, False, False] and (g["sub_in_player_id"][1], g["sub_out_player_id"][1]) == (6, 5)


def test_every_kept_game_has_ten_players_the_whole_way(plays, box):
    stints, log, *_ = plays
    fives = stints[floor.FIVE].to_numpy()
    assert (np.diff(np.sort(fives, 1), axis=1) > 0).all(), "somebody is on the floor twice"
    seconds = stints.groupby("game_id").seconds.sum()
    assert ((seconds - 2880) % 300 == 0).all() and (seconds >= 2880).all()
    assert (log.why == "").mean() > .9 and log.average_off[log.why == ""].max() <= floor.AVERAGE_OFF


def test_the_points_add_up_to_the_final_scores(plays, box):
    stints = plays[0]
    got = stints.groupby("game_id")[["home_points", "away_points"]].sum()
    final = box.drop_duplicates(["game_id", "home_away"]).pivot(index="game_id", columns="home_away", values="team_score").loc[got.index]
    assert (got.home_points == final.home).all() and (got.away_points == final.away).all()


def test_a_players_side_is_always_his_team(plays, box):
    stints, team = plays[0], box.set_index(["game_id", "athlete_id"]).home_away
    for side, k in (("home", "h"), ("away", "a")):
        for i in range(1, 6):
            assert (team.loc[list(zip(stints.game_id, stints[f"{k}{i}"]))] == side).all()
