# Better ranges, and direction trained directly on 400+ coins (registered 2026-12-24 08:40 VN, before any score of it was computed)
Follows `fcast`: ranges deployed (R1), direction from the book weights closed.
## A. Ranges
Same data, refits, targets, embargo, quantile step and scores as `fcast` R1. New inputs, all from 4h candles up to the closed bar: the coin's own volatilities (1, 6, 42, 180 bars), BTC's (1, 6, 42), the mean of the five
(1, 6, 42), signed returns of the last 1 / 6 / 42 bars over volatility, 6-bar over 180-bar volume, hour of day, share of the forecast window that falls on a weekend.
R2 = ridge (alpha 10, standardised inputs). R3 = R1 + boosted trees on its residual (depth 4, 200 trees, rate 0.03, min leaf 500, l2 10).
Gate per horizon on 2021-09-24 .. 2025-09-23: pooled pinball at least 1 % below R1, below R1 in at least 3 of 4 years, 80 % coverage in 76-84 %. The better passing row replaces R1 if it is also not worse than R1 on
2025-09-24 .. 2026-09-23 (scored once). Known limit: R1 has already been scored on that year, R2 / R3 have not.
## B. Direction
Rows: every day x every coin of the top 60 by 30-day volume (panel of `xsml`, delisted coins included), known at 00:00 UTC, target = sign of the return from the 04:00 open over the next 1 / 3 / 7 days. Inputs: the coin's
1-90 day returns over volatility, volatility ratio, distance to the 90-day high / low, skew, taker share (7 d minus 30 d), funding (7 and 30 d), volume ratio; the same returns for BTC and for the equal-weight market, market
volatility ratio, breadth (share of coins above their 28-day-ago price), mean funding.
P1 = logistic regression (C 0.01, standardised). P2 = boosted trees classifier (depth 3, 200 trees, rate 0.03, min leaf 1000, l2 10). Each day has equal total weight. Expanding window, refit every 91 days, target ended at least a day
before the refit. Scored on the five majors only, against D0 = their past up-rate.
Gate per horizon on the four years: Brier skill > 0 with the 5 % bound of a 14-day block bootstrap > 0, and > 0 in at least 3 of 4 years. Six tests are run, so one bare pass at 5 % is weak evidence and would be labelled so.
A passing row is scored once on the last year. Nothing passing = direction closed for good on this data.

## Outcome A / B (2026-12-24): both FAIL, the last year was not opened
- Ranges: R2 / R3 are 0.4 / 0.6 % (1 day), 0.3 / 0.1 % (3 days), 0.3 / 0.2 % (7 days) better than R1, below the 1 % gate. R1 stays. Ceiling (diagnostic): from a constant width to knowing the future volatility exactly, R1 captures
  54 / 55 / 53 % of the possible gain, the 30-day volatility 45 / 51 / 49 %.
- Direction on 415 coins: Brier skill P1 -0.26 / -0.71 / +0.05 %, P2 -2.01 / -3.37 / -3.84 % at 1 / 3 / 7 days; hit rate 50-52 %. Closed for good on this data.
