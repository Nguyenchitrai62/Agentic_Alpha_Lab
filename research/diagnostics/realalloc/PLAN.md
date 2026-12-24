# Trend part against dips when execution is realistic (registered 2026-12-24 about 18:50 VN, before any run)
`alloc4p` chose today's split (trend x1.0, dips x1.7) with ideal execution on Binance prices. `scorecard/realistic` showed on 75 unseen days that Bybit prices, late orders, slipping stops and harder fills cost the dips about 2 points and the trend part 0.5. So the split is chosen again under all of these at once.
Conditions of every row (= BYLS): Bybit 1m candles (Binance before a coin's Bybit listing: SOL 2021-10-15), every order 15 minutes after the bar opens, limits fill only on a trade 2 bps beyond the price, stops fill half-way to the worst price of their minute. Decisions, models, costs, four clocks and the
paired +-5 % noise as in `g2noise`, 5 draws.
| row | trend (book_mult) | dips (kd) |
|---|---|---|
| G2 | 1.00 | 1.70 |
| HD | 1.00 | 0.85 |
| BD2 | 1.25 | 1.275 |
| BD1 | 1.50 | 0.85 |
| T10 / T15 / T20 | 1.0 / 1.5 / 2.0 | none |
Choice on 2021-09-24 .. 2025-09-23 (project criterion): average yearly maximum DD <= 20 %, no losing year on average, then the highest average worst year. It replaces G2 only if its worst year is higher with t >= 3 over the draws and its mean is not lower by more than 0.25 %/month.
Check: the most recent year and the 75 unseen days under the same conditions; the choice stands unless it is worse than G2 on BOTH. The 75 days were known to favour the trend part when this was written, so they are weak evidence. No further row.

## Result under realistic execution (5 paired draws)
| row | 2021-2025 %/month | worst year | yearly DD | full-path DD | most recent year, DD | 75 unseen days, DD |
|---|---|---|---|---|---|---|
| G2 | 3.84 | 1.38 | 22.0 | 24.1 | 3.68, 14.3 | -10.96, 17.5 |
| **HD** | 3.20 | 1.20 | 15.5 | 16.0 | 3.38, 11.0 | +2.38, 8.2 |
| BD2 | 3.53 | 1.40 | 21.4 | 24.0 | 3.94, 14.0 | -1.84, 11.8 |
| BD1 | 3.47 | 1.08 | 22.1 | 25.7 | 3.66, 14.9 | +8.22, 11.1 |
| T10 | 1.83 | 0.35 | 15.6 | 20.0 | 3.04, 10.8 | +14.45, 5.8 |
| T15 | 2.62 | 0.40 | 18.2 | 23.7 | 3.13, 14.9 | +22.09, 9.0 |
| T20 | 3.03 | 0.20 | 24.5 | 28.0 | 0.60, 18.2 | +28.55, 12.6 |
The choice rule names HD (yearly DD <= 20 %, no losing year, highest worst year among those). The replacement rule does NOT hold: HD's worst year is 0.18 below G2's and its mean 0.65 lower. So nothing is switched. But G2 itself breaks the project's 20 % drawdown limit here, which the plan did not foresee.
Decision, beyond the written rule and stated as such: HD is scored next to G2 on new data (`scripts/prospective_g2.py`), and any first use of real money should start from HD's size, not G2's. Trend-only rows look best in the 75 days and are the weakest on the selection years: that is the window, not a reason to switch.

## What costs what (`parts.py`, no noise, G2 / HD %/month on the selection years; ideal Binance execution 5.60 for G2)
Bybit prices 5.02 / 3.99; each alone on top of Bybit: 15 minutes late 4.83 / 3.79, slipping stops 4.76 / 3.69, 2 bps beyond for a fill 4.57 / 3.70; all together 3.96 / 3.22. The bot reacts within minutes, so the late row is harsher than reality; the queue at the limit price cannot be measured from
candles, so the fill row is a guess on the safe side. G2 lies between 3.96 and 5.02.
