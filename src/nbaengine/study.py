"""The history run: walk through every season, score each step against the closing line, register the numbers and freeze
the live model.

Runs on the laptop, because the older closing lines and the first model's stored forecasts aren't in the repository. The
scheduled job never runs this.
"""
from __future__ import annotations

import copy
import hashlib
import json
import pickle
import re
from pathlib import Path

import numpy as np
import pandas as pd

from . import config, first_model, floor, lines, minutes, oncourt, picture, score, shooting, sources, v1, v2, v3
from . import simulate as sim
from .book import Book
from .minutes import Habits
from .results import Results, fmt, pct, write_markdown

NAMES = {"elo": "Elo and rest", "first": "my first model, team form", "box": "box score players, from the team's last box score", "ratings": "box score players with better ratings", "last": "the engine, from the team's last box score",
         "list": "the engine, the overnight injury list", "told": "the engine, told who was available", "played": "the engine, told who actually played", "line": "the closing line"}
MONEYLINE_ENDS = "2022-12-22"
CURVE_ENDS = 2022                                # the last season in the curve that turns a spread into a win probability
ABBR = {"GSW": "GS", "NOP": "NO", "NYK": "NY", "SAS": "SA", "UTA": "UTAH", "WAS": "WSH"}             # the league's own names, and the box scores'
SRC = "study.run"

SETTINGS, CHECK = range(config.FIRST_SCORED, 2024), range(2024, config.SEASON)
VERSIONS = {"v1": "version 1's minutes", "v2": "the engine's minutes"}
LINEUPS = {"last": "lineups from the team's last box score", "told": "told who was available"}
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



# ------------------------------------------------------------------------------------------- scoring
def register(res: Results, group: str, d: pd.DataFrame, names, what: str, win_line: bool = True) -> None:
    res.add(f"{group}.games", len(d), fmt(len(d)), SRC, f"games: {what}")
    for n in names:
        p, m, t = ("line_p", "line_margin", "line_total") if n == "line" else (f"p_{n}", f"m_{n}", f"t_{n}")
        if n != "line" or win_line:
            for key, value, digits, note in (("brier", score.brier(d[p], d.win).mean(), 4, "Brier score"), ("log_loss", score.log_loss(d[p], d.win).mean(), 4, "log loss"), ("auc", score.auc(d[p], d.win), 3, "AUC")):
                res.add(f"{group}.{n}.{key}", value, fmt(value, digits), SRC, f"{note}, {NAMES[n]}, {what}")
        for key, col, real, note in (("margin", m, d.margin, "margin"), ("total", t, d.total, "total")):
            if col in d and d[col].notna().mean() > .999:              # three of the history games have a moneyline and no spread
                miss = (real - d[col]).abs().mean()
                res.add(f"{group}.{n}.{key}", miss, fmt(miss, 2), SRC, f"average miss on the {note} in points, {NAMES[n]}, {what}")


def shares(res: Results, group: str, d: pd.DataFrame, names, what: str) -> None:
    """The main question: how much of the gap between the first model and the line each step closes."""
    first, line = score.brier(d.p_first, d.win), score.brier(d.line_p, d.win)
    for n in names:
        mid, low, high = score.share_closed(first, score.brier(d[f"p_{n}"], d.win), line, d.day)
        for k, v, note in (("share", mid, "share of the Brier gap between the first model and the line that is closed"), ("share_low", low, "bottom of its 95% range"), ("share_high", high, "top of its 95% range")):
            res.add(f"{group}.{n}.{k}", v, pct(v), SRC, f"{note}, {NAMES[n]}, {what}")
        away = np.mean((d[f"p_{n}"] - d.line_p) ** 2)
        res.add(f"{group}.{n}.away", away, fmt(away, 4), SRC, f"average squared distance from the line's win probability, {NAMES[n]}, {what}")


def by_season(d: pd.DataFrame, first: str) -> dict[int, dict]:
    """How far my first model and the engine were behind the line, a season at a time."""
    out = {}
    for y, g in d.groupby("season"):
        line = score.brier(g.line_p, g.win)
        gaps = {"first": score.brier(g[first], g.win) - line, "last": score.brier(g.p_last, g.win) - line}
        out[int(y)] = {"games": len(g), **{k: [float(v.mean()), *score.day_range(v, g.day, 4000)] for k, v in gaps.items()}}
    return out


