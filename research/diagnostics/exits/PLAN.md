# When should a trend position be left early? (owner's idea, registered 2026-12-25 12:20 VN, before any number)
Owner: almost every trade, even a blind one, is in profit at some time; if the market turns against the open positions, leave early with a small loss or a small profit, but not so often that small wobbles eat the return.
Already closed: break-even stops, partial take-profit, networks for the dips' take-profit and holding time, agents that cut losers (they cut on price alone and too often), tightening when the forecast has gone. Not measured so far: what a position still earns, given the state it is in.
Step 0, measuring only, selection years 2021-09-24 .. 2025-09-23, Bybit, K12S's trend part on four clocks without noise:
a) best and worst point reached by every trend position, next to blind positions (same coins, same holding times, random start and side); and what a small fixed take-profit makes of blind entries.
b) for every 4 h bar a position is open: the return from this open to the position's real end, in daily sigma, by: profit now (sigma), share of the best profit given back, forecast (same side strong / weakened / gone), move of the other majors against the position over the last day, BTC's last 4 h bar against it.
A state is a candidate for an exit rule only if the remaining return is below -0.10 sigma, t <= -2 over position-clustered errors, and negative in >= 3 of 4 years. With 12-15 states looked at, one of them passes by luck now and then: the rule built from it must then win in the full engine.

## Step 0: result (4,015 trend positions, four clocks, median 44 h; daily sigma)
- In profit at some time by 0.1 / 0.5 / 1 sigma: trend 85 / 63 / 46 %, blind 90 / 61 / 41 %. Of the losing trend positions 48 % had been up 0.5. The owner is right about the fact.
- It is not a source of profit by itself: blind entries with a take-profit of 0.15 / 0.3 / 0.6 sigma win 86 / 76 / 65 % of the time and lose 0.03 sigma each after fees; the rare large losses pay for the many small wins.
- What a position still earns (all bars +0.149, t 2.0): other majors against it by > 0.5 sigma in a day +0.17, by > 1 +0.18, against it and in small profit +0.28, against it and at a loss +0.09; was up 0.5 and is now at a loss +0.32 (t 2.7); profit above 1.5 +0.49. Price moving against a trend position is no reason to leave.
- One candidate in 24 states: the forecast still points the same way but asks for less than half the position held: -0.24, t -2.2, years +0.51 -0.31 -0.32 -0.22 (888 bars, 403 positions). About one in 24 is what luck gives.

## Step 1: engine rows (registered 2026-12-25 12:25 VN, before any run)
All on K12S (SEQ), Bybit, bot delay, 5 paired draws, selection years. An early exit is the engine's normal closing limit order; after it no new position on the same side of that coin for 6 bars (one day), so that it cannot churn.
- W: leave when the forecast asks for less than half the position held.
- V: the same state, but cut the position to what the forecast asks for at once, instead of waiting for the once-a-day adjustment.
- M: the owner's rule with a brake: leave when the other majors have moved against the position by more than 1 daily sigma within a day and the position is at a loss or in a profit below 0.5 sigma.
Pass: gain >= 0.10 %/month, t >= 3, better in >= 3 of 4 years, worst year not lower, yearly DD not more than 0.5 higher. A passing row is repeated on the second training (SEQ2) and then meets the most recent year once.

## Step 1: result, all closed
| row | %/month | gain by year 2021 .. 2024 | gain, t | worst year | early exits per clock |
|---|---|---|---|---|---|
| K12S | 4.16 | | | 1.78 | |
| W leave when the forecast has halved | 4.18 | -0.02 -0.21 0.00 +0.31 | +0.02, 0.8 | 1.76 | about 115 |
| V cut to the forecast at once | 4.16 | -0.02 -0.12 0.00 +0.14 | 0.00, 0.0 | 1.76 | about 120 |
| M the owner's rule, market turned by > 1 sigma | 3.88 | -0.67 -0.55 +0.24 -0.12 | **-0.28, -7.3** | 1.11 | about 710 |
Leaving because the market has turned costs most in the weak years: there the turns are wobbles and the position comes back. The most recent year is not opened.
