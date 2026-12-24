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
