# Results

Every number quoted on the site and in the README, and the function that worked it out. Written by the code, so don't edit it by hand.
Exact values are in [results/study.json](results/study.json) and [results/live.json](results/live.json).

## check

The same measures on three seasons held back until the model was fixed. The line is the point spread.

| Key | Shown as | What it is | From |
|---|---|---|---|
| `check.box.auc` | 0.735 | AUC, box score players, from the team's last box score, regular season, 2023-24 to 2025-26, with a point spread | `study.run` |
| `check.box.away` | 0.0089 | average squared distance from the line's win probability, box score players, from the team's last box score, regular season, 2023-24 to 2025-26, with a point spread | `study.run` |
| `check.box.brier` | 0.2072 | Brier score, box score players, from the team's last box score, regular season, 2023-24 to 2025-26, with a point spread | `study.run` |
| `check.box.log_loss` | 0.6009 | log loss, box score players, from the team's last box score, regular season, 2023-24 to 2025-26, with a point spread | `study.run` |
| `check.box.margin` | 11.04 | average miss on the margin in points, box score players, from the team's last box score, regular season, 2023-24 to 2025-26, with a point spread | `study.run` |
| `check.box.share` | 6% | share of the Brier gap between the first model and the line that is closed, box score players, from the team's last box score, regular season, 2023-24 to 2025-26, with a point spread | `study.run` |
| `check.box.share_high` | 24% | top of its 95% range, box score players, from the team's last box score, regular season, 2023-24 to 2025-26, with a point spread | `study.run` |
| `check.box.share_low` | -20% | bottom of its 95% range, box score players, from the team's last box score, regular season, 2023-24 to 2025-26, with a point spread | `study.run` |
| `check.box.total` | 15.66 | average miss on the total in points, box score players, from the team's last box score, regular season, 2023-24 to 2025-26, with a point spread | `study.run` |
| `check.elo.auc` | 0.728 | AUC, Elo and rest, regular season, 2023-24 to 2025-26, with a point spread | `study.run` |
| `check.elo.away` | 0.0117 | average squared distance from the line's win probability, Elo and rest, regular season, 2023-24 to 2025-26, with a point spread | `study.run` |
| `check.elo.brier` | 0.2092 | Brier score, Elo and rest, regular season, 2023-24 to 2025-26, with a point spread | `study.run` |
| `check.elo.log_loss` | 0.6053 | log loss, Elo and rest, regular season, 2023-24 to 2025-26, with a point spread | `study.run` |
| `check.elo.margin` | 11.13 | average miss on the margin in points, Elo and rest, regular season, 2023-24 to 2025-26, with a point spread | `study.run` |
| `check.elo.share` | -15% | share of the Brier gap between the first model and the line that is closed, Elo and rest, regular season, 2023-24 to 2025-26, with a point spread | `study.run` |
| `check.elo.share_high` | 1% | top of its 95% range, Elo and rest, regular season, 2023-24 to 2025-26, with a point spread | `study.run` |
| `check.elo.share_low` | -37% | bottom of its 95% range, Elo and rest, regular season, 2023-24 to 2025-26, with a point spread | `study.run` |
| `check.first.auc` | 0.733 | AUC, my first model, team form, regular season, 2023-24 to 2025-26, with a point spread | `study.run` |
| `check.first.brier` | 0.2078 | Brier score, my first model, team form, regular season, 2023-24 to 2025-26, with a point spread | `study.run` |
| `check.first.log_loss` | 0.6026 | log loss, my first model, team form, regular season, 2023-24 to 2025-26, with a point spread | `study.run` |
| `check.games` | 3,682 | games: regular season, 2023-24 to 2025-26, with a point spread | `study.run` |
| `check.last.auc` | 0.740 | AUC, the engine, from the team's last box score, regular season, 2023-24 to 2025-26, with a point spread | `study.run` |
| `check.last.away` | 0.0081 | average squared distance from the line's win probability, the engine, from the team's last box score, regular season, 2023-24 to 2025-26, with a point spread | `study.run` |
| `check.last.brier` | 0.2045 | Brier score, the engine, from the team's last box score, regular season, 2023-24 to 2025-26, with a point spread | `study.run` |
| `check.last.log_loss` | 0.5946 | log loss, the engine, from the team's last box score, regular season, 2023-24 to 2025-26, with a point spread | `study.run` |
| `check.last.margin` | 10.93 | average miss on the margin in points, the engine, from the team's last box score, regular season, 2023-24 to 2025-26, with a point spread | `study.run` |
| `check.last.share` | 33% | share of the Brier gap between the first model and the line that is closed, the engine, from the team's last box score, regular season, 2023-24 to 2025-26, with a point spread | `study.run` |
| `check.last.share_high` | 51% | top of its 95% range, the engine, from the team's last box score, regular season, 2023-24 to 2025-26, with a point spread | `study.run` |
| `check.last.share_low` | 11% | bottom of its 95% range, the engine, from the team's last box score, regular season, 2023-24 to 2025-26, with a point spread | `study.run` |
| `check.last.total` | 14.80 | average miss on the total in points, the engine, from the team's last box score, regular season, 2023-24 to 2025-26, with a point spread | `study.run` |
| `check.line.auc` | 0.759 | AUC, the closing line, regular season, 2023-24 to 2025-26, with a point spread | `study.run` |
| `check.line.brier` | 0.1980 | Brier score, the closing line, regular season, 2023-24 to 2025-26, with a point spread | `study.run` |
| `check.line.log_loss` | 0.5788 | log loss, the closing line, regular season, 2023-24 to 2025-26, with a point spread | `study.run` |
| `check.line.margin` | 10.65 | average miss on the margin in points, the closing line, regular season, 2023-24 to 2025-26, with a point spread | `study.run` |
| `check.played.auc` | 0.754 | AUC, the engine, told who actually played, regular season, 2023-24 to 2025-26, with a point spread | `study.run` |
| `check.played.away` | 0.0041 | average squared distance from the line's win probability, the engine, told who actually played, regular season, 2023-24 to 2025-26, with a point spread | `study.run` |
| `check.played.brier` | 0.1997 | Brier score, the engine, told who actually played, regular season, 2023-24 to 2025-26, with a point spread | `study.run` |
| `check.played.log_loss` | 0.5830 | log loss, the engine, told who actually played, regular season, 2023-24 to 2025-26, with a point spread | `study.run` |
| `check.played.margin` | 10.82 | average miss on the margin in points, the engine, told who actually played, regular season, 2023-24 to 2025-26, with a point spread | `study.run` |
| `check.played.share` | 83% | share of the Brier gap between the first model and the line that is closed, the engine, told who actually played, regular season, 2023-24 to 2025-26, with a point spread | `study.run` |
| `check.played.share_high` | 102% | top of its 95% range, the engine, told who actually played, regular season, 2023-24 to 2025-26, with a point spread | `study.run` |
| `check.played.share_low` | 66% | bottom of its 95% range, the engine, told who actually played, regular season, 2023-24 to 2025-26, with a point spread | `study.run` |
| `check.played.total` | 14.67 | average miss on the total in points, the engine, told who actually played, regular season, 2023-24 to 2025-26, with a point spread | `study.run` |
| `check.ratings.auc` | 0.738 | AUC, the same with better ratings, regular season, 2023-24 to 2025-26, with a point spread | `study.run` |
| `check.ratings.away` | 0.0086 | average squared distance from the line's win probability, the same with better ratings, regular season, 2023-24 to 2025-26, with a point spread | `study.run` |
| `check.ratings.brier` | 0.2052 | Brier score, the same with better ratings, regular season, 2023-24 to 2025-26, with a point spread | `study.run` |
| `check.ratings.log_loss` | 0.5960 | log loss, the same with better ratings, regular season, 2023-24 to 2025-26, with a point spread | `study.run` |
| `check.ratings.margin` | 10.95 | average miss on the margin in points, the same with better ratings, regular season, 2023-24 to 2025-26, with a point spread | `study.run` |
| `check.ratings.share` | 27% | share of the Brier gap between the first model and the line that is closed, the same with better ratings, regular season, 2023-24 to 2025-26, with a point spread | `study.run` |
| `check.ratings.share_high` | 45% | top of its 95% range, the same with better ratings, regular season, 2023-24 to 2025-26, with a point spread | `study.run` |
| `check.ratings.share_low` | 5% | bottom of its 95% range, the same with better ratings, regular season, 2023-24 to 2025-26, with a point spread | `study.run` |
| `check.ratings.total` | 14.79 | average miss on the total in points, the same with better ratings, regular season, 2023-24 to 2025-26, with a point spread | `study.run` |
| `check.told.auc` | 0.752 | AUC, the engine, told who was available, regular season, 2023-24 to 2025-26, with a point spread | `study.run` |
| `check.told.away` | 0.0040 | average squared distance from the line's win probability, the engine, told who was available, regular season, 2023-24 to 2025-26, with a point spread | `study.run` |
| `check.told.brier` | 0.2002 | Brier score, the engine, told who was available, regular season, 2023-24 to 2025-26, with a point spread | `study.run` |
| `check.told.log_loss` | 0.5839 | log loss, the engine, told who was available, regular season, 2023-24 to 2025-26, with a point spread | `study.run` |
| `check.told.margin` | 10.77 | average miss on the margin in points, the engine, told who was available, regular season, 2023-24 to 2025-26, with a point spread | `study.run` |
| `check.told.share` | 78% | share of the Brier gap between the first model and the line that is closed, the engine, told who was available, regular season, 2023-24 to 2025-26, with a point spread | `study.run` |
| `check.told.share_high` | 95% | top of its 95% range, the engine, told who was available, regular season, 2023-24 to 2025-26, with a point spread | `study.run` |
| `check.told.share_low` | 61% | bottom of its 95% range, the engine, told who was available, regular season, 2023-24 to 2025-26, with a point spread | `study.run` |
| `check.told.total` | 14.69 | average miss on the total in points, the engine, told who was available, regular season, 2023-24 to 2025-26, with a point spread | `study.run` |

