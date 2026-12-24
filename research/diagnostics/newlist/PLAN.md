# Hedged shorts of newly listed perpetuals (registered 2026-12-24 09:15 VN, before any return of it was computed; only event counts were seen)
Why: forecasting prices failed (`fcast`, `fcast2`, `xsml`). This uses an event instead: supply is released and attention fades after a listing. There are 435 listings in the four selection years, far more independent events than any rule on
five coins. Research only: the owner trades majors only, so a pass leads to a paper ledger, not to orders.
Data: the `xsml` stores (every Binance USDT perp incl. delisted, crypto only). Listing day = first day with volume, after 2020-01-02; a coin counts once.
Rule: at 04:00 UTC of day listing + 3, if the median daily volume so far is >= 5 M USDT, short 5 % of equity; hold to day 30 (row L30) or day 60 (row L60) after listing. Total shorts <= 100 % of equity (new ones skipped when full, larger volume first).
Stop-loss 50 % above the entry, checked on 4h highs, filled at the stop or at the bar's open if that is worse. Hedge: long BTC and ETH, half each, equal to the short notional, reset daily.
Costs: coins 0.055 % + 0.10 % per side (stops + 0.50 %), hedge 0.055 % + 0.02 %. Funding: shorts receive nothing and pay whenever funding is negative; longs pay max(0.03 % a day, actual).
Gate on 2021-09-24 .. 2025-09-23: (a) net Sharpe >= 1.0; (b) at most one losing year; (c) |daily correlation with G2| < 0.3; (d) mean return above the 95th percentile of 40 controls: the same rule, dates and counts on random coins older than
120 days; (e) G2 + 0.5 x sleeve beats G2 scaled to the same drawdown, in %/month and in the worst year. The better passing row (higher worst year of the mix) is scored ONCE on 2025-09-24 .. 2026-09-23 and 2026-09-24 .. 2026-11-23.
