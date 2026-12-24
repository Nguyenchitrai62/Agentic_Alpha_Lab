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
