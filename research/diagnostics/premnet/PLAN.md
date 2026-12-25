# CRASH with the sign of forced selling: the perp's premium minute by minute (registered 2026-12-25 about 07:50 VN, before the download and any training)
Dips pay because someone is forced to sell; rips do not (`newbids`). The network sees price, range, volume and taker share, not who sells. When positions are liquidated the perpetual falls below spot: Binance publishes that gap (premium index, 1-minute candles, every USD-M coin since 2020). Until now it was only used as a slow filter (`oc_premexpo`,
`oc_fundclock`), never in the minutes before a fill.
Change against SEQ, one only: two more channels on the same 96 steps, premium close of the coin and of BTC divided by the coin's 4h sigma, times 10 (mean of each five-minute step), clipped to +-20, 0 where missing. Same fills (175,703, 77 coins), 15 summary values, network, epochs, embargo, anchors, cut points, size rule x0.5 / x1 / x1.5.
Trained twice: PREM1 (seeds 0-4) against SEQ, PREM2 (seeds 5-9) against SEQ2; K12S settings, realistic execution, 5 paired draws.
Rule, selection years: mean of the two trainings minus mean of SEQ and SEQ2 >= 0.17 %/month (the spread seen between trainings), each of the two above its partner, the mean gain positive in >= 3 of 4 years, mean worst year not lower, mean yearly DD not higher by more than 0.5. Then the most recent year as a veto (mean gain > 0) and the 75 unseen days with a
frozen model. A pass needs a live feed of the premium index before the bot can use it. No other row.

## Result: CLOSED
Data: 4,525 monthly files, 72 alts, 0.1 % missing; 60 random fills rebuilt from values strictly before the fill differ by at most 0.001.
| row | %/month | 2021 / 22 / 23 / 24 | worst year | yearly / full DD | rank correlation |
|---|---|---|---|---|---|
| SEQ / SEQ2 | 4.162 / 3.991, mean 4.077 | 1.72 2.57 3.59 8.56 | 1.72 | 16.0 / 15.2 | 0.16 0.37 0.35 0.35 / 0.13 0.40 0.38 0.35 |
| PREM1 / PREM2 | 4.135 / 4.033, mean 4.084 | 1.76 2.46 3.74 8.51 | 1.76 | 15.5 / 15.4 | 0.17 0.39 0.36 0.36 / 0.21 0.39 0.31 0.34 |
Mean gain +0.007 %/month (the rule asked for 0.17); PREM1 is below SEQ. The premium does carry a sign of forced selling (before September 2021 the fills with the lowest premium earned 0.38 sigma, the highest 0.18), but price, range and volume of the same minutes already tell it. The most recent year is not opened. No live feed is built.
