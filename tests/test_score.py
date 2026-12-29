import numpy as np
import pytest
from sklearn.metrics import log_loss, roc_auc_score

from nbaengine import score


@pytest.fixture
def made_up():
    rng = np.random.default_rng(0)
    p = rng.uniform(.05, .95, 400).round(2)
    return p, (rng.uniform(size=400) < p).astype(int)


def test_scores_match_scikit_learn(made_up):
    p, won = made_up
    assert score.auc(p, won) == pytest.approx(roc_auc_score(won, p))
    assert score.log_loss(p, won).mean() == pytest.approx(log_loss(won, p))
    assert score.brier([.7, .2], [1, 1]).tolist() == pytest.approx([.09, .64])


def test_moneyline_margin_comes_out_in_proportion():
    assert score.no_margin([-110], [-110])[0] == pytest.approx(.5)
    assert score.no_margin([-200], [170])[0] == pytest.approx((200 / 300) / (200 / 300 + 100 / 270))


def test_the_range_resamples_days_and_not_games():
    """Thirty games that all share one result a day are only as good as their days."""
    days = np.repeat(np.arange(20), 30)
    values = np.repeat(np.random.default_rng(3).normal(size=20), 30)
    low, high = score.day_range(values, days, draws=2000)
    low1, high1 = score.day_range(values, np.arange(600), draws=2000)
    assert high - low > 4 * (high1 - low1)
    assert low < values.mean() < high


def test_calibration_groups_cover_every_game(made_up):
    c = score.calibration(*made_up)
    assert c.games.sum() == 400 and c.forecast.is_monotonic_increasing
