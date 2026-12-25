# The dip ladder on other time frames (registered 2026-12-25 about 11:55 VN, before any number)
The ladder works on 4 h bars. Shorter bars give more events, also in quiet markets where the weak years are; longer bars give larger rebounds. As fixed rules an hourly ladder (v229) and a daily one (`oc_dipdaily`) were closed; no network ever chose among their fills.
Base rates first, no training: majors, Bybit 1m candles, 2021-09-24 .. 2025-09-23, bars of 60, 120, 240 (today's), 480 and 1440 minutes, every start hour of the bar (hour offsets 0 .. bar - 1), sigma = 60 days of bar returns, rungs 2.5 / 3 / 3.5 / 4 / 5, bids from 1/15 of the bar on (minute 16 of 240), take-profit 1 sigma, stop 4 sigma on 5-minute closes, 8-sigma backstop,
otherwise sold at the bar's end; 2 bps beyond the limit, gate fees, 1 bp funding when 00 / 08 / 16 UTC is crossed.
Reported per frame and year: fills, days with fills, mean net result in sigma and in bps, t over days.
A frame other than 240 goes to training only if its mean net result in sigma over the four years is >= 0 and its worst year is not below that of the 240-minute ladder by more than 0.05 sigma (the network lifted its chosen fills by 0.1-0.3 sigma so far, it cannot rescue a deep loss). If several, the one with the most days with fills.

## Base rates (Bybit, majors, every start hour)
| bar | fills, days | mean, sigma (bps) | t | 2021 / 22 / 23 / 24, sigma |
|---|---|---|---|---|
| 60 | 15,347, 939 | -0.053 (-8.1) | -1.3 | -0.09 -0.12 0.00 -0.02 |
| 120 | 16,308, 822 | +0.029 (-0.5) | +0.7 | -0.02 -0.05 +0.02 +0.17 |
| 240 (today) | 17,018, 667 | +0.092 (+10.6) | +1.6 | -0.02 -0.01 +0.08 +0.33 |
| 480 | 17,086, 477 | **+0.177 (+35.4)** | +2.6 | **+0.08 +0.08 +0.19 +0.39** |
| 1440 | 16,625, 286 | +0.275 (+107.7) | +2.9 | +0.33 -0.12 +0.43 +0.36 |
120 and 480 pass; 1440 fails on its worst year, 60 on its mean. The rule names 120 (more days). Amendment before any training: there are two GPU accounts, so 480 is trained as well; it is the frame with the better numbers and leaving it out because of a tie-break written for one account would be foolish. Both are judged alone, by the same gate.

## Training (registered before the data build)
`newbids/twin.py` unchanged (SEQ's network, two independent groups of three seeds, 77 coins, same embargo and anchors) on the fills of the 120- and the 480-minute ladder: Binance candles, inputs as `rawnets/data_crash.py` with every bar constant scaled to the bar (sigma 60 days, its median 180 days, trend 7 days, moves per minute in units of sigma / sqrt(bar)).
Clocks: majors every start hour; alts hour 0 (120) and hours 0 2 4 6 (480). The builder run at 240 must reproduce `crash.npz`.
Gate per frame, for each of the two trainings, majors, selection years: chosen fills (forecast above +0.10 sigma) positive in all four years, t >= 3 over days, >= 100 a year, better than the rest every year; and, new, the mean of the chosen fills in 2021 and 2022 together >= +0.10 sigma (the weak years are the point).
Pass -> a portfolio test on Bybit next to and in place of the 4 h ladder, registered separately, with the most recent year closed until then.

## Third and last row, JOINT (registered 2026-12-25 11:42 VN, while f480 and f120 are still training and before any of their results was seen)
One network on the fills of all three frames together (120, 240, 480: about 522,000 fills, three times the data), with the bar length log2(B / 240) as a 16th summary value. Same network, embargo, anchors, weights (one coin-hour counts once, across frames too) and two groups of three seeds; 4 passes instead of 8, so that the number of steps grows by half and not threefold.
Runs on the second Kaggle account, which has one free GPU session (the owner asked for the free account to be used; the owner's own sessions there are not touched).
Judged per frame by the same gate (majors, selection years, both trainings). For the 240-minute fills also the rank correlation next to the network in use: JOINT replaces it only through a portfolio run of its own, never on single fills.
With three rows and three frames there are five gates; one pass at t just above 3 is weak evidence and will be called that.

## Result on single fills (majors, selection years, Binance fills)
| network | chosen fills, mean by year 2021 .. 2024 | all, t over days | 2021 + 2022 | gate |
|---|---|---|---|---|
| 480, training 1 / 2 | +0.13 +0.27 +0.24 +0.43 / +0.13 +0.33 +0.22 +0.44 | +0.26, 4.3 / +0.27, 4.6 | +0.19 / +0.22 | **PASS / PASS** |
| 120, training 1 / 2 | +0.03 +0.03 +0.09 +0.25 / +0.03 +0.05 +0.13 +0.21 | +0.09, 2.1 / +0.11, 2.6 | +0.03 / +0.04 | fail / fail |
Rank correlation 480: 0.19 0.42 0.34 0.40. It chooses about 80 % of the fills: most of the result is the better base rate of the frame, the network removes the bad fifth.

## Portfolio test of the 8 h ladder (registered 2026-12-25 12:35 VN, before any run)
Sleeve S8 on Bybit 1m candles: majors, eight start hours with 1/8 of the equity each, bids from minute 32, only fills whose forecast is above +0.10 (a Bybit fill without a forecast is skipped), take-profit 1 sigma (2 bps beyond), stop 4 sigma on 5-minute closes sold half-way to the next minute's low, 8-sigma backstop, else sold at the bar's end; gate fees and funding.
Size: notional x sigma equal for every fill, times 1 / (1 + other majors down by 2.5 sigma) as in the bot, at most 0.312 open risk and 2.0 gross per clock; the unit is set so that the mean risk per fill equals that of K12C's dips on its clocks (from weights, not from results).
Added hour by hour to K12S on the whole account (as `pairadd`, losses marked on minute lows and assumed to coincide inside the hour). Rows: A50 and A100 = half and full unit. Training 1 with SEQ, training 2 with SEQ2, 5 draws.
Control C50 / C100: the 4 h ladder with its own network, same machinery and unit: more of what we have. An 8 h sleeve that does no better than that is only more risk.
Pass (mean of the two trainings and the same sign in both): gain >= 0.25 %/month, better in >= 3 of 4 years, worst year higher, yearly DD at most 1 point higher, full DD <= 18, and a gain larger than the control's at the same size with a DD not higher. Of two passing rows the one with the higher worst year.
Then, once: the most recent year: S8 alone > 0, gain > 0, DD not more than 1 point higher.

## Portfolio test: FAILS, the 8 h sleeve is closed as an addition
| row (mean of the two trainings) | %/month | gain | years | yearly DD |
|---|---|---|---|---|
| K12S (this script's metric) | 4.25 | | 1.72 2.66 4.24 8.51 | 15.1 |
| A50 / A100, 8 h | 4.65 / 5.03 | +0.40 / +0.78 | A50: 1.74 2.94 4.69 9.39 | 19.0 / 23.3 |
| C50 / C100, 4 h control | 4.81 / 5.35 | +0.56 / +1.09 | C50: 1.81 2.96 4.95 9.69 | 18.4 / 22.2 |
The drawdown rises by 3.9 points at half size (1 allowed) and the control earns more at a lower one. The frame's better base rate per fill does not survive the portfolio: its 8 clocks buy the same crashes, held twice as long (alone 0.05 0.54 0.89 1.61 %/month at full unit). The most recent year is not opened. JOINT is still training; its gates stay as registered.

## JOINT on single fills (13:22 VN)
Gates: 480 PASS / PASS (+0.25 / +0.23 sigma, t 4.1 / 3.7), 240 fail (t 2.8 / 2.4), 120 fail (t 2.3 / 2.1). As an extra 8 h sleeve it is no better than f480 (+0.26 / +0.27), whose portfolio failed: no second portfolio run for that.
Rank correlation on the 4 h fills, network in use (two trainings) -> JOINT (two trainings): 2021 0.16 0.13 -> 0.23 0.20; 2022 0.37 0.40 -> 0.37 0.38; 2023 0.35 0.38 -> 0.37 0.36; 2024 0.35 0.35 -> 0.41 0.37.
## JOINT in place of the crash network (registered 13:22 VN, before any run)
Sizes x0.5 / x1 / x1.5 as today. The network in use takes its cut points from its training forecasts, JOINT did not store them. So: cut points = 20 % and 80 % quantile of the same network's forecasts for 4 h fills of this anchor before the bar (at least 300; until then the size stays x1). No outcome enters.
Rows on K12S's frame (Bybit, 5 paired draws, selection years): J1 J2 = the two JOINT trainings; Q1 Q2 = the two networks in use with these same cut points (control for the cutting rule).
Pass: mean(J1, J2) - mean(SEQ, SEQ2) >= 0.17 %/month (the difference two trainings of one network show), both J rows above that mean, also above mean(Q1, Q2) by >= 0.10, better in >= 3 of 4 years, worst year not lower, yearly DD not more than 0.5 higher. Then the most recent year once as a veto.

## JOINT in place of the crash network: NOT ADOPTED (13:32 VN)
| row | %/month | worst | yearly DD | years |
|---|---|---|---|---|
| in use, two trainings | 4.16 / 3.99 | 1.78 / 1.66 | 15.7 / 16.4 | 1.72 2.57 3.59 8.56 |
| J1 / J2 | 4.17 / 4.13 | 1.78 / 1.80 | 16.6 / 16.5 | 1.79 2.50 3.46 9.01 |
| Q1 / Q2, in use with causal cuts | 4.28 / 4.07 | 1.75 / 1.73 | 15.5 / 16.5 | 1.74 2.61 3.67 8.83 |
J - in use +0.08 (0.17 needed), J - Q -0.03. The better rank correlation in 2021 does not reach the account. The crash network stays.