## compare

One version against another on the same games. A gain above zero means the second one was better.

| Key | Shown as | What it is | From |
|---|---|---|---|
| `compare.check.box_last.brier.gain` | 0.00236 | Brier score, the engine, from the team's last box score against box score players, from the team's last box score, how much lower it is, 2023-24 to 2025-26, playoffs included | `study.run` |
| `compare.check.box_last.brier.high` | 0.00383 | Brier score, the engine, from the team's last box score against box score players, from the team's last box score, top of its 95% range, 2023-24 to 2025-26, playoffs included | `study.run` |
| `compare.check.box_last.brier.low` | 0.00086 | Brier score, the engine, from the team's last box score against box score players, from the team's last box score, bottom of its 95% range, 2023-24 to 2025-26, playoffs included | `study.run` |
| `compare.check.box_last.games` | 3,944 | games: 2023-24 to 2025-26, playoffs included | `study.run` |
| `compare.check.box_last.margin.gain` | 0.096 | average miss on the margin, the engine, from the team's last box score against box score players, from the team's last box score, how much lower it is, 2023-24 to 2025-26, playoffs included | `study.run` |
| `compare.check.box_last.margin.high` | 0.147 | average miss on the margin, the engine, from the team's last box score against box score players, from the team's last box score, top of its 95% range, 2023-24 to 2025-26, playoffs included | `study.run` |
| `compare.check.box_last.margin.low` | 0.046 | average miss on the margin, the engine, from the team's last box score against box score players, from the team's last box score, bottom of its 95% range, 2023-24 to 2025-26, playoffs included | `study.run` |
| `compare.check.last_told.brier.gain` | 0.00406 | Brier score, the engine, told who was available against the engine, from the team's last box score, how much lower it is, 2023-24 to 2025-26, playoffs included | `study.run` |
| `compare.check.last_told.brier.high` | 0.00577 | Brier score, the engine, told who was available against the engine, from the team's last box score, top of its 95% range, 2023-24 to 2025-26, playoffs included | `study.run` |
| `compare.check.last_told.brier.low` | 0.00233 | Brier score, the engine, told who was available against the engine, from the team's last box score, bottom of its 95% range, 2023-24 to 2025-26, playoffs included | `study.run` |
| `compare.check.last_told.games` | 3,944 | games: 2023-24 to 2025-26, playoffs included | `study.run` |
| `compare.check.last_told.margin.gain` | 0.142 | average miss on the margin, the engine, told who was available against the engine, from the team's last box score, how much lower it is, 2023-24 to 2025-26, playoffs included | `study.run` |
| `compare.check.last_told.margin.high` | 0.210 | average miss on the margin, the engine, told who was available against the engine, from the team's last box score, top of its 95% range, 2023-24 to 2025-26, playoffs included | `study.run` |
| `compare.check.last_told.margin.low` | 0.075 | average miss on the margin, the engine, told who was available against the engine, from the team's last box score, bottom of its 95% range, 2023-24 to 2025-26, playoffs included | `study.run` |
| `compare.season.last_list.brier.gain` | 0.00237 | Brier score, the engine, that morning's injury list against the engine, from the team's last box score, how much lower it is, this season before the live record, with an injury list no more than two days old | `study.run` |
| `compare.season.last_list.brier.high` | 0.00634 | Brier score, the engine, that morning's injury list against the engine, from the team's last box score, top of its 95% range, this season before the live record, with an injury list no more than two days old | `study.run` |
| `compare.season.last_list.brier.low` | -0.00139 | Brier score, the engine, that morning's injury list against the engine, from the team's last box score, bottom of its 95% range, this season before the live record, with an injury list no more than two days old | `study.run` |
| `compare.season.last_list.games` | 478 | games: this season before the live record, with an injury list no more than two days old | `study.run` |
| `compare.season.last_list.margin.gain` | 0.054 | average miss on the margin, the engine, that morning's injury list against the engine, from the team's last box score, how much lower it is, this season before the live record, with an injury list no more than two days old | `study.run` |
| `compare.season.last_list.margin.high` | 0.185 | average miss on the margin, the engine, that morning's injury list against the engine, from the team's last box score, top of its 95% range, this season before the live record, with an injury list no more than two days old | `study.run` |
| `compare.season.last_list.margin.low` | -0.076 | average miss on the margin, the engine, that morning's injury list against the engine, from the team's last box score, bottom of its 95% range, this season before the live record, with an injury list no more than two days old | `study.run` |
| `compare.settings.box_last.brier.gain` | 0.00176 | Brier score, the engine, from the team's last box score against box score players, from the team's last box score, how much lower it is, 2009-10 to 2022-23, playoffs included | `study.run` |
| `compare.settings.box_last.brier.high` | 0.00239 | Brier score, the engine, from the team's last box score against box score players, from the team's last box score, top of its 95% range, 2009-10 to 2022-23, playoffs included | `study.run` |
| `compare.settings.box_last.brier.low` | 0.00114 | Brier score, the engine, from the team's last box score against box score players, from the team's last box score, bottom of its 95% range, 2009-10 to 2022-23, playoffs included | `study.run` |
| `compare.settings.box_last.games` | 17,818 | games: 2009-10 to 2022-23, playoffs included | `study.run` |
| `compare.settings.box_last.margin.gain` | 0.055 | average miss on the margin, the engine, from the team's last box score against box score players, from the team's last box score, how much lower it is, 2009-10 to 2022-23, playoffs included | `study.run` |
| `compare.settings.box_last.margin.high` | 0.074 | average miss on the margin, the engine, from the team's last box score against box score players, from the team's last box score, top of its 95% range, 2009-10 to 2022-23, playoffs included | `study.run` |
| `compare.settings.box_last.margin.low` | 0.037 | average miss on the margin, the engine, from the team's last box score against box score players, from the team's last box score, bottom of its 95% range, 2009-10 to 2022-23, playoffs included | `study.run` |
| `compare.settings.box_ratings.brier.gain` | 0.00117 | Brier score, the same with better ratings against box score players, from the team's last box score, how much lower it is, 2009-10 to 2022-23, playoffs included | `study.run` |
| `compare.settings.box_ratings.brier.high` | 0.00173 | Brier score, the same with better ratings against box score players, from the team's last box score, top of its 95% range, 2009-10 to 2022-23, playoffs included | `study.run` |
| `compare.settings.box_ratings.brier.low` | 0.00062 | Brier score, the same with better ratings against box score players, from the team's last box score, bottom of its 95% range, 2009-10 to 2022-23, playoffs included | `study.run` |
| `compare.settings.box_ratings.games` | 17,818 | games: 2009-10 to 2022-23, playoffs included | `study.run` |
| `compare.settings.box_ratings.margin.gain` | 0.035 | average miss on the margin, the same with better ratings against box score players, from the team's last box score, how much lower it is, 2009-10 to 2022-23, playoffs included | `study.run` |
| `compare.settings.box_ratings.margin.high` | 0.050 | average miss on the margin, the same with better ratings against box score players, from the team's last box score, top of its 95% range, 2009-10 to 2022-23, playoffs included | `study.run` |
| `compare.settings.box_ratings.margin.low` | 0.019 | average miss on the margin, the same with better ratings against box score players, from the team's last box score, bottom of its 95% range, 2009-10 to 2022-23, playoffs included | `study.run` |
| `compare.settings.last_played.brier.gain` | 0.00303 | Brier score, the engine, told who actually played against the engine, from the team's last box score, how much lower it is, 2009-10 to 2022-23, playoffs included | `study.run` |
| `compare.settings.last_played.brier.high` | 0.00371 | Brier score, the engine, told who actually played against the engine, from the team's last box score, top of its 95% range, 2009-10 to 2022-23, playoffs included | `study.run` |
| `compare.settings.last_played.brier.low` | 0.00235 | Brier score, the engine, told who actually played against the engine, from the team's last box score, bottom of its 95% range, 2009-10 to 2022-23, playoffs included | `study.run` |
| `compare.settings.last_played.games` | 17,818 | games: 2009-10 to 2022-23, playoffs included | `study.run` |
| `compare.settings.last_played.margin.gain` | 0.061 | average miss on the margin, the engine, told who actually played against the engine, from the team's last box score, how much lower it is, 2009-10 to 2022-23, playoffs included | `study.run` |
| `compare.settings.last_played.margin.high` | 0.084 | average miss on the margin, the engine, told who actually played against the engine, from the team's last box score, top of its 95% range, 2009-10 to 2022-23, playoffs included | `study.run` |
| `compare.settings.last_played.margin.low` | 0.037 | average miss on the margin, the engine, told who actually played against the engine, from the team's last box score, bottom of its 95% range, 2009-10 to 2022-23, playoffs included | `study.run` |
| `compare.settings.ratings_minutes.brier.gain` | 0.00059 | Brier score, the engine, from the team's last box score against the same with better ratings, how much lower it is, 2009-10 to 2022-23, playoffs included | `study.run` |
| `compare.settings.ratings_minutes.brier.high` | 0.00083 | Brier score, the engine, from the team's last box score against the same with better ratings, top of its 95% range, 2009-10 to 2022-23, playoffs included | `study.run` |
| `compare.settings.ratings_minutes.brier.low` | 0.00035 | Brier score, the engine, from the team's last box score against the same with better ratings, bottom of its 95% range, 2009-10 to 2022-23, playoffs included | `study.run` |
| `compare.settings.ratings_minutes.games` | 17,818 | games: 2009-10 to 2022-23, playoffs included | `study.run` |
| `compare.settings.ratings_minutes.margin.gain` | 0.021 | average miss on the margin, the engine, from the team's last box score against the same with better ratings, how much lower it is, 2009-10 to 2022-23, playoffs included | `study.run` |
| `compare.settings.ratings_minutes.margin.high` | 0.029 | average miss on the margin, the engine, from the team's last box score against the same with better ratings, top of its 95% range, 2009-10 to 2022-23, playoffs included | `study.run` |
| `compare.settings.ratings_minutes.margin.low` | 0.012 | average miss on the margin, the engine, from the team's last box score against the same with better ratings, bottom of its 95% range, 2009-10 to 2022-23, playoffs included | `study.run` |

