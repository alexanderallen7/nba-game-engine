# Everything tried for version 3

Versions 1 and 2 came first and had far fewer choices in them. Those are in sections 7 and 8 of the plan, with what each one was picked from.

Each line is one variation, scored on the settings seasons (2009-10 to 2022-23, 17,818 games, playoffs included) with the lineup from each team's last box score. The gain is how much lower the Brier score got, in hundred-thousandths, with a 95% range from resampling game days. The rule for keeping one is in section 4 of [the plan](plan.md). With this many tries, one or two would pass by luck.

| Variation | Compared with | Gain | 95% range | Kept |
|---|---|---|---|---|
| On-court ratings, 200-day half-life, pull of 1,000 possessions | Version 2 | 62 | 33 to 91 | |
| 200 days, 3,000 | Version 2 | 47 | 25 to 69 | |
| 200 days, 9,000 | Version 2 | 16 | -3 to 36 | |
| 400 days, 1,000 | Version 2 | 77 | 45 to 109 | Yes |
| 400 days, 3,000 | Version 2 | 63 | 38 to 87 | |
| 400 days, 9,000 | Version 2 | 25 | 5 to 45 | |
| 800 days, 1,000 | Version 2 | 77 | 43 to 110 | |
| 800 days, 3,000 | Version 2 | 67 | 39 to 93 | |
| 800 days, 9,000 | Version 2 | 31 | 10 to 52 | |
| 400 days, 300 | Version 2 | 62 | 29 to 96 | |
| 400 days, 500 | Version 2 | 69 | 37 to 103 | |
| 400 days, 500, no box score start | Version 2 | 62 | 25 to 101 | |
| 400 days, 1,000, no box score start | Version 2 | 70 | 31 to 110 | |
| 400 days, 3,000, no box score start | Version 2 | 71 | 33 to 109 | |
| Separate offense and defense ratings | Version 2 | 77 | 40 to 113 | Yes |
| Three games in four nights, four in six | With on-court ratings | -45 | -71 to -19 | |
| Length of the road trip or home stand | With on-court ratings | -19 | -39 to 1 | |
| Miles since the last game | With on-court ratings | -5 | -14 to 5 | |
| Time zones since the last game | With on-court ratings | -8 | -22 to 6 | |
| Altitude, one number for Denver and Utah | With on-court ratings | 2 | -17 to 21 | |
| Altitude, one number each | With on-court ratings | -2 | -22 to 19 | |
| The league's home edge over the last 400 games | With on-court ratings | -12 | -31 to 6 | |
| The league's home edge over the last 1,200 games | With on-court ratings | -7 | -30 to 17 | |
| Earlier seasons fade by half every 3 seasons | With on-court ratings | 11 | -8 to 29 | |
| Earlier seasons fade by half every 6 seasons | With on-court ratings | 11 | 1 to 21 | Yes |
| Earlier seasons fade by half every 12 seasons | With on-court ratings | 7 | 2 to 12 | |
| Box score rating: each past game counts 0.97 | The setting in use, 0.985 | -23 | -38 to -8 | |
| Box score rating: 0.98 | 0.985 | -8 | -14 to -1 | |
| Box score rating: 0.99 | 0.985 | 6 | -2 to 13 | |
| Box score rating: 0.995 | 0.985 | 7 | -9 to 23 | |
| Box score rating: 300 minutes of average play mixed in | 600 minutes | -6 | -12 to -1 | |
| Box score rating: 1,200 minutes | 600 minutes | 5 | -2 to 10 | |
| Box score rating: 0.4 of the weight kept over a summer | 0.6 | -9 | -17 to -1 | |
| Box score rating: 0.8 | 0.6 | 4 | -3 to 11 | |
| Box score rating: all of it | 0.6 | 4 | -10 to 16 | |
| Record late in the season | With the changes kept above | -1 | -6 to 3 | |
| Record late in the season, poor teams apart | With the changes kept above | -3 | -13 to 5 | |
| How a team has done against its forecasts, fast | With the changes kept above | -1 | -8 to 7 | |
| How a team has done against its forecasts, slow | With the changes kept above | -2 | -11 to 6 | |
| Different weights early in the season | With the changes kept above | -18 | -33 to -3 | |
| Different weights in the playoffs | With the changes kept above | -3 | -22 to 16 | |
| Elo and rest alone when a team has no known lineup | With the changes kept above | 12 | -1 to 27 | Yes, its margin miss passed |
| One margin, halfway between the two models | The win model alone | 26 | 5 to 47 | Yes |
| One margin, 35% from the margin model | The win model alone | 23 | 9 to 38 | |
| One margin, 65% from the margin model | The win model alone | 24 | -4 to 51 | |
| Shooting luck out of the on-court ratings: free throws in full, threes by half | With the changes kept above | 24 | 10 to 39 | Yes |
| The same, threes in full (first version) | With the changes kept above | 33 | 6 to 60 | |
| Stretches late in a blowout count a quarter as much | With the changes kept above | -1 | -7 to 4 | |
| Shooting luck out of Elo as well (first version) | With the half adjustment | 5 | -15 to 24 | |
| Shooting luck out of the box score stats as well (first version) | With the half adjustment | -8 | -24 to 8 | |
| Out of both (first version) | With the half adjustment | -29 | -63 to 3 | |

