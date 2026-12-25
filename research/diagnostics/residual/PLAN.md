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

## Result of the screen
| measure | IC by year | t | residual, low / high fifth | |
|---|---|---|---|---|
| 16 dvol (level) | +0.11 +0.11 +0.05 +0.10 | +3.4 | -0.14 / +0.10 | **PASS** |
| 5 retail | -0.15 -0.05 -0.08 -0.02 | -3.3 | +0.06 / +0.04 | fail (no difference in money) |
| 15 dvol24 | +0.14 +0.06 +0.10 0.00 | +2.8 | -0.08 / -0.04 | fail |
| 8 bigshare60 | -0.04 -0.07 -0.05 -0.04 | -2.5 | -0.05 / -0.01 | fail |
| 13 biddrop, 12 imb1, 14 imb5 | from 2023 | -2.3 -2.0 -1.5 | | fail |
| the other ten: open interest, order size, spot, OKX, margin longs | signs change | below 1.5 | | fail |

## Training with DVOL (written before the training)
DVOL describes the whole market, so every coin can carry it, not only the majors as the plan assumed. One change against SEQ: two more summary values, log(DVOL / 70) by its availability stamp and a flag (0 and 0 before 2021-03-24). DV1 (seeds 0-4) against SEQ, DV2 (seeds 5-9) against SEQ2, rule of `premnet`: mean gain >= 0.17 %/month, each above its partner,
>= 3 of 4 years, worst year not lower, yearly DD not higher by more than 0.5; then the most recent year and the 75 unseen days.

## DVOL in the network: CLOSED
| row | %/month | 2021 / 22 / 23 / 24 | yearly / full DD | rank correlation |
|---|---|---|---|---|
| SEQ / SEQ2, mean 4.077 | 4.162 / 3.991 | 1.72 2.57 3.59 8.56 | 16.0 / 15.2 | 0.16 0.37 0.35 0.35 / 0.13 0.40 0.38 0.35 |
| DV1 / DV2, mean 4.004 | 3.957 / 4.051 | 1.66 2.61 3.45 8.43 | 15.7 / 14.9 | 0.22 0.36 0.34 0.30 / 0.18 0.32 0.35 0.31 |
Gain -0.07 (the rule asked for +0.17). The level of DVOL moves slowly: its link with the residual rests on a few long stretches, so counting days as independent flattered its t. A slow input also lets the network remember periods instead of crashes: rank correlation fell in 2022 and 2024.
So none of the 17 measures helps: for the dips the store holds nothing more. What is left for them is the live record of liquidations and book depth, and new prices.
For the next screen of slow measures: cluster by month, not by day.