## data

What was read.

| Key | Shown as | What it is | From |
|---|---|---|---|
| `data.box_rows` | 661,385 | player lines of box scores read, 2007-08 to this season | `study.run` |

## first

My first model, rebuilt on this project's files, against its own stored forecasts.

| Key | Shown as | What it is | From |
|---|---|---|---|
| `first.rebuilt` | 0.2116 | Brier score, my first model, its method rebuilt on this project's files, on the same 15,890 games | `study.run` |
| `first.stored` | 0.2117 | Brier score, my first model, its own stored forecasts, on the same 15,890 games | `study.run` |

## floor

Working out who was on the court from the play-by-play.

| Key | Shown as | What it is | From |
|---|---|---|---|
| `floor.games` | 24,864 | games with play-by-play, 2007-08 to this season | `study.run` |
| `floor.kept` | 24,290 | games whose rebuilt lineups match the box score minutes | `study.run` |
| `floor.off` | 0.25 | minutes a player's rebuilt time is off by on average, in the games kept | `study.run` |
| `floor.share` | 97.7% | share of games kept | `study.run` |
| `floor.stints` | 847,916 | stretches with the same ten players | `study.run` |

## history

Every step from my first model to the line, on past games with a closing moneyline. Each season was forecast by models that saw only earlier seasons.

