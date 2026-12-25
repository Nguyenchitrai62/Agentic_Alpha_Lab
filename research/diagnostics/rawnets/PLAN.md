# Two networks on raw minute data, trained at the same time (registered 2026-12-24 about 21:20 VN, before any training)
Owner's wish: several directions in parallel, train the best model possible. Networks on 4h candles failed (`onemodel` BIG); no network ever saw the raw order flow or the minutes before a dip fill. Kaggle GPU, one account each. Anchors 2021 .. 2025, one training per anchor, 5 seeds averaged.
## FLOW (trend part)
Causal transformer on 15-minute steps, 480 steps (5 days), five majors pooled. Inputs per step: return and range over 7-day volatility; net aggressive flow of four order sizes (< 10k, 10-100k, 0.1-1M, > 1M USD) over the past 30-day mean volume; total volume; trade-count imbalance small / large; the same return and net
flows of BTC. Targets: risk-scaled moves over 1 / 3 / 7 / 14 days from the next step's open. Labels must end 24 days before the anchor. Forecast = mean of 3 / 7 / 14 days at the close of each 4h bar; long / short rule and sizing of the members.
Rows on K12C (`realcombo` harness): FLOW_20 and FLOW_50 = 20 / 50 % of the trend book taken by FLOW.
## CRASH (dip part)
Every ladder fill (2.5 / 3 / 3.5 / 4 / 5 sigma; take-profit 1 sigma, stop 4 sigma on 5-minute closes, 8-sigma backstop, sold at the next bar's open, fees, adverse funding) of the majors (4 clocks) and about 70 alts (2 clocks). Input: the 60 one-minute and the 36 five-minute steps before the fill minute (coin and BTC:
return, range, volume, taker share) plus depth, volatility, trend, minute, hour, number of majors already 2.5 sigma down. Nothing of the fill minute itself. Target: net result / sigma, clipped to +-6. Train: exits at least 7 days before the anchor. Second learner in the same job: gradient trees on the summary inputs (GBM), to see whether the
raw minutes add anything. Bot only: sizes would be refreshed every minute.
Rows on K12C: size x1.5 / x1 / x0.5 by the top / bottom fifth of the forecast (cut points from the training rows), rescaled to mean 1 on the training rows: SEQ and GBM. Missing forecast = x1.
## Rule
As `adaptmem`: paired gain over K12C >= 0.10 %/month with t >= 3, positive in >= 3 of 4 years, worst year not lower, yearly DD not higher by more than 0.5. Best worst year wins; the most recent year can veto. Training logs print the selection years only.

## Result on the selection years (5 paired draws; written before the most recent year was opened)
| row | %/month | gain by year | t | worst year | yearly / full DD |
|---|---|---|---|---|---|
| K12C | 3.777 | | | 1.585 | 16.1 / 16.0 |
| FLOW_20 / FLOW_50 | 3.574 / 3.290 | -0.22 -0.72 -0.05 +0.21 / -0.76 -1.89 +0.27 +0.52 | -4.8 / -12.6 | 1.27 / 0.11 | 17.2 / 22.7 |
| **SEQ** | **4.162** | +0.20 +0.72 +0.20 +0.42 | 17.1 | **1.782** | 15.7 / 15.0 |
| GBM | 4.094 | -0.07 +0.69 +0.29 +0.37 | 28.7 | 1.516 | 15.8 / 15.4 |
FLOW closed (rank correlation -0.11, 0.03, 0.06, 0.10: it needs more years of data than exist). GBM fails on the worst year. SEQ passes every condition. Rank correlation of SEQ with the result of the majors' fills: 0.16, 0.37, 0.35, 0.35 (GBM 0.06, 0.16, 0.26, 0.27).
`leakcheck.py`: 75 random fills of three coins, every input rebuilt from candles that stop at the minute before the fill: largest difference 0.008 (16-bit rounding).
Next: the most recent year for SEQ as a veto (gain > 0, t >= 2).

## Most recent year (veto): SEQ passes
K12C 3.652 -> SEQ 3.842 %/month, gain +0.189, t 12.7, better in 5 of 5; yearly DD 12.0 -> 12.4, full path 16.0 -> 15.1.

## 75 unseen days, written before the frozen model is trained (2026-12-24 about 22:20 VN)
One frozen SEQ: same network, 5 seeds, all fills with exits at least 7 days before 2026-09-24; cut points from its training rows. Majors' fills of 2026-10-09 .. 12-22 are built by the same code from public candles. One run of `scorecard/realistic.py` conditions BOT: K12C against K12C + SEQ. It decides nothing alone (75 days are
short, and K12C itself was seen there); reported as it comes. SEQ becomes the paper candidate unless it lowers the return by more than 2 points or raises the drawdown by more than 2 points there.