def compare(res: Results, key: str, d: pd.DataFrame, old: str, new: str, what: str) -> None:
    """One step against another on the same games."""
    res.add(f"compare.{key}.games", len(d), fmt(len(d)), SRC, f"games: {what}")
    for name, one, two, digits, note in (("brier", score.brier(d[f"p_{old}"], d.win), score.brier(d[f"p_{new}"], d.win), 4, "Brier score"), ("margin", (d.margin - d[f"m_{old}"]).abs(), (d.margin - d[f"m_{new}"]).abs(), 2, "average miss on the margin")):
        low, high = score.day_range(one - two, d.day)
        for k, value, text in (("gain", (one - two).mean(), "how much lower it is"), ("low", low, "bottom of its 95% range"), ("high", high, "top of its 95% range")):
            res.add(f"compare.{key}.{name}.{k}", value, fmt(value, digits + 1), SRC, f"{note}, {NAMES[new]} against {NAMES[old]}, {text}, {what}")


# ------------------------------------------------------------------------------------------- where the line still wins
def new_faces(boxes: list[pd.DataFrame]) -> set[tuple[int, int]]:
    """Team-games within ten games of a regular's first one for a new team that season."""
    out = set()
    for box in boxes:
        b = box[(box.minutes > 0) & box.team_id.isin(config.TEAMS)][["game_id", "team_id", "athlete_id", "minutes"]]
        order = {t: {g: i for i, g in enumerate(x.game_id.drop_duplicates())} for t, x in b.groupby("team_id")}
        moved = b.groupby("athlete_id").team_id.nunique()
        for _, x in b[b.athlete_id.isin(moved[moved > 1].index)].groupby("athlete_id"):
            first = x.drop_duplicates("team_id")
            for r in first.iloc[1:].itertuples():
                here = x[x.team_id == r.team_id]
                if here.minutes.head(10).mean() >= 20:
                    start = order[r.team_id][r.game_id]
                    out |= {(g, r.team_id) for g, i in order[r.team_id].items() if start <= i < start + 10}
    return out


def played_so_far(games: pd.DataFrame) -> np.ndarray:
    """The fewer of the two teams' games so far this season."""
    count, out = {}, []
    for y, h, a in zip(games.season, games.home_id, games.away_id):
        out.append(min(count.get((y, h), 0), count.get((y, a), 0)))
        for t in (h, a):
            count[y, t] = count.get((y, t), 0) + 1
    return np.array(out)


WHERE = {"opening": "a team's first game", "early": "each team's games 2 to 10", "middle": "games 11 to 70", "late": "after both teams have played 70", "tired": "at least one team played the day before",
         "rested": "neither team played the day before", "trade": "a team within ten games of adding a regular", "no_trade": "no such team"}


def where(res: Results, d: pd.DataFrame) -> dict:
    n, tired = d.so_far, (d.b2b_h == 1) | (d.b2b_a == 1)
    picks = {"opening": n == 0, "early": (n > 0) & (n < 10), "middle": (n >= 10) & (n < 70), "late": n >= 70, "tired": tired, "rested": ~tired, "trade": d.new_face, "no_trade": ~d.new_face}
    line, out = score.brier(d.line_p, d.win), {}
    for key, pick in picks.items():
        k = pick.to_numpy()
        res.add(f"where.{key}.games", int(k.sum()), fmt(k.sum()), SRC, f"games with a closing moneyline: {WHERE[key]}")
        for name in ("last", "played"):
            gap = score.brier(d[f"p_{name}"], d.win) - line
            low, high = score.day_range(gap[k], d.day.to_numpy()[k])
            out[f"{key}.{name}"] = [float(gap[k].mean()), low, high]
            for part, value, note in (("gap", gap[k].mean(), "how much higher its Brier score is than the line's"), ("low", low, "bottom of its 95% range"), ("high", high, "top of its 95% range")):
                res.add(f"where.{key}.{name}.{part}", value, fmt(value, 4), SRC, f"{NAMES[name]}, {note}: {WHERE[key]}")
    return out


# ------------------------------------------------------------------------------------------- the simulator against history
REACH = 15                                       # points either side
BATCH = 25


