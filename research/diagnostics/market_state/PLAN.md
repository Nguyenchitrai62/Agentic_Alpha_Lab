# The state of the market, all of it in one model (registered 2026-12-25 14:35 VN, before any number)
Reopened direction 2. About 25 gates were tried one at a time (options, funding, open interest, positioning, breadth, premiums), each as a cut-off that halves something; never together, never learned.
Inputs known at a 4 h open T (about 40): DVOL level, change over 1 and 7 days, distance to realised volatility; funding of the coin and of the majors now and over 7 days, share of 77 coins with negative funding; open interest of BTC and of the majors, change over 1 and 7 days; top-trader and all-account long / short ratios against their 30 days, taker ratio of a day; perp premium 4 h and 1 day; Coinbase premium against its 7 days; Bitfinex margin longs over 7 days;
breadth (share of coins up over 1, 7, 28 days), dispersion, common share of the moves; BTC over 1, 7, 28, 90 days, against its 200-day mean; the coin's own returns and volatility; hour. Direction-like inputs also times the side of the position. Metrics are used 10 minutes, Bitfinex 2 hours, DVOL after its stamp.
Two questions, each with boosted trees (GB) and a ridge on ranks (RR), pooled over 77 coins, walk-forward by anchor with 7 days of embargo:
A. trend part: what does a position on the wanted side earn over the next day (sigma)? Taught by the teacher signal of `trader` on 77 coins and by the real signal of the majors before the anchor (weight 4); judged on the majors' real signal.
B. dips: what does a fill of the ladder earn? Taught by the 175,703 fills of `rawnets` with the coin's state at the bar's open; judged on the majors by the correlation with what the crash network (mean of two trainings) leaves over.
A model goes on to the engine only if on the selection years its rank correlation with the outcome is positive in >= 3 of 4 years and in 2021 and 2022 together, and t >= 2.5 over days (four models are looked at). Then: A as the share of the trend part (F20 execution; share = 1 + half the standardised forecast, cut to 0 .. 1.5), B as a factor on the dip size (x0.75 / x1 / x1.25 by thirds of the training forecasts), judged against F20 / K12S by the usual rule.

## Result of the gate (14:35 VN; 31 market inputs, 75 with the coin's own and the side-turned copies; 520,477 taught positions, 166,208 real)
| model | rank correlation 2021 / 22 / 23 / 24 | 2021-22 | t over days | |
|---|---|---|---|---|
| A GB, trend part | 0.094 0.076 0.024 0.021 | +0.085 | 3.7 | **PASS** |
| A RR | 0.066 0.016 0.040 0.025 | +0.040 | 2.5 (just below) | fail |
| B GB, dips, against the residual of the crash network | -0.031 0.018 0.029 0.150 | -0.007 | 1.6 | fail |
| B RR, the same | 0.037 0.053 0.058 0.059 | +0.045 | 2.2 | fail |
A GB by third of its forecast, next day in sigma: 2021 -0.05 +0.01 +0.17, 2022 -0.05 +0.03 +0.13, 2023 +0.03 +0.05 +0.07, 2024 +0.03 +0.01 +0.07.
## Engine run of A GB (details fixed 14:40 VN, before the run)
The trees stop early on a random tenth of the rows, so the seed matters: two trainings, seeds 0 and 1 (M a, M b). Share = 1 + half the standardised forecast, 0 .. 1.5, F20 execution, on K12S (SEQ), 5 paired draws.
Pass: both trainings gain >= 0.10 %/month over F20 with t >= 3; the mean of the two better in >= 3 of 4 years, worst year higher, yearly DD not more than 0.5 higher; ahead of the same mean share held constant and of its shares with days shuffled inside the year. Then the most recent year once.

## Engine run, selection years (14:56 VN)
| row | %/month | years | worst | yearly DD | against F20, t |
|---|---|---|---|---|---|
| K12S / F20 | 4.16 / 4.52 | 1.78 2.73 3.68 8.59 / 2.07 2.71 4.11 9.36 | 1.78 / 2.07 | 15.7 / 16.0 | |
| **M, training 1** | **5.30** | 2.44 3.66 5.13 10.13 | 2.44 | 16.0 | +0.78, 33 |
| **M, training 2** | **5.19** | 2.45 3.79 4.81 9.85 | 2.45 | 15.7 | +0.66, 31 |
| constant share (mean of the year) | 4.46 | 2.10 2.74 4.02 9.12 | 2.10 | 15.8 | -0.06 |
| shares with days shuffled (one draw) | 4.01 | 1.59 1.30 4.85 8.44 | 1.30 | 16.4 | -0.52 |
Every condition passes. It looks too good, and one shuffle moves a single year by up to 1.4 points, so before the most recent year is opened (written before these checks):
1. Placebo: 2,000 shuffles of the shares in blocks of 1 and of 10 days inside each year, scored bar by bar on the real signal. The model must beat 95 % of both kinds.
2. Delay: shares used 4, 24 and 72 hours late. The states are slow, so a delay of 4 hours may not cost more than a third of the gain; if it did, something at the bar itself would leak.
3. Causality: the table of states rebuilt from sources cut off at random moments must give the same row.
4. Which inputs carry it: each group of inputs replaced by its missing value in the forecast years.
All of 1 to 3 must hold.

