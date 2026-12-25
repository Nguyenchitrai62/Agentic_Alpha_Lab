# Less weight on the dips? (registered 2026-12-25 17:40 VN, before any run)
Every split between trend part and dips was chosen on the five majors in 2021-2025, where the dips look best. Independent evidence since then: the plain ladder earns +0.100 sigma a fill on the majors (standard error 0.05) and +0.019 (0.06) on 72 other coins; the crash network adds about 0.04 on both; in the 75 unseen days the dips lost about 17 points while the trend part gained 14.5. Averaging the two groups puts the true edge of the ladder at roughly 0.06, about 60 to 70 % of what the present size assumes, so the size should be about a third smaller, before any look at returns.
Rows (trend part x, dips x; K12S is 1.00 / 1.20), crash network training 1, all else as K12S:
A 1.25 / 0.80 (the size the estimate asks for, the freed risk to the trend part) | B 1.50 / 0.40 | C 1.50 / 0.00 (trend part only).
The selection years cannot decide this: they are the source of the overestimate. They only have to show that nothing breaks. Rule for A (B and C show the slope):
1. Selection years: full and yearly DD <= 18, no losing year, %/month not more than 0.5 below K12S (4.16).
2. Most recent year and 75 unseen days: the sum of the two total returns above K12S's, and neither yearly DD more than 1 point higher.
Both -> A becomes a paper bot next to K12S (K12S keeps running) and a row on the daily score. Known beforehand: the 75 days favour the trend part, that is where the doubt came from in part, so condition 2 is weaker evidence than it looks; the most recent year alone is reported separately.

## Result (17:46 VN): A fails condition 1, the split stays
| trend part / dips | %/month | years | yearly DD | full DD |
|---|---|---|---|---|
| 1.00 / 1.20 (K12S) | 4.16 | 1.78 2.73 3.68 8.59 | 15.7 | 15.0 |
| A 1.25 / 0.80 | 3.96 | 1.41 2.74 3.94 7.88 | 17.0 | **20.6** |
| B 1.50 / 0.40 | 3.60 | 0.98 2.02 4.41 7.12 | 17.9 | 22.9 |
| C 1.50 / 0.00 | 2.88 | 0.50 1.84 3.83 5.40 | 18.1 | 23.6 |
A was asked to stay at or below 18 % and does not. The most recent year and the 75 days are not opened for these rows. The dips are worth more to the account than their own profit: they earn at other times than the trend part, and without them the long drawdowns get deeper. Moving their risk to the trend part is no remedy for a doubtful edge; only running the whole system smaller would be, at a proportional loss of return.
