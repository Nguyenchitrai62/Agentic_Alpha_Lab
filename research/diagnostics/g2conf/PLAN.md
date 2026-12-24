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
