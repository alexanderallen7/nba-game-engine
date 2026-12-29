import csv

import pytest
from conftest import utc

from nbaengine import record
from nbaengine.ledger import FORECAST, Ledger, LedgerError, digest, row_hash

TIP = "2026-12-30T00:00:00Z"


def made(p=".6000", game=1, tip=TIP, date="2026-12-29", version="1.0", star=36.0):
    return {"version": version, "model": "abc", "game_id": game, "date": date, "tip": tip, "away": "CHI", "home": "ATL", "p_home": p, "margin": "3.10", "total": "221.00", "p_home_elo": ".5500",
            "margin_elo": "1.50", "margin_low": "-14", "margin_high": "20", "total_low": "198", "total_high": "245", "lineup_from": "list", "list_day": date, "results_through": "2026-12-28", "results_missing": 0, "lineup": {"home": {"playing": [[1, "A", star]], "out": []}, "away": {"playing": [], "out": []}}}


def final(game=1, date="2026-12-29", tip=TIP, home=110, away=100):
    return {"game_id": game, "season_type": 2, "date": date, "tip": tip, "away": "CHI", "home": "ATL", "away_score": away, "home_score": home}


@pytest.fixture
def ledger(tmp_path):
    book = Ledger(tmp_path / "live")
    book.begin(utc("2026-12-29T07:20:00"))
    return book


def test_a_later_run_adds_and_never_replaces(ledger):
    assert ledger.publish(utc("2026-12-29T07:20:00"), [made()]) == (1, 0)
    before = (ledger.folder / "forecasts.csv").read_bytes()
    assert ledger.publish(utc("2026-12-29T13:00:00"), [made()]) == (0, 1)
    assert (ledger.folder / "forecasts.csv").read_bytes() == before
    assert ledger.publish(utc("2026-12-29T18:00:00"), [made(".6300")]) == (1, 0)
    assert (ledger.folder / "forecasts.csv").read_bytes().startswith(before)
    again = Ledger(ledger.folder)
    again.verify()
    again.add_results(utc("2026-12-30T12:50:00"), [final()])
    g = again.graded()[0]
    assert (g["first"]["p_home"], g["last"]["p_home"], g["home_won"], g["margin"], g["total"]) == (".6000", ".6300", True, 10, 210)


def test_a_new_lineup_alone_is_a_new_forecast(ledger):
    ledger.publish(utc("2026-12-29T07:20:00"), [made()])
    assert ledger.publish(utc("2026-12-29T13:00:00"), [made(star=31.0)]) == (1, 0)


def test_a_new_version_leaves_the_old_forecast_alone(ledger):
    ledger.publish(utc("2026-12-29T07:20:00"), [made()])
    ledger.publish(utc("2026-12-29T13:00:00"), [made(version="2.0")])
    assert [r["version"] for r in ledger.forecasts] == ["1.0", "2.0"]
    ledger.verify()


@pytest.mark.parametrize("late", ["2026-12-29T23:50:01", "2026-12-30T00:00:00", "2026-12-30T02:00:00"])
def test_nothing_is_published_within_ten_minutes_of_tip(ledger, late):
    with pytest.raises(LedgerError):
        ledger.publish(utc(late), [made()])
    assert ledger.forecasts == [] and not (ledger.folder / "forecasts.csv").exists()


def rewrite(folder, change):
    path = folder / "forecasts.csv"
    with open(path, encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    rows = change(rows) or rows
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, FORECAST, lineterminator="\n")
        w.writeheader(), w.writerows(rows)


def test_any_change_to_an_old_forecast_is_caught(ledger):
    ledger.publish(utc("2026-12-29T07:20:00"), [made(game=1), made(game=2), made(game=3)])

    def nudge(rows):
        rows[0]["p_home"] = ".7000"

    def nudge_and_rehash(rows):
        rows[0]["p_home"] = ".7000"
        rows[0]["hash"] = row_hash(rows[0])

    for change in (nudge, nudge_and_rehash, lambda rows: [rows[0], rows[2]], lambda rows: rows[1:], lambda rows: [rows[1], rows[0], rows[2]]):
        clean = (ledger.folder / "forecasts.csv").read_bytes()
        rewrite(ledger.folder, change)
        with pytest.raises(LedgerError):
            Ledger(ledger.folder).verify()
        (ledger.folder / "forecasts.csv").write_bytes(clean)
    Ledger(ledger.folder).verify()


def test_a_changed_lineup_is_caught(ledger):
    ledger.publish(utc("2026-12-29T07:20:00"), [made()])
    path = ledger.folder / "lineups.jsonl"
    path.write_text(path.read_text().replace("36.0", "30.0"))
    with pytest.raises(LedgerError):
        Ledger(ledger.folder).verify()


