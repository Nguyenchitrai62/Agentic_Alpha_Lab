# oos_20261224 - replay of the frozen rules on data that did not exist when they were frozen

Written 2026-12-24 BEFORE any price, member row or outcome after 2026-10-15 was looked at.

## Windows
- PRIMARY: 2026-10-09 00:00 .. 2026-12-23 00:00 UTC (75 days). Every rule below was frozen by 2026-10-08.
- SECONDARY (reported, not used to judge): 2026-09-30 .. 2026-12-23 (contains the days already scored by oc_bookoos).

## Rules (no refit, no new parameter)
Harness: research/diagnostics/oc_bookoos/score_oos.py (4 clocks, gate costs, fills from minute 5, stop-first, adverse funding).
Books: 0.8 x v240_O1 + 0.2 x v285_CB, frozen models (cutoffs 2026-09-11 / 2026-09-08). The runners were off from 2026-10-15, so
the member rows are computed now AS OF each bar (ADVISOR_ASOF): a frozen-model replay, NOT live prospective paper. Label it so.
| row | definition |
|---|---|
| G2 | book + dip sleeve (kd 1.7, corr sizing, gross cap 2.0) |
| BOOK / DIP | each leg of G2 alone |
| C2, K2, B7, B7C2 | G2 with the frozen dip-size multiplier of scripts/{chronos,kronos,cascade}_shadow.py |
| X13 | G2 with a constant 1.3x dip multiplier = exposure control for B7 |

## Reported for every row
Total and monthly return, DD (max of close and 1m-marked), trades, win rate, percentile in the historical bootstrap band of the
same length.

## Reading, fixed in advance
- 75 days cannot pass the 5 %/month gate (a zero-edge process passes the paper gates 31-38 % of the time at 8-12 weeks).
- WARNING if G2 is below the 5th percentile of its band or DD > 15 %; STOP-AND-INVESTIGATE if DD > 20 %.
- A tilt is "supported" only if it beats G2 on return without a higher DD; B7 must also beat X13. Supported = keep in paper,
  never a deployment decision. No rule, threshold or model is changed because of this result.
- After this replay the window counts as inspected research data.

## Addendum (still before any outcome)
- The deployed runners use --bear-book, so every row with a book applies the frozen v421 bear rule (BTC 4h open below its 1200-bar mean ->
  long book weights x0.5). The share of bars where it binds is reported.
- Harness check first: `score.py check` must reproduce oc_oosweek3 (2026-09-30..10-07, +1.621 %, DD 0.766 %) from the same logged rows.
- Member check: replayed rows are compared with every row the live system logged up to 2026-10-15.

## Test 2 - is the dip-rebound mechanism still alive? (registered 2026-12-24 before any alt price after 2026-09-24 was fetched)
The five majors give few fills in 75 days. The same frozen ladder on many coins measures the mechanism with far more fills.
EVIDENCE ONLY: trading stays majors-only (user rule).
- Universe: every USD-M perp stored in alts_intraday_20260926 + alts2020_intraday_20260930 (fixed December-2020 list, no selection by
  later performance) that still has archives for the whole window, plus the five majors as a separate group.
- Rule (v178/v181, R2 rungs): bids at 2.5/3/3.5/4/5 sigma below open(T), sigma = std of 360 4h open-to-open returns known at T; bids
  live minutes 5..238; fill on a 1m trade-through at the bid (maker 0.02 %); take-profit limit at bid x (1 + 1.0 sigma), from the minute
  after the fill (maker 0.02 %); otherwise exit at open(T+4h) with taker 0.055 % + max(2 bps, 0.25 x range of that minute); long funding
  0.01 % when a settlement is crossed. 4 clocks (0/1/2/3 h).
- Window: bars T in 2026-10-09 .. 2026-12-22. Same code on 2025-09-24 .. 2026-09-23 as the reference year.
- Statistic: mean net bps per fill, t-statistic over UTC-day clusters (fills on one day are not independent), share of positive days.
- Reading: ALIVE if the day-clustered mean > 0 with t >= 1.65; DEAD if the mean <= 0; otherwise INCONCLUSIVE.

## Test 3 - the MANUAL pipelines the app shows (registered 2026-12-24 02:10 VN, before any of these replays was run)
Same frozen member rows, scripts/forward_trade.py (the code behind the app), window 2026-10-09 .. 2026-12-23, candidates v342_M3, v340_M2, v362 (M4), v367 (M5),
v315, plus the single-clock BOT v321_R2 for reference. Report return, DD, trades, win rate. Reading: WARNING if a row loses more than 5 % or has
DD > 15 %; supported if it is positive with DD <= 15 %. No rule changes.
