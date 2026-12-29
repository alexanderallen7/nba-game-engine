"""Version 3: version 2 with on-court ratings and team pace, and one simulator behind every number.

`raw` forecasts each season with straight-line models fit on the seasons before it: a win probability, a margin, a total
and possessions. `finish` turns those into one margin for each game, takes out the forecasts' own recent lean, and reads
the win probability from the simulator. `freeze` saves everything the live job needs.
"""
from __future__ import annotations

import copy
import hashlib
import itertools
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

from . import config, v1, v2
from . import simulate as sim
from .book import Book
from .floor import FIVE
from .minutes import SAVED, Habits, fit
from .oncourt import WINDOW, number
from .shooting import CAREER, FREE, THREE
from .sources import STATS

VERSION = "3.0"
WIDE = (*STATS, "offense", "defense")            # the last two are the on-court ratings
FADE, LEAN_FADE = 6.0, 3.0                       # seasons for an earlier season to count half: in the models, and in what is learned from their misses
FIRST_SD = 12.0                                  # points. Only the first scored season uses it, having no misses to learn from
FIRST_SPREAD = sim.Spread(.92, .94, 3.8, .77, .045, .37)
HISTORY_DRAWS = 4_000                            # simulated games behind each point of the history's curves. The live job plays 20,000
# Each forecast: the lineup its models learn from, the lineup it is given, and the forecast whose past misses set its spread.
FORECASTS = {"last": ("last", "last", "last"), "played": ("played", "played", "played"), "told": ("played", "told", "told"), "list": ("played", "list", "told")}
ALL = {**FORECASTS, "ratings": ("old", "old", "ratings"), "with": ("played", "with", "told")}        # two more for the comparisons: version 1's minutes, and regulars who sat put back
SHAPE = ["poss", "poss_2", "home_2", "away_2", "home_4", "away_4"]


# ------------------------------------------------------------------------------------------- pace
class Pace:
    """The league's recent possessions per team per game, and how far each team's games have been from it."""
    HALF, KEEP, PULL, START = 200, .95, 4.0, 93.0

    def __init__(self):
        self.league, self.teams = v1.Level(self.HALF), {}

    def now(self) -> float:
        level = self.league.now()
        return self.START if level is None else float(level)

    def team(self, t: int) -> float:
        s = self.teams.get(t)
        return 0.0 if s is None else s[0] / (s[1] + self.PULL)

    def add_day(self, games: list[tuple[int, int, float]]) -> None:
        """A day's games together: home, away, possessions."""
        level = self.now()
        for h, a, poss in games:
            for t in (h, a):
                s = self.teams.setdefault(t, [0.0, 0.0])
                s[0], s[1] = s[0] * self.KEEP + poss - level, s[1] * self.KEEP + 1
        self.league.add(np.array([g[2] for g in games]))

    def save(self) -> dict:
        return {"weight": self.league.weight, "sum": float(self.league.sums), "teams": {str(t): s for t, s in sorted(self.teams.items())}}

    @classmethod
    def from_saved(cls, d: dict) -> Pace:
        p = cls()
        p.league, p.teams = v1.Level(cls.HALF, d["weight"], d["sum"]), {int(t): list(s) for t, s in d["teams"].items()}
        return p


def by_day(games: pd.DataFrame):
    day = games.day.to_numpy()
    yield from itertools.pairwise(np.r_[0, np.flatnonzero(day[1:] != day[:-1]) + 1, len(day)])


def add_pace(games: pd.DataFrame, pace: Pace | None = None) -> tuple[pd.DataFrame, Pace]:
    pace, out = pace or Pace(), np.empty((len(games), 3))
    home, away, poss = games.home_id.to_numpy(), games.away_id.to_numpy(), games.poss.to_numpy(float)
    for a, b in by_day(games):
        out[a:b, 0] = pace.now()
        out[a:b, 1:] = [[pace.team(h), pace.team(v)] for h, v in zip(home[a:b], away[a:b])]
        pace.add_day([(int(home[i]), int(away[i]), poss[i]) for i in range(a, b) if poss[i] == poss[i]])
    return games.assign(pace_level=out[:, 0], pace_h=out[:, 1], pace_a=out[:, 2]), pace


