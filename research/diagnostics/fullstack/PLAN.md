# The whole system under realistic execution: trend + dips + networks + quarterly carry (registered 2026-12-25 about 01:55 VN, before the run)
Nothing is chosen here. The quarterly cash-and-carry (buy spot, short the dated future when the annualised basis is >= 4 %, hold to delivery; 33 frozen trades 2021-2025, fees included) was audited in October and runs on paper; its overlay method is `oc_levfrontier` (f 0.25 of the equity per pair, one account, compounding).
It has never been added to the networks. Rows: G2, K12C, K12S, G2S from the realistic runs (`realcombo`, `rawnets`; Bybit prices, bot delay, slipping stops, 2 bps beyond), each without and with carry; mean over the five noise draws.
Reported: %/month per year, five-year figure, worst year, yearly and full-path DD, and from the block bootstrap of daily returns the chance of a losing year, of a DD above 20 % and of >= 5 %/month within a year.
Known limits: the carry legs are priced on Binance futures and spot at gate fees without extra slippage; 57 % of its profit came from 2021 and 2023, when the basis was high; the current basis is 4-5 % a year.

## Result (realistic execution, mean of five draws)
| row | 2021 / 22 / 23 / 24 | selection years | most recent year | five years | yearly / full DD | bootstrap, one year: median, P(>= 5 %/month), P(DD > 20 %), P(loss) |
|---|---|---|---|---|---|---|
| G2 | 1.70 1.68 3.30 9.72 | 4.05 | 3.84 | 4.01 | 20.2 / 21.9 | 4.0, 36 %, 21 %, 3.2 % |
| G2 + carry | 1.89 1.75 3.86 10.00 | 4.32 | 3.89 | 4.24 | 19.7 / 21.4 | 4.3, 39 %, 19 %, 2.4 % |
| K12S | 1.78 2.70 3.65 8.54 | 4.14 | 3.84 | 4.08 | 15.5 / 15.1 | 4.1, 35 %, 10 %, 2.0 % |
| **K12S + carry** | 1.98 2.77 4.21 8.82 | 4.41 | 3.89 | 4.31 | 15.3 / **14.8** | 4.3, 39 %, 8 %, 1.3 % |
| G2S | 2.05 2.89 3.79 10.31 | 4.71 | 3.96 | 4.56 | 19.2 / 17.5 | 4.6, 44 %, 17 %, 1.9 % |
| **G2S + carry** | 2.24 2.96 4.34 10.59 | **4.98** | 4.01 | 4.79 | 19.1 / 17.3 | 4.8, 47 %, 15 %, 1.4 % |
G2S + carry reaches 5 %/month on the selection years to the rounding, with no losing year and DD under 20 %. The gate also asks for 5 % in the most recent year: 4.01, not met. The mean is carried by 2024 (10.6 %/month); three of five years are between 2.2 and 4.4. The bootstrap repeats the past, it knows nothing of the edge fading: the dips'
size was looked at several times and the 75 unseen days lost money (G2S -9.2 %, K12S -2.9 %, without carry), so the real chances are lower than the table's.

## Correction 2026-12-25, 03:25 VN: mean of two trainings of the crash network (seeds 0-4 and 5-9)
| row | 2021 / 22 / 23 / 24 | selection years | most recent year | five years | yearly / full DD | P(>= 5 %/month), P(DD > 20 %), P(loss) in a year |
|---|---|---|---|---|---|---|
| K12S + carry | 1.91 2.63 4.14 8.80 | 4.34 | 3.88 | 4.25 | 15.6 / 15.0 | 38 %, 8 %, 1.5 % |
| G2S + carry | 2.13 2.75 4.31 10.59 | 4.89 | 4.01 | 4.72 | 19.3 / 17.7 | 46 %, 17 %, 1.6 % |
These replace the table above (4.41 and 4.98 on the selection years came from one set of seeds). G2S + carry is just below 5 %/month on the selection years, not at it.