## Checks (15:10 VN)
1. Placebo: PASS. Better than 100 % of 2,000 shuffles, blocks of 1 and of 10 days, both trainings.
2. Delay: **FAIL as written**: used 4 h late the gain over a constant share falls from 35.6 to 13.3 (training 1) and from 28.8 to 15.0 (training 2) points, a third was allowed. The most recent year stays closed.
3. Causality of the 31 market inputs and the funding: PASS, 8 random moments, no difference.
The delay test has a flaw that can explain part of 2: a share is made for one side of the trade; after a turn of the signal the late share belongs to the opposite side. Repeated properly (written before the run): the states of 4, 24, 72 hours ago with the side of now, and in the same run the inputs by group. If the states 4 h old still lose more than a third, the direction stops here until the cause is found.

### Delay repeated with the side of now, and the cause (15:20 VN)
States 4 h late: 35.6 -> 13.3 and 28.8 -> 14.9 points: the same loss, so the turned side was not the reason. Cause looked for as the rule demands (`when.py`, `audit2.py`):
- The fresh part of the share (now less the bar before) earns -0.3 in the first minute, +2.0 after 5, +3.5 after 15, +7.1 after 60, +14.3 after 120, +18.2 points after 240 minutes (t 2.9). A stale price, a bounce or a future value would pay at once; this builds up over the bar. By year -0.1 6.6 6.4 5.3; in all five coins and all four clocks.
- Bar returns agree with the 1m candles, the majors' last bar uses opens up to T, Coinbase and Binance hours line up (0.999 at lag 0, -0.01 at +-1), DVOL is used an hour after its stamp, check 3 finds no future value.
- No source carries it alone: without any one group the gain stays between 7 and 42 points; BTC's trend, positioning, open interest and the premiums matter most, options and funding not at all.
- The premise of the check was wrong: the share is not slow, it moves by 0.13 a bar around a mean distance from 1 of 0.23.
So: no leak found, the forecast is a fast one and loses half its worth in 4 hours. It must be computed at every 4 h open within minutes, as the bot does.
### The most recent year (rule written before opening, 15:25 VN)
Rows Ma, Mb on 2025-09-24 .. 2026-09-23, forecasts of the model fitted before that anchor. Pass: both trainings above F20 (4.23 %/month) with t >= 2 over the draws, and yearly DD at most 1 point above F20's 12.6.

## The most recent year (15:28 VN, opened once): FAILS, not adopted
| row | %/month | yearly DD | against F20, t |
|---|---|---|---|
| K12S / F20 | 3.84 / 4.23 | 12.4 / 12.6 | |
| M, training 1 / 2 | 3.83 / 3.97 | 14.0 / 13.9 | -0.41, -10.8 / -0.26, -5.3 |
All forecasts, also those of the selection years, came from models that had not seen their year, so the evidence is four years for it and one against, and the one against is the only one that was not looked at while the model was being designed (the inputs were chosen in the knowledge of about 25 earlier tests on 2021-2025). By the written rule it does not enter the bot.
What stays: a joint model on all states carries information that the single cut-offs missed (t 3.7, better than 100 % of the placebos in 2021-2025). Whether it is still there can only be told by new data: it is worth a live feed and a score line, not another variant on old data.
B (dips): fail at the gate, see above.

# New data (registered 2026-12-25 15:40 VN, before any of it was fetched or scored)
The model is frozen as for a new anchor: fitted on everything that ended 7 days before 2026-09-24, seeds 0 and 1, share = mean of the two trainings' shares; no change of inputs, sizes or cut. Kept in `models/frozen/` (local). `scripts/state_shadow.py` fetches the public sources (Binance archive and API, Deribit, Bitfinex, Coinbase store), runs the same `state.py` code on store + new rows, and writes for every hour and major a share for a long and for a short.
Parity first: on 2026-08-20 .. 2026-09-20 the live path must give the shares of the research path (median difference < 0.01, 95 % < 0.05).
Then the 75 days 2026-10-09 .. 12-22 on Bybit candles (`trader/unseen.py`): BOOKM against BOOKF (trend part alone) and K12SM against K12SF and K12S.
What it can decide: nothing about real money. Better than F20 on the trend part -> two of three unseen looks are mixed, the row stays on the daily score. Worse -> it stays on the daily score as a control only and gets no further work. To enter a paper bot it must lead K12S and K12SF after 13 weeks of daily scores from 2026-12-25.

## New data: result (15:52 VN)
Parity: premium, funding, DVOL, Bitfinex, BTC candles and, after one correction, the metrics agree with the stores in every common row; live and research shares 2026-08-20 .. 09-20: median and 95 % gap 0.000, largest 0.065. PASS.
Stamps of the metrics: until 2023 the store stamps the end of the 5 minutes, from about 2024 on their start (Binance has since republished the files with the end). With the 10 minutes of delay used here (5 in `residual`) nothing was known early; the live feed is shifted to the store's stamps.
75 unseen days on Bybit, 2026-10-09 .. 12-22:
| | old rules | F20 | F20 + model |
|---|---|---|---|
| trend part alone | +14.52 %, DD 5.8 | +12.78 %, 6.1 | **+11.07 %, 7.6** |
| K12S | -2.94 %, 12.6 | -4.91 %, 13.0 | -6.28 %, 13.2 |
Worse than F20 in both unseen periods. By the rule written before: it stays on the daily score (row K12SM, `scripts/prospective_g2.py`) as a control only and gets no further work.
Lesson: four walk-forward years, two trainings, 100 % of the placebos beaten and no leak were not enough. The choice of what to feed the model came from years of work on 2021-2025; that knowledge is itself a fit to those years. From now on a model that looks good on 2021-2025 is a hypothesis, the unseen periods and new data decide.
