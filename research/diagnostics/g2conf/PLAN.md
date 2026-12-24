# Should strong signals get more money? Dose-response of size to confidence in G2 (registered 2026-12-24 about 15:35 VN, before any run)
Owner's suggestion: a signal should come with its size; high confidence = more, weak = little or nothing. G2 already does this: book size is proportional to the model output |w| (nothing is opened below 0.05), and a trained agent sets every dip bid to x0.5 / x1 / x1.5.
Earlier tests cut or scaled by OTHER confidence measures (member agreement, clock agreement, skipping the weakest quarter): closed. Not tested before: the slope itself.

Rows (four clocks, engine, costs and 10 paired noise draws of `g2noise`; same average exposure as G2: every changed row is rescaled by the ratio of trailing 90-day mean sizes, known at the decision):
| row | book size | dip size |
|---|---|---|
| REF | |w| | agent |
| B0 (control) | same size for every signal with |w| >= 0.05 | agent |
| B15 | |w|^1.5 | agent |
| D0 (control) | |w| | no agent, all x1 |
| D2 | |w| | agent squared (x0.25 / x1 / x2.25) |
| BD | |w|^1.5 | agent squared |

Reading: if B0 / D0 are worse than REF, the confidence carries money. B15, D2, BD can be adopted (paper only) under the rule of `g2noise`: mean paired gain >= 0.10 %/month on the selection years with t >= 3, positive in >= 3 of 4 years, mean worst year not lower, mean yearly maximum DD
not higher; then the most recent year can only veto (gain > 0, t >= 2). Highest mean worst year wins among survivors.
Descriptive, selection years only, clock 0: return per unit of position over the next 4 h and next 24 h by fifth of |w|; return of dip fills by agent size. Shown on the page only if stronger groups are better in at least 3 of the 4 years.

## Result of round 1 (selection years, 10 paired draws; G2 without noise 5.601 reproduces)
| row | %/month | gain | t | worst year | max yearly DD |
|---|---|---|---|---|---|
| REF | 5.519 | | | 2.640 | 17.15 |
| B0 equal book sizes | 4.427 | -1.09 | -26.9 | 1.847 | 17.30 |
| D0 equal dip sizes | 5.239 | -0.28 | -7.9 | 2.633 | 17.79 |
| B15 | 5.835 | +0.32 | 8.1 | 2.768 | 18.46 |
| D2 | 5.591 | +0.07 | 1.7 | 2.550 | 16.87 |
| BD | 5.986 | +0.47 | 8.1 | 2.742 | 18.08 |
Confidence carries money. No row passes: B15 and BD raise the drawdown, D2 gains too little.
M5 trend trades of the selection years by opening size: 5-10 % of equity: 577 trades, +0.23 % each, 9 % of the profit; 10-20 %: 157, +2.04 %, 31 %; above 20 %: 49, +4.64 %, 60 % (stored single-clock replay).

## Round 2, written before its runs (2026-12-24 about 15:50 VN; formed after seeing round 1, so the selection years are used a second time)
A. G2 at equal risk: BD90 and BD80 = BD with every book weight x0.9 / x0.8. Same rule as round 1.
B. MANUAL M5, weak signals not opened at all (only the opening is stopped, exits stay as they are). Four clocks each scored ALONE (a person follows one) and averaged; 10 paired draws. Rows: M5; SK10 = open trend positions only when |w| >= 0.10; P15 = |w|^1.5 at equal average size; PS =
both. Orders per week are counted. Adopt for the page's paper pipeline if either (1) mean gain >= 0.10 with t >= 3, worst year and DD not worse by more than 0.10; or (2) at least 30 % fewer trend orders with mean and worst year not lower by more than 0.10 and DD not higher by more than 0.10
(easier at the same result). Highest mean among those that pass. The most recent year can only veto: gain > 0 with t >= 2 for (1), loss not above 0.10 for (2).

## Result of round 2 (selection years)
| row | %/month | gain | t | worst year | DD | verdict |
|---|---|---|---|---|---|---|
| BD90 | 6.150 | +0.63 | 14.3 | 2.766 | 17.34 | fails on DD (+0.19) |
| BD80 | 6.229 | +0.71 | 14.6 | 2.569 (REF 2.640) | 16.69 | fails on the worst year (-0.07) |
| M5 (4 clocks alone, averaged) | 4.21 | | | 0.30 | 23.92 | 3.8 trend fills a week |
| SK10 | 4.14 | -0.07 | -1.2 | 0.05 | 24.76 | CLOSED: 2.0 fills a week, but worst year -0.25 and DD +0.8 |
| P15 / PS | 4.01 / 3.97 | -0.20 / -0.24 | -3.2 / -3.4 | -0.63 / -0.42 | 27.3 | CLOSED |
M5 by clock without noise: 6.03 / 2.32 / 4.28 / 3.71 %/month, DD 18.0 / 33.2 / 21.5 / 24.0: the clock on the page is the lucky one.

## Final check, written before its runs (2026-12-24 about 16:15 VN)
One finalist, BD85 (book |w|^1.5 x 0.85, dips agent squared). It is an interpolation after two looks at the selection years, so passing them is necessary but proves little. Control REF85 = G2 with book x0.85. No other factor will be tried.
Candidate for paper only if ALL hold: (1) the rule of round 1 on the selection years; (2) better than REF85 there; (3) most recent year: gain > 0 with t >= 2 and DD not above REF by more than 0.5; (4) 75 unseen days (2026-10-09 .. 12-22, frozen replay, one run): return not lower and DD not higher than G2 by
more than 0.5 point each.

## Result of the final check: CLOSED
| row | selection years | most recent year | 75 unseen days (with the deployed dip agents) |
|---|---|---|---|
| REF (G2) | 5.519, worst 2.640, DD 17.15 | 4.557, DD 12.83 | -7.67 %, DD 15.71 |
| REF85 | +0.285 (t 15.6) | -0.432 (t -13.8) | -10.85 %, DD 17.15 |
| BD85 | +0.661 (t 14.2), worst 2.666, DD 17.04 | **-0.731 (t -12.0)**, DD 14.07 | **-13.91 %**, DD 17.74 |
BD85 passes the selection years and fails both unseen sets clearly. The present proportional sizing stays. A t of 14 over noise draws says nothing about other years: three looks at the selection years were enough to find a slope that does not travel.
What stands: equal sizes lose 1.09 %/month (selection years), so size must follow confidence, in proportion.

## Side finding: the scorer of new data left out the dip agents
`score.py` / `prospective_g2.py` gave every dip bid size x1 and the default take-profit, while the deployed plan uses the frozen v321 agents. Fixed 2026-12-24 16:40 VN, before any trade had been scored from the start date; the agents now used equal the live plans on 100 of 100 bids.
75 days: G2 -8.13 % / DD 15.17 -> -7.67 % / 15.71; C2 -8.19 / 16.96 -> -6.96 / 17.11; dips alone -9.67 -> -10.22. The reading (WARNING) does not change.

## Page
Trend orders carry a label from the size the model asked for: strong >= 20 % of equity, medium 10-20 %, weak below. Stronger groups were better in 3 of 4 selection years (the display rule); most recent year +2.72 / +2.46 / +0.61 % per trade. Dip bids show the agent's size factor only, no claim: in the most recent year x1.5
bids did worse than x1 (+0.09 vs +0.45 %).
