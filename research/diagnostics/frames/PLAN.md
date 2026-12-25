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

## Third and last row, JOINT (registered 2026-12-25 11:50 VN, while f480 and f120 are still training and before any of their results was seen)
One network on the fills of all three frames together (120, 240, 480: about 522,000 fills, three times the data), with the bar length log2(B / 240) as a 16th summary value. Same network, embargo, anchors, weights (one coin-hour counts once, across frames too) and two groups of three seeds; 4 passes instead of 8, so that the number of steps grows by half and not threefold.
Runs on the second Kaggle account, which has one free GPU session (the owner asked for the free account to be used; the owner's own sessions there are not touched).
Judged per frame by the same gate (majors, selection years, both trainings). For the 240-minute fills also the rank correlation next to the network in use: JOINT replaces it only through a portfolio run of its own, never on single fills.
With three rows and three frames there are five gates; one pass at t just above 3 is weak evidence and will be called that.
