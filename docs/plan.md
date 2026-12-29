# Plan

Written on December 28, 2026, before any modeling code in this project. The questions, scoring,
seasons, thresholds and decision rules below were fixed first. Anything changed later goes in the
amendment log at the end, and a change made after seeing a result is marked that way.

Before writing this I ran a rough model once and looked over the data files. Section 2 lists what
that showed.

## 1. What the project asks

1. **How close can free public data get to the closing line?** My first model, `nba-winpred`, rates
   teams. This one rates players. What share of the gap between the first model and the closing line
   does it close, using only what was known before tip? The goal is half or more.
2. **What is a player worth when he sits?** How many points of margin, and how much win probability,
   does a team lose, and who picks up his minutes?
3. **Where does the rest of the gap come from?** How much is ratings, how much is minutes, how much
   is knowing who plays, and what's left?

It probably won't beat the line, and nothing here is built to find out what to bet. The line is a
yardstick, because it is the best public forecast there is.

## 2. Results already seen

These were known before the plan. None of them can be called a finding of this project's tests.

A rough model was built on December 28, 2026, with first settings and no tuning. It keeps 14 box
score stats per player per minute, pulls each player toward a league average, estimates minutes from
a moving average, adds up each team, and puts the difference beside Elo, rest and back-to-backs. I
ran it again the same day on fresh files and got the same historical numbers.

**Regular-season games matched to the closing moneyline, 2009-10 to December 22, 2022 (15,891 games)**

| | AUC | Brier (lower is better) |
|---|---|---|
| Elo and rest | 0.713 | 0.2109 |
| Players, last game's lineup | 0.720 | 0.2090 |
| Players, who actually played | 0.727 | 0.2067 |
| Closing line | 0.736 | 0.2034 |

`nba-winpred` reports 0.710 and 0.2117 for its best public model on 15,904 games.

**Average miss on the final margin, in points**

| | 2009-10 to 2024-25 (19,101 games) | 2025-26 (1,230 games) |
|---|---|---|
| Elo and rest | 10.01 | 11.41 |
| Players, last game's lineup | 9.92 | 11.27 |
| Players, who actually played | 9.89 | 11.17 |
| The line | 9.68 | 10.85 |

**This season, with that morning's injury list**

| | Brier, 445 games | Margin miss, 445 games | Brier, 457 games | Margin miss, 457 games |
|---|---|---|---|---|
| Elo and rest | 0.2264 | 11.45 | 0.2250 | 11.41 |
| Players, last game's lineup | 0.2200 | 11.27 | 0.2189 | 11.22 |
| Players, that morning's list | 0.2175 | 11.22 | 0.2168 | 11.19 |
| Players, who actually played | 0.2161 | 11.18 | 0.2156 | 11.17 |
| The line | | 10.94 | | 10.96 |

The 457-game column is the rerun, after 12 more games. On the 445 games the morning list beat the
last lineup by 0.0026, with a 95% range of -0.0008 to 0.0060, so that gain isn't proven.

Also seen: the free play-by-play files carry a point spread for each game. It correlates with the
closing spread in my older file at 0.993 to 0.998 and misses the final margin by the same amount
(9.48 against 9.47 points in 2017-18, 9.73 against 9.76 in 2022-23, 10.51 against 10.52 in 2024-25).

**So the seasons through 2025-26, and this season through December 28, 2026, have all been looked at
in some form.** The only clean test is games played after this plan was committed.

## 3. Seasons and what each is for

A season goes by the year it ends, so 2027 means 2026-27.

| Games | Used for |
|---|---|
| 2007-08 and 2008-09 | Warming up ratings, and the first training season |
| 2009-10 to 2022-23 | Picking settings. Each season is forecast by a model fit on the seasons before it |
| 2023-24 to 2025-26 | A check. A finished version is scored here once, and every look is logged in section 10 |
| October 20 to December 28, 2026 | Building the parts that need an injury list, which exists for this season only |
| December 29, 2026 on | The test. Only forecasts published before tip count |

