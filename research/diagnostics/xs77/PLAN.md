# A third, market-neutral return source: weekly cross-sectional sleeve on 77 coins (registered 2026-12-24 02:20 VN, before any return was computed)
Why: G2 = trend book + dip ladder, both lose in some regimes. A sleeve that is long some coins and short others can diversify both. Earlier work: only 1-day reversal
on the 5 majors (oc_xsrev, closed). NOTE: the owner's rule is majors-only trading; this is research. A positive result needs the owner's decision, nothing is traded.
Universe (causal, no survivorship): every USDT perp listed >= 28 days in Dec 2020 (72 alts, delisted ones end at delisting) + 5 majors. On each rebalance day: coins with >= 90
days of history and a price that day, the 40 with the highest median 30-day quote volume.
Clock: signal from daily closes up to Sunday 24:00 UTC; trade at the price of Monday 00:10 UTC; hold 7 days. Robustness (reported): the other six weekdays; the score is the
MEAN over the seven weekday clocks (1/7 capital each), so no lucky weekday can be picked.
Portfolio: long the top fifth, short the bottom fifth (8 / 8), inverse 30-day-volatility weights inside each leg, gross 1.0 (0.5 / 0.5). A delisted coin is closed at its last price.
Costs: 0.055 % taker + 0.05 % slippage per side on turnover; funding adverse as the gate rule: longs pay 0.03 % a day, shorts receive 0.
Rows (three, no others): MOM = return over days -28..-1 divided by volatility; LOWVOL = minus 30-day volatility (long quiet, short wild coins), legs scaled to equal 60-day BTC beta;
COMB = mean rank of the two.
Reading: a row passes the first gate only if on 2021-09-24 .. 2025-09-23 (four years): net Sharpe >= 1.0, no more than one losing year, |daily correlation with G2| < 0.3. The best passing row
(higher worst year) is then scored ONCE on 2025-09-24 .. 2026-09-23 and on 2026-09-24 .. 12-22. Otherwise closed.

## Outcome (selection years 2021-09-24 .. 2025-09-23, mean of 7 weekday clocks): ALL THREE FAIL, last year and unseen days never opened
| row | %/month | Sharpe | DD % | years %/month | corr with G2 |
|---|---|---|---|---|---|
| MOM | -0.51 | -0.20 | 44.4 | -0.56, -0.18, -2.23, 0.93 | 0.03 |
| LOWVOL | 1.45 | 0.97 | 28.2 | -1.11, 2.20, -0.52, 5.38 | -0.02 |
| COMB | -0.22 | -0.01 | 35.9 | -0.50, 1.13, -1.87, 0.38 | -0.04 |
LOWVOL is a near miss (Sharpe 0.97 < 1.0) but has two losing years and 28 % drawdown; all weekday clocks are positive (0.8 .. 1.7). Closed, not re-tuned.
