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