# ------------------------------------------------------------------------------------------- what the models read
def diff(kind: str) -> list[str]:
    return [f"{kind}_{s}" for s in WIDE]


def both(kind: str) -> list[str]:
    return [f"{kind}_sum_{s}" for s in WIDE]


def team_inputs(kind: str) -> list[str]:
    return v1.TEAM + diff(kind)


def total_inputs(kind: str) -> list[str]:
    return [*(f"{c}_off" for c in both(kind)[: len(STATS)]), *both(kind)[len(STATS):], *v1.TOTAL_REST, "pace_h", "pace_a"]


def with_sums(games: pd.DataFrame, sums: dict[str, np.ndarray]) -> pd.DataFrame:
    new = {}
    for kind, v in sums.items():
        h, a = v[0::2], v[1::2]
        new.update({c: h[:, i] - a[:, i] for i, c in enumerate(diff(kind))})
        new.update({c: h[:, i] + a[:, i] for i, c in enumerate(both(kind))})
    return pd.concat([games, pd.DataFrame(new, index=games.index)], axis=1)


def add_levels(games: pd.DataFrame, kinds, level: v1.Level | None = None) -> tuple[pd.DataFrame, v1.Level]:
    """The recent average total before each day, and the 14 summed stats measured from their recent averages."""
    level = level or v1.Level(v1.HALF_LIFE)
    n = len(STATS)
    seen = games[["total", *both("played")[:n]]].to_numpy(float)
    before = np.full(seen.shape, np.nan)
    for a, b in by_day(games):
        if level.weight > 0:
            before[a:b] = level.now()
        level.add(seen[a:b])
    new = {"level": before[:, 0], "rest_sum": games.rest_h + games.rest_a, "b2b_sum": games.b2b_h + games.b2b_a}
    for k in kinds:
        off = games[both(k)[:n]].to_numpy(float) - before[:, 1:]
        new.update({f"{c}_off": off[:, i] for i, c in enumerate(both(k)[:n])})
    return pd.concat([games, pd.DataFrame(new, index=games.index)], axis=1), level


# ------------------------------------------------------------------------------------------- fitting
def fading(season: np.ndarray, now: int, half: float) -> np.ndarray:
    return .5 ** ((now - 1 - season) / half)


def _fit(x: np.ndarray, y: np.ndarray, w: np.ndarray, how: str) -> dict:
    from sklearn.linear_model import LogisticRegression, Ridge
    mu, sd, w = x.mean(0), x.std(0), w * len(w) / w.sum()
    sd = np.where(sd > 1e-9, sd, 1.0)
    m = LogisticRegression(C=v1.WIN_C, max_iter=500) if how == "win" else Ridge(alpha=v1.RIDGE)
    m.fit((x - mu) / sd, y, w)
    return {"mean": mu.tolist(), "sd": sd.tolist(), "coef": np.ravel(m.coef_).tolist(), "intercept": float(np.ravel(m.intercept_)[0])}


def fit_game(games: pd.DataFrame, columns: list[str], season: int) -> dict:
    x, w = games[columns].to_numpy(float), fading(games.season.to_numpy(), season, FADE)
    return {"win": _fit(x, games.win.to_numpy(), w, "win"), "margin": _fit(x, games.margin.to_numpy(float), w, "margin")}


def fit_scoring(games: pd.DataFrame, kind: str, season: int) -> dict:
    """The total and the possessions, each measured from its recent league average."""
    out = {}
    for name, y, base in (("total", games.total, games.level), ("pace", games.poss, games.pace_level)):
        ok = (y.notna() & base.notna() & games.level.notna()).to_numpy()
        out[name] = _fit(games.loc[ok, total_inputs(kind)].to_numpy(float), (y - base).to_numpy(float)[ok], fading(games.season.to_numpy()[ok], season, FADE), "margin")
    return out


