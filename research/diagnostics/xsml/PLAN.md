# Machine-learned cross-sectional forecast on every Binance USDT perp (registered 2026-12-24, before any return or label was computed)
Why: five majors give too few independent observations; about 300 ideas on them are closed. The deployed book shows skill on unseen days at 1-7 days
(rank IC 0.12-0.28, 75 days, small sample) and none at 4 h. `xs77` tried three hand-written rules on 77 coins (all failed, LOWVOL near). New here: all
perps ever listed, funding and flow features, learned weights. The owner's rule is majors-only trading: this is research, nothing is traded from it.
Data: data.binance.vision monthly 4h klines + funding rates, every USDT perp including delisted ones. Excluded: index / stable / non-crypto contracts.
Universe on day t (causal): >= 60 days of history, a candle that day, the 60 with the highest median 30-day quote volume.
Clock: features from candles closed by 00:00 UTC of day t; trade at the 04:00 UTC open (4 h late on purpose); horizon 7 days, 7 daily tranches of 1/7 capital
(= the mean of the seven weekday clocks, no clock can be picked).
Features (all turned into cross-sectional ranks in [-0.5, 0.5] within the day's universe): returns 1, 3, 7, 14, 28, 60, 90 d (the last three without the
latest 7 days too for 28); volatility 7, 30 d; vol ratio; 60 d beta and residual volatility vs the universe mean; 30 d skew; 30 d maximum daily return; distance
from the 90 d high and low; dollar volume level, 7/30 volume ratio; Amihud 30 d; taker-buy share 1, 7, 30 d; average trade size ratio 7/30; funding mean 1, 7, 30 d;
age. No raw levels, no calendar, no coin identity.
Label: open(t+7d 04:00) / open(t 04:00) log return divided by 30 d volatility, then cross-sectional rank. Walk-forward: expanding window, refit every 91 days from
2021-09-24, training rows only where the label window ended >= 8 days before the refit date. Hyper-parameters fixed here, never tuned:
- RIDGE: ridge alpha 1000 on the ranks. - GBM: HistGradientBoosting, depth 3, 200 trees, lr 0.03, min leaf 500, l2 10, mean of 5 seeds on random 70 % of days.
- ENS: mean of the daily ranks of the two predictions.
Portfolio: long top fifth / short bottom fifth (12 / 12), inverse 30 d volatility inside a leg (cap 20 % of the leg), legs scaled to equal 60 d beta, gross 1.0.
A delisted coin is closed at its last price. Costs per side on turnover 0.055 % taker + 0.05 % slippage. Funding stricter than the gate rule: a long pays
max(0.03 % a day, actual), a short receives nothing and pays when actual funding is negative.
Gate 1 (2021-09-24 .. 2025-09-23): net Sharpe >= 1.0, at most one losing year, |daily correlation with G2| < 0.3, net above the 95th percentile of 20 runs with labels
shuffled within each day. The best passing row (higher worst year) is scored ONCE on 2025-09-24 .. 2026-09-23 and 2026-09-24 .. 2026-11-23. Otherwise closed.
Reported anyway: IC per year, long and short leg separately, top-60 vs top-30 universe, costs x2 (robustness, not selectable).

Before any result (2026-12-24 08:2x VN): a coin must also have traded volume on the last day (halted perps keep flat zero-volume candles). ANTUSDT (old coin) is lost: its symbol now belongs to a stock.

## Outcome (2021-09-24 .. 2025-09-23): ALL THREE FAIL, the last year was never opened
| row | %/month | Sharpe | DD % | years %/month | rank IC by year |
|---|---|---|---|---|---|
| RIDGE | -0.22 | -0.08 | 27.2 | -0.12, -0.03, -1.09, 0.36 | 0.04 0.10 0.04 0.11 |
| GBM | 0.11 | 0.16 | 22.1 | 0.03, 0.54, -0.35, 0.23 | 0.06 0.09 0.05 0.10 |
| ENS | 0.05 | 0.12 | 24.8 | 0.21, 0.50, -0.89, 0.38 | 0.05 0.10 0.05 0.11 |
The ranks are predicted well in every year and earn nothing: the target is a median (log return over volatility), while a short of volatile coins pays for their rare
jumps. Likely reading, not separately tested. Lesson: a rank IC is not evidence of profit. Placebo not run (gate already failed). Closed.