## 75 unseen days: SEQ holds (Bybit prices, bot delay, slipping stops, 2 bps beyond)
| row | total | DD |
|---|---|---|
| G2 | -10.90 % | 17.5 |
| K12C | -5.81 % | 14.5 |
| **K12S = K12C + SEQ** | **-2.94 %** | **12.6** |
1,582 fills, rank correlation 0.139; mean result by size factor: x0.5 -0.57 sigma (470 fills), x1 -0.40 (937), x1.5 -0.20 (175). Frozen model equals Kaggle to 0.0005; 519 of 519 fills of August-September built twice are identical. K12S is the paper candidate (`scripts/prospective_g2.py`), bot only.

## Two controls, written before their runs (2026-12-24 about 22:55 VN)
MEAN = every fill gets the year's average factor (is SEQ only a change of exposure?). SHUF = the same factors with whole days swapped at random within the year (is it timing?). Selection years, 5 draws. SEQ's claim stands only if its paired gain is above both.

## Controls: SEQ's gain is timing, not exposure
| row | %/month | gain over K12C | t | worst year | yearly DD |
|---|---|---|---|---|---|
| SEQ | 4.162 | **+0.385** | 17.1 | 1.782 | 15.7 |
| MEAN (same average size) | 3.724 | -0.053 | -2.2 | 1.469 | 15.7 |
| SHUF (same factors, days swapped) | 3.700 | -0.077 | -3.4 | 1.250 | 15.3 |
The claim stands. One shuffle only, so SHUF is one draw of luck, not a distribution. t measures the engine's noise, not the luck of the years.
Limits: the ladder's fills cluster in few days (1,101 of 1,893 days have any), so four good years are fewer independent events than they look; the size must be refreshed every minute, which the paper bot cannot do yet; one network design was tried, none was tuned.

# Two next steps on SEQ (registered 2026-12-24 about 23:30 VN, before any run)
A. Risk level. SEQ lowered the drawdown, so part of the dip size may come back. Rows: K15S = kd 1.5 and G2S = kd 1.7, both with C2 and SEQ, against K12S. Choice: yearly AND full-path DD <= 20 %, no losing year, then the highest worst year; differences below 0.10 go to the higher mean. A choice of risk, not new skill.
B. TPNET. Same network, inputs and training rows as SEQ, four outputs: the net result with the take-profit at 0.5 / 1 / 1.5 / 2 sigma. At the fill the take-profit with the highest forecast is used instead of the old agent's; the size stays SEQ's. Row K12ST against K12S. Rule as before: gain >= 0.10 with t >= 3, >= 3 of 4 years, worst year not lower,
yearly DD not higher by more than 0.5; then the most recent year as a veto (gain > 0, t >= 2) and the 75 unseen days reported. No other row; if both pass, their combination is scored once, labelled.

C. Learning curve of SEQ (diagnostic, registered 2026-12-24 about 23:50 VN, before its run): the same network trained on the majors plus a random 25 % / 50 % / 100 % of the alts, 2 seeds each, selection years only. Reported: rank correlation and the result by fifth of the forecast on the majors' fills. If 100 % is clearly above 50 % in >= 3 of 4 years,
more coins are worth downloading; otherwise not. No engine run, no choice of a trading row.

## A, selection years (written before the most recent year was opened for these rows)
| row | %/month | worst year | yearly / full-path DD |
|---|---|---|---|
| K12S | 4.162 | 1.782 | 15.7 / 15.0 |
| K15S | 4.371 | 1.937 | 18.3 / 16.7 |
| **G2S** (kd 1.7, C2, SEQ) | **4.742** | **2.066** | 19.3 / 17.5 |
All within 20 %, no losing year; the highest worst year is G2S. (G2 without the networks: 4.04, 1.55, 20.9 / 22.9.)

## A, later data
| row | most recent year, yearly DD, full-path DD | 75 unseen days, DD |
|---|---|---|
| K12C | 3.652, 12.0, 16.0 | -5.81, 14.5 |
| K12S | 3.842, 12.4, 15.1 | **-2.94, 12.6** |
| G2S | **3.959**, 14.4, 17.5 | -9.21, 17.7 |
| G2 / G2 with C2 | 3.835, 14.1, 21.9 / - | -10.90, 17.5 / -9.71, 18.3 |
G2S is the rule's choice and stays under 20 % everywhere, but in the 75 days its larger dips cost 6 points more than K12S. The plan set no veto for A, so both go on the paper score: G2S as the higher-return level, K12S as the lower-risk one. Which level real money uses is decided on new data.

## B, TPNET: CLOSED
Against K12S on the selection years: 4.014 vs 4.162 %/month, worst year 1.723 vs 1.782, yearly DD 17.0 vs 15.7. Its chosen level beats the fixed 1-sigma level on single fills in 2 of 4 years only, never the best fixed level. The old agent's take-profit stays.

