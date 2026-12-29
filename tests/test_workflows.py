"""The schedule has to leave room for GitHub starting a job hours late."""
import itertools
import re
from pathlib import Path

from nbaengine import config

TEXT = (config.ROOT / ".github" / "workflows" / "forecast.yml").read_text(encoding="utf-8")


def starts() -> list[int]:
    """Every scheduled start, in minutes after midnight UTC."""
    out = []
    for minute, hours in re.findall(r'cron: "(\d+) ([\d,]+) \* ', TEXT):
        out += [int(h) * 60 + int(minute) for h in hours.split(",")]
    return sorted(out)


def test_ten_runs_a_day_spread_out():
    s = starts()
    assert len(s) == 10 and max(b - a for a, b in itertools.pairwise(s[1:])) <= 180


def test_a_run_five_hours_late_still_beats_the_earliest_tip():
    injury_list, box_scores, earliest_tip = 6 * 60 + 45, 12 * 60 + 30, 15 * 60 + 30
    assert any(t > injury_list and t + 5 * 60 < earliest_tip - 10 for t in starts())
    assert any(t > box_scores and t < earliest_tip - 60 for t in starts())


def test_forecasts_are_saved_before_the_site_is_built():
    assert TEXT.index("Save the record") < TEXT.index("Build the site")
    assert "cancel-in-progress: false" in TEXT and "--force" not in TEXT


def test_months_cover_the_season():
    assert set(re.findall(r'\* \* ?([\d,-]+) \*"|\* ([\d,-]+) \*"', TEXT)) and TEXT.count("1-6,10-12") == 4


def test_nothing_from_the_private_folders_is_tracked():
    ignored = (config.ROOT / ".gitignore").read_text(encoding="utf-8").split()
    assert {"data/", "private/", "preview/"} <= set(ignored) and Path(config.ROOT / "models").exists()
