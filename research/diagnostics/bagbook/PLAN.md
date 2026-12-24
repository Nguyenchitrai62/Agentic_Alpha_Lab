# The trend part trained again with other seeds, and their average (registered 2026-12-25 about 03:40 VN, before any training)
Every fit of the six members (gradient trees, `random_state=0`) stops early on a random tenth of its rows. All research since September used that single seed, so the trend part may carry luck of its own, as the crash network did (`rawnets` G).
Same data, features, targets, anchors, embargo and rules; seeds 1-5 instead of 0. Kaggle CPU, two accounts. Check first: seed 0 on Kaggle must reproduce the stored predictions.
Rows (harness of `rawnets/run.py`, K12S settings: Bybit, bot delay, slipping stops, 2 bps beyond, dips x1.2, Chronos tilt, crash network; 5 paired draws):
- REF: the deployed members, seed 0. S1 .. S5: all six members with that seed.
- BAG: every forecast (returns and volatility) averaged over seeds 1-5 before the position rule.
Reported whatever comes out: luck of seed 0 = REF minus the mean of S1-S5, on the selection years and in the most recent year (already opened for REF); the quoted figures of every pipeline are corrected by it.
BAG replaces the single seed only under the usual rule: gain over REF >= 0.10 %/month with t >= 3, positive in >= 3 of 4 years, worst year not lower, yearly DD not higher by more than 0.5, then the most recent year (gain > 0, t >= 2). If BAG is not better than REF but better than the mean of S1-S5 by >= 0.10, that is said too: averaging would
then be the safer choice for the next yearly training. No other row.
