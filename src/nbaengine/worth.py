"""What a player is worth: the same game with him and without him.

The minutes model runs again on whoever is left, the teammates' minutes are added up again, and the game model gives a new
margin. The page in the browser does the same arithmetic in JavaScript (site/assets/worth.js), and a test holds the two
together.
"""
from __future__ import annotations

from typing import NamedTuple

import numpy as np

from . import simulate as sim
from . import v3
from .minutes import expect, inputs
from .sources import STATS

BOX, WIDE = len(STATS), len(v3.WIDE)
SLOPE = .25 / sim.NORMAL.pdf(0)                  # how fast the margin a win probability implies moves with the win model's score, near even
RANGE = 1.96


class Team(NamedTuple):
    """One team's sheet for one game."""
    about: np.ndarray            # the team's row for the minutes model
    base: np.ndarray             # a row a player
    rates: np.ndarray            # 16 numbers a player, for every minute he plays
    times: np.ndarray            # what his chance of getting in is multiplied by
    playing: np.ndarray          # who is in the lineup
    fit: str                     # which minutes model: "told" with an injury list, "last" without one
    players: np.ndarray


def minutes_of(team: Team, playing: np.ndarray, times: np.ndarray, model: dict) -> tuple[np.ndarray, np.ndarray]:
    """Chances and expected minutes for everyone on the sheet, zero for the ones who aren't playing."""
    at = np.flatnonzero(playing)
    side = np.zeros(len(at), int)
    x = inputs(team.base[at], np.tile(team.about, (len(at), 1)), side)
    told = team.fit == "told"
    chance, minutes = np.zeros(len(playing)), np.zeros(len(playing))
    chance[at], minutes[at] = expect(model["minutes"][team.fit], x, side, times[at] if told else 1.0, model["listed"]["most"] if told else 1.0)
    return chance, minutes


def change(team: Team, model: dict, out=(), back=()) -> tuple[np.ndarray, np.ndarray]:
    """The team's chances and minutes with some players sitting and others playing for sure, by their place on the sheet."""
    playing, times = team.playing.copy(), team.times.copy()
    playing[list(back)], times[list(back)] = True, 1.0
    playing[list(out)] = False
    return minutes_of(team, playing, times, model)


# ------------------------------------------------------------------------------------------- how sure it is
def weights(part: dict) -> np.ndarray:
    """Points of margin for one more unit of each of the 16 summed numbers."""
    n = len(v3.v1.TEAM)
    margin, win = (np.array(part[k]["coef"])[n:] / np.array(part[k]["sd"])[n:] for k in ("margin", "win"))
    return (margin + part["sd"] * SLOPE * win) / 2


def spread_of(delta: np.ndarray, rates: np.ndarray, seen: np.ndarray, cover: np.ndarray, model: dict) -> float:
    """The standard deviation of a change in margin when each player's minutes move by `delta`. It has three parts: the
    game model's weights, the players' box score numbers, and their on-court ratings. `cover` is the on-court part for
    these players, offense then defense."""
    b, w = weights(model["list"]), model["worth"]
    moved = delta @ rates
    from_weights = moved @ np.array(w["weights"]) @ moved
    from_box = (delta ** 2 / (seen + w["prior"])).sum() * (b[:BOX] @ np.array(w["box"]) @ b[:BOX])
    g = np.r_[delta / 48 * b[BOX], delta / 48 * b[BOX + 1]]
    return float(np.sqrt(from_weights + from_box + g @ cover @ g))
