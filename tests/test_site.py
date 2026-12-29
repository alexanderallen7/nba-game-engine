import json
import re
import shutil

import pytest
from conftest import NAMES, utc

from nbaengine import config, live, picture, record, sitebuild
from nbaengine.ledger import Ledger
from nbaengine.results import Results, load_all, markdown


@pytest.fixture(scope="module")
def week(tmp_path_factory):
    """Four days of the sample season run the way the job runs, with one day where every run came too late."""
    from conftest import FIXTURES
    raw, folder = tmp_path_factory.mktemp("raw"), tmp_path_factory.mktemp("week") / "live"
    for k in NAMES:
        shutil.copy(FIXTURES / NAMES[k], raw / NAMES[k])
    for t in ("2026-11-08T08:00", "2026-11-08T18:00", "2026-11-09T08:00", "2026-11-10T08:00", "2026-11-12T04:45", "2026-11-12T13:00"):
        live.run(utc(t + ":00"), raw, folder)
    return folder


def test_every_page_builds_and_every_number_checks_out(week, tmp_path):
    used = sitebuild.build(week, tmp_path / "out")
    assert set(used) == {name for name, _ in sitebuild.PAGES} and all(used.values())
    page = (tmp_path / "out" / "record.html").read_text(encoding="utf-8")
    assert "Missed" in page and "no score yet" in page and "Last one before tip" in page


def test_the_site_builds_before_the_first_run(tmp_path):
    sitebuild.build(tmp_path / "nothing", tmp_path / "out")
    assert "hasn't run yet" in (tmp_path / "out" / "index.html").read_text(encoding="utf-8")


def test_the_site_builds_from_the_real_record(tmp_path):
    sitebuild.build(config.LIVE, tmp_path / "out")


@pytest.mark.parametrize("old,new", [
    (lambda h: re.search(r'data-how="pct">(\d+)%', h).group(0), 'data-how="pct">1%'),
    (lambda h: "<h2>In short</h2>", "<h2>In short</h2><p>It got 61 games right.</p>"),
    (lambda h: "<h2>In short</h2>", "<h2>In short</h2><p>This finds an edge.</p>"),
    (lambda h: "<h2>In short</h2>", "<h2>In short</h2><p>A pause \u2014 and more.</p>"),
])
def test_a_wrong_or_loose_number_stops_the_build(week, tmp_path, old, new):
    sitebuild.build(week, tmp_path / "out")
    html = (tmp_path / "out" / "index.html").read_text(encoding="utf-8")
    registry, facts = {**load_all(), **record.numbers(Ledger(week)).entries}, sitebuild.Facts(week)
    assert sitebuild.check(html, "index.html", registry, facts) > 50
    with pytest.raises(sitebuild.SiteError):
        sitebuild.check(html.replace(old(html), new, 1), "index.html", registry, facts)


def test_two_chances_always_add_up():
    for p in ("0.4950", "0.5050", "0.5000", "0.3349", "0.9999", "0.4898"):
        home, away = (int(sitebuild.shown(p, how)[:-1]) for how in ("pct", "other_pct"))
        assert home + away == 100


def test_the_live_numbers_match_the_ledger(week):
    """Work the record out again by hand, from the files."""
    res = record.numbers(Ledger(week))
    games = [g for g in Ledger(week).graded() if g["last"]]
    assert res.get("live.graded")["value"] == len(games) > 10 and res.get("live.missed")["value"] > 0
    brier = sum((float(g["last"]["p_home"]) - g["home_won"]) ** 2 for g in games) / len(games)
    miss = sum(abs(float(g["first"]["margin"]) - (int(g["home_score"]) - int(g["away_score"]))) for g in games) / len(games)
    assert res.get("live.last.brier")["value"] == pytest.approx(brier) and res.get("live.first.margin")["value"] == pytest.approx(miss)


def test_the_committed_numbers_match_the_committed_record():
    Ledger(config.LIVE).verify()
    saved = Results.load(config.RESULTS / "live.json").entries
    if saved or Ledger(config.LIVE).forecasts:
        assert json.loads(json.dumps(record.numbers(Ledger(config.LIVE)).entries)) == saved
    assert (config.ROOT / "RESULTS.md").read_text(encoding="utf-8") == markdown(load_all())


def test_the_readme_chart_matches_the_registry():
    for theme in picture.THEMES:
        assert (picture.FOLDER / f"steps-{theme}.svg").read_text(encoding="utf-8") == picture.draw(load_all(), theme), "run picture.save()"


def test_readme_numbers_come_from_the_registry():
    text, registry = (config.ROOT / "README.md").read_text(encoding="utf-8"), load_all()
    marks = re.findall(r"<!--([rc]):([\w.]+)-->(.*?)<!--/-->", text)
    assert len(marks) > 10
    for kind, key, said in marks:
        assert (registry[key]["text"] if kind == "r" else sitebuild.shown(sitebuild.setting(key), "0")) == said, key
    left = re.sub(r"<!--[rc]:.*?<!--/-->|```.*?```|\]\([^)]*\)|`[^`]*`|https?://\S+|\[alexanderallen7[^\]]*\]", " ", text, flags=re.DOTALL)
    for pattern in (*sitebuild.ALLOWED, r"Python 3\.11", r"(?m)^[1-4]\. "):
        left = re.sub(pattern, " ", left)
    assert not re.search(r"\d", left), re.search(r".{0,30}\d.{0,30}", left).group(0)
    assert not sitebuild.BANNED.search(left)