Regular-season games are scored. Playoff games feed the ratings and are forecast on the live page,
with their own line in the record. Games with a team outside the league's 30 (All-Star, exhibitions)
are left out everywhere.

## 4. Scoring

- **Win probability:** Brier score, the average squared miss. Also log loss, with forecasts held
  between 1% and 99%, and AUC.
- **Margin and total:** the average miss in points.
- **Calibration:** games sorted into ten equal groups by forecast, average forecast against how
  often the home team won.
- **Ranges:** 95%, from 10,000 resamples of whole game days, seed 2027. Games on one day share news
  and forecasts, so they stay together.
- **The line as a win probability:** the closing moneyline with the margin taken out in proportion.
  Where there is no moneyline, the spread turned into a probability by a logistic curve fit on
  seasons through 2021-22.
- **Distance from the line:** the average squared difference between a forecast and the line's win
  probability. Results are noisy and the line is not, so this shows progress on far fewer games. It
  is a second measure and never replaces the first.

**When a change is kept.** On the settings seasons, a change has to lower the pooled Brier score with
a 95% range on the difference that leaves out zero. If the range covers zero, it can still be kept if
it lowers the margin miss with a range that leaves out zero and does not raise the Brier score.
Otherwise it is dropped and reported as a null.

## 5. The main question

Fixed now: share closed = (Brier of `nba-winpred` minus Brier of the engine) divided by (Brier of
`nba-winpred` minus Brier of the closing line), all three on the same games. `nba-winpred` means its
public logistic regression.

It is reported on three sets of games, side by side:

1. **History.** Regular-season games from 2009-10 to December 22, 2022 with a stored `nba-winpred`
   forecast and a closing moneyline. The engine gets only what was known before tip. There were no
   saved injury lists then, so it uses the last game's lineup or a forecast of who plays. Settings
   were picked on these seasons, so this number flatters the engine a little.
2. **Check.** 2023-24 to 2025-26. `nba-winpred` stops in 2022, so its method (ten-game form, rest,
   back-to-backs, Elo, who played last game) is rebuilt on the new files. The rebuild has to land
   within 0.0015 of the original's Brier score on the history games before it is used.
3. **Live.** Published forecasts from December 29, 2026 on, against the same rebuild.

If the check number is less than half of the history number, the check number leads.

**What the live games can and can't settle.** About 750 regular-season games are left. The gap being
split is about 0.008 of Brier score, and on 750 games the share will have a wide range. I expect it
to agree or disagree with history and not to prove anything alone.

## 6. The live record

These rules start with the first run on GitHub.

- A game belongs to its date in U.S. Eastern time. Each run forecasts the games of the current
  Eastern date that have not started.
- **Nothing is published within 10 minutes of tip.** The scheduled tip in the league's schedule is
  the tip.
- A forecast holds the win probability, margin and total, the lineup and minutes assumed, the date of
  the injury list used, the model version, the time it was made, and a SHA-256 hash that also covers
  the hash of the row before it. Changing any old row breaks every hash after it.
- **No stored forecast is ever edited or removed.**
- A later run adds a new forecast when any published number or the lineup has changed. When nothing
  has changed it writes that down in the run log instead.
- Two forecasts are graded for each game: the first, and the last before tip.
- A game whose tip passes with no forecast is marked "missed." It is counted, left out of the score
  and never filled in.
- A forecast counts only if the game is played on the date it was made for. If a game is postponed,
  its forecasts are void and it starts over on the new date.
- A new model version starts on the day it is switched on. Old forecasts keep the version that made
  them, and the record is never restated with a newer model.
- An Elo-and-rest forecast is stored beside each one, so the simple method can't be added afterward.
- If the day's injury list is missing, the newest list up to two days old is used. With none that
  recent, the lineup is the last game's. The page says which.