def learn(games: pd.DataFrame, kind: str, season: int) -> dict:
    train = games[(games.season < season) & (games.season > config.FIRST_SEASON)]
    return {**fit_game(train, team_inputs(kind), season), **fit_scoring(train, kind, season)}


def raw(games: pd.DataFrame, names=tuple(FORECASTS), seasons=range(config.FIRST_SCORED, config.SEASON + 1)) -> pd.DataFrame:
    """The straight-line forecasts, each season from the ones before it: rp_ and rm_ for the game, rt_ and rn_ for the total and the possessions."""
    out = {c: np.full(len(games), np.nan) for n in names for c in (f"rp_{n}", f"rm_{n}", f"rt_{n}", f"rn_{n}")} | {c: np.full(len(games), np.nan) for c in ("p_elo", "m_elo")}
    season = games.season.to_numpy()
    for y in seasons:
        test = np.flatnonzero(season == y)
        if not len(test):
            continue
        fits, now = {k: learn(games, k, y) for k in {ALL[n][0] for n in names}}, games.iloc[test]
        elo = fit_game(games[(season < y) & (season > config.FIRST_SEASON)], v1.TEAM, y)
        out["p_elo"][test], out["m_elo"][test] = (v1.apply(elo[h], now[v1.TEAM].to_numpy(float), h) for h in ("win", "margin"))
        for n in names:
            f, use = fits[ALL[n][0]], ALL[n][1]
            x, t = now[team_inputs(use)].to_numpy(float), now[total_inputs(use)].to_numpy(float)
            out[f"rp_{n}"][test], out[f"rm_{n}"][test] = v1.apply(f["win"], x, "win"), v1.apply(f["margin"], x, "margin")
            out[f"rt_{n}"][test], out[f"rn_{n}"][test] = now.level + v1.apply(f["total"], t, "margin"), now.pace_level + v1.apply(f["pace"], t, "margin")
    return games.assign(**out)


# ------------------------------------------------------------------------------------------- one margin, and the games behind it
def halfway(margin, p, sd: float):
    """Halfway between the margin model's answer and the margin the win model implies."""
    return (np.asarray(margin, float) + sd * sim.value(p)) / 2


def misses(games: pd.DataFrame, name: str, season: int) -> dict | None:
    """What a forecast's misses in earlier seasons say about the next one: how wide it is, which way it leans, and the simulator's spread."""
    past = (games.season < season) & games[f"rm_{name}"].notna()
    d = games[past]
    if not len(d):
        return None
    w = fading(d.season.to_numpy(), season, FADE)
    sd = float(np.sqrt(np.average((d.margin - d[f"rm_{name}"]) ** 2, weights=w)))
    ok = d.poss_2.notna().to_numpy()
    by_two = float(d.poss_2[ok].mean() / d.poss[ok].mean())
    if f"h_{name}" not in d or d[f"h_{name}"].isna().all():
        return {"sd": sd, "lean": 0.0, "by_two": by_two, "spread": FIRST_SPREAD}
    ok &= d[f"h_{name}"].notna().to_numpy()
    w = fading(d.season.to_numpy(), season, LEAN_FADE)
    lean = float(np.average((d.margin - d[f"h_{name}"])[ok], weights=w[ok]))
    seen = pd.DataFrame({"m": d[f"h_{name}"] + lean, "t": d[f"rt_{name}"], "n": d[f"rn_{name}"] * by_two, "w": w, **{c: d[c] for c in SHAPE}})[ok]
    return {"sd": sd, "lean": lean, "by_two": by_two, "spread": sim.measure(seen)}


def one_curve(job: tuple) -> np.ndarray:
    return sim.curve(*job)


