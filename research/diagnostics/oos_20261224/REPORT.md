# Frozen rules on data they had never seen: 2026-10-09 .. 2026-12-23 (75 days)

Label: frozen-model REPLAY (the paper runners were off from 2026-10-12), full engine, 4 clocks, gate costs. Pre-registration: PLAN.md. The window is now
inspected research data; no rule was changed because of it.

| row | total % | %/month | DD % | win % (all trades) | percentile of 5y history |
|---|---|---|---|---|---|
| G2 (deployed) | -8.13 | -3.38 | 15.17 | 60.4 | 2.6 |
| book alone | +14.94 | +5.81 | 5.85 | 64.7 | 63.9 |
| dips alone | -9.67 | -4.04 | 12.67 | 59.1 | 1.7 |
| K2 (Kronos tilt) | -6.92 | -2.87 | 13.70 | 60.5 | - |
| C2 (Chronos tilt) | -8.19 | -3.41 | 16.96 | 60.7 | 2.5 |
| B7 (cascade x1.5) | -8.64 | -3.60 | 17.13 | 61.5 | 2.5 |
| B7C2 | -6.12 | -2.53 | 17.21 | 62.2 | 3.3 |
| X13 (constant 1.3x dips) | -12.07 | -5.08 | 18.72 | 60.6 | 0.3 |

Market in the window: the five majors fell 41 % on average (BTC 81,711 -> 48,020; worst day 2026-12-04: -14.6 % on average).

Earlier 75-day windows with the majors down more than 35 % (89 overlapping windows, 2022 and 2025-26): G2 median +9.0 %, worst -5.4 %. So the crash alone does not explain -8.1 %.

## Reading by the rules fixed in advance
- WARNING: G2 is below the 5th percentile and DD > 15 %. Not STOP (DD <= 20 %).
- K2 is the only tilt that is "supported" (less loss AND lower DD than G2; better on 2 of 4 clocks, so the margin is thin). It still lost money. B7 beats its exposure control X13 but
  not G2's DD. Supported = stays in paper.
- Test 2 (dip rebound mechanism on 5 majors + 64 alts): DEAD by the fixed rule (mean -21.9 / -33.8 bps per fill, t -0.98 / -0.61). The loss sits in one crash day
  (2026-12-04); without it: majors -0.5, alts +28.9 bps. One quarter cannot separate "dead" from "unlucky".

## Why G2 lost while its book won
Dip rungs are x1.5 when the book is long the coin and x0.5 otherwise, so in Oct-Dec the ladder was largest exactly in the coins and weeks that crashed: dips cost
about 20 points inside G2 while the book earned about 14.

## Follow-ups run the same night (pre-registered, selection on 2021-2024 only)
| question | answer |
|---|---|
| Is the x1.5/x0.5 lean wrong? (`align4p`) | No. (1.5, 0.5) 5.60 %/month beats (1, 1) 5.01 and (0.5, 1.5) 3.64 in all four selection years and all folds. Kept. |
| Would a book-heavier mix be better? (`alloc4p`) | No. book x1.5 / dips x0.5: 4.84; x1.25 / x0.75: 5.30; G2 5.60. Kept. |
| Is the dip edge decaying? (`align4p/decay.py`) | Per-trade edge by year: +8.9, +7.9, +16.6, +52.3, +4.3 bps; day-clustered t = 0.4, 0.4, 1.0, 6.0, 0.3. Most profit comes from a few strong-trend quarters. Not a steady decline, but far less certain than the headline 5.4 %/month suggests. |
| What is realistic? (`expect.py`) | 5y Sharpe 2.57; the best of 330 worthless strategies would show 1.24, so skill is likely real but inflated. Keeping half of the edge: median 2.4 %/month, 15 % chance of a losing year, 30 % chance of DD > 20 % within a year. |
| Skip dips the price only creeps into? (`fast4p`) | Informative (fast flush +67 bps per fill, slow drift +2) but over 5 years no better than plain extra size (return/DD 0.330 vs 0.334): rejected by the fixed rule. |

## Test 3 - pipelines of the app on the same 75 days (scripts/forward_trade.py, single clock, `manual.py`)
| pipeline | total % | %/month | DD % | trades (dip / book) | win % | reading fixed in advance |
|---|---|---|---|---|---|---|
| M1 v315 (book only) | +6.70 | +2.67 | 9.99 | 0 / 74 | 62.2 | supported |
| M2 v340 (one dip limit) | -4.12 | -1.69 | 9.69 | 102 / 74 | 62.5 | neutral |
| M5 v367 | -13.16 | -5.56 | 18.22 | 147 / 62 | 64.1 | WARNING |
| M3 v342 | -13.32 | -5.63 | 18.18 | 147 / 69 | 61.1 | WARNING |
| M4 v362 | -13.49 | -5.71 | 18.22 | 147 / 65 | 60.4 | WARNING |
| R2 v321 (bot, one clock) | -12.91 | -5.45 | 18.44 | 412 / 75 | 59.3 | WARNING |

The order is the order of dip exposure. The app lists M5 first because of its past-year numbers; on new data M5, M4 and M3 lost 13 %. A person who follows the app
by hand should use M1 or M2 until the dip pipelines have recovered on new data. 75 days are too few to retire anything.

## Decision table for the new paper run (`decision.py`, fixed 2026-12-24)
Stop / go on the total return of `paper_d17bfg2` since 2026-12-24: 13 weeks -7 % / +12 %, 26 weeks -3.5 % / +17.5 %; in between: continue on paper. Stop = 5th percentile if the
back-tested edge is fully real, go = 80th percentile if there is no edge. Power is low: with no edge at all the run is stopped at 26 weeks only 48 % of the time.
The -8.1 % of the 75-day replay would itself be a stop reading.