## C, learning curve: more coins are not worth downloading
Rank correlation on the majors' fills, anchors 2021-2024: 25 % of the alts 0.00 0.30 0.30 0.30; 50 % 0.13 0.37 0.33 0.31; 100 % 0.17 0.32 0.31 0.35. 50 % beats 25 % in all four years, 100 % beats 50 % in two: the rule (3 of 4) is not met. The limit now is the number of independent crash days, not of coins.

# Live in the paper bot since 2026-12-25 00:34 VN
`scripts/crash_shadow.py` writes the factor of all 100 bids (5 coins, 4 clocks, 5 depths) once a minute; `bot/run.py --crash-tilt` re-reads it every cycle (25 s) and amends the resting bids; paper runner `paper_k12s` (dip-mult 1.2, Chronos tilt, crash network). Safety: a feed older than 3 minutes, missing or unreadable means normal sizes.
One difference from the research rows, chosen from the training inputs before any live result: the network only saw bids about to fill (95 % of the fills had the price within 1.8 sigma one minute before), so farther bids keep x1; the research rows used the factor on every fill. `tests/test_crash_shadow.py` rebuilds stored
fills with the live code: same inputs.
Not modelled in the replay: up to 25 s between a new factor and the amended order.

D. NEAR (check of what the bot really does, written before its run, 2026-12-25 about 00:55 VN): SEQ's factor only where the price was within 2 sigma of the bid one minute before the fill, x1 otherwise; kd 1.2 as K12S. Reported next to K12S on the selection years and the most recent year; it replaces K12S as the quoted figure of the paper bot whatever it shows.

## D, result, and a correction of the live rule
NEAR against K12S: 4.022 vs 4.162 %/month on the selection years, 3.791 vs 3.842 in the most recent year: the 2-sigma limit gives away a third of the gain. The reason given for it was wrong: a far bid that fills is a sudden crash, the training data contain such fills (7 % with a gap above 1.5 sigma, mean result +0.47 sigma), and the research
rows used the factor there. The bot now applies the factor to every bid as K12S does; far bids only count at normal size in the bot's budget of RESTING bids (the engine's budget counts fills), otherwise the deepest bids would be dropped in quiet markets. Restarted 2026-12-25 00:48 VN.

E. HOLD: a network that decides whether an open dip is kept (registered 2026-12-25 about 01:00 VN, before any training)
Checkpoints 15, 45 and 105 minutes after the fill, while the position is open (at most minute 234 of the bar). Input: the same 96 steps ending with the checkpoint minute, the 15 summary values with the open result in sigma in place of the distance to the bar's open, the take-profit multiple (1 or 1.5) and the time since the fill. Target:
net result of keeping it under the rules minus net result of selling at the next minute's open (0.055 % + 2 bps), in sigma, clipped to +-6. Same 77 coins, embargo, anchors; 3 seeds, 6 epochs. Decision, fixed: sell at market when the forecast is below -0.10 sigma, otherwise keep. The engine is asked at the three checkpoints only.
Row K12H = K12S + HOLD against K12S under the usual rule (gain >= 0.10, t >= 3, >= 3 of 4 years, worst year not lower, yearly DD not higher by more than 0.5), then the most recent year as a veto and the 75 unseen days. No other threshold, no other checkpoints.

## E, HOLD: CLOSED
K12H 3.994 vs K12S 4.162 %/month on the selection years (worst year 1.868 vs 1.782, yearly DD 15.7 both). Rank correlation of the forecast with keep-minus-sell: -0.04, 0.06, 0.15, 0.14; the positions it sold would have gained 0.06 and 0.15 sigma more by being kept in 2022 and 2024. Selling early also pays the taker fee. The most
recent year is not opened. What the minutes before a crash tell is whether to buy, not when to leave.

# F. SEQH: SEQ that also learned the crashes of 2017-2019 (registered 2026-12-25 about 01:50 VN, before any download or training)
The learning curve (C) says more coins no longer help; what is missing is independent crash days. The training data start in March 2020. Binance SPOT 1m candles (quote volume and taker share included) go back to August 2017: the 2018 bear market and the 2019 crashes were never shown to the network.
Added rows: ladder fills on about 30 USDT spot pairs of that time (dead ones included), fills with the bar open before 2020-03-01, built by the code of `data_crash.py`. One change only: same network, seeds, epochs, embargo, anchors; the cut points still come from the majors' training fills since 2020, as in SEQ.
Row SEQH (kd 1.2, C2) against K12S = SEQ under the usual rule: paired gain >= 0.10 %/month with t >= 3, positive in >= 3 of 4 years, worst year not lower, yearly DD not higher by more than 0.5; then the most recent year as a veto (gain > 0, t >= 2), then a frozen model on the 75 unseen days. Rank correlation and result by fifth are
reported next to SEQ's. This is the sixth row built on SEQ and judged on the same four years: a narrow pass would be weak evidence. No other row.

