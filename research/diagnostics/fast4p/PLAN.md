# Fast flush only: withdraw a dip bid while the price creeps towards it (registered 2026-12-24 02:00 VN, before any engine run)
Screen (screen.py, selection years 2021-09-24 .. 2025-09-23 only, G2 fills of the engine): net return per fill grows monotonically with the distance (in 4h sigmas)
between the close two minutes before the fill and the bid: < 0.25: +1.6 bps, 0.25-0.5: 10, 0.5-1: 20, 1-1.5: 28, 1.5-2.5: 42, > 2.5: 67. Mechanism: a
fast flush is forced selling that rebounds, a slow drift is information. (The screen used the same years that select the rule: folds and the last year decide.)
Rule: at fill minute f the bid counts as withdrawn if the CLOSE of minute f-2 was <= level x (1 + K x sigma) (known >= 1 minute before, bot cycle 20 s);
a withdrawn rung is not bought again in that bar. Everything else = G2.
Rows: S25 (K = 0.25), S50 (K = 0.5), S50K (K = 0.5, dip multiple 1.7 -> 2.1, budget scaled with it, gross cap 2.0 unchanged). Reference G2.
Selection: robust criterion on 2021-2024 + folds. The most recent year is scored once for the pick, only if the pick is not G2. If a row is picked: placebo =
withdraw the same share of fills at random (20 seeds, ledger level) and the 75-day window as a labelled extra. No further variants.

## Outcome of the registered run: S50K picked on dev (5.693 / worst 2.611 / DD 16.93 vs G2 5.601 / 2.588 / 16.91); last year once: 5.152 / DD 11.04 vs 4.648 / 12.90
## Controls (registered 2026-12-24 02:05 VN after that outcome, before they were run). They can only REJECT S50K, no control row can be picked.
- X21: dip multiple 2.1 WITHOUT the rule (is it only size?).  - P1-P3: multiple 2.1, 40 % of the rungs withdrawn at random (seeds 1-3).
- L3 / L5: S50K with the close of minute f-3 / f-5 (slower bot).
- 75-day window 2026-10-09 .. 12-23: S50K vs G2 (4-clock mix, score.py).
S50K is "supported" (paper candidate) only if: 5y return/DD ratio above X21 AND 5y mean above every P row AND L3 5y mean >= G2 5y mean. The window is reported, not a gate.

## Outcome of the controls: REJECTED (first condition fails)
| row | 5y %/month | worst year | max DD | return/DD | last year | 75 unseen days |
|---|---|---|---|---|---|---|
| G2 | 5.410 | 2.588 | 16.91 | 0.320 | 4.648 / 12.90 | -8.13 / 15.17 |
| S50K | 5.585 | 2.611 | 16.93 | 0.330 | 5.152 / 11.04 | -6.35 / 14.66 |
| X21 (size only) | 6.041 | 2.934 | 18.08 | 0.334 | 4.690 / 14.11 | -12.10 / 18.55 |
| L3 / L5 (slower bot) | 5.766 / 5.889 | 2.280 / 2.587 | 17.29 / 17.45 | 0.333 / 0.337 | 5.219 / 5.017 | - |
| P1-P3 (random 40 %) | 4.925 / 4.693 / 4.892 | 2.39 / 1.94 / 2.18 | 15.0 / 15.4 / 15.2 | 0.31-0.33 | 4.30-4.44 | - |
The rule carries information (+0.75 pp/month over random withdrawal, both conditions 2 and 3 hold) but over five years plain extra size buys the same return per
unit of drawdown. Its advantage is only in the newest 15 months. By the fixed rule it is NOT a paper candidate. Hypothesis kept: score S50 / S50K vs G2 with
score_fast.py on days after 2026-12-24 only. No bot code was written.