Several runs a day are scheduled because GitHub can start a scheduled job hours late.

## 7. Version 1

The rough model, written again with tests. Its fixed settings are the rough model's:

- Fourteen stats per minute. Each past game counts 0.985 as much as the next. 600 minutes of weight on
  the league average. 60% of a player's history carries into a new season.
- Expected minutes are a moving average, 0.88 old and 0.12 new, scaled to 240 a team and capped at 40.
- Elo moves 20 points a game with a margin multiplier, 80 points of home court, and a quarter of the
  way back to 1505 each season.
- Logistic regression (C = 0.05) for the winner and ridge regression (300) for the margin, fit on every
  season before the one being forecast.
- **The lineup:** everyone who played in the team's last five games, except players listed as Out or
  Suspended and players whose latest game was for another team. "Day-To-Day" counts as playing.

It has to match the tables in section 2, to the digits shown, before anything else is built.

**The total is new.** It is the league's recent average total plus a ridge regression (300) on both
teams' summed stats, measured from their own recent league average, plus rest. The recent average
gives half weight to games a set number of games back. That number is picked from 100, 200, 400 and
800 on the settings seasons by average miss. A plain "league's recent average" is the yardstick, along
with the closing total through June 2025.

## 8. Later versions, and what each has to do

**Player ratings.** Rebuild who was on the floor from the substitutions, and infer who started each
quarter. A game is used if no player's rebuilt minutes are more than 2 minutes off the box score and
the average miss is 0.75 of a minute or less. The number of games lost is reported. Ratings come from
ridge regression on how the score moves with each lineup, pulled toward the box score rating. The
strength of the pull is picked on the settings seasons. Kept only under the rule in section 4.

*How the on-court ratings are tuned* (added December 28, 2026, after the lineups were rebuilt and before any
rating was worked out). 97.7% of games pass the tolerance above. Each stretch with the same ten players is
one observation: the margin, over the possessions played. A rating is points of margin per 100 possessions.
Older stretches count less. The pull is toward a box score rating: weights on the 14 stats, learned from
earlier seasons' stretches. I try half-lives of 200, 400 and 800 days and pulls worth 1,000, 3,000 and 9,000
possessions, and pick by the average squared miss on the margin, on the settings seasons with the guess
lineup. Then the rating goes into the game model beside what is already there and has to pass section 4.

*Other changes to try* (listed before trying them, each judged by section 4 on the settings seasons, in this
order): the box score rating's own settings (how fast old games fade, the pull to average, the carry between
seasons), three games in four nights and four in six, travel, altitude in Denver and Utah, the league's recent
home advantage, and giving recent seasons more weight when the game model is fit. Trying several raises the
chance that one passes by luck, so the count goes on the site, and the check seasons are the guard.

**Who plays, and how much.** For each player, a chance of playing and a number of minutes if he does.
On history this can use rest, back-to-backs, recent minutes and who was missing lately. The injury
list can only be tested on this season, and the site will say so. A minutes model has to beat the
moving average on average miss in minutes, and then pass section 4's rule on games.

**The minutes model for version 2** (added December 28, 2026, before any of it was built)

*What's wrong.* Version 1 gives players who usually play 32 minutes or more an average of 30.1 this
season. When they play, they get 33.5. It spreads minutes over everyone who played in the last five
games, about 13 players a team, and scales them all by the same amount.

*Two parts.* The chance a player gets in, and his minutes if he does. Both use only earlier games: his
recent and usual minutes, starts, games missed, rest, how lopsided the game looks, and how many usual
minutes are missing from his team and from his position. The two are multiplied and then adjusted so
the team adds up to 240, with bench players able to rise more than starters who are near the most
anyone plays.

*Three lineups.*

