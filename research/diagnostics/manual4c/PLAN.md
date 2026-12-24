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