| Key | Shown as | What it is | From |
|---|---|---|---|
| `history.box.auc` | 0.720 | AUC, box score players, from the team's last box score, regular season, 2009-10 to December 22, 2022, with a closing moneyline | `study.run` |
| `history.box.away` | 0.0068 | average squared distance from the line's win probability, box score players, from the team's last box score, regular season, 2009-10 to December 22, 2022, with a closing moneyline | `study.run` |
| `history.box.brier` | 0.2091 | Brier score, box score players, from the team's last box score, regular season, 2009-10 to December 22, 2022, with a closing moneyline | `study.run` |
| `history.box.log_loss` | 0.6054 | log loss, box score players, from the team's last box score, regular season, 2009-10 to December 22, 2022, with a closing moneyline | `study.run` |
| `history.box.margin` | 9.76 | average miss on the margin in points, box score players, from the team's last box score, regular season, 2009-10 to December 22, 2022, with a closing moneyline | `study.run` |
| `history.box.share` | 32% | share of the Brier gap between the first model and the line that is closed, box score players, from the team's last box score, regular season, 2009-10 to December 22, 2022, with a closing moneyline | `study.run` |
| `history.box.share_high` | 43% | top of its 95% range, box score players, from the team's last box score, regular season, 2009-10 to December 22, 2022, with a closing moneyline | `study.run` |
| `history.box.share_low` | 21% | bottom of its 95% range, box score players, from the team's last box score, regular season, 2009-10 to December 22, 2022, with a closing moneyline | `study.run` |
| `history.box.total` | 14.84 | average miss on the total in points, box score players, from the team's last box score, regular season, 2009-10 to December 22, 2022, with a closing moneyline | `study.run` |
| `history.elo.auc` | 0.713 | AUC, Elo and rest, regular season, 2009-10 to December 22, 2022, with a closing moneyline | `study.run` |
| `history.elo.away` | 0.0083 | average squared distance from the line's win probability, Elo and rest, regular season, 2009-10 to December 22, 2022, with a closing moneyline | `study.run` |
| `history.elo.brier` | 0.2108 | Brier score, Elo and rest, regular season, 2009-10 to December 22, 2022, with a closing moneyline | `study.run` |
| `history.elo.log_loss` | 0.6090 | log loss, Elo and rest, regular season, 2009-10 to December 22, 2022, with a closing moneyline | `study.run` |
| `history.elo.margin` | 9.84 | average miss on the margin in points, Elo and rest, regular season, 2009-10 to December 22, 2022, with a closing moneyline | `study.run` |
| `history.elo.share` | 11% | share of the Brier gap between the first model and the line that is closed, Elo and rest, regular season, 2009-10 to December 22, 2022, with a closing moneyline | `study.run` |
| `history.elo.share_high` | 19% | top of its 95% range, Elo and rest, regular season, 2009-10 to December 22, 2022, with a closing moneyline | `study.run` |
| `history.elo.share_low` | 2% | bottom of its 95% range, Elo and rest, regular season, 2009-10 to December 22, 2022, with a closing moneyline | `study.run` |
| `history.first.auc` | 0.710 | AUC, my first model, team form, regular season, 2009-10 to December 22, 2022, with a closing moneyline | `study.run` |
| `history.first.brier` | 0.2117 | Brier score, my first model, team form, regular season, 2009-10 to December 22, 2022, with a closing moneyline | `study.run` |
| `history.first.log_loss` | 0.6109 | log loss, my first model, team form, regular season, 2009-10 to December 22, 2022, with a closing moneyline | `study.run` |
| `history.games` | 15,890 | games: regular season, 2009-10 to December 22, 2022, with a closing moneyline | `study.run` |
| `history.last.auc` | 0.723 | AUC, the engine, from the team's last box score, regular season, 2009-10 to December 22, 2022, with a closing moneyline | `study.run` |
| `history.last.away` | 0.0058 | average squared distance from the line's win probability, the engine, from the team's last box score, regular season, 2009-10 to December 22, 2022, with a closing moneyline | `study.run` |
| `history.last.brier` | 0.2073 | Brier score, the engine, from the team's last box score, regular season, 2009-10 to December 22, 2022, with a closing moneyline | `study.run` |
| `history.last.log_loss` | 0.6009 | log loss, the engine, from the team's last box score, regular season, 2009-10 to December 22, 2022, with a closing moneyline | `study.run` |
| `history.last.margin` | 9.71 | average miss on the margin in points, the engine, from the team's last box score, regular season, 2009-10 to December 22, 2022, with a closing moneyline | `study.run` |
| `history.last.share` | 54% | share of the Brier gap between the first model and the line that is closed, the engine, from the team's last box score, regular season, 2009-10 to December 22, 2022, with a closing moneyline | `study.run` |
| `history.last.share_high` | 65% | top of its 95% range, the engine, from the team's last box score, regular season, 2009-10 to December 22, 2022, with a closing moneyline | `study.run` |
| `history.last.share_low` | 43% | bottom of its 95% range, the engine, from the team's last box score, regular season, 2009-10 to December 22, 2022, with a closing moneyline | `study.run` |
| `history.last.total` | 14.22 | average miss on the total in points, the engine, from the team's last box score, regular season, 2009-10 to December 22, 2022, with a closing moneyline | `study.run` |
| `history.line.auc` | 0.736 | AUC, the closing line, regular season, 2009-10 to December 22, 2022, with a closing moneyline | `study.run` |
| `history.line.brier` | 0.2035 | Brier score, the closing line, regular season, 2009-10 to December 22, 2022, with a closing moneyline | `study.run` |
| `history.line.log_loss` | 0.5919 | log loss, the closing line, regular season, 2009-10 to December 22, 2022, with a closing moneyline | `study.run` |
| `history.line.margin` | 9.55 | average miss on the margin in points, the closing line, regular season, 2009-10 to December 22, 2022, with a closing moneyline | `study.run` |
| `history.line.total` | 13.88 | average miss on the total in points, the closing line, regular season, 2009-10 to December 22, 2022, with a closing moneyline | `study.run` |
| `history.played.auc` | 0.733 | AUC, the engine, told who actually played, regular season, 2009-10 to December 22, 2022, with a closing moneyline | `study.run` |
| `history.played.away` | 0.0039 | average squared distance from the line's win probability, the engine, told who actually played, regular season, 2009-10 to December 22, 2022, with a closing moneyline | `study.run` |
| `history.played.brier` | 0.2043 | Brier score, the engine, told who actually played, regular season, 2009-10 to December 22, 2022, with a closing moneyline | `study.run` |
| `history.played.log_loss` | 0.5945 | log loss, the engine, told who actually played, regular season, 2009-10 to December 22, 2022, with a closing moneyline | `study.run` |
| `history.played.margin` | 9.66 | average miss on the margin in points, the engine, told who actually played, regular season, 2009-10 to December 22, 2022, with a closing moneyline | `study.run` |
| `history.played.share` | 90% | share of the Brier gap between the first model and the line that is closed, the engine, told who actually played, regular season, 2009-10 to December 22, 2022, with a closing moneyline | `study.run` |
| `history.played.share_high` | 101% | top of its 95% range, the engine, told who actually played, regular season, 2009-10 to December 22, 2022, with a closing moneyline | `study.run` |
| `history.played.share_low` | 80% | bottom of its 95% range, the engine, told who actually played, regular season, 2009-10 to December 22, 2022, with a closing moneyline | `study.run` |
| `history.played.total` | 14.15 | average miss on the total in points, the engine, told who actually played, regular season, 2009-10 to December 22, 2022, with a closing moneyline | `study.run` |
| `history.ratings.auc` | 0.722 | AUC, the same with better ratings, regular season, 2009-10 to December 22, 2022, with a closing moneyline | `study.run` |
| `history.ratings.away` | 0.0061 | average squared distance from the line's win probability, the same with better ratings, regular season, 2009-10 to December 22, 2022, with a closing moneyline | `study.run` |
| `history.ratings.brier` | 0.2077 | Brier score, the same with better ratings, regular season, 2009-10 to December 22, 2022, with a closing moneyline | `study.run` |
| `history.ratings.log_loss` | 0.6019 | log loss, the same with better ratings, regular season, 2009-10 to December 22, 2022, with a closing moneyline | `study.run` |
| `history.ratings.margin` | 9.73 | average miss on the margin in points, the same with better ratings, regular season, 2009-10 to December 22, 2022, with a closing moneyline | `study.run` |
| `history.ratings.share` | 49% | share of the Brier gap between the first model and the line that is closed, the same with better ratings, regular season, 2009-10 to December 22, 2022, with a closing moneyline | `study.run` |
| `history.ratings.share_high` | 60% | top of its 95% range, the same with better ratings, regular season, 2009-10 to December 22, 2022, with a closing moneyline | `study.run` |
| `history.ratings.share_low` | 39% | bottom of its 95% range, the same with better ratings, regular season, 2009-10 to December 22, 2022, with a closing moneyline | `study.run` |
| `history.ratings.total` | 14.24 | average miss on the total in points, the same with better ratings, regular season, 2009-10 to December 22, 2022, with a closing moneyline | `study.run` |