G. SEQ2, a repeat of SEQ (registered 2026-12-25 about 01:55 VN, before its training): identical data and code, seeds 5-9 instead of 0-4. Question: how much of K12S's gain is the luck of its five seeds? Reported as a control for F and for K12S; |SEQ - SEQ2| is the smallest difference between two networks that means anything, so F also has to beat the
mean of SEQ and SEQ2 by 0.10. SEQ stays the network of the paper bot whichever of the two is higher.
F, data note (before the build): 36 spot pairs. Exchange maintenance leaves holes (0.3-0.5 %): prices are carried flat through them for the sigma of the bars, and a bar with more than 10 missing minutes in it or in the four hours before it gives no fills.

## F and G, selection years (written before the control rows below were run)
| row | %/month | gain over K12C by year | worst year | yearly / full DD | rank correlation 2021..2024 |
|---|---|---|---|---|---|
| SEQ (K12S) | 4.162 | +0.20 +0.72 +0.20 +0.42 | 1.782 | 15.7 / 15.0 | 0.16 0.37 0.35 0.35 |
| SEQ2 (seeds 5-9) | 3.991 | +0.07 +0.40 +0.03 +0.35 | 1.657 | 16.3 / 15.4 | 0.13 0.40 0.38 0.35 |
| SEQH (with 2017-2019) | 4.057 | +0.09 +0.65 -0.04 +0.42 | 1.671 | 16.1 / 15.1 | 0.22 0.36 0.40 0.35 |
F CLOSED: below SEQ and below the mean of SEQ and SEQ2 (4.077). The most recent year is not opened for it.
G: the network is real (0.92 / 0.84 correlation between the two trainings, both above K12C in all four years) but its size was flattered: +0.385 with one set of seeds, +0.214 with the other. The honest gain is about +0.30, and differences below about 0.17 between two networks mean nothing.
Control rows for the quoted figures: SEQ2 at kd 1.7 (G2S2) on the selection years; SEQ2 and G2S2 in the most recent year (already opened for SEQ and G2S). They choose nothing.

## G, control rows
| row | selection years, worst, full DD | most recent year, gain over K12C |
|---|---|---|
| SEQ / SEQ2 at kd 1.2 | 4.162 1.782 15.0 / 3.991 1.657 15.4 | 3.842 +0.189 / 3.830 +0.178 |
| SEQ / SEQ2 at kd 1.7 | 4.742 2.066 17.5 / 4.557 1.810 18.2 | 3.959 +0.306 / 3.973 +0.321 |
The gain in the most recent year repeats almost exactly. Quoted figures are now means of the two trainings: K12S 4.08, G2S 4.65 %/month on the selection years.

# Does the crash network work on coins it is not used for? (registered 2026-12-25 16:22 VN, before the run)
The one improvement in K12S was judged on five coins. The same network (seeds 5-9, same rows, anchors, embargo, cut points from the training fills of the majors) now also forecasts every fill of the 72 other coins in the years after each anchor. Its training always held those coins' earlier fills; the years judged are unseen as for the majors.
Measured per year, 2021 .. 2025 (the last one 2025-09-24 .. 2026-09-23, never looked at on these coins): rank correlation; mean result of a fill weighted with the size factor x0.5 / x1 / x1.5 less the plain mean (sigma), days as clusters.
Confirmed if the sizing gain is positive in all five years and t >= 3 over all of them. If the last year fails, K12S is no longer called an improvement over K12C until the daily score says so.

## Other coins: result (17:16 VN): supported, NOT confirmed by the rule
Gain of the size factor over equal sizes, sigma per fill (one training, seeds 5-9; Binance fills):
| year from 24 Sept. | 2021 | 2022 | 2023 | 2024 | 2025 (most recent, first look on these coins) | all, t over days |
|---|---|---|---|---|---|---|
| 72 other coins (119,800 fills) | +0.038 | +0.054 | +0.070 | **-0.020** | +0.029 | +0.039, t 2.8 |
| the five majors | +0.025 | +0.051 | +0.066 | +0.035 | +0.005 | +0.037, t 3.4 |
Asked were a gain in all five years and t >= 3: four of five and 2.8, so "confirmed" is not reached. In favour: the size of the gain is the same as on the majors, 97 % of the 72 coins gain, the rank correlation is positive every year (0.17 to 0.34), and the most recent year is positive.
The rule's second sentence does not apply (the last year did not fail), K12S keeps its place as leading candidate. Against it: on the majors the last year's gain is almost nothing (+0.005), and in 2024 the fills it enlarged on other coins earned less (+0.02) than those it halved (+0.20).
