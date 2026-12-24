# Which way of placing orders is best for a person? (registered 2026-12-24 10:05 VN, before any run)
Owner's request: judge the options on profit AND on ease of use; the entry 1-2 / TP 1-2 ticket is an example, not an order. The current way is a candidate like the others.
Yardstick: a person who is awake for 4 of the 6 four-hour windows (rows "H"); the full-time version (all 6 windows, "F") is reported to show what sleeping costs.
sigma = 60-day std of 4h returns, p = price at the start of the window, levels in sigma from p.
| option | orders per session | levels | leaves by |
|---|---|---|---|
| A current | 2 separate bids per coin | bids -3, -4; each its own TP (+1.0 or +1.5 above its bid, the better on the selection years = favours A) and SL 8 below its bid | end of the 4h window (market) |
| T1 ticket 4h | 1 ticket per coin | entry 1 / 2 at -3 / -4, half each; TP1 -2, TP2 -1 (reduce-only, half of the planned size each, so entry 1 alone leaves at TP1); one SL at -11.5 | end of the 4h window (market) |
| T3 ticket 24h | as T1 | as T1, entries rest 4h | 24 h after the start; no new ticket for that coin meanwhile |
| T2 ticket once a day | 1 ticket per coin per DAY | daily sigma d = sigma x sqrt 6: entries -1.5 d / -2.25 d, TP1 -1.0 d, TP2 -0.5 d, SL -4.25 d; entries rest 24 h | 72 h after the start; no new ticket meanwhile |
| D trend orders only | the pipeline's book | no dip orders | - |
Execution: 1m candles, bids live from minute 16, fill only when the price trades through, TP not in the minute of an entry, stop before TP inside one minute and at the open if that is worse; maker 0.02 %, stops / time exits taker 0.055 %, longs pay
0.01 % per 8 h. Risk per entry equal: weight = 0.7 % / (stop distance + 2 %). Four clocks (start at 00 / 01 / 02 / 03 UTC = 07-10 h VN), mean of four. H = the first four windows after the start.
Mix = 0.75 x book (4-clock mean of the G2 book) + dips scaled so that every dip option alone has the drawdown of A alone; then the whole mix scaled to a 15 % drawdown. Compared on %/month, 2021-09-24 .. 2025-09-23.
Choice rule: drop options with a losing year. Take the highest %/month of the H rows; an option within 10 % (relative) of it with fewer orders per day is preferred. The winner and A are then scored ONCE on 2025-09-24 .. 2026-09-23 and on
2026-10-09 .. 12-22. The page changes only if the winner is not worse than A on the most recent year.
