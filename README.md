# NBA Game Engine

How close can free public data get to the closing line on NBA games, and what is a player worth when he sits?

**Live site: [alexanderallen7.github.io/nba-game-engine](https://alexanderallen7.github.io/nba-game-engine/)**

**Built with:** Python, NumPy, pandas, scikit-learn, Parquet (PyArrow), Jinja, plain JavaScript, pytest, GitHub Actions and GitHub Pages.

The engine rates every player, works out who should play and for how long, and simulates each game <!--c:simulate.GAMES-->20,000<!--/--> times. A win probability, margin and total go up before tip and get graded the next morning. A posted forecast is never edited, though a newer one can be added before tip.

**The closing line is still the better forecast.** My first model, [nba-winpred](https://github.com/alexanderallen7/nba-winpred), left a gap to the line, and I set out to close half of it. On <!--r:history.games-->15,890<!--/--> past games the engine closes <!--r:history.last.share-->54%<!--/--> (95% range <!--r:history.last.share_low-->43%<!--/--> to <!--r:history.last.share_high-->65%<!--/-->). I picked its settings on those seasons, so three later ones matter more. No setting was picked on them, though I did look at them five times along the way, and [the plan](docs/plan.md) logs each look. On their <!--r:check.games-->3,682<!--/--> games it closes <!--r:check.last.share-->33%<!--/--> (<!--r:check.last.share_low-->11%<!--/--> to <!--r:check.last.share_high-->51%<!--/-->), which falls short of the goal. It was <!--r:check.2024.last.share-->54%<!--/--> in 2023-24, <!--r:check.2025.last.share-->30%<!--/--> in 2024-25 and <!--r:check.2026.last.share-->6%<!--/--> in 2025-26. One season is too few games to measure this well, so I can't tell a trend from luck.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/steps-dark.svg">
  <img src="docs/images/steps-light.svg" alt="How far each step gets from my first model to the closing line, on past seasons and on later ones. Better player ratings and knowing who plays do most of the work. The table below has the scores.">
</picture>

| Forecast | Past seasons, Brier score | Share of the gap | Later seasons, Brier score | Share of the gap |
|---|---|---|---|---|
| Elo and rest | <!--r:history.elo.brier-->0.2108<!--/--> | <!--r:history.elo.share-->11%<!--/--> | <!--r:check.elo.brier-->0.2092<!--/--> | <!--r:check.elo.share-->-15%<!--/--> |
| My first model: team form | <!--r:history.first.brier-->0.2117<!--/--> | none | <!--r:check.first.brier-->0.2078<!--/--> | none |
| Player ratings from box scores | <!--r:history.box.brier-->0.2091<!--/--> | <!--r:history.box.share-->32%<!--/--> | <!--r:check.box.brier-->0.2072<!--/--> | <!--r:check.box.share-->6%<!--/--> |
| Better player ratings | <!--r:history.ratings.brier-->0.2077<!--/--> | <!--r:history.ratings.share-->49%<!--/--> | <!--r:check.ratings.brier-->0.2052<!--/--> | <!--r:check.ratings.share-->27%<!--/--> |
| **Better minutes. This is the engine** | <!--r:history.last.brier-->0.2073<!--/--> | <!--r:history.last.share-->54%<!--/--> | <!--r:check.last.brier-->0.2045<!--/--> | <!--r:check.last.share-->33%<!--/--> |
| Told who was available | | | <!--r:check.told.brier-->0.2002<!--/--> | <!--r:check.told.share-->78%<!--/--> |
| Told who actually played | <!--r:history.played.brier-->0.2043<!--/--> | <!--r:history.played.share-->90%<!--/--> | <!--r:check.played.brier-->0.1997<!--/--> | <!--r:check.played.share-->83%<!--/--> |
| The closing line | <!--r:history.line.brier-->0.2035<!--/--> | all | <!--r:check.line.brier-->0.1980<!--/--> | all |

Past seasons are 2009-10 to December 22, 2022, scored against the moneyline. The later ones are 2023-24 to 2025-26, scored against the point spread because the older file's moneylines end. A lower Brier score is better. The two "told" rows know more than the engine does in those seasons, which have no saved injury lists. They show that most of what the line still knows is who's going to play. In <!--r:seasons.closer-->17<!--/--> of <!--r:seasons.count-->17<!--/--> seasons the engine was closer to the line than my first model, and in <!--r:seasons.behind-->17<!--/--> of <!--r:seasons.count-->17<!--/--> the line was still better.

**When a regular sits, the engine gets the size about right.** In <!--r:sitting.games-->7,189<!--/--> past games with at least one out, the real margin moved <!--r:sitting.slope-->1.06<!--/--> points for each point the engine expected (95% range <!--r:sitting.low-->0.91<!--/--> to <!--r:sitting.high-->1.20<!--/-->). With exactly one out it was <!--r:sitting.one.slope-->0.88<!--/--> (<!--r:sitting.one.low-->0.65<!--/--> to <!--r:sitting.one.high-->1.12<!--/-->). On the site you can sit any player in the day's games and watch the forecast move.

## How it works

1. **Player ratings.** Each player has <!--c:v1.STAT_COUNT-->14<!--/--> box score stats per minute and a rating from who was on the court when points were scored. For the second one I rebuilt the ten players on the floor through <!--r:floor.kept-->24,290<!--/--> games from play-by-play. Shooting luck is taken out of it.
2. **Minutes.** One model gives the chance that a player gets in, and another gives his minutes. When somebody sits, his minutes go to teammates, more of them at his position.
3. **Expected margin and total.** The two lineups, Elo, rest and pace go into regressions fit on earlier seasons.
4. **Simulation.** Every number for a game comes from the same simulated games. The last two minutes are copied from real games that stood at a similar score, so late fouling and overtime are in there.

I tried <!--r:tried.count-->70<!--/--> changes for this version and kept <!--r:tried.kept-->11<!--/-->. [All of them are listed](docs/tried.md) with their results. Two simpler versions came first, and the plan has the choices behind those.

## How the record stays honest

- A forecast is made on the day of the game and never within ten minutes of tip. The job checks the clock again right before it goes public.
- Each stored forecast has a hash that covers its own numbers and the hash of the one before it. Changing an old one breaks every hash after it. Rewriting the whole file would get around that, so each update is also compared with the one before, and every run prints the newest hash in its public log.
- When the numbers or the lineup change during the day, a new forecast is added. The first and the last are both graded.
- A game that tips before a forecast goes up is marked missed. It's never filled in.
- I wrote [the plan](docs/plan.md) after one rough model and before the rest of the code. It lists the results I had already seen, each change since, and each look at the later seasons.
- A forecast that has seen the future looks great and means nothing, so I scrambled every box score and play from January 15, 2023 on and reran the whole history. No forecast up to and including that day moved. That covers box scores and plays, and not the schedule or the injury lists. [The script](tests/look_ahead.py) is in the repo.
- Every number on the site and on this page comes from [RESULTS.md](RESULTS.md) or the stored files. The build stops if one doesn't match.

## Limits

- The injury list is saved once a day, in the middle of the night. News from the afternoon isn't in the forecast.
- Three numbers that depend on an injury list were set on this season's games before the record began, because no older lists exist. Until early December those lists were saved in the afternoon, so I put each one back to how it stood overnight.
- A posted forecast is mostly a morning forecast, and the closing line is set right before tip with the whole day's news in it.
- There's no player tracking data in the ratings, and I haven't compared them with published ones such as EPM or DARKO.
- A neutral-court game gets full home advantage, and nothing is learned from play-in games. Both are a handful a season.
- The live record will take most of a season to say much. The gap to the line is small, and a few hundred games can't measure a share of it well.

## Run it

You need Python 3.11.

```
python -m venv .venv
.venv/Scripts/python -m pip install -e ".[dev]" -c constraints.txt
.venv/Scripts/python -m pytest
.venv/Scripts/python -m nbaengine live --folder preview/live
.venv/Scripts/python -m nbaengine site --folder preview/live
```

On macOS and Linux it's `.venv/bin/python`. The `live` command downloads the day's files and forecasts the games that haven't started. It needs `--folder` on your own computer, because only the scheduled job adds to the real record. The history run (`python -m nbaengine study`) also needs a file of older closing lines, which isn't in this repository, and it takes about six minutes.

| Folder | What's in it |
|---|---|
| `src/nbaengine` | The code |
| `live` | Every forecast, the lineup behind it, the results, the day's ratings and a log of each run |
| `models` | The weights, fit on earlier seasons, and the ratings as they stood when this season began |
| `results` | The numbers behind [RESULTS.md](RESULTS.md) and the charts |
| `site` | Page templates, styles and the code that sits a player in the browser |
| `docs` | [The plan](docs/plan.md) and [everything tried](docs/tried.md) |

## Credit

Box scores, play-by-play, the schedule and the injury list come from [SportsDataverse](https://github.com/sportsdataverse/sportsdataverse-data), which collects them from ESPN and shares them under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The sample files in `tests/fixtures` are cut from theirs. Older closing lines come from [a public domain file on Kaggle](https://www.kaggle.com/datasets/cviaxmiwnptr/nba-betting-data-october-2007-to-june-2024). The typeface is [Archivo](https://github.com/Omnibus-Type/Archivo), under the [Open Font License](site/assets/archivo-license.txt). This project isn't connected with the NBA or any team.