def finish(games: pd.DataFrame, known: dict[str, np.ndarray], endings: pd.DataFrame, overtimes: pd.DataFrame, names=tuple(FORECASTS), seasons=range(config.FIRST_SCORED, config.SEASON + 1), workers: int = 3) -> tuple[pd.DataFrame, dict]:
    """The published numbers: p_, m_, t_ and n_ for each forecast. `known` says which games had a lineup for both teams. Where
    one didn't, Elo and rest stand in. Also returns what was learned from misses, by forecast and season."""
    games = games.copy()
    order = sorted(names, key=lambda n: ALL[n][2] != n)                    # the ones others learn from go first
    for n in order:
        for c in ("h", "p", "m", "t", "n"):
            games[f"{c}_{n}"] = np.nan
    season, learned, jobs, todo = games.season.to_numpy(), {}, {}, []
    for y in seasons:
        at = np.flatnonzero(season == y)
        if not len(at):
            continue
        real = sim.endings(endings[endings.season < y], overtimes[overtimes.season < y])
        for n in order:
            source = ALL[n][2]
            if source not in names or misses(games, source, y) is None:
                source = "played" if source == "told" else source
            k = learned.get((source, y)) or misses(games, source, y) or {"sd": FIRST_SD, "lean": 0.0, "by_two": .94, "spread": FIRST_SPREAD}
            learned[source, y] = {**k, "curve": (source, y)}
            now = games.iloc[at]
            here = known[n][at]
            h = halfway(np.where(here, now[f"rm_{n}"], now.m_elo), np.where(here, now[f"rp_{n}"], now.p_elo), k["sd"])
            h = np.where(now[f"rm_{n}"].notna(), h, np.nan)
            jobs.setdefault((source, y), (k["spread"], real, sim.GAMES if y == config.SEASON else HISTORY_DRAWS))
            learned[n, y] = {**k, "curve": (source, y)}
            m, t, poss = h + k["lean"], now[f"rt_{n}"].to_numpy(float), now[f"rn_{n}"].to_numpy(float) * k["by_two"]
            for c, v in (("h", h), ("m", m), ("t", t), ("n", poss)):
                games.iloc[at, games.columns.get_loc(f"{c}_{n}")] = v
            todo.append((n, at, (source, y)))
    with ProcessPoolExecutor(workers) as pool:
        tables = dict(zip(jobs, pool.map(one_curve, jobs.values())))
    for n, at, key in todo:
        m, t, poss = (games[f"{c}_{n}"].to_numpy(float)[at] for c in ("m", "t", "n"))
        ok = ~np.isnan(m)
        games.iloc[at[ok], games.columns.get_loc(f"p_{n}")] = sim.look_up(tables[key], m[ok], t[ok], poss[ok])
    return games, {k: {**v, "curve": tables[v["curve"]]} for k, v in learned.items()}


# ------------------------------------------------------------------------------------------- one game
def means(part: dict, elo: dict, team: np.ndarray, h: np.ndarray, a: np.ndarray, level: np.ndarray, pace: np.ndarray, known: bool = True) -> tuple[float, float, float]:
    """One game's margin, total and possessions by two minutes left, from a frozen model. `team` is Elo and rest, `h` and `a` each
    side's 16 summed numbers, `level` the league's recent total and 14 stats, `pace` the league's and the two teams'."""
    x = np.r_[team, h - a]
    t = np.r_[(h + a)[: len(STATS)] - level[1:], (h + a)[len(STATS):], team[1] + team[2], team[3] + team[4], pace[1:]]
    fits, given = (part, x) if known else (elo, team)
    m = halfway(v1.apply(fits["margin"], given, "margin"), v1.apply(fits["win"], given, "win"), part["sd"]) + part["lean"]
    return float(m), float(level[0] + v1.apply(part["total"], t, "margin")), float((pace[0] + v1.apply(part["pace"], t, "margin")) * part["by_two"])


