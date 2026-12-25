# Bids that follow the price instead of a fixed ladder (registered 2026-12-25 14:00 VN, before any number)
Reopened direction 3 and 4 (`docs/REOPENED_DIRECTIONS.md`). Today's dip bids stand at 2.5 to 5 sigma below the 4 h open, a place chosen by hand; a crash network only sets their size. A bot can renew its bids every few minutes, so the bids could instead stand a certain distance below the price of now, chosen by a network together with target and stop.
Step 0, base rates, no training: majors, Bybit 1m candles, 2021-09-24 .. 2025-09-23. Every 15 minutes a bid is placed d x sigma (sigma of 4 h returns, 60 days, known at the last 4 h open) below the last close, d = 1, 1.5, 2, 2.5, 3, 4; it works from the second minute after placing and lives for the 15 minutes. Fill 2 bps beyond.
Outcome for each fill: target 0.5 / 1 / 1.5 sigma above the fill (2 bps beyond, maker), stop 4 sigma on 5-minute closes sold half-way to the next minute's low, 8 sigma backstop, sold at market after 4 h; gate fees, funding. While a bid of the same depth is filled and open on a coin no second one is counted.
Reported per depth and target: fills, days, mean net result in sigma and bps by year, t over days.
To training only if some depth has a mean of at least +0.05 sigma at target 1 with 2021 and 2022 together not below zero, and at least 500 fills a year over the majors (otherwise a network has nothing to choose from).

## Step 0: result (Bybit, target 1 sigma)
| distance below the last close | fills a year | win | mean, sigma | t | 2021 / 22 / 23 / 24 |
|---|---|---|---|---|---|
| 1.0 | 1,243 | 67 % | -0.010 | -0.3 | -0.11 -0.05 +0.04 +0.07 |
| 1.5 | 499 | 73 % | +0.010 | +0.2 | -0.08 -0.02 -0.02 +0.22 |
| 2.0 | 258 | 78 % | +0.061 | +0.6 | +0.02 +0.06 -0.14 +0.45 |
| 2.5 | 145 | 83 % | +0.116 | +0.9 | -0.07 +0.18 -0.11 +0.69 |
| 3.0 | 91 | 86 % | +0.151 | +1.1 | -0.06 +0.19 -0.02 +0.92 |
The condition for training FAILS: the depths with a positive mean have too few fills.
Amendment, open and before any training (14:00 VN): the owner asked today that no direction be dropped on a test without a learned model, and the second Kaggle account is idle. So the network is trained all the same; the condition above was only meant to save GPU time and is no evidence. The gate below is not softer than for the other networks.
## BIDNET (registered now)
Fills of bids renewed every 15 minutes at 1, 1.5, 2 and 3 sigma below the last close, 77 coins, Binance candles 2020-2026; inputs as the crash network (the 4 hours before the fill in 96 steps of the coin and of BTC, 15 summary values, distance among them). One network with three outputs: the result with target 0.5, 1 and 1.5 sigma. Two trainings of three seeds, embargo and anchors as before (`newbids/twin.py`).
A fill is taken when the best of its three forecasts is above +0.10 sigma, with that target. Gate, majors, selection years, both trainings: chosen fills positive in all four years, t >= 3 over days, >= 100 a year, better than the rest every year, 2021 and 2022 together >= +0.10 sigma.
Pass -> the portfolio script of `frames` with the 4 h control.

## Result (15:00 VN): the gate fails, narrowly on t
Chosen fills, training 1 / 2: +0.10 +0.08 +0.07 +0.25 / +0.07 +0.17 +0.09 +0.18 sigma by year, all +0.11 / +0.12, t 2.4 / 2.4 over about 790 days (3 needed), 2021 and 2022 together +0.09 / +0.12 (0.10 needed). Positive in every year in both trainings, about 1,400 fills a year, but too weak to tell from luck; rank correlation 0.08 to 0.29.
Not adopted. What was tested: this network, 4 depths, 3 targets, one stop, 4 hours of holding.
