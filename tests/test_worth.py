"""The player page's arithmetic: Python against the JavaScript that runs in the browser, and both against common sense."""
import itertools
import json
import shutil
import subprocess

import numpy as np
import pytest
from test_live import morning

from nbaengine import config, live, sources, v3, worth

DAY = "2026-11-11"
NODE = shutil.which("node")
SCRIPT = """
const W = require(process.argv[1]), fs = require("fs"), d = JSON.parse(fs.readFileSync(process.argv[2]));
console.log(JSON.stringify(d.asks.map(([g, moves]) => { const r = W.again(d.model, d.games[g], moves); return [r.margin, r.p, r.now.map(s => s.minutes), r.now.map(s => s.chance), r.check]; })));
"""


@pytest.fixture(scope="module")
def night(box, schedule, injuries, plays, frozen):
    return live.work_out(DAY, morning(DAY), box, schedule, injuries, plays, frozen)


@pytest.fixture(scope="module")
def python(night, schedule, injuries, frozen):
    """The same questions answered from the full model, with nothing rounded."""
    state, news = night.state, sources.News(sources.known_by(injuries, DAY, morning(DAY))).on(DAY)

    def again(game: dict, moves: dict) -> tuple[float, float, list, list]:
        g = schedule[schedule.game_id == game["game_id"]].iloc[0]
        rest_from, sums, minutes, chances = live.last_played(schedule, DAY), [], [], []
        for us, them in ((g.home_id, g.away_id), (g.away_id, g.home_id)):
            rest = state.book.rest(us, np.datetime64(DAY), rest_from.get(us))
            team = live.sheet_of(state, us, them, us == g.home_id, rest, False, np.datetime64(DAY), news)
            at = {str(p): i for i, p in enumerate(team.players.tolist())}
            c, m = worth.change(team, frozen, [at[p] for p, x in moves.items() if x == "out" and p in at], [at[p] for p, x in moves.items() if x == "in" and p in at])
            sums.append(live.sums_of(team, m)), minutes.append(m), chances.append(c)
        part = frozen[game["kind"]]
        pace = np.array([state.pace.now(), state.pace.team(g.home_id), state.pace.team(g.away_id)])
        margin, total, poss = v3.means(part, frozen["elo"], np.array(game["team"]), *sums, state.level, pace)
        return margin, float(v3.sim.look_up(part["curve"], margin, total, poss)), minutes, chances
    return again


def asks(night) -> list:
    """Every game as it stands, then each regular sitting, a pair sitting, everybody out who could come back, and a bench cleared."""
    out = []
    for i, g in enumerate(night.games):
        out.append([i, {}])
        for s in g["sides"]:
            on = sorted((p for p in s["players"] if p["in"]), key=lambda p: -p["base"][0])
            out += [[i, {str(p["id"]): "out"}] for p in on[:6]] + [[i, {str(p["id"]): "out" for p in on[:2]}], [i, {str(p["id"]): "out" for p in on[6:9]}]]
            out += [[i, {str(p["id"]): "in"}] for p in s["players"] if not p["in"]] + [[i, {str(p["id"]): "in"}] for p in on if p["times"] < 1]
    return out


@pytest.mark.skipif(NODE is None, reason="needs node")
def test_the_browser_gets_the_same_answer_as_python(night, python, frozen, tmp_path):
    questions = asks(night)
    data = json.loads(json.dumps({"model": live.for_browser(frozen), "games": night.games, "asks": questions}))
    (tmp_path / "data.json").write_text(json.dumps(data), encoding="utf-8")
    got = json.loads(subprocess.run([NODE, "-e", SCRIPT, str(config.SITE / "assets" / "worth.js"), str(tmp_path / "data.json")], capture_output=True, text=True, check=True).stdout)
    kinds = {x for _, moves in questions for x in moves.values()}
    assert len(got) == len(questions) > 60 and kinds == {"in", "out"}
    for (i, moves), (margin, p, minutes, chances, _) in zip(questions, got):
        game = night.games[i]
        before, now = python(game, {}), python(game, moves)
        assert abs(margin - now[0]) < .01, "the plan allows a tenth of a point"
        assert abs(p - (game["p_home"] + now[1] - before[1])) < .001
        for mine, theirs in itertools.chain(zip(minutes, now[2]), zip(chances, now[3])):
            assert np.allclose(mine, theirs, atol=.02)


def test_as_posted_the_page_shows_the_posted_forecast(night, python):
    for g, f in zip(night.games, night.made):
        margin, p, *_ = python(g, {})
        assert abs(margin - float(f["margin"])) < .006 and abs(p - float(f["p_home"])) < .005


def test_when_somebody_sits_his_minutes_are_all_handed_out(night, python):
    for g in night.games:
        star = max((p for p in g["sides"][0]["players"] if p["in"]), key=lambda p: p["base"][0])
        _, _, minutes, _ = python(g, {str(star["id"]): "out"})
        assert all(abs(m.sum() - 240) < 1e-6 for m in minutes)
        assert minutes[0][[p["id"] for p in g["sides"][0]["players"]].index(star["id"])] == 0


def test_the_players_page_ranks_people_worth_ranking(night):
    rows = night.players["players"]
    assert len(rows) > 200 and rows == sorted(rows, key=lambda r: (-r["worth"], r["id"]))
    names = [r["name"] for r in rows[:12]]
    assert {"Nikola Jokic", "Shai Gilgeous-Alexander", "Victor Wembanyama"} <= set(names)
    for r in rows:
        assert r["worth_low"] < r["worth"] < r["worth_high"] and r["net_low"] < r["net"] < r["net_high"]
        assert len(r["path"]) == len(night.players["dates"]) and r["minutes"] >= live.RATED_MINUTES


def test_a_players_value_is_the_change_in_an_even_game(night, frozen, injuries):
    """Work one out the long way: a margin with him less a margin without him, against a team that makes it even."""
    state, r = night.state, night.players["players"][0]
    team_id = state.book.players[r["id"]][3]
    team = live.sheet_of(state, team_id, -1, True, 2, False, np.datetime64(DAY), sources.News(sources.known_by(injuries, DAY, morning(DAY))).on(DAY))
    k = team.players.tolist().index(r["id"])
    part, level, pace = frozen["list"], state.level, np.array([state.pace.now(), 0, 0])
    here, gone = (live.sums_of(team, worth.change(team, frozen, **who)[1]) for who in ({"back": [k]}, {"out": [k]}))
    even = (here + gone) / 2
    margin = lambda h: v3.means(part, frozen["elo"], np.array([-60.0, 2, 2, 0, 0]), h, even, level, pace)[0]
    assert margin(here) - margin(gone) == pytest.approx(r["worth"], abs=.1)
