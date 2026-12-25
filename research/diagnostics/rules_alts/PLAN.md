# Which hand-written management rules earn their place? Judged on coins that never chose them (registered 2026-12-25 16:10 VN, before any run)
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