## listed

Players on the injury list, or missing without being on it.

| Key | Shown as | What it is | From |
|---|---|---|---|
| `listed.doubtful` | 0.60 | what the chance of getting in is multiplied by for players listed day-to-day | `study.run` |
| `listed.doubtful_rows` | 641 | cases it was set on this season, players listed day-to-day | `study.run` |
| `listed.late.doubtful.got_in` | 51% | players listed day-to-day, same games: how often they got in | `study.run` |
| `listed.late.doubtful.said` | 52% | players listed day-to-day, same games: the average chance they were given | `study.run` |
| `listed.late.unseen.got_in` | 13% | players missing from the last box score and not on the injury list in two weeks, same games: how often they got in | `study.run` |
| `listed.late.unseen.said` | 11% | players missing from the last box score and not on the injury list in two weeks, same games: the average chance they were given | `study.run` |
| `listed.late.v1.wrong` | 45.7 | minutes on the wrong player, version 1, this season after November 20, with the list numbers set on games up to then | `study.run` |
| `listed.late.v2.wrong` | 37.3 | minutes on the wrong player, the engine, this season after November 20, with the list numbers set on games up to then | `study.run` |
| `listed.most` | 98% | the most anyone's chance can be: how often players given more than 98% got in this season | `study.run` |
| `listed.most_rows` | 5,159 | cases it was set on | `study.run` |
| `listed.unseen` | 0.29 | what the chance of getting in is multiplied by for players missing from the last box score and not on the injury list in two weeks | `study.run` |
| `listed.unseen_rows` | 668 | cases it was set on this season, players missing from the last box score and not on the injury list in two weeks | `study.run` |

## minutes

How good each version's expected minutes are.

| Key | Shown as | What it is | From |
|---|---|---|---|
| `minutes.season.list.v1.star_got` | 33.4 | what those players got, version 1, this season with that morning's injury list | `study.run` |
| `minutes.season.list.v1.star_said` | 30.3 | expected minutes for players who usually play 32 or more, when they played, version 1, this season with that morning's injury list | `study.run` |
| `minutes.season.list.v1.wrong` | 45.8 | minutes on the wrong player, out of 240, version 1, this season with that morning's injury list | `study.run` |
| `minutes.season.list.v2.star_got` | 33.4 | what those players got, the engine, this season with that morning's injury list | `study.run` |
| `minutes.season.list.v2.star_said` | 33.3 | expected minutes for players who usually play 32 or more, when they played, the engine, this season with that morning's injury list | `study.run` |
| `minutes.season.list.v2.wrong` | 36.8 | minutes on the wrong player, out of 240, the engine, this season with that morning's injury list | `study.run` |
| `minutes.settings.last.v1.star_got` | 34.6 | what those players got, version 1, the engine, from the team's last box score, 2009-10 to 2022-23, playoffs included | `study.run` |
| `minutes.settings.last.v1.star_said` | 34.5 | expected minutes for players who usually play 32 or more, when they played, version 1, the engine, from the team's last box score, 2009-10 to 2022-23, playoffs included | `study.run` |
| `minutes.settings.last.v1.wrong` | 41.0 | minutes on the wrong player, out of 240, version 1, the engine, from the team's last box score, 2009-10 to 2022-23, playoffs included | `study.run` |
| `minutes.settings.last.v2.star_got` | 34.6 | what those players got, the engine, the engine, from the team's last box score, 2009-10 to 2022-23, playoffs included | `study.run` |
| `minutes.settings.last.v2.star_said` | 33.5 | expected minutes for players who usually play 32 or more, when they played, the engine, the engine, from the team's last box score, 2009-10 to 2022-23, playoffs included | `study.run` |
| `minutes.settings.last.v2.wrong` | 39.5 | minutes on the wrong player, out of 240, the engine, the engine, from the team's last box score, 2009-10 to 2022-23, playoffs included | `study.run` |
| `minutes.settings.told.v1.star_got` | 34.3 | what those players got, version 1, the engine, told who was available, 2013-14 to 2022-23, playoffs included | `study.run` |
| `minutes.settings.told.v1.star_said` | 32.4 | expected minutes for players who usually play 32 or more, when they played, version 1, the engine, told who was available, 2013-14 to 2022-23, playoffs included | `study.run` |
| `minutes.settings.told.v1.wrong` | 36.5 | minutes on the wrong player, out of 240, version 1, the engine, told who was available, 2013-14 to 2022-23, playoffs included | `study.run` |
| `minutes.settings.told.v2.star_got` | 34.2 | what those players got, the engine, the engine, told who was available, 2013-14 to 2022-23, playoffs included | `study.run` |
| `minutes.settings.told.v2.star_said` | 33.8 | expected minutes for players who usually play 32 or more, when they played, the engine, the engine, told who was available, 2013-14 to 2022-23, playoffs included | `study.run` |
| `minutes.settings.told.v2.wrong` | 30.8 | minutes on the wrong player, out of 240, the engine, the engine, told who was available, 2013-14 to 2022-23, playoffs included | `study.run` |

## model

What the frozen model was fit on.

| Key | Shown as | What it is | From |
|---|---|---|---|
| `model.games` | 23,077 | games the engine was fit on, 2008-09 to 2025-26, playoffs included | `study.run` |
| `model.lean` | 0.5 | points taken off the home team, which is how far the forecasts have leaned its way in earlier seasons | `study.run` |

## season

The same measures on this season, worked out before the live record began.

