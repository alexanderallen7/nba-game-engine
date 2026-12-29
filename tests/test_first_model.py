"""My first model, rebuilt so later seasons can be compared with it."""
import numpy as np
from conftest import FIXTURES, NAMES

from nbaengine import config, first_model, lines


def test_the_daily_job_gets_the_same_first_model_as_the_history_run(history):
    got = first_model.yardsticks(FIXTURES, lines.from_plays(FIXTURES / NAMES["plays"]))
    want = history[history.p_rebuilt.notna()].set_index("game_id").p_rebuilt
    both = [(float(v["p_first"]), want[g]) for g, v in got.items() if g in want.index]
    assert len(both) > 100 and max(abs(a - b) for a, b in both) < .0001


def test_the_line_is_the_home_teams_and_agrees_with_its_probability():
    for v in first_model.yardsticks(FIXTURES, lines.from_plays(FIXTURES / NAMES["plays"])).values():
        m, p = float(v["line_margin"]), float(v["p_line"])
        assert abs(m) < 1 or (m > 0) == (p > .5)


def test_a_games_own_result_is_not_in_its_inputs():
    t, players = first_model.team_games(FIXTURES, [config.SEASON])
    last = t.day.max()
    broken, minutes = t.copy(), players.copy()
    broken.loc[broken.day == last, ["points", "against", "assists", "fg"]] = 7
    minutes.loc[minutes.day == last, "minutes"] = 0
    a, cols, _ = first_model.features(t, players)
    b, _, _ = first_model.features(broken, minutes)
    a, b = (x[x.day == last].set_index("game_id").sort_index() for x in (a, b))
    assert len(a) > 2 and np.allclose(a[cols].astype(float), b[cols].astype(float))
