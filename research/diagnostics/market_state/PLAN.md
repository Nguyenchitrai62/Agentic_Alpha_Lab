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
