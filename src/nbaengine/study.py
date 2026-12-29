"""The history run: walk through every season, score it, register the numbers and freeze the live model.

Runs on the laptop, because the older closing lines aren't in the repository. The scheduled job never runs this.
"""
from __future__ import annotations

import copy
from pathlib import Path

import numpy as np
import pandas as pd

from . import config, lines, minutes, score, sources, v1, v2
from .book import Book
from .minutes import Habits
from .results import Results, fmt, pct, write_markdown

NAMES = {"elo": "Elo and rest", "last": "players, from the team's last box score", "list": "players, that morning's injury list", "told": "players, everyone available that night", "played": "players, who actually played", "line": "the closing line"}
MONEYLINE_ENDS = "2022-12-22"


def register(res: Results, group: str, d: pd.DataFrame, names, what: str, win=True, win_line=True) -> None:
    src = "study.run"
    res.add(f"{group}.games", len(d), fmt(len(d)), src, f"games: {what}")
    for n in names:
        p, m = ("line_p", "line_margin") if n == "line" else (f"p_{n}", f"m_{n}")
        if win and (n != "line" or win_line):
            b = score.brier(d[p], d.win)
            res.add(f"{group}.{n}.brier", b.mean(), fmt(b.mean(), 4), src, f"Brier score, {NAMES[n]}, {what}")
            res.add(f"{group}.{n}.auc", score.auc(d[p], d.win), fmt(score.auc(d[p], d.win), 3), src, f"AUC, {NAMES[n]}, {what}")
        miss = (d.margin - d[m]).abs().mean()
        res.add(f"{group}.{n}.margin", miss, fmt(miss, 2), src, f"average miss on the margin in points, {NAMES[n]}, {what}")


SETTINGS, CHECK = range(config.FIRST_SCORED, 2024), range(2024, config.SEASON)
VERSIONS = {"v1": "version 1", "v2": "version 2"}
SPLIT = "2026-11-20"
SITUATIONS = {"doubtful": "players listed day-to-day", "unseen": "players missing from the last box score and not on the injury list in two weeks"}
STAR = 32                                        # usual minutes


def judge_minutes(res: Results, span: str, kind: str, rows: v2.Rows, sides: np.ndarray, new: tuple, what: str) -> None:
    """Minutes on the wrong player and star minutes, both versions, on the same team-games."""
    both = {"v1": v2.old_minutes(rows, kind), "v2": new}
    n = len(sides)
    for v, (a, said) in both.items():
        use = sides[a.sides]
        wrong = v2.on_the_wrong_player(rows, a, said, n)[use].mean()
        star = (rows.base[a.at, 0] >= STAR) & (rows.minutes[a.at] > 0) & sides[rows.side[a.at]]
        for key, value, digits, note in (("wrong", wrong, 1, "minutes on the wrong player, out of 240"), ("star_said", said[star].mean(), 1, "expected minutes for players who usually play 32 or more, when they played"),
                                         ("star_got", rows.minutes[a.at][star].mean(), 1, "what those players got")):
            res.add(f"minutes.{span}.{kind}.{v}.{key}", value, fmt(value, digits), "study.run", f"{note}, {VERSIONS[v]}, {what}")


def compare(res: Results, key: str, old: pd.DataFrame, new: pd.DataFrame, kind: str, what: str) -> None:
    """Version 2 against version 1 on the same games."""
    d = old[["game_id", "day", "win", "margin", f"p_{kind}", f"m_{kind}"]].merge(new[["game_id", f"p_{kind}", f"m_{kind}"]], on="game_id", suffixes=("_1", "_2")).dropna()
    res.add(f"compare.{key}.games", len(d), fmt(len(d)), "study.run", f"games: {what}")
    b1, b2 = score.brier(d[f"p_{kind}_1"], d.win), score.brier(d[f"p_{kind}_2"], d.win)
    m1, m2 = (d.margin - d[f"m_{kind}_1"]).abs(), (d.margin - d[f"m_{kind}_2"]).abs()
    for name, one, two, digits, note in (("brier", b1, b2, 4, "Brier score"), ("margin", m1, m2, 2, "average miss on the margin")):
        low, high = score.day_range(one - two, d.day)
        for k, value, dig, text in (("v1", one.mean(), digits, "version 1"), ("v2", two.mean(), digits, "version 2"), ("gain", (one - two).mean(), digits + 1, "how much lower version 2's is"), ("low", low, digits + 1, "bottom of its 95% range"), ("high", high, digits + 1, "top of its 95% range")):
            res.add(f"compare.{key}.{name}.{k}", value, fmt(value, dig), "study.run", f"{note}, {text}, {what}")


