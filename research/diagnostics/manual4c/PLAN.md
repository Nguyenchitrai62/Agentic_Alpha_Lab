# Which MANUAL pipeline should the page put first? (registered 2026-12-24 about 17:10 VN, before any run)
The page lists M5 first, from a replay on one 4h clock. `g2conf` showed that clock is the lucky one for M5 (6.0 %/month on the selection years against 2.3 / 4.3 / 3.7 on the other three). A person follows ONE clock and cannot know which one will be lucky.
Every row as a person can place it: orders 15 minutes after the bar opens, the bar at (20 + clock) UTC slept through, dip sizes cut when they are placed so that all stops together cost at most 26 % of the equity (`guardPlan` of the page). Gate costs. Each clock is an account of its own; numbers are
averages of the four accounts over 5 paired noise draws (+-5 % on book weights and dip sizes, `g2noise`).
| row | what |
|---|---|
| M1 | trend orders only |
| M2 | trend x0.75 + one dip bid |
| M3 / M4 / M5 | trend x0.75 + two dip bids, other exits (as on the page) |
| M5h | M5 with every dip bid at half size (the only new row) |
Choice on 2021-09-24 .. 2025-09-23: among rows with average yearly maximum DD <= 20 %, the highest average worst year; a difference below 0.10 goes to the row with fewer orders per week.
Check on 2025-09-24 .. 2026-09-23 and on the 75 unseen days (four clocks): the chosen row replaces M5 as the page's default unless it is worse than M5 on BOTH. The single-clock results of M1-M5 on the 75 days were known before this test (M1 +6.7, M2 -4.1, M3-M5 about -13 %), so that check is weak evidence.

## Result (each clock = one account, average of four)
| row | 2021-2025 %/month | worst year | DD | the four clocks | most recent year, DD | 75 unseen days, DD | trend / dip fills a week |
|---|---|---|---|---|---|---|---|
| M1 | 2.04 | -0.24 | 16.3 | 2.57 2.38 1.62 1.57 | 3.40, 10.7 | +11.7, 11.5 | 4.3 / 0 |
| M2 | 2.93 | 0.49 | 20.7 | 4.33 2.90 2.50 2.00 | 3.55, 10.2 | +2.7, 13.3 | 4.1 / 4.3 |
| M3 | 2.78 | 0.28 | 22.2 | 4.26 2.10 2.25 2.51 | 3.62, 12.9 | -0.8, 15.3 | 4.1 / 6.3 |
| M4 | 2.85 | 0.02 | 22.3 | 4.33 1.86 2.53 2.69 | 3.74, 12.4 | +0.5, 14.3 | 3.9 / 6.2 |
| M5 | 2.77 | -0.01 | 22.9 | 4.28 1.83 2.41 2.57 | 3.60, 12.6 | +0.6, 14.6 | 3.5 / 6.2 |
| **M5h** | **2.85** | **0.55** | **18.9** | 3.95 2.51 2.50 2.43 | 3.39, 9.5 | +5.2, 11.3 | 3.6 / 6.4 |
Choice: M5h (only M1 and M5h have DD <= 20 %). It is worse than M5 in the most recent year (-0.21) and better in the 75 days, so it replaces M5 as the page's default size.
Clock 0, the one on the page, is the best clock for EVERY row on the selection years: the pipelines were designed on it. The honest expectation for MANUAL is about 2.9 %/month, not 4-6.

## Why the paper log of M5 shows about -13 % and this test +7.8 % on the same clock (`explain.py`)
One assumption: the bar a person sleeps through is the one at 20:00 UTC, and the crash of 2026-12-04 (BTC 48.8k -> 42.7k) fell into it. Trading that bar too, M5 loses 14.7 % and M5h 1.7 %. The better figure of the schedule is luck; the smaller loss of the half size is not.
Later windows: `run.py unseen 2026-12-24 <last closed bar>`.