# ------------------------------------------------------------------------------------------- the frozen model
def unsure(games: pd.DataFrame, rows: v2.Rows, sd: float, season: int, times: int = 200) -> dict:
    """What the ranges on a player's worth need. `weights`: how much the game model's 16 player weights move when it is fit on
    resampled game days. `box`: how much one minute of a player's box score stats strays from his rate."""
    from .book import PRIOR_MINUTES
    train = games[(games.season < season) & (games.season > config.FIRST_SEASON)]
    x, w = train[team_inputs("played")].to_numpy(float), fading(train.season.to_numpy(), season, FADE)
    day, _ = pd.factorize(train.day)
    rng, out, n = np.random.default_rng(sim.SEED), [], len(v1.TEAM)
    for _ in range(times):
        k = w * np.bincount(rng.integers(0, day.max() + 1, day.max() + 1), minlength=day.max() + 1)[day]
        use = k > 0
        win, margin = _fit(x[use], train.win.to_numpy()[use], k[use], "win"), _fit(x[use], train.margin.to_numpy(float)[use], k[use], "margin")
        out.append((np.array(margin["coef"])[n:] / np.array(margin["sd"])[n:] + sd * .25 / sim.NORMAL.pdf(0) * np.array(win["coef"])[n:] / np.array(win["sd"])[n:]) / 2)
    return {"weights": np.cov(np.array(out).T).tolist(), "prior": PRIOR_MINUTES}


def stray(boxes, book_at_start: Book) -> np.ndarray:
    """The 14 stats' covariance for one minute of play: how far each box score line was from the player's rate times his minutes."""
    from .book import games_in
    from .oncourt import rates_of
    total, minutes, book = np.zeros((len(STATS), len(STATS))), 0.0, copy.deepcopy(book_at_start)
    for box in boxes:
        for g in games_in(box, teams=config.TEAMS):
            if g.season != book.season:
                book.new_season(g.season)
            for ids, m, v in (g.home_box, g.away_box):
                on = m > 0
                off = v[on] - rates_of(book, ids[on]) * m[on][:, None]
                total += off.T @ off
                minutes += m[on].sum()
            book.add(g)
    return total / minutes


def plain(k: dict) -> dict:
    return {**k, "spread": k["spread"]._asdict(), "curve": np.round(k["curve"], 5).tolist()}


def freeze(games: pd.DataFrame, rows: v2.Rows, learned: dict, told: dict, listed: dict, weights: np.ndarray, season: int = config.SEASON) -> dict:
    """The models for a season, fit on every season before it, with the league's averages as they stood at its start."""
    before = np.repeat(games.season.to_numpy(), 2)[rows.side] < season
    minutes = {"told": told}
    for kind in ("last", "played"):
        a = v2.lineup(rows, kind, before)
        minutes[kind] = fit(a.x, rows.minutes[a.at])
    train = games[(games.season < season) & (games.season > config.FIRST_SEASON)]
    earlier = games[games.season < season]
    level = v1.Level(v1.HALF_LIFE)
    seen = earlier[["total", *both("played")[: len(STATS)]]].to_numpy(float)
    for a, b in by_day(earlier):
        level.add(seen[a:b])
    pace = Pace()
    add_pace(earlier, pace)
    return {"version": VERSION, "season": season, "fit_on": [int(train.season.min()), int(train.season.max())], "games": len(train),
            "elo": fit_game(train, v1.TEAM, season), "last": {**learn(games, "last", season), **plain(learned["last", season])},
            "list": {**learn(games, "played", season), **plain(learned["told", season])}, "level": {"weight": level.weight, "sums": level.sums.tolist()}, "pace": pace.save(),
            "minutes": minutes, "listed": listed, "oncourt": weights.tolist()}


FILES = ("{}.json", "{}_players.parquet", "{}_stints.parquet", "{}_endings.parquet")
KEPT = ["day", "season", "home_points", "away_points", "home_poss", "away_poss", *FIVE]
LUCK = ["home_luck", "away_luck"]
SHOT = {FREE: "career_free_throws", THREE: "career_threes"}


def paths(folder: Path, version: str = VERSION, season: int = config.SEASON) -> list[Path]:
    return [Path(folder) / f.format(f"v{version}_{season}") for f in FILES]