| Key | Shown as | What it is | From |
|---|---|---|---|
| `season.box.auc` | 0.715 | AUC, box score players, from the team's last box score, this season before the live record, with an injury list no more than two days old | `study.run` |
| `season.box.brier` | 0.2202 | Brier score, box score players, from the team's last box score, this season before the live record, with an injury list no more than two days old | `study.run` |
| `season.box.log_loss` | 0.6306 | log loss, box score players, from the team's last box score, this season before the live record, with an injury list no more than two days old | `study.run` |
| `season.box.margin` | 11.19 | average miss on the margin in points, box score players, from the team's last box score, this season before the live record, with an injury list no more than two days old | `study.run` |
| `season.box.total` | 14.70 | average miss on the total in points, box score players, from the team's last box score, this season before the live record, with an injury list no more than two days old | `study.run` |
| `season.elo.auc` | 0.699 | AUC, Elo and rest, this season before the live record, with an injury list no more than two days old | `study.run` |
| `season.elo.brier` | 0.2249 | Brier score, Elo and rest, this season before the live record, with an injury list no more than two days old | `study.run` |
| `season.elo.log_loss` | 0.6412 | log loss, Elo and rest, this season before the live record, with an injury list no more than two days old | `study.run` |
| `season.elo.margin` | 11.39 | average miss on the margin in points, Elo and rest, this season before the live record, with an injury list no more than two days old | `study.run` |
| `season.first.auc` | 0.705 | AUC, my first model, team form, this season before the live record, with an injury list no more than two days old | `study.run` |
| `season.first.brier` | 0.2206 | Brier score, my first model, team form, this season before the live record, with an injury list no more than two days old | `study.run` |
| `season.first.log_loss` | 0.6307 | log loss, my first model, team form, this season before the live record, with an injury list no more than two days old | `study.run` |
| `season.games` | 478 | games: this season before the live record, with an injury list no more than two days old | `study.run` |
| `season.last.auc` | 0.722 | AUC, the engine, from the team's last box score, this season before the live record, with an injury list no more than two days old | `study.run` |
| `season.last.away` | 0.0079 | average squared distance from the line's win probability, the engine, from the team's last box score, this season before the live record, with an injury list no more than two days old | `study.run` |
| `season.last.brier` | 0.2140 | Brier score, the engine, from the team's last box score, this season before the live record, with an injury list no more than two days old | `study.run` |
| `season.last.log_loss` | 0.6158 | log loss, the engine, from the team's last box score, this season before the live record, with an injury list no more than two days old | `study.run` |
| `season.last.margin` | 11.11 | average miss on the margin in points, the engine, from the team's last box score, this season before the live record, with an injury list no more than two days old | `study.run` |
| `season.last.share` | 68% | share of the Brier gap between the first model and the line that is closed, the engine, from the team's last box score, this season before the live record, with an injury list no more than two days old | `study.run` |
| `season.last.share_high` | 203% | top of its 95% range, the engine, from the team's last box score, this season before the live record, with an injury list no more than two days old | `study.run` |
| `season.last.share_low` | -2% | bottom of its 95% range, the engine, from the team's last box score, this season before the live record, with an injury list no more than two days old | `study.run` |
| `season.last.total` | 14.49 | average miss on the total in points, the engine, from the team's last box score, this season before the live record, with an injury list no more than two days old | `study.run` |
| `season.line.auc` | 0.734 | AUC, the closing line, this season before the live record, with an injury list no more than two days old | `study.run` |
| `season.line.brier` | 0.2110 | Brier score, the closing line, this season before the live record, with an injury list no more than two days old | `study.run` |
| `season.line.log_loss` | 0.6094 | log loss, the closing line, this season before the live record, with an injury list no more than two days old | `study.run` |
| `season.line.margin` | 10.92 | average miss on the margin in points, the closing line, this season before the live record, with an injury list no more than two days old | `study.run` |
| `season.list.auc` | 0.728 | AUC, the engine, that morning's injury list, this season before the live record, with an injury list no more than two days old | `study.run` |
| `season.list.away` | 0.0056 | average squared distance from the line's win probability, the engine, that morning's injury list, this season before the live record, with an injury list no more than two days old | `study.run` |
| `season.list.brier` | 0.2117 | Brier score, the engine, that morning's injury list, this season before the live record, with an injury list no more than two days old | `study.run` |
| `season.list.log_loss` | 0.6111 | log loss, the engine, that morning's injury list, this season before the live record, with an injury list no more than two days old | `study.run` |
| `season.list.margin` | 11.05 | average miss on the margin in points, the engine, that morning's injury list, this season before the live record, with an injury list no more than two days old | `study.run` |
| `season.list.share` | 93% | share of the Brier gap between the first model and the line that is closed, the engine, that morning's injury list, this season before the live record, with an injury list no more than two days old | `study.run` |
| `season.list.share_high` | 233% | top of its 95% range, the engine, that morning's injury list, this season before the live record, with an injury list no more than two days old | `study.run` |
| `season.list.share_low` | 21% | bottom of its 95% range, the engine, that morning's injury list, this season before the live record, with an injury list no more than two days old | `study.run` |
| `season.list.total` | 14.43 | average miss on the total in points, the engine, that morning's injury list, this season before the live record, with an injury list no more than two days old | `study.run` |
| `season.played.auc` | 0.732 | AUC, the engine, told who actually played, this season before the live record, with an injury list no more than two days old | `study.run` |
| `season.played.away` | 0.0034 | average squared distance from the line's win probability, the engine, told who actually played, this season before the live record, with an injury list no more than two days old | `study.run` |
| `season.played.brier` | 0.2107 | Brier score, the engine, told who actually played, this season before the live record, with an injury list no more than two days old | `study.run` |
| `season.played.log_loss` | 0.6084 | log loss, the engine, told who actually played, this season before the live record, with an injury list no more than two days old | `study.run` |
| `season.played.margin` | 11.02 | average miss on the margin in points, the engine, told who actually played, this season before the live record, with an injury list no more than two days old | `study.run` |
| `season.played.share` | 102% | share of the Brier gap between the first model and the line that is closed, the engine, told who actually played, this season before the live record, with an injury list no more than two days old | `study.run` |
| `season.played.share_high` | 207% | top of its 95% range, the engine, told who actually played, this season before the live record, with an injury list no more than two days old | `study.run` |
| `season.played.share_low` | 47% | bottom of its 95% range, the engine, told who actually played, this season before the live record, with an injury list no more than two days old | `study.run` |
| `season.played.total` | 14.47 | average miss on the total in points, the engine, told who actually played, this season before the live record, with an injury list no more than two days old | `study.run` |

## simulator

The simulated games against real ones.

| Key | Shown as | What it is | From |
|---|---|---|---|
| `simulator.check.games` | 3,944 | games played over by the simulator: 2023-24 to 2025-26, playoffs included | `study.run` |
| `simulator.check.margin_inside` | 78% | how often the margin landed in the range that held 8 in 10 simulated games, 2023-24 to 2025-26, playoffs included | `study.run` |
| `simulator.check.margin_worst` | 1.8 | largest gap, in percentage points, between the simulated chance of winning by more than some number and how often it happened, for every number from -15 to 15, 2023-24 to 2025-26, playoffs included | `study.run` |
| `simulator.check.one_got` | 4.1% | real games decided by one point, 2023-24 to 2025-26, playoffs included | `study.run` |
| `simulator.check.one_said` | 3.4% | simulated games decided by one point, 2023-24 to 2025-26, playoffs included | `study.run` |
| `simulator.check.ties` | 0 | simulated games that ended tied, 2023-24 to 2025-26, playoffs included | `study.run` |
| `simulator.check.total_inside` | 79% | how often the total landed in the range that held 8 in 10 simulated games, 2023-24 to 2025-26, playoffs included | `study.run` |
| `simulator.check.total_worst` | 2.9 | the same for totals within 15 points of the forecast, 2023-24 to 2025-26, playoffs included | `study.run` |
| `simulator.settings.games` | 15,196 | games played over by the simulator: 2011-12 to 2022-23, playoffs included | `study.run` |
| `simulator.settings.margin_inside` | 80% | how often the margin landed in the range that held 8 in 10 simulated games, 2011-12 to 2022-23, playoffs included | `study.run` |
| `simulator.settings.margin_worst` | 1.1 | largest gap, in percentage points, between the simulated chance of winning by more than some number and how often it happened, for every number from -15 to 15, 2011-12 to 2022-23, playoffs included | `study.run` |
| `simulator.settings.one_got` | 4.0% | real games decided by one point, 2011-12 to 2022-23, playoffs included | `study.run` |
| `simulator.settings.one_said` | 3.6% | simulated games decided by one point, 2011-12 to 2022-23, playoffs included | `study.run` |
| `simulator.settings.ties` | 0 | simulated games that ended tied, 2011-12 to 2022-23, playoffs included | `study.run` |
| `simulator.settings.total_inside` | 79% | how often the total landed in the range that held 8 in 10 simulated games, 2011-12 to 2022-23, playoffs included | `study.run` |
| `simulator.settings.total_worst` | 1.4 | the same for totals within 15 points of the forecast, 2011-12 to 2022-23, playoffs included | `study.run` |

