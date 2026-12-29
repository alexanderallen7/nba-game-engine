import numpy as np
import pytest

from nbaengine import simulate as sim
from nbaengine.v3 import FIRST_SPREAD


@pytest.fixture(scope="module")
def played(frozen):
    """Nine games from one-sided to even, 20,000 times each."""
    margin, total, poss = np.repeat([-12.0, 0.0, 7.0], 3), np.tile([205.0, 228.0, 246.0], 3), np.tile([92.0, 98.0, 103.0], 3)
    return margin, total, *sim.play(margin, total, poss, frozen["list"]["spread"], frozen["endings"])


def test_no_game_ends_tied(played):
    *_, home, away = played
    assert home.shape[1] == sim.GAMES and (home != away).all() and min(home.min(), away.min()) > 25


def test_the_average_game_is_the_forecast(played):
    margin, total, home, away = played
    assert abs((home - away).mean(1) - margin).max() < .15 and abs((home + away).mean(1) - total).max() < .15


def test_the_win_probability_agrees_with_the_margin(played):
    """It has to rise with the margin, sit at half when the margin is zero, and be what a bell curve that wide would give."""
    margin, _, home, away = played
    p, wide = (home > away).mean(1), (home - away).std(1)
    assert np.allclose(p[3:6], .5, atol=.012) and p[:3].max() < p[3:6].min() < p[6:].min()
    assert max(abs(p - [sim.NORMAL.cdf(m / s) for m, s in zip(margin, wide)])) < .02


def test_the_chances_at_every_spread_agree_with_each_other(played):
    *_, home, away = played
    d = home - away
    cover = np.array([(d > k).mean(1) for k in range(-20, 21)])
    assert (np.diff(cover, axis=0) <= 0).all() and np.allclose(cover[20], (home > away).mean(1))


def test_the_grid_gives_what_playing_the_game_gives(frozen):
    """The browser and the history read win probability off a grid. Between its points it has to stay close to the real thing."""
    part, rng = frozen["list"], np.random.default_rng(4)
    margin, total, poss = rng.uniform(-18, 18, 25), rng.uniform(200, 250, 25), rng.uniform(90, 106, 25)
    home, away = sim.play(margin, total, poss, part["spread"], frozen["endings"])
    assert abs(sim.look_up(np.array(part["curve"]), margin, total, poss) - (home > away).mean(1)).max() < .012


def test_a_faster_game_is_wider(frozen):
    wide = [np.std(np.subtract(*sim.play(0.0, 225.0, p, FIRST_SPREAD, frozen["endings"]))) for p in (85.0, 105.0)]
    assert wide[1] > wide[0]
