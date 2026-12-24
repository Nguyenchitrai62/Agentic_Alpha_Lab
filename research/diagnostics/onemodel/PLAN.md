# One large model instead of six small ones (registered 2026-12-24 about 18:10 VN, before any training)
Owner's suggestions: one large model; more and better data; a test close to reality. Today the trend part is 0.8 x (A + B) + 0.2 x D, each trained yearly and quarterly: three data sets (order-level whale flow + TradingView indicators; options + TradingView; Coinbase premium), the same three tree
forecasters inside each. v427 / v428 replaced the forecaster, never the split of the data. v324-v326 (GRU on 77 coins) and v261 (network trained on net Sharpe) had no skill; new since then: candles of about 670 crypto perps, delisted ones included.
| model | what |
|---|---|
| U | the members' own forecasters and rules, but every one sees ALL inputs at once (flow, TradingView, options, Coinbase premium); mean of yearly and quarterly training, as today |
| U1 | exactly one forecaster: one tree ensemble (1200 trees, depth 6, rate 0.02, leaf 300, l2 1) on the union of all inputs, target = mean of the 3 / 7 / 14 day risk-scaled moves; yearly and quarterly training averaged; same long / short rule and vol sizing |
| BIG | one transformer (about 4 M weights, 128 bars of 4 h, targets 1 / 3 / 7 / 14 days) trained on all crypto perps, then fine-tuned on the five majors; one training per anchor, Kaggle GPU; same long / short rule. Majors-only trading as always |
Leakage rules: for anchor A only rows whose label ends before A minus the members' embargo; inputs as in the audited builders; BIG standardises with past-only rolling statistics.
Scoring (`g2noise` harness: four-clock G2, dips unchanged, 10 paired draws, selection years 2021-2025): each model replaces the six members completely (100 %) and by half (50 %). Reported besides: rank correlation with the 7-day move per year, against the base book's.
Rule: as `g2noise`: mean paired gain >= 0.10 %/month with t >= 3, positive in >= 3 of 4 years, mean worst year not lower, mean yearly maximum DD not higher; among passing rows the highest mean worst year; then the most recent year can veto (gain > 0, t >= 2). A survivor is frozen for paper. No other row.

## Result (selection years, 10 paired draws)
| book | rank correlation with the 7-day move (2021..2024, mean) | G2 %/month | gain | t | worst year | DD |
|---|---|---|---|---|---|---|
| six small members (today) | 0.121 -0.031 0.021 0.080, 0.048 | 5.519 | | | 2.640 | 17.15 |
| U 100 % / 50 % | 0.146 -0.024 0.035 0.055, 0.053 | 4.888 / 5.212 | -0.63 / -0.31 | -13.6 / -4.8 | 2.38 / 2.43 | 17.2 / 17.6 |
| U1 100 % / 50 % | 0.195 -0.024 0.030 0.057, 0.065 | 2.643 / 4.695 | -2.88 / -0.82 | -46 / -13 | 0.14 / 1.71 | 20.8 / 18.0 |
| BIG 100 % / 50 % | 0.184 -0.064 -0.063 0.001, 0.014 | 1.352 / 3.553 | -4.17 / -1.97 | -102 / -47 | -0.15 / 0.48 | 25.2 / 28.7 |
ALL CLOSED. One model on all data ranks the moves slightly better and earns less: the six members err at different times and their average is steadier. BIG (4.81 M weights, 669 coins, 3.55 M candles, Kaggle T4, 17 minutes) learned the coins it saw and little about the majors' next year.
A slip: the log of `build.py` printed U1's rank correlation of the most recent year (0.267 yearly, 0.23 / 0.04 / 0.49 / 0.21 quarterly). It decided nothing; U1 was already far below the members on the selection years.

## Closer to reality: the 75 unseen days on Bybit (`research/diagnostics/scorecard/realistic.py`)
| row | G2, DD | trend part | dips |
|---|---|---|---|
| Binance prices (as reported) | -7.67, 15.7 | +14.94 | -10.22 |
| Bybit prices | -8.27, 16.3 | +14.75 | -10.93 |
| + every order 15 minutes late | -8.52, 16.3 | +14.65 | -10.93 |
| + stops slip, limits need a trade 2 bps beyond | -10.96, 17.5 | +14.45 | -12.01 |
The trend part does not care about execution, the dips do.
