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

## Seed result, and the smoothed comparison (rule written 2026-12-24 about 12:15 VN, before the smoothed runs)
Correlations are identical across seeds (spread <= 0.01), blends are not: POOL 2.51-2.95, worst year -0.69 .. +0.32; P930 2.43-2.66, a losing year on every seed. POOL5: 2.863, worst 0.157, fitness 0.4528 against the median seed's 0.4146: candidate by the rule.
Noise floor (`base.py`): the base book with +-5 % random noise on its weights gives 2.526 +- 0.132 %/month and worst year -0.145 +- 0.137, so two single runs must differ by about 0.37 to mean anything. POOL5 at 20 % is +0.36 over the base, at 10 % it is -0.12.
Smoothed comparison (`smooth.py`): 12 common noise draws, paired differences to the base book. Rows: 10 / 20 / 30 % POOL5, 20 % P9305. POOL5 goes on to the 4-phase engine only if the paired mean gain at 20 % is >= 0.15 %/month with t >= 3, AND 10 % and 30 %
are both above the base, AND the mean worst year is not lower.

## Smoothed result
| row | %/month | worst year | paired gain | t | better in |
|---|---|---|---|---|---|
| base | 2.481 | -0.162 | | | |
| POOL5 10 % | 2.426 | -0.226 | -0.055 | -1.1 | 6 of 12 |
| POOL5 20 % | 2.667 | -0.143 | +0.187 | 2.8 | 8 of 12 |
| POOL5 30 % | 2.807 | -0.035 | +0.326 | 7.3 | 12 of 12 |
| P9305 20 % | 2.449 | -0.451 | -0.032 | -0.5 | 5 of 12 |
POOL5 FAILS the written rule (t below 3 at 20 %, 10 % below the base): CLOSED, no 4-phase run. The 30 % row looks good but was not the row to be judged, and t here measures only the engine's noise, not the luck of four particular years.
Lasting result: `smooth.py` is the way to compare book variants. A single run of the MANUAL engine carries +-0.13 %/month of pure noise. The noise of the 4-phase G2 engine has not been measured.
