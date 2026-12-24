# Middle dip size and the Chronos tilt under realistic execution (registered 2026-12-24 about 19:30 VN, before any run)
`realalloc`: under realistic Bybit execution G2 (dips kd 1.7) earns 3.84 %/month but breaks the 20 % drawdown limit (24.1 full path); HD (kd 0.85) earns 3.20 with 16.0. C2, the Chronos size tilt, is the one change that survived every check (`g2noise`) and it lowered the drawdown on ideal execution. Never tested: a middle size, and C2 under
all difficulties at once. This is the fifth look at the selection years for the size of the dips; the numbers below are a choice of risk level, not evidence of new skill.
Rows (execution, noise, draws and years of `realalloc`; G2 and HD taken from its runs): HDC = kd 0.85 with C2; K12 = kd 1.2; K12C = kd 1.2 with C2. Nothing else.
Choice: average yearly maximum DD <= 20 % AND full-path DD <= 20 %, no losing year, then the highest average worst year; differences below 0.10 go to the higher mean.
Check on the most recent year and the 75 unseen days: the chosen row becomes the candidate in place of HD unless it is worse than HD on BOTH. It is scored on new data next to G2; no money, no switch of the main paper runner.

## Amendment, before any score was read (2026-12-24 about 19:40 VN; the 15-minute runs were stopped half-way and are deleted unread)
Owner's correction: a bot acts within seconds of the pipeline's output, not after 15 minutes. Measured on `paper_d17bfg2`: plans are ready 2-5 minutes after a bar opens, trend orders follow at once, but dip bids wait on purpose until minute 16 (old rule of the plan). So for the BOT every row now has trend orders from minute 5
(`win_start` 5) and dip bids from minute 16 as deployed; Bybit prices, slipping stops and the 2 bps beyond the limit stay. The 15 minutes stay for MANUAL only. G2 and HD are run again under these conditions.
Two rows are added for the question the measurement raises: G2E and HDE = G2 and HD with dip bids from minute 6. They compete under the same rule. Rows: G2, HD, HDC, K12, K12C, G2E, HDE.

## Result for the bot (Bybit prices, trend orders from minute 5, slipping stops, 2 bps beyond the limit; 5 paired draws)
| row | 2021-2025 %/month | worst year | yearly DD | full-path DD | most recent year, DD | 75 unseen days, DD |
|---|---|---|---|---|---|---|
| G2 | 4.04 | 1.55 | 20.9 | 22.9 | 3.84, 14.1 | -10.9, 17.5 |
| HD | 3.35 | 1.27 | 15.5 | 15.6 | 3.54, 10.9 | +2.5, 8.2 |
| HDC | 3.52 | 1.30 | 14.6 | 15.1 | 3.53, 10.8 | +1.3, 9.7 |
| K12 | 3.45 | 1.60 | 17.5 | 17.3 | 3.71, 11.9 | -3.2, 11.4 |
| **K12C** | **3.78** | **1.59** | **16.1** | **16.0** | 3.65, 12.0 | -5.8, 14.5 |
| G2E dips from minute 6 | 3.37 | 0.09 | 34.7 | 33.8 | 3.46, 16.5 | not run |
| HDE dips from minute 6 | 3.36 | 1.34 | 16.4 | 16.7 | 3.36, 12.0 | not run |
Choice by the rule: K12 and K12C tie on the worst year (0.01 apart), the higher mean decides: K12C. Better than HD in the most recent year, worse in the 75 days: not worse on both, so it is the leading candidate. It keeps 94 % of G2's return with two thirds of its drawdown. It still misses 5 %/month.
Dip bids from minute 6 are worse at both sizes: the wait until minute 16 stays.
