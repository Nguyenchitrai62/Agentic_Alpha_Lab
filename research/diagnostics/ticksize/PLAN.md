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