"First version" means before I fixed two mistakes in how threes were read. Blocked threes went to the blocker, and up to 7% of a season's misses were skipped. The half adjustment gained 29 before the fix and 24 after it.

## For the total

The gain here is points off the average miss, on the same games and lineup.

| Variation | Compared with | Gain | 95% range | Kept |
|---|---|---|---|---|
| On-court ratings | Version 2 | 0.17 | 0.14 to 0.20 | Yes |
| Team pace | Version 2 | 0.52 | 0.46 to 0.59 | Yes |
| Both | Version 2 | 0.64 | 0.57 to 0.71 | Yes |
| Earlier seasons fade by half every 6 seasons | Both | 0.008 | 0.003 to 0.014 | Yes |
| Earlier seasons fade by half every 3 seasons | Both | 0.011 | 0.002 to 0.021 | |

## For the simulator

Judged by the largest gap between the simulated chance and what happened, over every margin from -15 to 15 and every total within 15 points of the forecast. The limit was 2 points.

| Variation | Largest gap on margins | Largest gap on totals | Kept |
|---|---|---|---|
| Independent possessions | 5.6 | 1.6 | |
| Spread measured from past misses | 2.5 | 1.5 | |
| With some games wider than others | 2.3 | 1.7 | |
| With the forecasts' recent lean taken out as well | 1.2 | 1.7 | Yes |
| With wider games reaching the total too | 1.2 | 2.0 | |

These gaps came from one set of random numbers shared by every game, which adds about a point of noise. Checked again with a new set for every 25 games, the one I kept is off by at most 1.2 points on margins and 0.4 on totals.

## For the forecasts' lean toward the home team

The version I kept takes the lean from earlier seasons once a year. These let it drift from day to day in place of that. The gain is in Brier score again, on 2011-12 to 2022-23, against taking nothing off. The length is how many games it takes for a miss to count half, and the pull is how many games of no lean are mixed in. The window is how far back the spread of the misses is measured.

| Variation | Compared with | Gain | 95% range | Kept |
|---|---|---|---|---|
| Length 600, pull 300, window 1,500 | No lean taken off | 5 | -16 to 27 | |
| Length 600, pull 300, window 4,000 | No lean taken off | 5 | -17 to 26 | |
| Length 1,200, pull 300, window 1,500 | No lean taken off | 3 | -18 to 25 | |
| Length 1,200, pull 300, window 4,000 | No lean taken off | 3 | -18 to 25 | |
| Length 1,200, pull 1,000, window 1,500 | No lean taken off | 6 | -10 to 22 | |
| Length 1,200, pull 1,000, window 4,000 | No lean taken off | 6 | -10 to 22 | |
| Length 2,500, pull 500, window 1,500 | No lean taken off | 3 | -17 to 23 | |
| Length 2,500, pull 500, window 4,000 | No lean taken off | 3 | -16 to 24 | |
| No lean taken off, window 4,000 | Window 1,500 | -2 | -5 to 2 | |