def judge_listed(res: Results, games: pd.DataFrame, rows: v2.Rows, told: dict, a: v2.Lineup, through: str) -> None:
    """The three numbers that need a list, set on games through SPLIT and tried on the ones after."""
    early = np.repeat((games.day <= SPLIT).to_numpy(), 2)
    late = np.repeat(((games.day > SPLIT) & (games.day < through)).to_numpy(), 2)
    chance, said = v2.with_list(rows, a, told, v2.fit_listed(rows, told, early))
    old, before = v2.old_minutes(rows, "list")
    for v, (b, m) in {"v1": (old, before), "v2": (a, said)}.items():
        wrong = v2.on_the_wrong_player(rows, b, m, len(early))[late[b.sides]].mean()
        res.add(f"listed.late.{v}.wrong", wrong, fmt(wrong, 1), "study.run", f"minutes on the wrong player, {VERSIONS[v]}, this season after November 20, with the list numbers set on games up to then")
    here, on = late[rows.side[a.at]], rows.minutes[a.at] > 0
    doubtful, unseen = rows.doubtful[a.at], rows.unseen[a.at] & ~rows.doubtful[a.at]
    for key, group in (("doubtful", doubtful), ("unseen", unseen)):
        for k, value, note in (("said", chance[here & group].mean(), "the average chance they were given"), ("got_in", on[here & group].mean(), "how often they got in")):
            res.add(f"listed.late.{key}.{k}", value, pct(value), "study.run", f"{SITUATIONS[key]}, same games: {note}")


def old_told(rows: v2.Rows, sides: int) -> np.ndarray:
    a, minutes = v2.old_minutes(rows, "told")
    out = v2.summed(rows, a, minutes, sides)
    empty = np.ones(sides, bool)
    empty[a.sides[np.bincount(a.side) >= 5]] = False
    out[empty] = np.nan
    return out


