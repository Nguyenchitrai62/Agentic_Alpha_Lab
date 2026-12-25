# Which hand-written management rules earn their place? Judged on coins that never chose them (registered 2026-12-25 15:55 VN, before any run)
Every rule for handling a trend position was picked on BTC ETH SOL BNB XRP in 2021-2025. A management rule does not depend on the coin, so about 50 other coins are a large sample these rules have never seen. Coins outside the majors are used for judging only, nothing is traded there.
Signal: the walk-forward teacher signal of `trader` (quarterly fits, 2020-10 on), sized as the trend part sizes its own (v94.weights_ls: by volatility, gross 1 over five coins), longs halved while BTC is below its 200-day mean. The same signal for every variant, so only the rule differs.
Coins: every alt of the 77 with candles from 2020-10-01 to 2026-09-20, in alphabetical groups of five (one account each), clocks 0 and 2. Engine as for the majors: Binance 1m candles, orders from minute 5, 2 bps beyond the limit, stops half-way to the minute's low, gate fees and funding; no dips.
Variants, one change each against the rules in use (R0):
| | in use | variant |
|---|---|---|
| F20 | size changed once a day, gap above max(3 %, 40 %) | any gap above 20 %, every bar |
| BE | stop moved to the entry after +2 daily sigma | never moved |
| SL6 | stop 4 daily sigma away | 6 |
| TP0 | take-profit at 8 daily sigma | none |
| K0 | entry order 0.25 sigma (4 h) better than the price | 10 bps better |
| GV | whole account cut between 10 and 20 % drawdown | never cut |
Periods: judged 2021-01-01 .. 2025-09-23; 2025-09-24 .. 2026-09-20 only confirms.
A variant beats the rule in use if: mean gain in monthly return over the groups > 0 with t >= 3 (months as clusters, all groups and clocks of a month together), better in >= 4 of 5 calendar years, mean yearly drawdown of the groups not more than 1 point higher, and the same sign in the confirming year. Six are tried, hence t >= 3.
What follows: F20 passes -> it enters a paper bot next to K12S although it missed the 75-day check by 0.7 points, because this sample is far larger; F20 fails -> it is dropped for good. Any other passing variant -> one run on the majors (selection years, most recent year, 75 days), and it must not lose there. A rule that no variant beats stays.

## Round 1: result (16:04 VN; 35 coins qualify, 7 groups, 14 accounts)
| variant | gain, %/month (rule in use 0.76) | t | years 2021 .. 25 | confirming year | accounts better | yearly DD (18.0) |
|---|---|---|---|---|---|---|
| F20 | -0.05 | -0.8 | +0.05 -0.07 -0.15 -0.09 +0.08 | +0.06 | 43 % | 18.4 |
| BE never moved | +0.04 | 0.7 | -0.10 +0.04 +0.16 +0.14 -0.06 | +0.20 | 64 % | 18.3 |
| SL6 | +0.08 | 1.8 | -0.04 +0.14 +0.16 +0.12 -0.04 | +0.07 | 71 % | 18.0 |
| TP0 no take-profit | -0.01 | -0.3 | | -0.15 | 36 % | 18.0 |
| K0 entry at 10 bps | **-0.27** | -2.6 | -0.69 -0.30 -0.24 -0.06 +0.08 | -0.31 | 7 % | 18.6 |
| GV no governor | 0.00 | 0.0 | +0.13 +0.67 -0.60 +0.31 -0.79 | +0.29 | 50 % | 21.3 |
No variant passes. **F20 is dropped for good**: the +0.36 / +0.39 on the majors is not a property of the rule. The rules in use stay. The one rule that clearly earns its place is waiting for a better entry price.
## Round 2, the last on this sample (registered 16:06 VN, before its run)
Since a shallower entry costs, a deeper one may pay (v315 used 0.75 sigma, three bars, in MANUAL only): K50 and K75 = entry order 0.5 / 0.75 sigma (4 h) better than the price, resting 3 bars. LO = the two loosenings together (stop never moved to the entry, stop at 6 daily sigma, take-profit unchanged at 8). Same rule for passing; nine variants in all have then been looked at, so t >= 3 stays necessary.

## Round 2: result (16:09 VN)
| variant | gain | t | years 2021 .. 25 | confirming year | accounts better | yearly DD |
|---|---|---|---|---|---|---|
| K50 / K75 deeper entry | -0.09 / -0.07 | -1.2 / -0.6 | | -0.05 / +0.05 | 43 / 43 % | 18.3 / 18.1 |
| **LO** no break-even, stop at 6 | **+0.23** | **3.7** | 0.00 +0.24 +0.44 +0.47 -0.10 | +0.33 (t 2.3) | 93 % | 18.0 |
LO fails one condition: better in 3 of 5 years, 4 were asked. It is not adopted from here and the condition is not softened. 0.25 sigma is the right waiting distance: both sides of it cost.
What happens with LO (written before it is run on the majors): one look at K12S with LO on the selection years, the most recent year and the 75 days, as information only, then a row on the daily score. It may enter a paper bot only if, after 13 weeks from 2026-12-25, it leads K12S there. The selection years are expected to speak against it, since the present stops were picked on them.

## LO on the majors (16:18 VN, information only)
| K12S | in use | LO | |
|---|---|---|---|
| selection years | 4.16, DD 15.7 | 4.62, 16.3 | +0.01 +0.01 +1.51 +0.30 |
| most recent year | 3.84, 12.4 | 3.43, 16.0 | -0.41, DD +3.7 |
| 75 unseen days, trend part / K12S | +14.52 / -2.94 % | +13.72 / -3.90 % | |
Not adopted; row K12SL on the daily score.
What the whole exercise shows: a small change of a stop or resize rule, worth 0.0 to 0.2 %/month on 35 coins, moves a single year of the five majors by -0.4 to +1.5. A verdict from one year of five coins (F20 +0.39, LO -0.41, also the market-state model's -0.26 to -0.41) lies inside that noise. Judge rules and models on many coins wherever the question allows it.
