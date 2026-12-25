# Made for Bybit 1: leave when the other exchange has already reached the target (registered 2026-12-25 about 10:55 VN, before any run)
`venue`: a dip's take-profit is sometimes traded through on Binance and missed by a hair on Bybit; the price turns and the trade ends in a stop. A bot sees both exchanges.
Rule X, one version: the Bybit take-profit limit stays as it is. If, in a minute after the fill, Binance trades 2 bps beyond the same level (the Bybit target times Binance open / Bybit open of the bar) and the Bybit order is still open at that minute's close, the limit is moved to the market and the position leaves in the next minute: taker 0.055 %, price half-way to that
minute's low. Nothing else changes; entries, stops and the trend part are untouched.
Honest note: the idea comes from looking at the fills of the selection years, so a pass there is expected and proves little. The test is the most recent year and the 75 unseen days, which nobody has looked at for this.
Rows (rawnets settings, 5 paired draws): SEQX and SEQ2X against SEQ and SEQ2 (K12S), G2SX against G2S.
Rule: selection years: mean gain of the two K12S pairs >= 0.10 %/month, t >= 3 in both, >= 3 of 4 years, worst year not lower, yearly DD not higher by more than 0.5. Then the most recent year: mean gain > 0 with t >= 2; and the 75 unseen days: not worse than without X. All three -> the paper bot gets it.

## Result: CLOSED on the selection years
| pair | without X | with X | gain by year | t |
|---|---|---|---|---|
| SEQ | 4.162, worst 1.78, DD 15.7 | 4.052, 1.72, 15.2 | -0.06 -0.14 -0.06 -0.18 | -6.6 |
| SEQ2 | 3.991, 1.66, 16.3 | 3.945, 1.59, 15.9 | -0.06 -0.12 +0.12 -0.13 | -3.7 |
| G2S | 4.742, 2.07, 19.3 | 4.598, 1.96, 18.7 | -0.11 -0.15 -0.10 -0.23 | -5.7 |
The rule fires on 5.7 % of the fills, four times as often as the harmful misses it was made for (1.4 %): most of the time the Bybit limit fills by itself a few minutes later, at the better price and the maker fee. The idea looked good on the fills it came from because those had been picked by their ending. The most recent year is not opened.