def judge_simulator(res: Results, span: str, games: pd.DataFrame, learned: dict, endings: pd.DataFrame, overtimes: pd.DataFrame, what: str, name: str = "last", draws: int = 2000) -> dict:
    """Play every past game and compare the share of simulated games past each margin and total with what happened. The live
    page uses one set of random numbers for every game. Here each batch of games gets its own, because one set's luck
    would be in every game and wouldn't average out."""
    ks, parts = np.arange(-REACH, REACH + 1), []
    for y, d in games.groupby("season"):
        real = sim.endings(endings[endings.season < y], overtimes[overtimes.season < y])
        for i in range(0, len(d), BATCH):
            q = d.iloc[i:i + BATCH]
            h, a = sim.play(q[f"m_{name}"], q[f"t_{name}"], q[f"n_{name}"], learned[name, y]["spread"], real, draws, sim.SEED + 1 + len(parts))
            m, t, line = h - a, h + a, np.rint(q[f"t_{name}"].to_numpy())[:, None]
            parts.append(np.column_stack([*((m > k).mean(1) for k in ks), *((t > line + k).mean(1) for k in ks), *((np.abs(m) == k).mean(1) for k in range(1, 21)), (m == 0).sum(1), m.std(1), t.std(1), (m > 0).mean(1),
                                          *(np.quantile(m, [.1, .9], axis=1)), *(np.quantile(t, [.1, .9], axis=1))]))
    v, d, n = np.concatenate(parts), pd.concat([x for _, x in games.groupby("season")]), len(ks)
    margin, total, line = d.margin.to_numpy(), d.total.to_numpy(), np.rint(d[f"t_{name}"].to_numpy())
    said_m, got_m = v[:, :n].mean(0), np.array([(margin > k).mean() for k in ks])
    said_t, got_t = v[:, n:2 * n].mean(0), np.array([(total > line + k).mean() for k in ks])
    exact, got = v[:, 2 * n:2 * n + 20].mean(0), np.array([(np.abs(margin) == k).mean() for k in range(1, 21)])
    rest = v[:, 2 * n + 20:]
    res.add(f"simulator.{span}.games", len(d), fmt(len(d)), SRC, f"games played over by the simulator: {what}")
    for key, value, text, note in (("margin_worst", np.abs(said_m - got_m).max(), 1, "largest gap, in percentage points, between the simulated chance of winning by more than some number and how often it happened, for every number from -15 to 15"),
                                   ("total_worst", np.abs(said_t - got_t).max(), 1, "the same for totals within 15 points of the forecast"),
                                   ("margin_inside", ((margin >= rest[:, 4]) & (margin <= rest[:, 5])).mean(), 0, "how often the margin landed in the range that held 8 in 10 simulated games"),
                                   ("total_inside", ((total >= rest[:, 6]) & (total <= rest[:, 7])).mean(), 0, "how often the total landed in the range that held 8 in 10 simulated games")):
        res.add(f"simulator.{span}.{key}", value, fmt(100 * value, text) if key.endswith("worst") else pct(value, text), SRC, f"{note}, {what}")
    res.add(f"simulator.{span}.ties", int(rest[:, 0].sum()), fmt(rest[:, 0].sum()), SRC, f"simulated games that ended tied, {what}")
    one = (exact[0], got[0])
    for key, value, note in (("one_said", one[0], "simulated"), ("one_got", one[1], "real")):
        res.add(f"simulator.{span}.{key}", value, pct(value, 1), SRC, f"{note} games decided by one point, {what}")
    return {"margin": [[int(k), float(a), float(b)] for k, a, b in zip(ks, said_m, got_m)], "total": [[int(k), float(a), float(b)] for k, a, b in zip(ks, said_t, got_t)],
            "exact": [[i + 1, float(a), float(b)] for i, (a, b) in enumerate(zip(exact, got))]}


# ------------------------------------------------------------------------------------------- when a regular sits
REGULAR_MINUTES = 20


def absent(rows: v2.Rows) -> np.ndarray:
    """Which rows are regulars who played their team's last game and weren't available for this one."""
    base = {n: rows.base[:, i] for i, n in enumerate(v2.BASE)}
    return rows.known & ~rows.kinds["told"] & (base["missed"] == 0) & (base["usual"] >= REGULAR_MINUTES)


