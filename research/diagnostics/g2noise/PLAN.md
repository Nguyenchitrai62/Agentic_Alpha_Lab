# Noise of the four-clock G2 replay, and its two dip-size tilts compared without that noise (registered 2026-12-24 about 12:20 VN, before any run)
Why: `pool930` showed that one replay of the MANUAL engine carries +-0.13 %/month of pure noise. The strongest changes to G2 on file, the Chronos tilt C2, the downside-share tilt D1 and their mean AVG, are worth +0.14 / +0.18 / +0.14 on the
selection years, from single runs. Nothing is fitted here; all fits, features and code paths are the audited ones of `oc_d1c2`.
Design: 10 common draws. A draw multiplies every book weight and every dip size by 1 + N(0, 0.05), independent per bar and coin, the same numbers for all rows. Rows REF (= G2), C2, D1, AVG. Four clocks, years 2021-09-24 .. 2025-09-23, scored as v421. One run of
REF without noise must reproduce v421 (yearly 2.588 / 3.282 / 6.045 / 10.677).
Reported: spread of REF over the draws; paired gains.
Rule: a tilt is adopted as part of the main paper pipeline if its mean paired gain is >= 0.10 %/month with t >= 3, the mean gain is positive in at least 3 of the 4 years, the mean worst year is not lower and the mean yearly maximum DD is not higher. If several pass, the
one with the highest mean worst year. Known beforehand and no part of the rule: post-release year single runs C2 +0.106, D1 -0.057, AVG +0.048; 75 unseen days G2 -8.13 % / DD 15.17, C2 -8.19 % / DD 16.96. t measures engine noise only, not the luck of the years. Adoption means paper, not real money.

## Result (selection years, 10 common draws)
| row | %/month | worst year | max yearly DD | gain by year | t | better in |
|---|---|---|---|---|---|---|
| REF | 5.519 +- 0.122 (5.601 without noise, reproduces v421) | 2.640 | 17.15 | | | |
| C2 | 5.728 | 2.738 | 15.87 | +0.10 +0.22 +0.37 +0.14 | 5.1 | 10 of 10 |
| D1 | 5.697 | 2.904 | 16.45 | +0.26 +0.35 +0.58 -0.52 | 8.0 | 9 of 10 |
| AVG | 5.719 | 2.841 | 16.31 | +0.20 +0.25 +0.52 -0.18 | 5.2 | 10 of 10 |
All three pass; the rule names D1.

## Second check, written before its run (2026-12-24 about 12:35 VN)
D1 already failed the project's standing credibility checks before today (`oc_d1bybit`: fitted direction flips between years, post-release year negative under every friction). So the most recent year is re-scored with the same 10 draws for REF, C2, D1 and AVG. It has been
seen before by all rows and selects nothing new: it can only VETO. A row is adopted for paper only if its mean paired gain there is positive with t >= 2; among the survivors the order above (worst year) decides. Exposure is read from the mean multiplier of each row.
