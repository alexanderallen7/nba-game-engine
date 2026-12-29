"""Reproduce the plan's section 2 from the full downloads. Runs on the laptop and is skipped where the files aren't."""
import os
from pathlib import Path

import pytest

from nbaengine import config, lines, score, sources, v1

ODDS = Path(os.environ.get("NBAENGINE_ODDS", config.ROOT.parent / "nba-winpred" / "data" / "raw" / "nba_2008-2025.csv"))
pytestmark = pytest.mark.skipif(not (ODDS.exists() and (config.RAW / "player_box_2008.parquet").exists()), reason="needs the full downloads")


@pytest.fixture(scope="module")
def games():
    """The rough model's own rules: every game in the files, All-Star games included."""
    boxes = (sources.read_box(config.RAW / f"player_box_{y}.parquet") for y in range(2008, 2027))
    g, _ = v1.replay(boxes, None, drop_moved=False, teams=None)
    return v1.walk(g, names=("elo", "last", "played"))


def test_moneyline_table(games):
    d = lines.matched(games, ODDS)
    d = d[(d.season >= 2010) & d.line_p.notna() & (d.day <= "2022-12-22")]
    assert len(d) == 15891
    want = {"p_elo": (.713, .2109), "p_last": (.720, .2090), "p_played": (.727, .2067), "line_p": (.736, .2034)}
    for col, (auc, brier) in want.items():
        assert round(score.auc(d[col], d.win), 3) == auc and round(score.brier(d[col], d.win).mean(), 4) == brier


def test_margin_table(games):
    d = lines.matched(games, ODDS)
    d = d[(d.season >= 2010) & d.line_margin.notna()]
    assert len(d) == 19101
    for col, miss in {"m_elo": 10.01, "m_last": 9.92, "m_played": 9.89, "line_margin": 9.68}.items():
        assert round((d.margin - d[col]).abs().mean(), 2) == miss


def test_last_season(games):
    d = games[(games.season == 2026) & (games.season_type == 2)].copy()
    d["line"] = d.game_id.map(lines.from_plays(config.RAW / "play_by_play_2026.parquet"))
    d = d[d.line.notna()]
    assert len(d) == 1230
    for col, miss in {"m_elo": 11.41, "m_last": 11.27, "m_played": 11.17, "line": 10.85}.items():
        assert round((d.margin - d[col]).abs().mean(), 2) == miss