def save_model(model: dict, book: Book, habits: Habits, stints: pd.DataFrame, endings: pd.DataFrame, overtimes: pd.DataFrame, career: pd.DataFrame, folder: Path = config.MODELS) -> None:
    """`stints` needs a day number and a season. The last three seasons' are kept, and every real ending. `career` has every
    shooter's makes and tries."""
    Path(folder).mkdir(parents=True, exist_ok=True)
    season, files = model["season"], paths(folder, model["version"], model["season"])
    start = {"elo": {str(k): v for k, v in sorted(book.elo.items())}, "last_day": {str(k): str(v) for k, v in sorted(book.last_day.items())}}
    files[0].write_text(json.dumps({**model, "start": start}, indent=1) + "\n", encoding="utf-8", newline="\n")
    players = habits.save().rename(columns={c: f"habit_{c}" for c in SAVED}).merge(book.save_players(), on="athlete_id", how="left")
    for kind, name in SHOT.items():
        c = career[career.kind == kind].rename(columns={"who": "athlete_id", "made": f"{name}_made", "tries": f"{name}_tried"}).drop(columns="kind")
        players = players.merge(c, on="athlete_id", how="left")
    players.to_parquet(files[1], index=False)
    recent = stints[(stints.season >= season - WINDOW) & (stints.season < season)][KEPT + LUCK]
    recent.astype({c: "int32" for c in KEPT} | {c: "float32" for c in LUCK}).to_parquet(files[2], index=False, compression="zstd")
    past, ot = endings[endings.season < season], overtimes[overtimes.season < season]
    both_ = pd.concat([past[["home_2", "away_2", "home_4", "away_4"]].assign(overtime=False), pd.DataFrame({"home_2": 0, "away_2": 0, "home_4": ot.home, "away_4": ot.away, "overtime": True})])
    both_.astype({c: "int16" for c in ("home_2", "away_2", "home_4", "away_4")}).to_parquet(files[3], index=False, compression="zstd")


def load_model(folder: Path = config.MODELS, version: str = VERSION, season: int = config.SEASON) -> dict:
    """The frozen model and everything as it stood after the last game of the season before. The book and the habits
    move on as games are added, so take copies of them with `fresh`."""
    files = paths(folder, version, season)
    text = files[0].read_text(encoding="utf-8")
    model, players = json.loads(text), pd.read_parquet(files[1])
    model["sha256"] = hashlib.sha256(text.encode() + b"".join(f.read_bytes() for f in files[1:])).hexdigest()
    rated = players[players.weight.notna()].reset_index(drop=True)
    e = pd.read_parquet(files[3])
    real, ot = e[~e.overtime], e[e.overtime].rename(columns={"home_4": "home", "away_4": "away"})
    for k in ("last", "list"):
        model[k]["spread"], model[k]["curve"] = sim.Spread(**model[k]["spread"]), np.array(model[k]["curve"])
    return {**model, "book": Book.from_saved(rated, model["start"]["elo"], model["start"]["last_day"], season - 1), "habits": Habits.from_saved(players.rename(columns={f"habit_{c}": c for c in SAVED})),
            "stints": pd.read_parquet(files[2]), "career": pd.concat([players[["athlete_id", f"{n}_made", f"{n}_tried"]].set_axis(["who", "made", "tries"], axis=1).assign(kind=k).dropna() for k, n in SHOT.items()], ignore_index=True)[CAREER],
            "endings": sim.endings(real, ot)}


def fresh(model: dict) -> tuple[Book, Habits]:
    return copy.deepcopy(model["book"]), copy.deepcopy(model["habits"])


def dated(stints: pd.DataFrame, games: pd.DataFrame) -> pd.DataFrame:
    """Stints with their game's day number and season. Ones from games that aren't in the table are dropped."""
    g = games.drop_duplicates("game_id").set_index("game_id").reindex(stints.game_id)
    ok = g.day.notna().to_numpy()
    return stints[ok].assign(day=number(g.day[ok]), season=g.season[ok].to_numpy(int))