| Lineup | Who is in it | Seasons |
|---|---|---|
| Guess | Everyone listed in the team's last box score. The chance covers injuries too. Known before tip | All |
| Told | Everyone available that night: he played, or the coach kept him out. Known only afterward. It stands in for a perfect injury list, and it's what the live model learns from | 2012-13 on, when the files start giving reasons |
| List | Everyone recently available and not on that morning's list | This season only |

*Measures, fixed now.*

- **Minutes on the wrong player:** half the sum of the differences between expected and actual minutes
  over everyone on a team, averaged over team-games. Out of 240, lower is better.
- **Star minutes:** players who usually play 32 or more. When they play, the average expected minutes
  should be within 1 minute of the average they got.

*Choices on the settings seasons.* Straight-line models or gradient boosting, and scaling or the
adjustment above, by minutes on the wrong player with the guess lineup. The simpler one is kept unless
the other puts at least 1 fewer minute on the wrong player.

*The decision.* Version 2 replaces version 1 if, on the settings seasons, it beats version 1 on minutes
on the wrong player with both the guess and the told lineups, star minutes pass, and neither the Brier
score nor the margin miss gets worse with either lineup. This is looser than section 4 on purpose: the
page shows these minutes to readers, so they should be right even if the forecasts barely move. **I can
say the forecasts got better only if section 4's own rule passes with the guess lineup.** Then it gets
one look at the check seasons.

This season is used for the parts that need a list: which players count as recently available, and how
often a day-to-day player gets in.

**The simulator.** One set of simulated games gives the win probability, the margin and the total, so
they agree with each other. It passes if, on the settings seasons, the forecast chance that the home
team wins by more than k points is within 2 percentage points of what happened, for every k from -15
to 15, and the same for totals within 15 points of the forecast. No simulated game ends tied.

**What's he worth?** The browser tool has to match Python within 0.1 of a point.

**Against the line.** The steps are scored in a fixed order: Elo and rest, team form (`nba-winpred`),
box score players with the last lineup, better ratings, better minutes, that morning's list, who
actually played, and the line. "Who actually played" knows more than anyone does before tip and is
always labeled that way.

If a result looks too good, I assume it saw the future and look for that first.

## 9. Sources and their terms

