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

## Selection years (2021-09-24 .. 2025-09-23), whole mix at 15 % drawdown
| option (H = awake 4 of 6 windows) | mix %/month | years | dips alone %/month, DD | win | bids to place per day |
|---|---|---|---|---|---|
| A current, TP +1.0 / +1.5 | 2.61 / 2.60 | 0.34, 2.27, 3.54, 4.34 / 0.31, 2.21, 3.61, 4.31 | 0.25, 4.8 / 0.30, 6.0 | 74 / 68 % | 40 |
| **T1 ticket 4h** | **2.79** | 0.35, 2.34, 3.99, 4.55 | 0.33, 5.7 | 74 % | 40 (20 tickets) |
| T3 ticket 24h | 2.46 | 0.34, 2.05, 3.31, 4.17 | 0.34, 7.4 | 80 % | 39 |
| T2 ticket once a day | 2.20 | 0.41, 2.19, 2.60, 3.63 | 0.43, 12.7 | 78 % | 9 (5 tickets) |
| D trend orders only | 1.94 | 0.52, 1.69, 2.39, 3.18 | - | - | few |
All six windows (F): A 2.66 / 2.75, T1 3.10, T3 2.52.
**Chosen by the rule: T1** (highest H row; no option within 10 % of it has fewer bids). The lead over A is small (+0.18). Written before the final run; T1 and A are now scored once.

## Unused periods, scored once (scales frozen on the selection years)
| option | 2025-09-24 .. 2026-09-23: mix, DD, win of the dips | 2026-10-09 .. 12-22: mix, DD, dips alone, win |
|---|---|---|
| A, TP +1.0 | 4.05 %/month, 7.7, 68 % | 4.77, 5.2, -0.51, 59 % |
| A, TP +1.5 | 3.99, 7.7, 62 % | 4.83, 5.1, -0.45, 53 % |
| **T1 ticket 4h** | **4.29**, 8.1, 68 % | **5.13**, 5.4, -0.46, 60 % |
| D trend orders only | 2.88, 6.9 | 4.63, 4.2 |
**Outcome: T1 is not worse than A, so the Manual page now shows it** (M3, M4, M5: entry 1 leaves at TP1, entry 2 at TP2, one stop). It is a small gain in all three periods, no new edge: in the unseen 75 days the dips lost
under every option and the trend book made the profit. Limits: the mix uses the G2 book with taker / maker costs as in PLAN, not the exact M5 book; sizes on the page are the plan's own; the M5 paper log still uses the old exits, so its result
is not the ticket's. Rerun `ordstyle.py` to score the ticket on later data.

## Correction (same day)
SUPERSEDED by `ticksize`: this study used small equal-risk sizes and the G2 book. With the real M5 book and sizes the old exits beat the ticket (3.09 against 2.75 %/month with the risk guard, 2.76 against 2.45 without). The ticket exits are off the page.
