# The trend part trained again with other seeds, and their average (registered 2026-12-25 about 03:40 VN, before any training)
Every fit of the six members (gradient trees, `random_state=0`) stops early on a random tenth of its rows. All research since September used that single seed, so the trend part may carry luck of its own, as the crash network did (`rawnets` G).
Same data, features, targets, anchors, embargo and rules; seeds 1-5 instead of 0. Kaggle CPU, two accounts. Check first: seed 0 on Kaggle must reproduce the stored predictions.
Rows (harness of `rawnets/run.py`, K12S settings: Bybit, bot delay, slipping stops, 2 bps beyond, dips x1.2, Chronos tilt, crash network; 5 paired draws):
- REF: the deployed members, seed 0. S1 .. S5: all six members with that seed.
- BAG: every forecast (returns and volatility) averaged over seeds 1-5 before the position rule.
Reported whatever comes out: luck of seed 0 = REF minus the mean of S1-S5, on the selection years and in the most recent year (already opened for REF); the quoted figures of every pipeline are corrected by it.
BAG replaces the single seed only under the usual rule: gain over REF >= 0.10 %/month with t >= 3, positive in >= 3 of 4 years, worst year not lower, yearly DD not higher by more than 0.5, then the most recent year (gain > 0, t >= 2). If BAG is not better than REF but better than the mean of S1-S5 by >= 0.10, that is said too: averaging would
then be the safer choice for the next yearly training. No other row.

## Check and result on the selection years (written before the most recent year of the new seeds was scored)
Seed 0 on Kaggle (scikit-learn 1.6.1) equals the stored fits exactly in 42 of 45 comparisons; the other three are member D from May 2026 on, where the Coinbase store was revised after the fits (192 of 5,535 test rows, training unaffected).
| row | %/month | 2021 / 22 / 23 / 24 | yearly / full DD |
|---|---|---|---|
| REF (seed 0) | 4.162 | 1.78 2.73 3.68 8.59 | 15.7 / 15.0 |
| S1 | 3.891 | 1.62 2.80 3.02 8.25 | 16.3 / 15.8 |
| S2 | 4.100 | 1.58 3.03 3.55 8.36 | 16.1 / 16.6 |
| S3 | 4.186 | 1.88 2.75 3.77 8.48 | 15.9 / 15.6 |
| S4 | 4.290 | 1.76 3.01 3.86 8.66 | 15.9 / 15.3 |
| S5 | 4.043 | 1.62 2.68 3.32 8.69 | 16.5 / 16.2 |
| BAG | 3.989 | 1.67 2.82 3.19 8.40 | 16.3 / 16.1 |
Mean of S1-S5 4.102: the luck of seed 0 is +0.06 %/month, small. No seed has a losing year or a drawdown above 17. Spread between seeds (sd) 0.15, so two versions of the trend part must differ by about 0.3 to mean anything. BAG is below REF and below the mean of its own seeds: CLOSED, averaging forecasts does not help.

## Most recent year
REF 3.842; S1 3.765, S2 3.901, S3 4.112, S4 3.895, S5 3.793; mean of S1-S5 3.893 with yearly DD 10.3-12.1 (REF 12.4). The luck of seed 0 is -0.05 here, +0.06 on the selection years: none.
So the trend part does not depend on its seed. Corrected figures of K12S (mean over the crash network's two trainings and over the trend seeds): about 4.0 %/month on the selection years, 3.9 in the most recent year. This tests the luck of the fits only, not the choice of features and rules, which was made on these same years.