def sitting(res: Results, games: pd.DataFrame, rows: v2.Rows, seasons) -> dict:
    """Games where somebody who usually plays 20 minutes or more had played his team's last game and wasn't available for
    this one. The forecast is worked out with him and without him, and the change is compared with what happened."""
    out, season = absent(rows), games.season.to_numpy()
    use = np.isin(season, list(seasons)) & (np.bincount(rows.side[out] // 2, minlength=len(games)) > 0)
    d = games[use]
    change, miss = (d.m_told - d.m_with).to_numpy(), (d.margin - d.m_with).to_numpy()
    how_many = np.bincount(rows.side[out] // 2, minlength=len(games))[use]
    groups = (("", how_many > 0, "at least one regular who had played the game before"), ("one.", how_many == 1, "exactly one regular who had played the game before"), ("more.", how_many > 1, "two or more regulars who had played the game before"))
    for key, k, who in groups:
        what = f"games where {who} wasn't available, both teams counted, 2013-14 to 2025-26"
        day = pd.factorize(d.day[k])[0]
        top, bottom = np.bincount(day, (change * miss)[k]), np.bincount(day, change[k] ** 2)
        take = np.random.default_rng(score.SEED).integers(0, len(top), (4000, len(top)))
        low, high = np.quantile(top[take].sum(1) / bottom[take].sum(1), [.025, .975])
        res.add(f"sitting.{key}games", int(k.sum()), fmt(k.sum()), SRC, what)
        for n, v, note in (("slope", top.sum() / bottom.sum(), "points the margin really moved for every point the engine said it would"), ("low", low, "bottom of its 95% range"), ("high", high, "top of its 95% range")):
            res.add(f"sitting.{key}{n}", v, fmt(v, 2), SRC, f"{note}, {what}")
    lean = float(miss.mean() - change.mean())
    res.add("sitting.lean", -lean, fmt(-lean, 1), SRC, "points the home team fell short of its expected margin on average, in the same games")
    points = []
    for part in np.array_split(np.argsort(change, kind="stable"), 8):
        lo, hi = score.day_range(miss[part], d.day.to_numpy()[part], 2000)
        points.append([float(change[part].mean()), float(miss[part].mean()), lo, hi, len(part)])
    return {"points": points}


# ------------------------------------------------------------------------------------------- putting it together
def cached(name: str, key: str, make):
    """Keep a slow step's answer until its inputs or its code change."""
    path = config.WORK / f"{name}.pkl"
    if path.exists():
        with open(path, "rb") as f:
            old, value = pickle.load(f)
        if old == key:
            return value
    value = make()
    config.WORK.mkdir(parents=True, exist_ok=True)
    with open(path, "wb") as f:
        pickle.dump((key, value), f, protocol=4)
    return value


def code(*modules) -> str:
    return "".join(Path(m.__file__).read_text(encoding="utf-8") for m in modules)


def key_of(*parts) -> str:
    h = hashlib.sha256()
    for p in parts:
        h.update(p.tobytes() if isinstance(p, np.ndarray) else str(p).encode())
    return h.hexdigest()


def rebuilt(raw: Path, seasons) -> tuple:
    """Every season's stints, how the rebuild went, how each game went, the overtimes, and the shooters' totals as each season began."""
    careers = {}
    parts, career = [], None
    for y in seasons:
        path, before = raw / f"play_by_play_{y}.parquet", career
        *tables, tries = cached(f"floor_{y}", key_of(sources.sha256(path), code(floor, shooting), "" if before is None else before.to_csv(index=False)), lambda y=y, before=before: floor.season(y, raw, before))
        parts.append([x.assign(season=y) for x in tables])
        careers[y], career = before, shooting.add(before, tries)
    return *(pd.concat(x, ignore_index=True) for x in zip(*parts)), careers


def stored_first(folder: Path, games: pd.DataFrame) -> pd.Series:
    """The first model's own stored forecasts, matched by day and teams."""
    p = pd.read_parquet(folder / "processed" / "preds_lr_public.parquet")
    g = pd.read_csv(folder / "raw" / "games.csv", usecols=["GAME_ID", "GAME_DATE_EST", "HOME_TEAM_ID", "VISITOR_TEAM_ID"]).drop_duplicates("GAME_ID")
    names = pd.read_csv(folder / "raw" / "teams.csv").set_index("TEAM_ID").ABBREVIATION.replace(ABBR)
    ids = games[games.season == config.SEASON].drop_duplicates("home_id").set_index("home").home_id
    p = p.merge(g, on="GAME_ID")
    p = pd.DataFrame({"day": pd.to_datetime(p.GAME_DATE_EST), "home_id": p.HOME_TEAM_ID.map(names).map(ids), "away_id": p.VISITOR_TEAM_ID.map(names).map(ids), "p_stored": p.p_home})
    return games[["day", "home_id", "away_id"]].merge(p, on=["day", "home_id", "away_id"], how="left").p_stored.set_axis(games.index)


def spread_curve(d: pd.DataFrame) -> tuple[float, float]:
    """The logistic curve that turns a point spread into a win probability, fit on results through 2021-22."""
    from sklearn.linear_model import LogisticRegression
    d = d[(d.season <= CURVE_ENDS) & d.line_margin.notna()]
    m = LogisticRegression(C=1e6).fit(d[["line_margin"]].to_numpy(float), d.win)
    return float(m.coef_[0][0]), float(m.intercept_[0])


def from_spread(margin, curve_: tuple[float, float]) -> np.ndarray:
    p = 1 / (1 + np.exp(-(curve_[0] * np.asarray(margin, float) + curve_[1])))
    assert abs(1 / (1 + np.exp(-curve_[1])) - .5) < .02, "an even spread has to mean about an even game"
    return p


def gather_all(raw: Path, injuries: pd.DataFrame, seasons) -> tuple:
    book, habits, starts, ready = Book(), Habits(), {}, []

    def boxes():
        for y in seasons:
            if y == config.SEASON:
                ready.append(copy.deepcopy((book, habits)))            # the live job starts from the way last season left them
            yield sources.read_box(raw / f"player_box_{y}.parquet")

    games, rows, _, _ = v2.gather(boxes(), injuries, book, habits, starts=starts)
    return games, rows, starts, ready[0]


def run(odds: Path, first: Path, raw: Path = config.RAW, results: Path = config.RESULTS, models: Path = config.MODELS, through: str = "2026-12-28", look: bool = False) -> pd.DataFrame:
    """`look` scores the check seasons. Each time it is on goes in section 10 of the plan."""
    seasons = range(config.FIRST_SEASON, config.SEASON + 1)
    injuries = sources.read_injuries(raw / f"injuries_{config.SEASON}.parquet")
    games, rows, starts, (book, habits) = gather_all(raw, injuries, seasons)
    season = np.repeat(games.season.to_numpy(), 2)
    stints, log, shapes, overtimes, careers = rebuilt(raw, seasons)
    key = key_of(code(oncourt), rows.side, rows.player, rows.rates, stints[floor.FIVE].to_numpy(), (stints.home_points + stints.home_luck).to_numpy(), (stints.away_points + stints.away_luck).to_numpy(), stints.home_poss.to_numpy(), stints.away_poss.to_numpy())
    ratings, _, weights = cached("oncourt", key, lambda: oncourt.walk(games, rows.side, rows.player, rows.rates.astype(float), stints.drop(columns="season"), starts, seasons, raw))
    old_rows, rows = rows, rows._replace(rates=np.hstack([rows.rates, (ratings / 48).astype(np.float32)]))

    # ---- minutes, then each lineup's sums
    sums, said = v2.walk_minutes(games, rows, seasons)
    a = v2.lineup(rows, "told", season[rows.side] < config.SEASON)
    told = minutes.fit(a.x, rows.minutes[a.at])
    listed = v2.fit_listed(rows, told, np.repeat((games.day < through).to_numpy(), 2))
    now_ = v2.lineup(rows, "list")
    said["list"] = (now_, v2.with_list(rows, now_, told, listed)[1])
    sums["list"] = v2.fill(sums["last"], v2.summed(rows, now_, said["list"][1], len(season)), now_)
    old, before = v2.old_minutes(rows, "last")
    sums["old"] = v2.summed(rows, old, before, len(season))
    base = {n: rows.base[:, i] for i, n in enumerate(v2.BASE)}
    back = rows.kinds["told"] | (rows.known & (base["missed"] == 0) & (base["usual"] >= REGULAR_MINUTES))
    sums["with"], _ = with_him(rows._replace(kinds={**rows.kinds, "with": back}), season, len(season))
    enough = {k: (np.bincount(said[k][0].sides, minlength=len(season)).reshape(-1, 2) > 0).all(1) for k in said}
    known = {**enough, "list": enough["list"] | enough["last"], "with": enough["told"], "ratings": enough["last"]}

    games = games.merge(shapes.drop(columns=["season", "periods"]), on="game_id", how="left")
    games = v3.with_sums(games, sums)
    games, _ = v3.add_levels(games, sums)
    games, _ = v3.add_pace(games)
    names = (*v3.FORECASTS, "ratings", "with")
    games, learned = v3.finish(v3.raw(games, names), known, shapes, overtimes, names)

    # ---- the steps before the engine
    v1_games, _ = v1.replay((sources.read_box(raw / f"player_box_{y}.parquet") for y in seasons), sources.out_lists(injuries))
    v1_games = v1.walk(v1.add_levels(v1_games, v1.HALF_LIFE)[0], names=("last",))
    v1_games = v1.walk_total(v1_games)
    assert (v1_games.game_id.to_numpy() == games.game_id.to_numpy()).all()
    games = games.assign(p_box=v1_games.p_last.to_numpy(), m_box=v1_games.m_last.to_numpy(), t_box=v1_games.t_last.to_numpy(), p_stored=stored_first(first, games).to_numpy())
    games = games.merge(first_model.forecasts(raw, seasons)[["game_id", "p_first"]].rename(columns={"p_first": "p_rebuilt"}), on="game_id", how="left")
    games["so_far"] = played_so_far(games)
    faces = new_faces([sources.read_box(raw / f"player_box_{y}.parquet") for y in seasons])
    games["new_face"] = [(g, h) in faces or (g, v) in faces for g, h, v in zip(games.game_id, games.home_id, games.away_id)]

    res, charts = Results(results / "study.json"), {}
    lined = lines.matched(games, odds)
    lined = lined[lined.season >= config.FIRST_SCORED]

    # ---- history
    ladder = ("elo", "first", "box", "ratings", "last", "played", "line")
    what = "regular season, 2009-10 to December 22, 2022, with a closing moneyline"
    money = lined[lined.line_p.notna() & (lined.day <= MONEYLINE_ENDS) & lined.p_stored.notna()].assign(p_first=lambda d: d.p_stored)
    register(res, "history", money, ladder, what)
    shares(res, "history", money, ("elo", "box", "ratings", "last", "played"), what)
    same = money[money.p_rebuilt.notna()]
    for k, col, note in (("stored", "p_stored", "its own stored forecasts"), ("rebuilt", "p_rebuilt", "its method rebuilt on this project's files")):
        value = score.brier(same[col], same.win).mean()
        res.add(f"first.{k}", value, fmt(value, 4), SRC, f"Brier score, my first model, {note}, on the same {fmt(len(same))} games")
    assert abs(res.entries["first.stored"]["value"] - res.entries["first.rebuilt"]["value"]) <= .0015, "the rebuild is too far from the original"
    curve_ = spread_curve(lined)
    spread = money[money.line_margin.notna()].assign(line_p=lambda d: from_spread(d.line_margin, curve_))
    value = score.share_closed(score.brier(spread.p_first, spread.win), score.brier(spread.p_last, spread.win), score.brier(spread.line_p, spread.win), spread.day)[0]
    res.add("history.last.share_by_spread", value, pct(value), SRC, "the same share with the point spread as the yardstick, which is what the later seasons use")
    since = money[money.season > v2.TOLD_FROM]
    what_ = "regular season, 2013-14 to December 22, 2022, with a closing moneyline"
    register(res, "told", since, ("last", "told", "played", "line"), what_)
    shares(res, "told", since, ("last", "told", "played"), what_)
    charts["where"] = where(res, money)
    totals = lined[lined.line_total.notna() & lined.season.isin(SETTINGS)]
    res.add("total.games", len(totals), fmt(len(totals)), SRC, "games: regular season, 2009-10 to 2022-23, with a closing total")
    for name, col, note in (("level", "level", "the league's recent average"), ("box", "t_box", NAMES["box"]), ("last", "t_last", NAMES["last"]), ("played", "t_played", NAMES["played"]), ("line", "line_total", "the closing total")):
        miss = (totals.total - totals[col]).abs().mean()
        res.add(f"total.{name}.miss", miss, fmt(miss, 2), SRC, f"average miss on the total in points, {note}")

    settings = games[games.season.isin(SETTINGS)]
    text = "2009-10 to 2022-23, playoffs included"
    for key, old_, new in (("box_ratings", "box", "ratings"), ("ratings_minutes", "ratings", "last"), ("box_last", "box", "last"), ("last_played", "last", "played")):
        compare(res, f"settings.{key}", settings, old_, new, text)
    charts["calibration"] = score.calibration(money.p_last, money.win).round(5).to_numpy().tolist()

    # ---- minutes, stints, the simulator, sitting out
    for kind, since_ in (("last", config.FIRST_SCORED), ("told", v2.TOLD_FROM + 1)):
        years = [y for y in SETTINGS if y >= since_]
        judge_minutes(res, "settings", kind, rows, np.isin(season, years), said[kind], f"{LINEUPS[kind]}, {'2009-10' if kind == 'last' else '2013-14'} to 2022-23, playoffs included")
    good = log.why == ""
    for k, v, t, note in (("games", len(log), fmt(len(log)), "games with play-by-play, 2007-08 to this season"), ("kept", good.sum(), fmt(good.sum()), "games whose rebuilt lineups match the box score minutes"), ("share", good.mean(), pct(good.mean(), 1), "share of games kept"),
                          ("off", log.average_off[good].mean(), fmt(log.average_off[good].mean(), 2), "minutes a player's rebuilt time is off by on average, in the games kept"), ("stints", len(stints), fmt(len(stints)), "stretches with the same ten players")):
        res.add(f"floor.{k}", int(v) if k in ("games", "kept", "stints") else v, t, SRC, note)
    charts["simulator"] = judge_simulator(res, "settings", settings[settings.season >= 2012], learned, shapes, overtimes, "2011-12 to 2022-23, playoffs included")
    tried = [x for x in (config.ROOT / "docs" / "tried.md").read_text(encoding="utf-8").splitlines() if x.startswith("| ") and not x.startswith("| Variation")]
    res.add("tried.count", len(tried), fmt(len(tried)), SRC, "variations tried for the engine, listed in docs/tried.md")
    yes = sum(bool(re.search(r"\| Yes[^|]*\|$", x)) for x in tried)
    res.add("tried.kept", yes, fmt(yes), SRC, "variations kept")

    if look:
        plays = pd.concat([lines.from_plays(raw / f"play_by_play_{y}.parquet") for y in (*CHECK, config.SEASON)])
        recent = lined[lined.season.isin(CHECK)][["game_id", "line_margin", "line_total"]]
        check = games[games.season.isin(CHECK) & (games.season_type == config.REGULAR)].merge(recent, on="game_id", how="left")
        check["line_margin"] = check.line_margin.fillna(check.game_id.map(plays))
        check = check[check.line_margin.notna() & check.p_rebuilt.notna()].assign(p_first=lambda d: d.p_rebuilt, line_p=lambda d: from_spread(d.line_margin, curve_))
        what = "regular season, 2023-24 to 2025-26, with a point spread"
        register(res, "check", check.drop(columns="line_total"), ("elo", "first", "box", "ratings", "last", "told", "played", "line"), what)
        shares(res, "check", check, ("elo", "box", "ratings", "last", "told", "played"), what)
        for y in CHECK:
            shares(res, f"check.{y}", check[check.season == y], ("last", "told"), f"regular season, {y - 1}-{y % 100}, with a point spread")
        each = charts["seasons"] = {**by_season(money, "p_stored"), **by_season(check, "p_rebuilt")}
        gaps = [(s["first"][0], s["last"][0]) for s in each.values()]
        for k, n, note in (("count", len(gaps), "seasons with a closing line, 2009-10 to 2025-26"), ("closer", sum(b < a for a, b in gaps), "seasons where the engine was closer to the line than my first model"), ("behind", sum(b > 0 for _, b in gaps), "seasons where the line had a better Brier score than the engine")):
            res.add(f"seasons.{k}", n, fmt(n), SRC, note)
        held = games[games.season.isin(CHECK)]
        for key, old_, new in (("box_last", "box", "last"), ("last_told", "last", "told")):
            compare(res, f"check.{key}", held, old_, new, "2023-24 to 2025-26, playoffs included")
        charts["simulator_check"] = judge_simulator(res, "check", held, learned, shapes, overtimes, "2023-24 to 2025-26, playoffs included")
        charts["sitting"] = sitting(res, games[games.season < config.SEASON], clip(rows, 2 * int((games.season < config.SEASON).sum())), range(v2.TOLD_FROM + 1, config.SEASON))
        sat = np.bincount(rows.side[absent(rows)], minlength=len(season)) > 0
        full = (season > v2.TOLD_FROM) & (season < config.SEASON)
        for span, sides, note in (("sat", full & sat, "teams missing a regular who had played their last game"), ("whole", full & ~sat, "teams missing nobody like that")):
            judge_minutes(res, span, "told", rows, sides, said["told"], f"{LINEUPS['told']}, {note}, 2013-14 to 2025-26")
        season_part(res, games, rows, said, plays, curve_, through)
        judge_listed(res, games, old_rows, told, now_, through)
        for part, k in charts["simulator_check"].items():
            charts["simulator_check"][part] = k

    model = v3.freeze(games, rows, learned, told, listed, weights[config.SEASON])
    last = [config.SEASON - 3, config.SEASON - 2, config.SEASON - 1]
    model["worth"] = {**v3.unsure(games, rows, model["list"]["sd"], config.SEASON), "box": v3.stray((sources.read_box(raw / f"player_box_{y}.parquet") for y in last), starts[last[0]]).tolist()}
    v3.save_model(model, book, habits, v3.dated(stints.drop(columns="season"), games), shapes, overtimes, careers[config.SEASON], models)
    first_model.freeze(models, curve_, raw)
    for key, note in SITUATIONS.items():
        res.add(f"listed.{key}", listed[key], fmt(listed[key], 2), SRC, f"what the chance of getting in is multiplied by for {note}")
        res.add(f"listed.{key}_rows", listed[f"{key}_rows"], fmt(listed[f"{key}_rows"]), SRC, f"cases it was set on this season, {note}")
    res.add("listed.most", listed["most"], pct(listed["most"]), SRC, "the most anyone's chance can be: how often players given more than 98% got in this season")
    res.add("listed.most_rows", listed["most_rows"], fmt(listed["most_rows"]), SRC, "cases it was set on")
    lean = learned["told", config.SEASON]["lean"]
    res.add("model.lean", -lean, fmt(-lean, 1), SRC, "points taken off the home team, which is how far the forecasts have leaned its way in earlier seasons")
    res.add("model.games", model["games"], fmt(model["games"]), SRC, "games the engine was fit on, 2008-09 to 2025-26, playoffs included")
    box_rows = sum(len(pd.read_parquet(raw / f"player_box_{y}.parquet", columns=["game_id"])) for y in seasons)
    res.add("data.box_rows", box_rows, fmt(box_rows), SRC, "player lines of box scores read, 2007-08 to this season")
    res.save()
    (results / "charts.json").write_text(json.dumps(charts, indent=1) + "\n", encoding="utf-8", newline="\n")
    games.to_parquet(config.WORK / "games.parquet", index=False)
    write_markdown(results)
    if results == config.RESULTS:
        picture.save()
    return games


def with_him(rows: v2.Rows, season: np.ndarray, sides: int) -> tuple[np.ndarray, tuple]:
    """The told lineup with the regulars who sat put back, using minutes models that learned from told lineups."""
    a, b = v2.lineup(rows, "with"), v2.lineup(rows, "told")
    sa, sb, out = season[rows.side[a.at]], season[rows.side[b.at]], np.full(len(a.at), np.nan)
    for y in range(v2.TOLD_FROM + 1, config.SEASON + 1):
        use = sa == y
        if use.any():
            out[use] = minutes.expect(minutes.fit(b.x[sb < y], rows.minutes[b.at[sb < y]]), a.x[use], np.unique(a.side[use], return_inverse=True)[1])[1]
    v = v2.summed(rows, a, out, sides)
    v[season <= v2.TOLD_FROM] = np.nan
    return v, (a, out)


def clip(rows: v2.Rows, sides: int) -> v2.Rows:
    n = int(np.searchsorted(rows.side, sides))
    return v2.Rows(*(({k: v[:n] for k, v in x.items()} if isinstance(x, dict) else x[:n]) for x in rows))


def season_part(res: Results, games: pd.DataFrame, rows: v2.Rows, said: dict, plays: pd.Series, curve_: tuple[float, float], through: str) -> None:
    """This season up to the live record, the only games with a saved injury list."""
    now = games[(games.season == config.SEASON) & (games.season_type == config.REGULAR) & games.list_day.notna() & (games.day <= through)].copy()
    now["line_margin"] = now.game_id.map(plays)
    now = now[now.line_margin.notna()]
    what = "this season before the live record, with an injury list no more than two days old, cut back to what was in it overnight"
    now = now.assign(line_p=from_spread(now.line_margin, curve_), p_first=now.p_rebuilt)
    now = now[now.p_first.notna()]
    register(res, "season", now, ("elo", "first", "box", "ratings", "last", "list", "told", "played", "line"), what)
    shares(res, "season", now, ("elo", "box", "ratings", "last", "list", "told", "played"), what)
    judge_minutes(res, "season", "list", rows, np.repeat(games.game_id.isin(now.game_id).to_numpy(), 2), said["list"], "this season with the overnight injury list")
    compare(res, "season.last_list", now, "last", "list", what)
