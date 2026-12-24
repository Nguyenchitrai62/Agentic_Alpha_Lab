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
