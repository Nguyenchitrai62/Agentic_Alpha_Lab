# Market-neutral ideas inside the 5 majors (registered 2026-12-24 02:35 VN, before any return was computed)
Both are screened on 2021-09-24 .. 2025-09-23 only.
## H - hedge every dip fill with a BTC short
From the fill minute to the exit minute of each G2 dip fill of ETH / SOL / BNB / XRP: short BTC perp, notional = fill notional x b. H1: b = 1. H2: b = 60-day beta of the
coin to BTC (4h returns, known at the bar open). BTC fills stay unhedged. Hedge cost: 2 x 0.055 % taker (open and close at the 1m close of the fill / exit minute), no funding.
Pass: the weighted yearly sum of net returns is at least 85 % of the unhedged sum AND the maximum drawdown of the cumulative daily sum falls by at least 25 %, and
the day-clustered t is higher. Only then an engine run.
## P - pair spreads between the majors
10 pairs, 1h closes. z = (log ratio - 30-day mean) / 30-day std, values up to hour t; trade at the open of hour t+1. Enter against the spread at |z| >= 2.5, exit at |z| <= 0.5, after
14 days, or stop at |z| >= 5. Equal notional legs, 1/10 of capital gross 0.2 per pair (max gross 2). Costs per side and leg 0.055 % + 0.02 %; funding 0.03 % a day on the long leg.
P1: all 10 pairs. P2: only pairs whose spread, over the trailing 180 days, has an hourly AR(1) half-life below 10 days. Pass: Sharpe >= 1.0, at most one losing year, |corr with G2| < 0.3.
No other variants.

## Outcome: both fail on the selection years
- P1 -2.80 %/month (Sharpe -1.42), P2 -0.11 (Sharpe -0.36): spreads between majors do not revert at this scale, they continue.
- H1 / H2 keep 53 / 55 % of the dip profit (83.0 / 85.7 vs 155.8), drawdown -26 %, t 4.3 vs 5.5: the rebound after a flush is a market-wide move. Closed.

# New direction: pair-spread BREAKOUT (registered 2026-12-24 02:40 VN)
Origin, disclosed: the sign was learned from P1 above on 2021-2025, so those years cannot confirm it; the most recent year and the unseen window can.
Same 10 pairs, z, costs and sizes as P1, position WITH the spread at |z| >= 2.5. B1: exit at |z| <= 0.5 or after 14 days. B2: exit at |z| <= 0.5 or after 30 days. No stop on z.
Gate 1 (2021-2025): Sharpe >= 1.0, at most one losing year, |corr with G2| < 0.3. The better passing row (worst year) then gets ONE look at 2025-09-24 .. 2026-09-23 and
2026-09-24 .. 12-22: supported only if both are positive. No other variants.

## Outcome: gate 1 fails (Sharpe), closed, most recent year not opened
B1 1.16 %/month, Sharpe 0.69, DD 18.0, years 0.38 / 1.14 / 0.40 / 2.61, corr 0.09. B2 1.16, 0.65, 24.0, years 0.01 / -0.03 / 0.74 / 3.89.
