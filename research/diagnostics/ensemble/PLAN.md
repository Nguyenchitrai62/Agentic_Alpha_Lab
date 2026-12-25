# The mean of the dip networks that already exist (registered 2026-12-25 17:50 VN, before any run)
Four networks forecast the 4 h dip fills, all walk-forward: the two trainings of the crash network (SEQ, SEQ2) and the two of JOINT (2 h, 4 h and 8 h fills together). None beats the others by more than training noise (`frames`). A mean of forecasts loses that noise. Nothing is trained or chosen here.
E2 = mean of SEQ and SEQ2; E4 = mean of all four, each divided by the standard deviation of its own forecasts made before the bar. Size x0.5 / x1 / x1.5 with cut points at the 20 % and 80 % quantile of the same mean's earlier forecasts of the anchor (as rows Q1, Q2 of `frames`: at least 300, x1 before).
Compared with the mean of SEQ and SEQ2 as in use (4.08 %/month) on K12S's frame, Bybit, 5 paired draws, selection years.
Pass: gain >= 0.10 %/month, t >= 3, better in >= 3 of 4 years, worst year not more than 0.05 lower, yearly DD not more than 0.5 higher. Of two passing rows E4 only if it is 0.05 better than E2, since E2 needs one network less in the bot.
Then the most recent year: not more than 0.15 %/month below the two in use (the noise of one replay, written here beforehand) and DD not more than 1 point higher. Then the bot's network becomes the mean of both trainings (E2) or the four are frozen for a paper bot (E4).

## Selection years (17:52 VN)
| row | %/month | years | yearly DD | less the two in use |
|---|---|---|---|---|
| SEQ / SEQ2 in use | 4.16 / 3.99 | 1.72 2.57 3.59 8.56 | 15.7 / 16.4 | |
| **E2** | 4.20 | 1.73 2.69 3.71 8.83 | 16.2 | +0.13 (+0.01 +0.12 +0.12 +0.27), t 7.0, DD +0.1: PASS |
| E4 | 4.22 | 1.71 2.70 3.80 8.83 | 16.4 | +0.15, t 5.9, DD +0.3: PASS, but not 0.05 better than E2 |
E2 goes on; now the most recent year once.

## The most recent year (17:56 VN, opened once): E2 PASSES
| row | %/month | yearly DD |
|---|---|---|
| SEQ / SEQ2 in use | 3.84 / 3.83 | 12.4 / 12.2 |
| **E2** | **4.10** | **11.8** |
+0.26 %/month (t 15.5), DD -0.5; asked was not more than 0.15 below. All conditions met. Part of the gain comes from the cut points that follow the forecasts (Q1 / Q2 against SEQ / SEQ2 +0.10 in the selection years), part from the mean.
What follows: the live model's second training (seeds 5-9, `crash_final2.py`, same rows and embargo) is made, the mean of both runs in a new paper bot K12E next to K12S. K12S keeps running unchanged as the reference, so its record is not mixed.
The cut points of the live version: 20 % and 80 % quantile of the mean forecasts of all majors' ladder fills since 2026-09-24 (the live anchor) up to the evening before, renewed by the daily scorer.
