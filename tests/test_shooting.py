import numpy as np
import pandas as pd
import pytest

from nbaengine import shooting
from nbaengine.shooting import FREE, THREE

DAY = pd.to_datetime(["2026-11-01", "2026-11-01", "2026-11-03"]).to_numpy()


def test_a_shooters_average_never_includes_the_day_itself():
    """A player who makes both of his free throws one day and misses one two days later."""
    kind, made, who = np.array([FREE] * 3), np.array([True, True, False]), np.array([7] * 3)
    t = shooting.averages(shooting.attempts(kind, made, who, DAY)).set_index("day").average
    pull, league = shooting.PULL[FREE], shooting.LEAGUE[FREE]
    assert t.loc["2026-11-01"] == pytest.approx(league) and t.loc["2026-11-03"] == pytest.approx((2 + league * pull) / (2 + pull))


def test_luck_by_hand():
    """A made free throw from a 76% shooter is worth .24 less. Half of a missed three from a 35.5% shooter comes back."""
    kind, made, who = np.array([FREE, THREE, 0]), np.array([True, False, True]), np.array([7, 7, 7])
    average = shooting.averages(shooting.attempts(kind, made, who, DAY))
    assert shooting.luck(kind, made, who, DAY, average).tolist() == pytest.approx([.76 - 1, .5 * 3 * .355, 0])


def test_which_plays_count_as_threes():
    plays = pd.DataFrame([
        ("misses 26-foot three point jumper", 0, False, 0, np.nan),            # older files: the words say so
        ("misses 25-foot jumper", 0, False, 0, np.nan),                        # or the distance does
        ("misses 24-foot two point shot", 0, False, 0, np.nan),
        ("makes 25-foot jumper", 0, True, 3, np.nan),
        ("misses 60-foot heave", 0, False, 0, 3),                              # nobody's average says much about those
        ("blocks 24-foot jumper", 24, False, 0, 3),
        ("makes free throw 1 of 2", 0, True, 1, np.nan)], columns=["text", "shot_distance", "scoring_play", "score_value", "points_attempted"]).assign(type_text="", shooting_play=True)
    assert shooting.shots(plays)[0].tolist() == [THREE, THREE, 0, THREE, 0, THREE, FREE]


def test_the_sample_seasons_tries_match_the_box_scores(plays, box):
    tries = plays[4]
    mine = tries[tries.kind == FREE].groupby("who").tries.sum()
    real = box.groupby("athlete_id").free_throws_attempted.sum()
    both = pd.concat([mine.rename("mine"), real[real > 0].rename("real")], axis=1).fillna(0)
    assert (both.mine == both.real).mean() > .95