def run(odds: Path, raw: Path = config.RAW, results: Path = config.RESULTS, models: Path = config.MODELS, through: str = "2026-12-28") -> pd.DataFrame:
    seasons = range(config.FIRST_SEASON, config.SEASON + 1)
    injuries = sources.read_injuries(raw / f"injuries_{config.SEASON}.parquet")
    book, habits, ready = Book(), Habits(), []

    def boxes():
        for y in seasons:
            if y == config.SEASON:
                ready.append(copy.deepcopy((book, habits)))            # the live job starts from the way last season left them
            yield sources.read_box(raw / f"player_box_{y}.parquet")

    games, rows, _, _ = v2.gather(boxes(), injuries, book, habits)
    sums, said = v2.walk_minutes(games, rows, seasons)
    season = np.repeat(games.season.to_numpy(), 2)
    a = v2.lineup(rows, "told", season[rows.side] < config.SEASON)
    told = minutes.fit(a.x, rows.minutes[a.at])
    listed = v2.fit_listed(rows, told, np.repeat((games.day < through).to_numpy(), 2))
    now_ = v2.lineup(rows, "list")
    said["list"] = (now_, v2.with_list(rows, now_, told, listed)[1])
    sums["list"] = v2.fill(sums["last"], v2.summed(rows, now_, said["list"][1], len(season)), now_)
    ratings = games
    leveled, _ = v1.add_levels(v2.with_sums(games, sums), v1.HALF_LIFE)
    games = v1.walk_total(v1.walk(leveled, names=tuple(v2.FORECASTS), forecasts=v2.FORECASTS))

    old_games, _ = v1.replay((sources.read_box(raw / f"player_box_{y}.parquet") for y in seasons), sources.out_lists(injuries))
    old_games = v1.walk(v2.with_sums(old_games, {"told": old_told(rows, len(season))}), names=tuple(v2.FORECASTS), forecasts=v2.FORECASTS)
    assert (old_games.game_id.to_numpy() == ratings.game_id.to_numpy()).all()
    res = Results(results / "study.json")
    regular = games[games.season_type == config.REGULAR]
    for span, years, what in (("settings", SETTINGS, "2009-10 to 2022-23"), ("check", CHECK, "2023-24 to 2025-26")):
        for kind, first in (("last", config.FIRST_SCORED), ("told", v2.TOLD_FROM + 1)):
            years_ = [y for y in years if y >= first]
            text = f"{NAMES[kind]}, {what if first <= years[0] else '2013-14 to 2022-23'}, playoffs included"
            judge_minutes(res, span, kind, rows, np.isin(season, years_), said[kind], text)
            compare(res, f"{span}.{kind}", old_games[old_games.season.isin(years_)], games, kind, text)

    old = lines.matched(games, odds)
    old = old[old.season >= config.FIRST_SCORED]
    money = old[old.line_p.notna() & (old.day <= MONEYLINE_ENDS)]
    register(res, "history.moneyline", money, ("elo", "last", "played", "line"), "regular season, 2009-10 to December 22, 2022, with a closing moneyline")
    spread = old[old.line_margin.notna()]
    register(res, "history.spread", spread, ("elo", "last", "played", "line"), "regular season, 2009-10 to 2024-25, with a closing spread", win=False)
    gap = {n: score.brier(money[f"p_{n}"], money.win).mean() for n in ("elo", "last", "played")}
    line = score.brier(money.line_p, money.win).mean()
    share = (gap["elo"] - gap["last"]) / (gap["elo"] - line)
    res.add("history.moneyline.share", share, pct(share), "study.run", "share of the Brier gap between Elo and the closing line that player ratings close, with the last game's lineup")
    before = money[["game_id", "win"]].merge(old_games[["game_id", "p_last"]], on="game_id")
    share = (gap["elo"] - score.brier(before.p_last, before.win).mean()) / (gap["elo"] - line)
    res.add("history.moneyline.share_v1", share, pct(share), "study.run", "the same share for version 1")
    same_side = ((spread.p_last > .5) == (spread.m_last > 0)).mean()
    res.add("history.disagree", 1 - same_side, pct(1 - same_side, 1), "study.run", "games where the win probability and the expected margin favored different teams")

    totals = old[old.line_total.notna()]
    res.add("total.games", len(totals), fmt(len(totals)), "study.run", "games: regular season, 2009-10 to 2024-25, with a closing total")
    for name, col, note in (("level", "level", "the league's recent average"), ("last", "t_last", NAMES["last"]), ("played", "t_played", NAMES["played"]), ("line", "line_total", "the closing total")):
        miss = (totals.total - totals[col]).abs().mean()
        res.add(f"total.{name}.miss", miss, fmt(miss, 2), "study.run", f"average miss on the total in points, {note}")

    now = regular[(regular.season == config.SEASON) & regular.list_day.notna() & (regular.day <= through)].copy()
    now["line_margin"] = now.game_id.map(lines.from_plays(raw / f"play_by_play_{config.SEASON}.parquet"))
    now = now[now.line_margin.notna()]
    register(res, "season", now, ("elo", "last", "list", "played", "line"), "this season before the live record, with an injury list no more than two days old", win_line=False)
    sides = np.repeat(games.game_id.isin(now.game_id).to_numpy(), 2)
    judge_minutes(res, "season", "list", rows, sides, said["list"], "this season with that morning's injury list")
    compare(res, "season.list", old_games[old_games.game_id.isin(now.game_id)], games, "list", "this season with that morning's injury list")
    better = score.brier(now.p_last, now.win) - score.brier(now.p_list, now.win)
    low, high = score.day_range(better, now.day)
    for key, value, note in (("gain", better.mean(), "how much lower the Brier score is with that morning's list than with the last game's lineup"), ("gain_low", low, "bottom of its 95% range"), ("gain_high", high, "top of its 95% range")):
        res.add(f"season.{key}", value, fmt(value, 4), "study.run", note)

    model = v2.freeze(games, rows, listed, told)
    v2.save_model(model, *ready[0], models)
    for key, what in SITUATIONS.items():
        res.add(f"listed.{key}", listed[key], fmt(listed[key], 2), "study.run", f"what the chance of getting in is multiplied by for {what}")
        res.add(f"listed.{key}_rows", listed[f"{key}_rows"], fmt(listed[f"{key}_rows"]), "study.run", f"cases it was set on this season, {what}")
    res.add("listed.most", listed["most"], pct(listed["most"]), "study.run", "the most anyone's chance can be: how often players given more than 98% got in this season")
    res.add("listed.most_rows", listed["most_rows"], fmt(listed["most_rows"]), "study.run", "cases it was set on")
    judge_listed(res, ratings, rows, told, now_, through)
    res.add("model.games", model["games"], fmt(model["games"]), "study.run", "games version 2 was fit on, 2008-09 to 2025-26, playoffs included")
    box_rows = sum(len(pd.read_parquet(raw / f"player_box_{y}.parquet", columns=["game_id"])) for y in seasons)
    res.add("data.box_rows", box_rows, fmt(box_rows), "study.run", "player lines of box scores read, 2007-08 to this season")
    res.save()
    config.WORK.mkdir(parents=True, exist_ok=True)
    games.to_parquet(config.WORK / "games.parquet", index=False)
    write_markdown(results)
    return games
