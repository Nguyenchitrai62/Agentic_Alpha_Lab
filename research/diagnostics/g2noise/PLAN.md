# Noise of the four-clock G2 replay, and its two dip-size tilts compared without that noise (registered 2026-12-24 about 12:20 VN, before any run)
Why: `pool930` showed that one replay of the MANUAL engine carries +-0.13 %/month of pure noise. The strongest changes to G2 on file, the Chronos tilt C2, the downside-share tilt D1 and their mean AVG, are worth +0.14 / +0.18 / +0.14 on the
selection years, from single runs. Nothing is fitted here; all fits, features and code paths are the audited ones of `oc_d1c2`.
Design: 10 common draws. A draw multiplies every book weight and every dip size by 1 + N(0, 0.05), independent per bar and coin, the same numbers for all rows. Rows REF (= G2), C2, D1, AVG. Four clocks, years 2021-09-24 .. 2025-09-23, scored as v421. One run of
REF without noise must reproduce v421 (yearly 2.588 / 3.282 / 6.045 / 10.677).
Reported: spread of REF over the draws; paired gains.
Rule: a tilt is adopted as part of the main paper pipeline if its mean paired gain is >= 0.10 %/month with t >= 3, the mean gain is positive in at least 3 of the 4 years, the mean worst year is not lower and the mean yearly maximum DD is not higher. If several pass, the
one with the highest mean worst year. Known beforehand and no part of the rule: post-release year single runs C2 +0.106, D1 -0.057, AVG +0.048; 75 unseen days G2 -8.13 % / DD 15.17, C2 -8.19 % / DD 16.96. t measures engine noise only, not the luck of the years. Adoption means paper, not real money.
