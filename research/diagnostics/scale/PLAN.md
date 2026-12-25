# How large may the whole system be? (registered 2026-12-25 about 11:15 VN, before any run)
Target: >= 5 %/month, drawdown <= 20 %, no losing year. K12S (trend x1.0, dips x1.2) uses 15 of the 20 points. The split between trend and dips was studied (`realalloc`, `realcombo`), the size of both together never since the crash network came. This is a choice of risk, not new skill: return and loss grow together.
Rows, all in K12S's proportion: x1.15 (trend 1.15, dips 1.38), x1.30 (1.30, 1.56), x1.45 (1.45, 1.74). Everything else as K12S (Bybit candles, bot delay, slipping stops, 2 bps beyond, gross cap of the dips 2.0, corr sizing, bear rule). Both trainings of the crash network, 5 paired draws.
Choice on 2021-09-24 .. 2025-09-23: the largest scale whose mean yearly maximum DD and full-path DD are both <= 18 % (two points kept in reserve: every drawdown here is a past one, measured on years the system was built on) and that has no losing year, in the mean over the two trainings.
Then shown, whatever they say: the most recent year, the 75 unseen days, and with the carry the chance of a drawdown above 20 % within a year (block bootstrap). If that chance is above 20 % at the chosen scale, the next smaller scale is named instead.

## Result: no larger scale is chosen
| scale of K12S (mean of two trainings, 5 draws) | %/month | worst year | yearly / full DD | years |
|---|---|---|---|---|
| x1.00 | 4.08 | 1.72 | 16.0 / 15.2 | 1.72 2.57 3.59 8.56 |
| x1.15 | 4.36 | 1.84 | 18.3 / 18.3 | 1.84 2.73 3.40 9.62 |
| x1.30 | 4.72 | 1.88 | 20.0 / 20.5 | 1.88 2.67 3.84 10.73 |
| x1.45 | 5.12 | 2.05 | 22.1 / 23.1 | 2.05 2.31 4.49 11.95 |
| for comparison G2S (dips only larger) | 4.65 | 1.94 | 19.5 / 17.9 | 1.94 2.68 3.84 10.35 |
x1.15 misses the 18 % reserve by 0.3 points, so the rule names none; the most recent year and the unseen days are not opened for these rows. What it teaches: 45 % more size buys 25 % more return and 50 % more drawdown; nearly all of the extra return comes in 2024, the weak years stay at 2-3 %/month at any size.
5 %/month on the selection years needs x1.45 and a drawdown of 23 %, beyond the owner's limit. If more risk is wanted, G2S is the better way to take it (4.65 at 17.9) than scaling everything (4.72 at 20.5).
