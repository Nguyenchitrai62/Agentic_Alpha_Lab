# The book's forecasting model trained on every USDT perp (registered 2026-12-24 about 12:00 VN, before any training)
Why: v316 changed only the training coins (5 -> 77) and the rank correlation with the 7-day move rose in 3 of 4 years (0.136 / -0.033 / 0.089 / 0.107 -> 0.153 / -0.045 / 0.186 / 0.113). The candles of all ~930 perps, delisted ones included, are new since today.
Everything else stays v316: features, targets, trees, embargo, anchors, scoring on the five majors only, the 20 % blend in the MANUAL engine. Trades stay majors-only.
Rows (two, no others). Added coins: every other crypto perp (no stocks, metals, indices, stablecoins), rows from the coin's 181st 4h bar on, every third bar (targets overlap by 18-84 bars).
- P930: majors + 72 alts + added coins, equal row weights.
- P930W: same rows; at each time the majors together weigh as much as all alts together, and every time weighs the same.
Reference: v316 POOL, recomputed in the same run (must reproduce its four correlations).
Gate (2021-09-24 .. 2025-09-23): correlation above POOL in >= 3 of 4 years AND a higher blend fitness AND no losing year. A pass goes to the 4-phase G2 engine as a separate pre-registered step, still on these four years. Otherwise closed. The most recent year
is not touched here.

## Added row P930M: other markets as INPUTS (registered 2026-12-24, after seeing only the correlations of POOL and P930 for 2021-2023, before any run of this row)
User rule of today: other markets are never traded but may inform crypto forecasts. v290 tried macro inputs on a five-coin model (blend 1.91 vs 3.01 %/month, rejected); here the same kind of input goes into the pooled model of P930.
Inputs: SPY, QQQ, GLD, dollar index, VIX, US 10-year yield: 5-day and 21-day change divided by its own 60-day volatility, plus VIX over its 60-day mean (13 columns). A New York day counts as known from 00:00 UTC of the next day; weekends carry the last value.
Gate: as above, correlation compared with P930 and with POOL (better than both in >= 3 of 4 years), blend fitness above both, no losing year. No other macro row.

## Results
| row | correlation 2021 / 22 / 23 / 24 | blend %/month (years) | DD | verdict |
|---|---|---|---|---|
| POOL (77 coins, reference) | 0.156 / -0.043 / 0.191 / 0.113 | 2.946 (0.32, 2.28, 3.77, 5.49) | 17.3 | v316 printed 2.752 with 64-bit inputs |
| P930 | 0.163 / -0.057 / 0.209 / 0.116 | 2.658 (-0.20, 2.54, 3.51, 4.85) | 17.9 | CLOSED: better correlation, less profit, a losing year |
| P930W | 0.155 / -0.035 / 0.137 / 0.102 | 2.198 (-0.80, 2.08, 3.35, 4.23) | 17.4 | CLOSED |
| P930M (other markets as inputs) | 0.167 / -0.059 / 0.141 / 0.072 | 2.575 (-0.25, 2.25, 3.67, 4.69) | 14.7 | CLOSED |

## Seed noise of the book's forecaster (registered 2026-12-24 about 12:05 VN, before its run)
Rounding the inputs to 32 bits moved the POOL blend by 0.19 %/month, so differences of that size may be noise. Seeds 0-4 for POOL and for P930 (the seed draws the early-stopping split of the trees). Reported: spread of the blend across seeds, and the mean over
the five seeds' predictions. One decision only: POOL5 (mean of five seeds) becomes a candidate for the 4-phase engine if its blend fitness is above the MEDIAN single POOL seed, its worst year is not lower than the median's, and no year loses. P930 stays closed
whatever comes out; its seeds only show whether the comparison above was inside the noise.
