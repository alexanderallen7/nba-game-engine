# NBA Game Engine

How close can free public data get to the closing line on NBA games, and what is a player worth when he sits?

**Live site: [alexanderallen7.github.io/nba-game-engine](https://alexanderallen7.github.io/nba-game-engine/)**

Every game gets a win probability, an expected margin and an expected total before tip. Each one is stored with the time it was made and never changed, then graded the next morning.

**Version 2 doesn't match the line.** It rates each player from his box scores, works out who should play and for how long, and puts that beside each team's Elo rating and rest. On <!--r:history.moneyline.games-->15,891<!--/--> past games it covers <!--r:history.moneyline.share-->27%<!--/--> of the distance from Elo to the closing line. Better player ratings and a game simulator come next.

Version 1 never went live. It gave players who usually play the most <!--r:minutes.season.list.v1.star_said-->30.3<!--/--> minutes when they got <!--r:minutes.season.list.v1.star_got-->33.4<!--/-->. Version 2 gives them <!--r:minutes.season.list.v2.star_said-->33.3<!--/-->, and it puts <!--r:minutes.season.list.v2.wrong-->36.8<!--/--> of a team's minutes on the wrong player where version 1 put <!--r:minutes.season.list.v1.wrong-->45.8<!--/-->.

| Regular season, 2009-10 to December 22, 2022 | AUC | Brier score | Miss on the margin |
|---|---|---|---|
| Elo and rest | <!--r:history.moneyline.elo.auc-->0.713<!--/--> | <!--r:history.moneyline.elo.brier-->0.2109<!--/--> | <!--r:history.moneyline.elo.margin-->9.84<!--/--> points |
| Version 2, from the last box score | <!--r:history.moneyline.last.auc-->0.720<!--/--> | <!--r:history.moneyline.last.brier-->0.2089<!--/--> | <!--r:history.moneyline.last.margin-->9.76<!--/--> points |
| Version 2, told who actually played | <!--r:history.moneyline.played.auc-->0.727<!--/--> | <!--r:history.moneyline.played.brier-->0.2066<!--/--> | <!--r:history.moneyline.played.margin-->9.72<!--/--> points |
| The closing line | <!--r:history.moneyline.line.auc-->0.736<!--/--> | <!--r:history.moneyline.line.brier-->0.2034<!--/--> | <!--r:history.moneyline.line.margin-->9.55<!--/--> points |

A lower Brier score is better. The third row knows more than anyone does before tip, so it's there to show what perfect news would be worth.

## How the record stays honest

- A forecast goes up on the day of the game and never within ten minutes of tip.
- Each stored forecast has a hash that covers its own numbers and the hash of the one before it. Changing an old one breaks every hash after it, and the tests check them all.
- When the numbers or the lineup change during the day, a new forecast is added. The first and the last are both graded.
- A game that tips before a forecast goes up is marked missed. It's never filled in.
- I wrote [the plan](docs/plan.md) before the modeling code. It lists the results I had already seen, and each change since.
- Every number on the site and on this page comes from [RESULTS.md](RESULTS.md) or the stored forecasts. The build stops if one doesn't match.

## Limits

- The injury list is saved once a day, in the middle of the night. News from the afternoon isn't in the forecast.
- Three numbers that depend on an injury list were set on this season's games before the record began, because no older lists exist.
- No saved injury lists exist for older seasons, so the history table takes each lineup from the team's last box score.
- I picked the model's settings on some of the same seasons shown above. The live record is the clean test.

## Run it

You need Python 3.11.

```
python -m venv .venv
.venv/Scripts/python -m pip install -e ".[dev]" -c constraints.txt
.venv/Scripts/python -m pytest
.venv/Scripts/python -m nbaengine live --folder preview/live
.venv/Scripts/python -m nbaengine site --folder preview/live
```

On macOS and Linux it's `.venv/bin/python`. The `live` command downloads the day's files and forecasts the games that haven't started. With `--folder` it's a practice run that leaves the real record alone. The history run (`python -m nbaengine study`) also needs a file of older closing lines, which isn't in this repository.

| Folder | What's in it |
|---|---|
| `src/nbaengine` | The code |
| `live` | Every forecast, the lineup behind it, the results and a log of each run |
| `models` | Version 2's weights, fit on earlier seasons, and the ratings as they stood when this season began |
| `results` | The numbers behind [RESULTS.md](RESULTS.md) |
| `site` | Page templates and styles |
| `docs` | [The plan](docs/plan.md) |

## Credit

Box scores, the schedule and the injury list come from [SportsDataverse](https://github.com/sportsdataverse/sportsdataverse-data), which collects them from ESPN and shares them under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The sample files in `tests/fixtures` are cut from theirs. Older closing lines come from [a public domain file on Kaggle](https://www.kaggle.com/datasets/cviaxmiwnptr/nba-betting-data-october-2007-to-june-2024). The typeface is [Archivo](https://github.com/Omnibus-Type/Archivo), under the [Open Font License](site/assets/archivo-license.txt). This project isn't connected with the NBA or any team.