## sitting

Games where a regular sat out.

| Key | Shown as | What it is | From |
|---|---|---|---|
| `sitting.games` | 7,189 | games where a regular who had played the game before wasn't available, 2013-14 to 2025-26 | `study.run` |
| `sitting.high` | 1.20 | top of its 95% range | `study.run` |
| `sitting.low` | 0.91 | bottom of its 95% range | `study.run` |
| `sitting.slope` | 1.06 | points the margin really moved for every point the engine said it would | `study.run` |

## told

The same measures on the later part of history, where the box scores say who was available.

| Key | Shown as | What it is | From |
|---|---|---|---|
| `told.games` | 11,218 | games: regular season, 2013-14 to December 22, 2022, with a closing moneyline | `study.run` |
| `told.last.auc` | 0.718 | AUC, the engine, from the team's last box score, regular season, 2013-14 to December 22, 2022, with a closing moneyline | `study.run` |
| `told.last.away` | 0.0060 | average squared distance from the line's win probability, the engine, from the team's last box score, regular season, 2013-14 to December 22, 2022, with a closing moneyline | `study.run` |
| `told.last.brier` | 0.2099 | Brier score, the engine, from the team's last box score, regular season, 2013-14 to December 22, 2022, with a closing moneyline | `study.run` |
| `told.last.log_loss` | 0.6069 | log loss, the engine, from the team's last box score, regular season, 2013-14 to December 22, 2022, with a closing moneyline | `study.run` |
| `told.last.margin` | 9.91 | average miss on the margin in points, the engine, from the team's last box score, regular season, 2013-14 to December 22, 2022, with a closing moneyline | `study.run` |
| `told.last.share` | 52% | share of the Brier gap between the first model and the line that is closed, the engine, from the team's last box score, regular season, 2013-14 to December 22, 2022, with a closing moneyline | `study.run` |
| `told.last.share_high` | 65% | top of its 95% range, the engine, from the team's last box score, regular season, 2013-14 to December 22, 2022, with a closing moneyline | `study.run` |
| `told.last.share_low` | 40% | bottom of its 95% range, the engine, from the team's last box score, regular season, 2013-14 to December 22, 2022, with a closing moneyline | `study.run` |
| `told.last.total` | 14.40 | average miss on the total in points, the engine, from the team's last box score, regular season, 2013-14 to December 22, 2022, with a closing moneyline | `study.run` |
| `told.line.auc` | 0.731 | AUC, the closing line, regular season, 2013-14 to December 22, 2022, with a closing moneyline | `study.run` |
| `told.line.brier` | 0.2058 | Brier score, the closing line, regular season, 2013-14 to December 22, 2022, with a closing moneyline | `study.run` |
| `told.line.log_loss` | 0.5972 | log loss, the closing line, regular season, 2013-14 to December 22, 2022, with a closing moneyline | `study.run` |
| `told.line.margin` | 9.74 | average miss on the margin in points, the closing line, regular season, 2013-14 to December 22, 2022, with a closing moneyline | `study.run` |
| `told.line.total` | 14.04 | average miss on the total in points, the closing line, regular season, 2013-14 to December 22, 2022, with a closing moneyline | `study.run` |
| `told.played.auc` | 0.729 | AUC, the engine, told who actually played, regular season, 2013-14 to December 22, 2022, with a closing moneyline | `study.run` |
| `told.played.away` | 0.0036 | average squared distance from the line's win probability, the engine, told who actually played, regular season, 2013-14 to December 22, 2022, with a closing moneyline | `study.run` |
| `told.played.brier` | 0.2064 | Brier score, the engine, told who actually played, regular season, 2013-14 to December 22, 2022, with a closing moneyline | `study.run` |
| `told.played.log_loss` | 0.5993 | log loss, the engine, told who actually played, regular season, 2013-14 to December 22, 2022, with a closing moneyline | `study.run` |
| `told.played.margin` | 9.84 | average miss on the margin in points, the engine, told who actually played, regular season, 2013-14 to December 22, 2022, with a closing moneyline | `study.run` |
| `told.played.share` | 92% | share of the Brier gap between the first model and the line that is closed, the engine, told who actually played, regular season, 2013-14 to December 22, 2022, with a closing moneyline | `study.run` |
| `told.played.share_high` | 105% | top of its 95% range, the engine, told who actually played, regular season, 2013-14 to December 22, 2022, with a closing moneyline | `study.run` |
| `told.played.share_low` | 81% | bottom of its 95% range, the engine, told who actually played, regular season, 2013-14 to December 22, 2022, with a closing moneyline | `study.run` |
| `told.played.total` | 14.33 | average miss on the total in points, the engine, told who actually played, regular season, 2013-14 to December 22, 2022, with a closing moneyline | `study.run` |
| `told.told.auc` | 0.726 | AUC, the engine, told who was available, regular season, 2013-14 to December 22, 2022, with a closing moneyline | `study.run` |
| `told.told.away` | 0.0037 | average squared distance from the line's win probability, the engine, told who was available, regular season, 2013-14 to December 22, 2022, with a closing moneyline | `study.run` |
| `told.told.brier` | 0.2072 | Brier score, the engine, told who was available, regular season, 2013-14 to December 22, 2022, with a closing moneyline | `study.run` |
| `told.told.log_loss` | 0.6007 | log loss, the engine, told who was available, regular season, 2013-14 to December 22, 2022, with a closing moneyline | `study.run` |
| `told.told.margin` | 9.83 | average miss on the margin in points, the engine, told who was available, regular season, 2013-14 to December 22, 2022, with a closing moneyline | `study.run` |
| `told.told.share` | 84% | share of the Brier gap between the first model and the line that is closed, the engine, told who was available, regular season, 2013-14 to December 22, 2022, with a closing moneyline | `study.run` |
| `told.told.share_high` | 96% | top of its 95% range, the engine, told who was available, regular season, 2013-14 to December 22, 2022, with a closing moneyline | `study.run` |
| `told.told.share_low` | 73% | bottom of its 95% range, the engine, told who was available, regular season, 2013-14 to December 22, 2022, with a closing moneyline | `study.run` |
| `told.told.total` | 14.35 | average miss on the total in points, the engine, told who was available, regular season, 2013-14 to December 22, 2022, with a closing moneyline | `study.run` |

## total

Expected totals, on past games with a closing total.

| Key | Shown as | What it is | From |
|---|---|---|---|
| `total.box.miss` | 14.86 | average miss on the total in points, box score players, from the team's last box score | `study.run` |
| `total.games` | 16,644 | games: regular season, 2009-10 to 2022-23, with a closing total | `study.run` |
| `total.last.miss` | 14.24 | average miss on the total in points, the engine, from the team's last box score | `study.run` |
| `total.level.miss` | 15.49 | average miss on the total in points, the league's recent average | `study.run` |
| `total.line.miss` | 13.90 | average miss on the total in points, the closing total | `study.run` |
| `total.played.miss` | 14.16 | average miss on the total in points, the engine, told who actually played | `study.run` |

## tried

How many ideas were tried and kept.

| Key | Shown as | What it is | From |
|---|---|---|---|
| `tried.count` | 61 | variations tried for the engine, listed in docs/tried.md | `study.run` |
| `tried.kept` | 11 | variations kept | `study.run` |

## where

How far the forecasts were from the line in different kinds of games. The gap is in Brier score, and above zero means the line was better.

