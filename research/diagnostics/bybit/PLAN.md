# Made for Bybit 1: leave when the other exchange has already reached the target (registered 2026-12-25 about 10:55 VN, before any run)
`venue`: a dip's take-profit is sometimes traded through on Binance and missed by a hair on Bybit; the price turns and the trade ends in a stop. A bot sees both exchanges.
Rule X, one version: the Bybit take-profit limit stays as it is. If, in a minute after the fill, Binance trades 2 bps beyond the same level (the Bybit target times Binance open / Bybit open of the bar) and the Bybit order is still open at that minute's close, the limit is moved to the market and the position leaves in the next minute: taker 0.055 %, price half-way to that
minute's low. Nothing else changes; entries, stops and the trend part are untouched.
Honest note: the idea comes from looking at the fills of the selection years, so a pass there is expected and proves little. The test is the most recent year and the 75 unseen days, which nobody has looked at for this.
Rows (rawnets settings, 5 paired draws): SEQX and SEQ2X against SEQ and SEQ2 (K12S), G2SX against G2S.
Rule: selection years: mean gain of the two K12S pairs >= 0.10 %/month, t >= 3 in both, >= 3 of 4 years, worst year not lower, yearly DD not higher by more than 0.5. Then the most recent year: mean gain > 0 with t >= 2; and the 75 unseen days: not worse than without X. All three -> the paper bot gets it.
