# Hedged shorts of newly listed perpetuals (registered 2026-12-24 09:15 VN, before any return of it was computed; only event counts were seen)
Why: forecasting prices failed (`fcast`, `fcast2`, `xsml`). This uses an event instead: supply is released and attention fades after a listing. There are 435 listings in the four selection years, far more independent events than any rule on
five coins. Research only: the owner trades majors only, so a pass leads to a paper ledger, not to orders.
Data: the `xsml` stores (every Binance USDT perp incl. delisted, crypto only). Listing day = first day with volume, after 2020-01-02; a coin counts once.
Rule: at 04:00 UTC of day listing + 3, if the median daily volume so far is >= 5 M USDT, short 5 % of equity; hold to day 30 (row L30) or day 60 (row L60) after listing. Total shorts <= 100 % of equity (new ones skipped when full, larger volume first).
Stop-loss 50 % above the entry, checked on 4h highs, filled at the stop or at the bar's open if that is worse. Hedge: long BTC and ETH, half each, equal to the short notional, reset daily.
Costs: coins 0.055 % + 0.10 % per side (stops + 0.50 %), hedge 0.055 % + 0.02 %. Funding: shorts receive nothing and pay whenever funding is negative; longs pay max(0.03 % a day, actual).
Gate on 2021-09-24 .. 2025-09-23: (a) net Sharpe >= 1.0; (b) at most one losing year; (c) |daily correlation with G2| < 0.3; (d) mean return above the 95th percentile of 40 controls: the same rule, dates and counts on random coins older than
120 days; (e) G2 + 0.5 x sleeve beats G2 scaled to the same drawdown, in %/month and in the worst year. The better passing row (higher worst year of the mix) is scored ONCE on 2025-09-24 .. 2026-09-23 and 2026-09-24 .. 2026-11-23.

## Result of L30 / L60 (2021-09-24 .. 2025-09-23): both FAIL gate (a); the last year was not opened
| row | %/month | Sharpe | DD | years | control 50 / 95 % | G2 + 0.5 x row | G2 at the same DD |
|---|---|---|---|---|---|---|---|
| L30 | 1.41 | 0.70 | 36.6 | 0.75, 0.91, 0.17, 3.85 | 0.12 / 0.72 | 6.21 | 6.23 |
| L60 | 1.93 | 0.85 | 34.5 | 0.61, 3.21, -0.35, 4.32 | 0.18 / 0.92 | 6.51 (worst 2.86) | 5.81 (worst 2.75) |
334-425 trades, win 58-61 %, about a third stopped out at -53 %. L60 passes everything but the Sharpe.
## Third and last variant, A60 (registered 2026-12-24 09:45 VN, POST-HOC: chosen after seeing L30 / L60)
Same as L60, hedge replaced: long an equal-weight basket of the 20 largest coins by 7-day median volume that are older than 120 days (BTC and ETH included when they qualify), reset daily, cost 0.105 % per side on the real turnover,
funding max(0.03 % a day, actual). Reason: new coins move with altcoins, not with BTC / ETH. Same gate; controls drawn as before with the same hedge. No further variant after this one, whatever the result.

## Outcome: CLOSED (2026-12-24)
A60: 0.62 %/month, Sharpe 0.41, DD 42.2, years 0.28 / 0.84 / -0.18 / 1.54; fails (a). It beats its own controls (95 % = -0.61), so new coins do fall more than old altcoins, but too little and too unevenly after a -53 % stop on a third
of the trades. Much of L60's profit was BTC / ETH outperforming altcoins, not the listing. The last year was never opened.
