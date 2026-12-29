# Results

Every number quoted on the site and in the README, and the function that worked it out. Written by the code, so don't edit it by hand.
Exact values are in [results/study.json](results/study.json) and [results/live.json](results/live.json).

## data

What was read.

| Key | Shown as | What it is | From |
|---|---|---|---|
| `data.box_rows` | 661,385 | player lines of box scores read, 2007-08 to this season | `study.run` |

## history

Forecasts made season by season, on games with a closing line.

| Key | Shown as | What it is | From |
|---|---|---|---|
| `history.disagree` | 2.5% | games where the win probability and the expected margin favored different teams | `study.run` |
| `history.moneyline.elo.auc` | 0.713 | AUC, Elo and rest, regular season, 2009-10 to December 22, 2022, with a closing moneyline | `study.run` |
| `history.moneyline.elo.brier` | 0.2109 | Brier score, Elo and rest, regular season, 2009-10 to December 22, 2022, with a closing moneyline | `study.run` |
| `history.moneyline.elo.margin` | 9.84 | average miss on the margin in points, Elo and rest, regular season, 2009-10 to December 22, 2022, with a closing moneyline | `study.run` |
| `history.moneyline.games` | 15,891 | games: regular season, 2009-10 to December 22, 2022, with a closing moneyline | `study.run` |
| `history.moneyline.last.auc` | 0.720 | AUC, players, last game's lineup, regular season, 2009-10 to December 22, 2022, with a closing moneyline | `study.run` |
| `history.moneyline.last.brier` | 0.2091 | Brier score, players, last game's lineup, regular season, 2009-10 to December 22, 2022, with a closing moneyline | `study.run` |
| `history.moneyline.last.margin` | 9.76 | average miss on the margin in points, players, last game's lineup, regular season, 2009-10 to December 22, 2022, with a closing moneyline | `study.run` |
| `history.moneyline.line.auc` | 0.736 | AUC, the closing line, regular season, 2009-10 to December 22, 2022, with a closing moneyline | `study.run` |
| `history.moneyline.line.brier` | 0.2034 | Brier score, the closing line, regular season, 2009-10 to December 22, 2022, with a closing moneyline | `study.run` |
| `history.moneyline.line.margin` | 9.55 | average miss on the margin in points, the closing line, regular season, 2009-10 to December 22, 2022, with a closing moneyline | `study.run` |
| `history.moneyline.played.auc` | 0.727 | AUC, players, who actually played, regular season, 2009-10 to December 22, 2022, with a closing moneyline | `study.run` |
| `history.moneyline.played.brier` | 0.2067 | Brier score, players, who actually played, regular season, 2009-10 to December 22, 2022, with a closing moneyline | `study.run` |
| `history.moneyline.played.margin` | 9.74 | average miss on the margin in points, players, who actually played, regular season, 2009-10 to December 22, 2022, with a closing moneyline | `study.run` |
| `history.moneyline.share` | 25% | share of the Brier gap between Elo and the closing line that player ratings close, with the last game's lineup | `study.run` |
| `history.spread.elo.margin` | 10.01 | average miss on the margin in points, Elo and rest, regular season, 2009-10 to 2024-25, with a closing spread | `study.run` |
| `history.spread.games` | 19,101 | games: regular season, 2009-10 to 2024-25, with a closing spread | `study.run` |
| `history.spread.last.margin` | 9.92 | average miss on the margin in points, players, last game's lineup, regular season, 2009-10 to 2024-25, with a closing spread | `study.run` |
| `history.spread.line.margin` | 9.68 | average miss on the margin in points, the closing line, regular season, 2009-10 to 2024-25, with a closing spread | `study.run` |
| `history.spread.played.margin` | 9.89 | average miss on the margin in points, players, who actually played, regular season, 2009-10 to 2024-25, with a closing spread | `study.run` |

## model

What the frozen model was fit on.

| Key | Shown as | What it is | From |
|---|---|---|---|
| `model.games` | 23,077 | games version 1 was fit on, 2008-09 to 2025-26, playoffs included | `study.run` |

## season

This season before the live record began.

| Key | Shown as | What it is | From |
|---|---|---|---|
| `season.elo.auc` | 0.699 | AUC, Elo and rest, this season before the live record, with an injury list no more than two days old | `study.run` |
| `season.elo.brier` | 0.2263 | Brier score, Elo and rest, this season before the live record, with an injury list no more than two days old | `study.run` |
| `season.elo.margin` | 11.38 | average miss on the margin in points, Elo and rest, this season before the live record, with an injury list no more than two days old | `study.run` |
| `season.gain` | 0.0016 | how much lower the Brier score is with that morning's list than with the last game's lineup | `study.run` |
| `season.gain_high` | 0.0054 | top of its 95% range | `study.run` |
| `season.gain_low` | -0.0022 | bottom of its 95% range | `study.run` |
| `season.games` | 478 | games: this season before the live record, with an injury list no more than two days old | `study.run` |
| `season.last.auc` | 0.715 | AUC, players, last game's lineup, this season before the live record, with an injury list no more than two days old | `study.run` |
| `season.last.brier` | 0.2202 | Brier score, players, last game's lineup, this season before the live record, with an injury list no more than two days old | `study.run` |
| `season.last.margin` | 11.19 | average miss on the margin in points, players, last game's lineup, this season before the live record, with an injury list no more than two days old | `study.run` |
| `season.line.margin` | 10.92 | average miss on the margin in points, the closing line, this season before the live record, with an injury list no more than two days old | `study.run` |
| `season.list.auc` | 0.717 | AUC, players, that morning's injury list, this season before the live record, with an injury list no more than two days old | `study.run` |
| `season.list.brier` | 0.2186 | Brier score, players, that morning's injury list, this season before the live record, with an injury list no more than two days old | `study.run` |
| `season.list.margin` | 11.17 | average miss on the margin in points, players, that morning's injury list, this season before the live record, with an injury list no more than two days old | `study.run` |
| `season.played.auc` | 0.723 | AUC, players, who actually played, this season before the live record, with an injury list no more than two days old | `study.run` |
| `season.played.brier` | 0.2160 | Brier score, players, who actually played, this season before the live record, with an injury list no more than two days old | `study.run` |
| `season.played.margin` | 11.13 | average miss on the margin in points, players, who actually played, this season before the live record, with an injury list no more than two days old | `study.run` |

## total

Expected totals.

| Key | Shown as | What it is | From |
|---|---|---|---|
| `total.games` | 19,104 | games: regular season, 2009-10 to 2024-25, with a closing total | `study.run` |
| `total.last.miss` | 14.93 | average miss on the total in points, players, last game's lineup | `study.run` |
| `total.level.miss` | 15.54 | average miss on the total in points, the league's recent average | `study.run` |
| `total.line.miss` | 13.93 | average miss on the total in points, the closing total | `study.run` |
| `total.played.miss` | 14.78 | average miss on the total in points, players, who actually played | `study.run` |
