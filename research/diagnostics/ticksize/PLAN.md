# How big should the dip tickets on the Manual page be? (registered 2026-12-24, before any run)
Finding that starts this: in the M5 paper log (2026-10-03 .. 12-16) one dip order was 27 % of the equity on average and up to 73 %; the ticket study (`ordstyle`) used about 5-9 %. The page shows the ticket levels with the plan's sizes, a
combination nobody has tested. M5 paper lost 14.8 % in those weeks, its dips about 19 points, most of it in 9 stops and in time exits.
Book part of every row: the real M5 book (engine_user, human schedule of `manual_human`: 15 minutes reaction, the bar at (20 + clock) UTC skipped), dips off. Four clocks, mean of four. Dip schedule: the same five of six windows.
| row | dip tickets (entry 1-2, TP 1-2, one stop, as on the page) | size of one entry |
|---|---|---|
| REF | none: M5 as it is, two separate bids (engine) | plan |
| P | ticket | plan: vol scale x governor x lean (1.5 with a long book, else 0.5) x agent |
| R | ticket | equal risk: w = 0.7 % / (stop distance + 2 %) |
| L | ticket | R x lean (1.5 / 0.5) |
R and L are scaled so that the dips alone have the drawdown of P alone on the selection years (same risk, other shape). Then every whole account (book + dips) is scaled to a 15 % drawdown. Selection years 2021-09-24 .. 2025-09-23.
Choice: no losing year, then the highest WORST year, ties (< 0.05 %/month) by the mean. Reported besides: drawdown of the worst single clock (a person trades one clock) and the largest total of resting bids in % of the equity.
The chosen row and P are scored once on 2025-09-24 .. 2026-09-23. The page takes the chosen row's size only if it is not worse than P there, and always scaled to the 15 % drawdown measured on the selection years.
The weeks after 2026-10-03 started this question, so they are not evidence for any row; they are reported last and labelled.

## Step 1 result (selection years, whole account at 15 % drawdown)
REF 3.29 %/month (years 0.85, 1.32, 3.92, 7.19), P 2.24, L 1.93, R 1.71 (one losing year), book alone 1.98. `check.py`: in ONE simulator with the plan's sizes the old exits give 2.56 %/month / DD 23.8 and the ticket 2.83 / 27.2, the same ratio, so the
exits do not explain the gap. The engine refuses a new fill when all open stops together would cost more than 26 % of the equity (`sleeve_risk_budget`). A person with ten resting bids has no such guard, so REF cannot be followed by hand as
simulated, and P is what the page has really been asking for.
## Step 2 (registered before its run)
The guard moved to the moment of placing: every bid of a session is multiplied by min(1, 0.26 / sum over ALL bids of w x (stop distance + 2 %)). 0.26 is the engine's own number, not tuned. Rows: O (old exits, no guard), P (ticket, no guard),
O26, T26 (with the guard). Two fixes for all rows: dip results are stamped at the END of their hour (they were one hour early), drawdowns on 4h closes as in the engine. Same choice rule among the rows a person can place: O, P, O26, T26.

## Step 2 result (selection years, whole account at 15 % drawdown)
| row | %/month | years | scale on the plan's sizes | loss if every stop of one session is hit | win of the dips |
|---|---|---|---|---|---|
| REF (engine, not placeable by hand) | 3.20 | 0.80, 1.26, 3.79, 7.08 | 0.89 | - | - |
| O old exits, no guard | 2.76 | 0.94, 1.88, 2.48, 5.81 | 0.64 | up to 78 % | 70 % |
| P ticket, no guard (on the page since this morning) | 2.45 | 0.90, 1.27, 2.72, 4.96 | 0.53 | up to 70 % | 72 % |
| **O26** old exits + guard | **3.09** | 0.52, 2.45, 3.26, 6.23 | 1.00 | 26 % | 70 % |
| T26 ticket + guard | 2.75 | 0.55, 1.71, 3.45, 5.34 | 0.86 | 22 % | 72 % |
| book alone | 1.92 | 0.05, 2.27, 1.81, 3.59 | 1.15 | - | - |
The registered rule (worst year first) picks **O**. DEVIATION, decided and written before the last year is opened: the page will take **O26** if it is not worse than P there, because O plans sessions that can lose 78 % of the account when all stops
are hit, against the project's 20 % drawdown limit, while O26 bounds that loss at 26 % and has the highest mean. O, O26 and P are scored once.
The `ordstyle` choice (ticket over two bids) does not survive the real M5 sizes: with the guard the old exits win by 0.34 %/month, without it by 0.31.

## Most recent year (2025-09-24 .. 2026-09-23), scored once with the scales of the selection years
| row | %/month | DD | worst single clock |
|---|---|---|---|
| **O26** | **3.92** | 9.4 | 2.81 %/month, DD 18.9 |
| O | 2.78 | 6.2 | 2.11, 12.7 |
| P (page this morning) | 2.38 | 6.6 | 1.68, 12.2 |
| REF (engine) | 3.59 | 8.8 | 2.36, 18.1 |
| book alone | 3.21 | 7.8 | 2.42, 8.9 |
**Outcome: O26 is on the Manual page** (`guardPlan` in frontend/app.js): plan prices, TP and SL; sizes cut at placement when all stops together would cost more than 26 % of the equity (it cuts in 72 % of the sessions). The ticket exits of
`ordstyle` were taken off the page the same morning. Limits: a person trades ONE clock; on the selection years the worst single clock had a 27 % drawdown (mean of four: 15 %). In-sample years for M5's own design remain in-sample.