def test_a_game_with_no_forecast_is_missed_and_not_filled_in(ledger):
    ledger.publish(utc("2026-12-29T07:20:00"), [made(game=1)])
    ledger.add_results(utc("2026-12-30T12:50:00"), [final(1), final(2)])
    done = {g["game_id"]: g["last"] for g in ledger.graded()}
    assert done["1"] and done["2"] is None


def test_games_from_before_the_record_are_not_missed(ledger):
    assert ledger.add_results(utc("2026-12-29T13:00:00"), [final(9, "2026-12-28", "2026-12-29T01:00:00Z")]) == 0
    assert ledger.graded() == []


def test_a_postponed_game_starts_over_on_its_new_date(ledger):
    ledger.publish(utc("2026-12-29T07:20:00"), [made(".6000")])
    new_tip = "2027-01-15T00:00:00Z"
    ledger.publish(utc("2027-01-14T13:00:00"), [made(".4000", tip=new_tip, date="2027-01-14")])
    ledger.add_results(utc("2027-01-15T13:00:00"), [final(date="2027-01-14", tip=new_tip)])
    (g,) = ledger.graded()
    assert g["first"]["p_home"] == g["last"]["p_home"] == ".4000"
    assert ledger.void({"1": "2027-01-14"}) == [("1", "2026-12-29")]


def test_a_game_waiting_for_its_score_is_not_void(ledger):
    ledger.publish(utc("2026-12-29T07:20:00"), [made()])
    assert ledger.void({"1": "2026-12-29"}) == []
    assert ledger.void({"1": None}) == ledger.void({}) == [("1", "2026-12-29")]
    ledger.add_results(utc("2026-12-30T12:50:00"), [final()])
    assert ledger.void({"1": None}) == []


def test_a_tip_moved_earlier_shuts_out_a_forecast_made_after_it(ledger):
    ledger.publish(utc("2026-12-29T13:00:00"), [made(".6000")])
    ledger.publish(utc("2026-12-29T23:00:00"), [made(".9000")])
    ledger.add_results(utc("2026-12-30T12:50:00"), [final(tip="2026-12-29T22:00:00Z")])
    assert ledger.graded()[0]["last"]["p_home"] == ".6000"


def test_a_corrected_score_is_a_new_row(ledger):
    ledger.publish(utc("2026-12-29T07:20:00"), [made()])
    assert ledger.add_results(utc("2026-12-30T07:00:00"), [final()]) == 1
    assert ledger.add_results(utc("2026-12-30T13:00:00"), [final()]) == 0
    assert ledger.add_results(utc("2026-12-31T13:00:00"), [final(home=112)]) == 1
    assert len(ledger.results) == 2 and ledger.graded()[0]["margin"] == 12


def test_the_same_lineup_always_has_the_same_hash():
    assert digest({"b": 1, "a": [1, "é"]}) == digest({"a": [1, "é"], "b": 1})


def test_yardsticks_are_written_once_and_only_for_finished_games(ledger):
    known = {1: {"p_first": "0.5500", "line_margin": "4.5", "p_line": "0.6500"}, 2: {"p_first": "0.4000", "line_margin": "-2.0", "p_line": "0.4300"}}
    ledger.publish(utc("2026-12-29T07:20:00"), [made()])
    assert ledger.add_yardsticks(utc("2026-12-30T12:50:00"), known) == 0
    ledger.add_results(utc("2026-12-30T12:50:00"), [final(), final(game=3)])
    assert ledger.add_yardsticks(utc("2026-12-30T12:50:00"), known) == 1                     # game 3's spread isn't in yet
    before = (ledger.folder / "yardsticks.csv").read_bytes()
    assert ledger.add_yardsticks(utc("2026-12-31T12:50:00"), {**known, 1: {**known[1], "line_margin": "9.5"}}) == 0
    assert (ledger.folder / "yardsticks.csv").read_bytes() == before
    game = next(g for g in Ledger(ledger.folder).graded() if g["game_id"] == "1")
    assert game["yardstick"]["line_margin"] == "4.5" and "yardstick" not in game["last"]


def test_playoffs_are_scored_apart_and_an_even_game_has_no_favorite(ledger):
    ledger.publish(utc("2026-12-29T07:20:00"), [made(".6000", 1), made(".5004", 2), made(".9000", 3), made(".7000", 4)])
    ledger.add_results(utc("2026-12-30T12:50:00"), [final(1), final(2), final(3, home=90), {**final(4), "season_type": 3}])
    n = {k: v["text"] for k, v in record.numbers(ledger).entries.items()}
    assert (n["live.graded"], n["live.right"], n["live.favored"], n["live.after.games"], n["live.after.brier"]) == ("3", "1", "2", "1", "0.0900")