| Source | What comes from it | Terms | Read |
|---|---|---|---|
| [sportsdataverse-data](https://github.com/sportsdataverse/sportsdataverse-data) | Box scores, schedule, play-by-play with substitutions and a point spread, and a daily copy of the injury list. The project collects them from ESPN | CC BY 4.0, stated in the repository. Reuse and sharing are allowed with credit and a note of changes. Credited on the methods page | Dec 28, 2026 |
| [NBA betting data, October 2007 to June 2024](https://www.kaggle.com/datasets/cviaxmiwnptr/nba-betting-data-october-2007-to-june-2024) on Kaggle, a later copy through June 2025 | Closing spreads and totals, and closing moneylines through December 22, 2022 | CC0, public domain. Used on my own computer to score forecasts. The file isn't in this repository | Dec 28, 2026 |
| My own `nba-winpred` | Its stored forecasts, 2009-10 to December 22, 2022 | Mine | |

**Read and not used**

| Source | Why not | Read |
|---|---|---|
| NBA.com and the league's official injury report | The [terms](https://www.nba.com/termsofuse) (updated July 13, 2026) allow downloads for personal, noncommercial use, bar republishing on another website without written permission, and bar regularly updated statistics databases without consent. The report would help, since it comes out during the day | Dec 28, 2026 |
| ESPN's own pages and feeds | Not read by script. Only the files sportsdataverse has published are used | |
| Kalshi's API | Its developer agreement (version 1.1, section 3.1) allows storing data only for your own trading and bars sharing it without written permission | Dec 28, 2026 |
| [The Odds API](https://the-odds-api.com/terms-and-conditions.html) | Its terms (updated August 31, 2026) allow showing prices, and values worked out from them, on a website, and bar passing on the raw data. My other site already pulls NBA prices twice a day, so an average line from those pulls could be shown here with no new calls. Version 1 doesn't need it: the free play-by-play files have the line the next day, which is when it's used | Dec 28, 2026 |

## 10. Looks at the check seasons

| Date | Version | What was scored |
|---|---|---|
| Dec 28, 2026 | Rough model | Section 2's tables |
| Dec 28, 2026 | Version 1 | The same measures with All-Star games left out, and the average miss on totals through 2024-25 |
| Dec 28, 2026 | Version 2 | Brier score and margin miss against version 1, with the guess and the told lineups |
| Dec 28, 2026 | Version 3 | Everything named "check" in [RESULTS.md](../RESULTS.md): every step against the line, the simulator, and version 3 against version 1. The games where a regular sat (2013-14 to 2025-26) take in these seasons too |
| Dec 28, 2026 | Version 3 again, after a review of the finished project | The simulator's check with fresh random numbers, each check season's share on its own, games with one regular out and with more than one, and minutes on teams missing a regular. The model these seasons are scored with didn't change, so their Brier scores and shares are the ones from the look before |

## 11. Amendments

| Date | Change | Why | After seeing a result? |
|---|---|---|---|
| Dec 28, 2026 | Section 7: version 1 is checked against section 2 in two steps. With the rough model's own rules the code matches every number. With section 3's rule on All-Star games applied, one number moves in the last digit: the last-lineup Brier score is 0.2091 and not 0.2090 | The rough model counted 22 All-Star games as real games. Section 3 leaves them out | Yes |
| Dec 28, 2026 | Section 7: the total gives half weight to games 100 games back | It had the lowest average miss of the four on the settings seasons, 14.86 points against 14.94 for the worst | Picked by the rule in section 7 |
| Dec 28, 2026 | History is now walked a day at a time. Every game of a day is written down before any of that day's results are added | A look-ahead I found by forecasting this whole season the live way and comparing. A player who changed teams and played in the afternoon was already off his old team's evening lineup. It touched 1 of this season's 478 games and moved one published number, in its last digit | Yes |
| Dec 28, 2026 | Section 8 gains a minutes model, with its measures and its decision rule. The live record will start with whichever version passes, and has not started yet | Version 1's star minutes are too low to publish | Before any result from the new model. After measuring version 1's error |
| Dec 28, 2026 | Section 8, minutes: straight-line models and plain scaling | On the settings seasons with the guess lineup, boosting put 0.30 fewer minutes on the wrong player and the other adjustment 0.06. The rule asked for 1 | Picked by the rule in section 8 |
| Dec 28, 2026 | Section 8, minutes: the star check uses the told lineup. The plan didn't say which | The live page works from a list, so that's the one it shows. It passes there: 33.77 expected, 34.21 played. With the guess lineup it's 33.55 against 34.61, just outside 1 minute, because the guess also has to allow for injuries nobody has announced | After seeing both |
| Dec 28, 2026 | Section 8, minutes: with a list, everyone who played in the team's last ten games or was in its last box score is considered, unless he's out or has since played for another team. The model's chance is multiplied by one number if he's listed day-to-day, and by another if he wasn't in the last box score and hasn't been on the list in two weeks | The seasons the model learns from have no lists, so it has never seen either case. Set on this season's games through November 20, the numbers were 0.61 and 0.26. On the games after that, day-to-day players were given a 52% chance and got in 51% of the time, and the others were given 11% and got in 13%. Minutes on the wrong player were 37.3 with both numbers and 38.3 with neither, against 45.7 for version 1. The live model uses every game through December 27, which gives 0.60 and 0.29 | The rule was picked from this season's results before the check seasons. I first logged 0.62 and 0.68 from a rough script that let in players who only turned up later, and corrected them after the first full run |
| Dec 28, 2026 | Section 8, minutes: the game model learns from the players who played, as version 1's does | Learning from the told lineup instead changed the Brier score by 0.0002 on 2015-16 to 2022-23, with a 95% range that includes zero | After results on the settings seasons |
| Dec 28, 2026 | Version 2 replaces version 1 before the live record starts | It passed section 8's rule. On the settings seasons the Brier score fell by 0.0003 with the guess lineup (95% range 0.0001 to 0.0005), which also passes section 4's rule, and by 0.0006 with the told lineup. The one look at the check seasons agreed: 0.0004 (0.0000 to 0.0007, just short of excluding zero) and 0.0012 (0.0005 to 0.0020) | After every result in RESULTS.md |
| Dec 28, 2026 | Section 8, minutes: nobody's chance can go above 98% when it comes from a list | The seasons the model learns from only show players who were available in the end, so it was too sure. Players it gave more than 98% got in 97.8% of the time this season. It barely changes the forecasts, and the page no longer says a player is certain to play | After results. Seen on the practice page |
| Dec 28, 2026 | Section 8: more settings for the on-court ratings, pulls of 300 and 500 and no box score start, on top of the nine planned | The best of the nine, 400 days and 1,000 possessions, was at the edge of the grid. None of the extras was better by more than chance | After seeing the nine |
| Dec 28, 2026 | Section 8: separate offense and defense ratings | Needed for the total and the simulator, and the margin's average squared miss was lower with them (156.05 against 156.22) | After results |
| Dec 28, 2026 | Section 8, more ideas to try: team pace for the total, a team's record late in the season, how a team has done against its own forecasts, and different weights early in the season and in the playoffs | The gap to the line on the settings seasons was widest in each team's first game and its last few | Listed before trying the last four; pace came first and had been tried |
| Dec 28, 2026 | Section 8, version 3's game model: the on-court ratings go in, earlier seasons fade by half every six years, and a game where either team has no known lineup uses Elo and rest alone | Each passed section 4 with the guess lineup, except the Elo rule, whose Brier range reached zero (gain 0.0001) while its margin miss passed. The box score settings, tired teams, travel, altitude, the league's home edge, late-season records, recent form and separate early-season or playoff weights didn't pass, so they're out | Picked by the rule, from 29 variations |
| Dec 28, 2026 | Section 8, the simulator: one margin for each game, halfway between the margin model's and the one the win model implies | The win probability, spread and total have to come from the same simulated games. With the guess lineup the halfway margin also had a better Brier score than the win model alone (gain 0.0003, 95% range 0.00005 to 0.0005) | After results |
| Dec 28, 2026 | Section 8, the simulator's design, before building it | Possessions, then points per possession for each team, up to two minutes left. The last two minutes and any overtimes are drawn from real ones that stood at a similar score, which is where late fouling and overtime come from. How far off ratings and minutes usually are is measured from earlier seasons' misses | Before results |
| Dec 28, 2026 | Section 8, the simulator: how wide the games are is measured from past misses, some games are wider than others, and the forecasts' recent lean toward the home team is taken out | Independent possessions made games too wide: the standard deviation of the margin was 15.2 points against 12.6 in real games, and the largest gap in section 8's check was 5.6 points. Measuring the spread brought it to 2.5, letting it vary by game to 2.3, and taking out the lean (about half a point a season) to 1.2 on margins and 1.7 on totals, which passes. Letting the variation reach totals made them worse and was dropped | After results on the settings seasons |
| Dec 28, 2026 | Section 8: three last ideas for the on-court ratings. Free throws count as the shooter's own average and not as made or missed; threes the same way, all of it or half; and stretches that start in the fourth quarter with a lead of 20 or more count a quarter as much | Whether a three goes in is mostly luck over a few games, and end-of-blowout lineups say little about regular ones. The shooter's average uses only earlier days, pulled to the league's | Listed before trying them |
| Dec 28, 2026 | Section 8: the same shooting adjustment in two more places. In the box score stats (makes, points and plus-minus) and in the margins that move Elo, at whichever strength does best in the on-court ratings | The half adjustment passed section 4 in the on-court ratings, and the same luck is in both | Listed before trying them, after seeing the half adjustment |
| Dec 28, 2026 | Section 8: shooting luck comes out of the on-court ratings, free throws in full and threes by half. Not out of Elo or the box score stats, and late blowout stretches count like any other | With the guess lineup the Brier score fell by 0.0002 (95% range 0.0001 to 0.0004) and the margin miss by 0.011 points. Threes in full did about as well with a wider range, and worse when told who played. None of the other three passed. The first runs read some threes wrong, and the number here is from after the fix | After results on the settings seasons. Every variation is in [tried.md](tried.md) |
| Dec 28, 2026 | Section 8: minutes don't go to named teammates, only to players at the same position and to the team | The minutes model already moves a missing starter's minutes toward his position. A pair by pair version would need each pair's history, and few pairs have enough games without one of them | Before trying it. Not tried |
| Dec 28, 2026 | Version 3 is fixed here and replaces version 2, before its one look at the check seasons | On the settings seasons its Brier score is 0.0018 lower than version 1's with the guess lineup (95% range 0.0011 to 0.0024) | After every settings-season result, before the check |
| Dec 28, 2026 | Section 5, the live set: my first model's forecast and the closing spread are saved for each graded game the morning after, in `live/yardsticks.csv`. The spread becomes a win probability by the curve in section 4. The share is shown once 200 games are graded, and the scores behind it from the first game | The daily job needs both to report the live set. On a few dozen games the first model can score better than the line by luck, and then the share means nothing | Before any live game |
| Dec 28, 2026 | Section 8, injury lists: each of this season's lists is put back to how it stood at 06:45 UTC (1:45 AM Eastern in winter) before it's used in the history run. An entry updated later goes back to what the list before said, or goes away if the player wasn't on it. The three list numbers were set again on those lists | A review found that most lists before December 10 were saved in the afternoon, so 317 of the 478 games had news that a morning forecast couldn't have had. Nothing live is affected, since a run can't read an entry from later than itself. The engine's Brier score with a list went from 0.2117 to 0.2122 and its share of the gap from 93% to 87%. The numbers went from 0.60, 0.29 and 98% to 0.59, 0.30 and 96%. On the later games, minutes on the wrong player went from 37.3 to 38.1. The rows above, and section 2's table with a list, used the lists as saved | Yes |
| Dec 28, 2026 | Section 8, injury lists: a player whose entry isn't on a late-saved list counts as off it all day | The lists don't say when somebody came off. I also tried keeping him on until the next day. Set on the days with late lists and tried on the 19 with true overnight ones, that rule gave day-to-day players a 60% chance and this one gave them 51%. They got in 49% of the time | After seeing both |
| Dec 28, 2026 | Section 8, the simulator's check: every 25 games get their own random numbers, in place of one set for all of them | One set's luck was in every game and didn't average out, which added about a point. The first check said the largest gaps on the check seasons were 1.8 points on margins and 2.9 on totals, so totals failed. With fresh numbers they're 1.7 and 1.6, and on the settings seasons 1.2 and 0.4. All four are inside the limit of 2. The forecasts themselves didn't change | Yes |
| Dec 28, 2026 | Section 6: each update to the record is compared with the one before it, and has to start with everything that was already there. The clock is read again right before a forecast goes public, and if any game in the batch is about to start, the whole batch stays out and the next run starts over | A hash chain alone can be rewritten from any point on. And a forecast could be made in time and still reach GitHub after tip, if GitHub were slow | Before any live game |
| Dec 28, 2026 | Section 6: a forecast is void only when the schedule shows the game called off or moved. A game that was played and has no confirmed score keeps waiting for one. Playoff and play-in games get their own line in the record. A forecast that rounds to 50% has no favorite, so it's left out of the count of favorites that won | The first version of the code called a forecast void after two days without a score, whatever the reason | Before any live game |