| Key | Shown as | What it is | From |
|---|---|---|---|
| `where.early.games` | 1,953 | games with a closing moneyline: each team's games 2 to 10 | `study.run` |
| `where.early.last.gap` | 0.0024 | the engine, from the team's last box score, how much higher its Brier score is than the line's: each team's games 2 to 10 | `study.run` |
| `where.early.last.high` | 0.0055 | the engine, from the team's last box score, top of its 95% range: each team's games 2 to 10 | `study.run` |
| `where.early.last.low` | -0.0007 | the engine, from the team's last box score, bottom of its 95% range: each team's games 2 to 10 | `study.run` |
| `where.early.played.gap` | 0.0004 | the engine, told who actually played, how much higher its Brier score is than the line's: each team's games 2 to 10 | `study.run` |
| `where.early.played.high` | 0.0032 | the engine, told who actually played, top of its 95% range: each team's games 2 to 10 | `study.run` |
| `where.early.played.low` | -0.0024 | the engine, told who actually played, bottom of its 95% range: each team's games 2 to 10 | `study.run` |
| `where.late.games` | 1,773 | games with a closing moneyline: after both teams have played 70 | `study.run` |
| `where.late.last.gap` | 0.0098 | the engine, from the team's last box score, how much higher its Brier score is than the line's: after both teams have played 70 | `study.run` |
| `where.late.last.high` | 0.0141 | the engine, from the team's last box score, top of its 95% range: after both teams have played 70 | `study.run` |
| `where.late.last.low` | 0.0056 | the engine, from the team's last box score, bottom of its 95% range: after both teams have played 70 | `study.run` |
| `where.late.played.gap` | 0.0033 | the engine, told who actually played, how much higher its Brier score is than the line's: after both teams have played 70 | `study.run` |
| `where.late.played.high` | 0.0065 | the engine, told who actually played, top of its 95% range: after both teams have played 70 | `study.run` |
| `where.late.played.low` | 0.0001 | the engine, told who actually played, bottom of its 95% range: after both teams have played 70 | `study.run` |
| `where.middle.games` | 11,928 | games with a closing moneyline: games 11 to 70 | `study.run` |
| `where.middle.last.gap` | 0.0031 | the engine, from the team's last box score, how much higher its Brier score is than the line's: games 11 to 70 | `study.run` |
| `where.middle.last.high` | 0.0043 | the engine, from the team's last box score, top of its 95% range: games 11 to 70 | `study.run` |
| `where.middle.last.low` | 0.0019 | the engine, from the team's last box score, bottom of its 95% range: games 11 to 70 | `study.run` |
| `where.middle.played.gap` | 0.0004 | the engine, told who actually played, how much higher its Brier score is than the line's: games 11 to 70 | `study.run` |
| `where.middle.played.high` | 0.0014 | the engine, told who actually played, top of its 95% range: games 11 to 70 | `study.run` |
| `where.middle.played.low` | -0.0006 | the engine, told who actually played, bottom of its 95% range: games 11 to 70 | `study.run` |
| `where.no_trade.games` | 13,686 | games with a closing moneyline: no such team | `study.run` |
| `where.no_trade.last.gap` | 0.0039 | the engine, from the team's last box score, how much higher its Brier score is than the line's: no such team | `study.run` |
| `where.no_trade.last.high` | 0.0051 | the engine, from the team's last box score, top of its 95% range: no such team | `study.run` |
| `where.no_trade.last.low` | 0.0027 | the engine, from the team's last box score, bottom of its 95% range: no such team | `study.run` |
| `where.no_trade.played.gap` | 0.0008 | the engine, told who actually played, how much higher its Brier score is than the line's: no such team | `study.run` |
| `where.no_trade.played.high` | 0.0018 | the engine, told who actually played, top of its 95% range: no such team | `study.run` |
| `where.no_trade.played.low` | -0.0002 | the engine, told who actually played, bottom of its 95% range: no such team | `study.run` |
| `where.opening.games` | 236 | games with a closing moneyline: a team's first game | `study.run` |
| `where.opening.last.gap` | 0.0061 | the engine, from the team's last box score, how much higher its Brier score is than the line's: a team's first game | `study.run` |
| `where.opening.last.high` | 0.0215 | the engine, from the team's last box score, top of its 95% range: a team's first game | `study.run` |
| `where.opening.last.low` | -0.0082 | the engine, from the team's last box score, bottom of its 95% range: a team's first game | `study.run` |
| `where.opening.played.gap` | 0.0079 | the engine, told who actually played, how much higher its Brier score is than the line's: a team's first game | `study.run` |
| `where.opening.played.high` | 0.0189 | the engine, told who actually played, top of its 95% range: a team's first game | `study.run` |
| `where.opening.played.low` | -0.0021 | the engine, told who actually played, bottom of its 95% range: a team's first game | `study.run` |
| `where.rested.games` | 10,207 | games with a closing moneyline: neither team played the day before | `study.run` |
| `where.rested.last.gap` | 0.0035 | the engine, from the team's last box score, how much higher its Brier score is than the line's: neither team played the day before | `study.run` |
| `where.rested.last.high` | 0.0049 | the engine, from the team's last box score, top of its 95% range: neither team played the day before | `study.run` |
| `where.rested.last.low` | 0.0021 | the engine, from the team's last box score, bottom of its 95% range: neither team played the day before | `study.run` |
| `where.rested.played.gap` | 0.0012 | the engine, told who actually played, how much higher its Brier score is than the line's: neither team played the day before | `study.run` |
| `where.rested.played.high` | 0.0023 | the engine, told who actually played, top of its 95% range: neither team played the day before | `study.run` |
| `where.rested.played.low` | 0.0001 | the engine, told who actually played, bottom of its 95% range: neither team played the day before | `study.run` |
| `where.tired.games` | 5,683 | games with a closing moneyline: at least one team played the day before | `study.run` |
| `where.tired.last.gap` | 0.0044 | the engine, from the team's last box score, how much higher its Brier score is than the line's: at least one team played the day before | `study.run` |
| `where.tired.last.high` | 0.0062 | the engine, from the team's last box score, top of its 95% range: at least one team played the day before | `study.run` |
| `where.tired.last.low` | 0.0025 | the engine, from the team's last box score, bottom of its 95% range: at least one team played the day before | `study.run` |
| `where.tired.played.gap` | 0.0002 | the engine, told who actually played, how much higher its Brier score is than the line's: at least one team played the day before | `study.run` |
| `where.tired.played.high` | 0.0017 | the engine, told who actually played, top of its 95% range: at least one team played the day before | `study.run` |
| `where.tired.played.low` | -0.0014 | the engine, told who actually played, bottom of its 95% range: at least one team played the day before | `study.run` |
| `where.trade.games` | 2,204 | games with a closing moneyline: a team within ten games of adding a regular | `study.run` |
| `where.trade.last.gap` | 0.0030 | the engine, from the team's last box score, how much higher its Brier score is than the line's: a team within ten games of adding a regular | `study.run` |
| `where.trade.last.high` | 0.0060 | the engine, from the team's last box score, top of its 95% range: a team within ten games of adding a regular | `study.run` |
| `where.trade.last.low` | 0.0001 | the engine, from the team's last box score, bottom of its 95% range: a team within ten games of adding a regular | `study.run` |
| `where.trade.played.gap` | 0.0012 | the engine, told who actually played, how much higher its Brier score is than the line's: a team within ten games of adding a regular | `study.run` |
| `where.trade.played.high` | 0.0036 | the engine, told who actually played, top of its 95% range: a team within ten games of adding a regular | `study.run` |
| `where.trade.played.low` | -0.0013 | the engine, told who actually played, bottom of its 95% range: a team within ten games of adding a regular | `study.run` |
