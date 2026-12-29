"""On-court ratings, tested on games played by made-up players whose true ratings are known."""
import numpy as np
import pandas as pd
import pytest

from nbaengine import oncourt
from nbaengine.floor import FIVE

SEASON, NOISE = 2027, 110.0                      # points per 100 possessions one possession is off by, about what real ones are


def league(seed: int, players: int = 120, stretches: int = 9000, pull: float = oncourt.PULL):
    """Twelve teams of ten. True ratings are spread the way the model believes they are."""
    rng = np.random.default_rng(seed)
    offense, defense = rng.normal(0, NOISE / np.sqrt(pull), (2, players))
    offense, defense = offense - offense.mean(), defense - defense.mean()
    teams = np.arange(players).reshape(-1, 10)
    rows = []
    for _ in range(stretches):
        h, a = rng.choice(len(teams), 2, replace=False)
        fives = [rng.choice(teams[t], 5, replace=False) for t in (h, a)]
        poss = rng.integers(2, 9)
        for off, dfn, edge in ((0, 1, 1.0), (1, 0, -1.0)):
            each = 112 + edge + offense[fives[off]].sum() - defense[fives[dfn]].sum()
            rows.append(((each + rng.normal(0, NOISE / np.sqrt(poss))) * poss / 100, poss))
        rows[-2:] = [(*rows[-2], *rows[-1], *np.sort(fives[0]), *np.sort(fives[1]))]
    t = pd.DataFrame(rows, columns=["home_points", "home_poss", "away_points", "away_poss", *FIVE])
    day = int(oncourt.number("2026-11-01"))
    return t.assign(home_luck=0.0, away_luck=0.0, day=day + np.arange(len(t)) * 40 // len(t), season=SEASON), offense, defense


def fit(stints, date="2026-12-31"):
    from nbaengine.book import Book
    return oncourt.track(stints, Book(), [], np.zeros(2 * len(oncourt.STATS)), [date], SEASON)


@pytest.fixture(scope="module")
def known():
    stints, offense, defense = league(1)
    return fit(stints), offense, defense


def test_it_finds_the_true_ratings(known):
    now, offense, defense = known
    assert np.corrcoef(now.ratings.sum(1), offense + defense)[0, 1] > .75
    assert abs(now.ratings.mean()) < .3


def test_the_ranges_hold_the_truth_about_as_often_as_they_say(known):
    """95% ranges on 120 players, for offense, defense and the two together."""
    now, offense, defense = known
    n = len(now.ids)
    sd = np.sqrt(np.diag(now.cover))
    both = np.sqrt(np.diag(now.cover[:n, :n]) + np.diag(now.cover[n:, n:]) + 2 * np.diag(now.cover[:n, n:]))
    inside = [np.mean(abs(now.ratings[:, 0] - offense) < 1.96 * sd[:n]), np.mean(abs(now.ratings[:, 1] - defense) < 1.96 * sd[n:]), np.mean(abs(now.ratings.sum(1) - offense - defense) < 1.96 * both)]
    assert all(.88 <= x <= 1 for x in inside), inside


def test_nothing_from_a_day_or_after_it_moves_that_mornings_ratings(known):
    stints, _, _ = league(2, stretches=2000)
    broken, day = stints.copy(), int(oncourt.number("2026-11-20"))
    broken.loc[broken.day >= day, ["home_points", "away_points"]] = 99
    a, b = (fit(t, "2026-11-20").ratings for t in (stints, broken))
    assert (broken.day >= day).any() and np.allclose(a, b, atol=1e-9)


def test_more_evidence_makes_a_range_narrower():
    few, many = (np.diag(fit(league(3, stretches=n)[0]).cover).mean() for n in (1500, 6000))
    assert many < few
