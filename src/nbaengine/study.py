"""The history run: walk through every season, score it, register the numbers and freeze the live model.

Runs on the laptop, because the older closing lines aren't in the repository. The scheduled job never runs this.
"""
from __future__ import annotations

import copy
from pathlib import Path

import pandas as pd

from . import config, lines, score, sources, v1
from .results import Results, fmt, pct, write_markdown

NAMES = {"elo": "Elo and rest", "last": "players, last game's lineup", "list": "players, that morning's injury list", "played": "players, who actually played", "line": "the closing line"}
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


def run(odds: Path, raw: Path = config.RAW, results: Path = config.RESULTS, models: Path = config.MODELS, through: str = "2026-12-28") -> pd.DataFrame:
    seasons = range(config.FIRST_SEASON, config.SEASON + 1)
    lists = sources.out_lists(sources.read_injuries(raw / f"injuries_{config.SEASON}.parquet"))
    earlier, book = v1.replay(sources.read_box(raw / f"player_box_{y}.parquet") for y in seasons[:-1])
    ready = copy.deepcopy(book)                                        # the live job starts from the ratings as last season left them
    this, _ = v1.replay([sources.read_box(raw / f"player_box_{config.SEASON}.parquet")], lists, book)
    games = pd.concat([earlier, this], ignore_index=True)
    leveled, _ = v1.add_levels(games, v1.HALF_LIFE)
    games = v1.walk_total(v1.walk(leveled))
    res = Results(results / "study.json")
    regular = games[games.season_type == config.REGULAR]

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
    better = score.brier(now.p_last, now.win) - score.brier(now.p_list, now.win)
    low, high = score.day_range(better, now.day)
    for key, value, note in (("gain", better.mean(), "how much lower the Brier score is with that morning's list than with the last game's lineup"), ("gain_low", low, "bottom of its 95% range"), ("gain_high", high, "top of its 95% range")):
        res.add(f"season.{key}", value, fmt(value, 4), "study.run", note)

    model = v1.freeze(games)
    v1.save_model(model, ready, models)
    res.add("model.games", model["games"], fmt(model["games"]), "study.run", "games version 1 was fit on, 2008-09 to 2025-26, playoffs included")
    box_rows = sum(len(pd.read_parquet(raw / f"player_box_{y}.parquet", columns=["game_id"])) for y in seasons)
    res.add("data.box_rows", box_rows, fmt(box_rows), "study.run", "player lines of box scores read, 2007-08 to this season")
    res.save()
    config.WORK.mkdir(parents=True, exist_ok=True)
    games.to_parquet(config.WORK / "games.parquet", index=False)
    write_markdown(results)
    return games
