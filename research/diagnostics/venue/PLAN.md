# Which exchange? The same system on Binance and on Bybit under the same difficulties (registered 2026-12-25 about 10:40 VN, before the runs)
`realalloc` parts: moving G2 from Binance to Bybit prices cost 0.58 %/month, more than any model change of the last two days earned; late orders, slipping stops and harder fills cost less. Never asked since: is that the exchange, or the fact that everything was developed on Binance prices?
Runs: K12C, K12S (both trainings) and G2S; `rawnets/run.py` unchanged (orders from minute 5, dips from 16, stop slip 0.5, 2 bps beyond the limit, gate fees) with the 1m candles of Binance in place of Bybit's; 5 paired draws, selection years and most recent year (opened already for all of these rows).
Reported: difference Binance minus Bybit per year and row, DD; then on single dip fills of the majors: share filled on one venue only, result of the fills both have, distance of the lows.
Reading, fixed now: "the exchange matters" if the mean difference over K12S and G2S is >= 0.30 %/month on the selection years, has the same sign in >= 3 of 4 years and in the most recent year. Then the owner is told, with the known side facts (fees, minimum order sizes); no change of the paper bot, no account action. If the difference sits in fills that
one venue alone has, the live bot cannot fix it; if it sits in price levels (basis between the venues at the bar's open), it can, and that becomes the next registered step.

## Result (written 2026-12-25 about 10:50 VN). The owner trades on Bybit and wants the system made for Bybit: no other exchange is proposed from here on
| selection years, %/month | Binance candles | Bybit candles | difference, by year |
|---|---|---|---|
| K12C | 4.166 | 3.777 | +0.21 +0.49 +0.87 -0.03 |
| K12S, two trainings | 4.544 / 4.385 | 4.162 / 3.991 | +0.16 +0.49 +0.85 +0.04 |
| G2S | 5.176 | 4.742 | +0.17 +0.65 +0.87 +0.03 |
The gap is 0.38-0.43 %/month, all of it before 2024-09. On single fills: 16,468 are filled on both venues (+0.085 sigma on Binance, +0.069 on Bybit), 717 on Binance only, 495 on Bybit only (both about +0.83: the price turned right at the bid). Among the shared fills only 3 % leave differently, and they carry 90 % of the difference: the take-profit is touched on
Binance and missed by a little on Bybit, then the trade ends in a stop (48 against 22 the other way) or in the time exit.

## Most recent year (2025-09-24 .. 2026-09-23)
Binance against Bybit candles: K12C 3.89 / 3.65, K12S 3.94 / 3.84 and 3.95 / 3.83 (two trainings), G2S 3.98 / 3.96. The written test for "the exchange matters" holds (>= 0.30 on the selection years, same sign), but the size does not last: +0.03 in 2024-25, +0.02 to +0.12 in the most recent year for the systems with the crash network.
The two markets now move together to the minute. Trading on Bybit costs next to nothing today; the lower figures quoted since `realalloc` stay the right ones, they already are Bybit figures.
