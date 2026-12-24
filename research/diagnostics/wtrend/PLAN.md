# Diversified trend following on a wide, causal coin universe (registered 2026-12-24 08:35 VN, before any return of it was computed)
Why: the deployed book has out-of-sample skill in the time-series direction at 1-7 days, on five coins. Trend funds earn from breadth. The lab tested trend only on the
5 majors (`oc_tsmom*`: more return, more DD) and its own book members on 10 alts (v336, worse). Never tested: textbook trend rules on all liquid perps, delisted ones included.
Research only: the owner's rule is majors-only trading, so a control row on the 5 majors is reported next to each row.
Data / clock: the `xsml` panel (all Binance USDT perps). Signal from closes before 00:00 UTC, trade at the 04:00 UTC open, every day. Universe: age >= 60 days, traded the day
before, top 30 by median 30-day volume. A coin that leaves the universe is closed.
Rows (parameters from the literature, none tuned):
- T1 long / short: Baz et al. (2015) CTA momentum, EMA pairs (8,24), (16,48), (32,96) as half-life definition, z-scored by 63 d price std then 252 d signal std, response x*exp(-x^2/4)/0.89, mean of three.
- T2 long only: Donchian ensemble (Zarattini, Pagani, Barbon 2025), lookbacks 5, 10, 20, 30, 60, 90, 150, 250, 360 d; enter at a new high, exit below the trailing max of the channel mid.
- T3: half T1, half T2.
Sizing: position = signal x (20 % / annual vol of the coin, 30 d) / sqrt(number of universe coins); the book is scaled to 20 % annual vol by its own trailing 60 d realised vol (causal), gross cap 2.0. A
position is changed only when the target differs by more than 20 % of the full-signal size.
Costs: 0.055 % + 0.05 % slippage per side; longs pay max(0.03 % a day, actual funding), shorts receive nothing and pay when funding is negative.
Gate on 2021-09-24 .. 2025-09-23: (a) net Sharpe >= 1.0; (b) at most one losing year; (c) G2 + 0.5 x sleeve beats G2 scaled by a constant to the same drawdown, in %/month over the four years and in the
worst year. Best passing row (higher worst year of the combination) is scored ONCE on 2025-09-24 .. 2026-09-23, then on 2026-09-24 .. 2026-11-23. Otherwise closed.

## Outcome (2021-09-24 .. 2025-09-23): ALL ROWS FAIL, the last year was never opened
| row | %/month | Sharpe | DD % | years %/month | G2 + 0.5 x row | G2 scaled to the same DD |
|---|---|---|---|---|---|---|
| T1 | -0.08 | 0.06 | 28.5 | 0.40, -0.37, 0.48, -0.81 | 5.36 | 5.74 |
| T2 | 0.23 | 0.23 | 38.9 | -2.89, 0.41, 2.52, 0.93 | 5.51 | 7.04 |
| T3 | -0.07 | 0.07 | 31.3 | -0.76, -0.70, 1.35, -0.14 | 5.35 | 6.62 |
Control on the 5 majors (not selectable): T1 0.08, T2 1.64 (Sharpe 0.91, one losing year), T3 0.67; none beats scaled G2. Breadth does not help: alts trend worse than majors. Closed.
