# What does the crash network get wrong, and does any other data source know? (registered 2026-12-25 about 09:30 VN, before any number was computed)
`premnet` cost two hours to show that one source adds nothing. This screen asks the same of every other minute-level source in the store at once, without training: 17 fixed measures against the part of the result that the network does not explain.
Residual: majors' ladder fills 2021-09-24 .. 2025-09-23 (17,185); within each year the net result (sigma, clipped to +-6) minus its straight-line fit on the mean forecast of SEQ and SEQ2.
Measures, all known before the fill minute E (open interest and ratios: stamp <= E - 5 min; margin longs <= E - 2 h; DVOL by its availability stamp):
- open interest (Binance, 5 min, from 2021-12): 1 oi15, 2 oi60, 3 oi240 = log change over 15 / 60 / 240 minutes; 4 top60 = change of the top traders' long/short position ratio over 60; 5 retail = accounts' long/short ratio over its 1-day mean
- perp orders by size (Binance, 1 min): 6 big15 = net buying by orders >= 100k USD over 15 min / all volume; 7 small15 = same for orders < 10k; 8 bigshare60 = their share of the last hour's volume
- spot (Binance): 9 spotnet15 = net taker buying over 15 min / volume; 10 spotshare60 = log spot / perp volume of the last hour minus its 1-day mean
- OKX perp: 11 okxnet15
- order book (Binance, from 2023): 12 imb1 = log bid / ask size within 1 %; 13 biddrop = log bid size within 1 % over its 1-day mean; 14 imb5 = as 12 within 5 %
- options and margin: 15 dvol24 = DVOL change over 24 h; 16 dvol = its level; 17 bfx24 = change of Bitfinex margin longs of the coin over 24 h (no BNB)
Test: rank of the measure inside coin and year against the rank of the residual inside the year; t with UTC days as clusters. A source passes if |t| >= 3.0 (17 tests), the sign is the same in at least 3 of 4 years (all three for the order book), and the residual differs by >= 0.15 sigma between the top and bottom fifth.
A pass is trained as extra input of the network (majors carry it, alts carry zero and a flag), twice, under the rule of `premnet`. No pass: the store holds nothing more for the dips, and only the live liquidation / book data are left to wait for.
