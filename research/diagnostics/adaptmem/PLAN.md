# Should money follow the member that is right at the moment? (registered 2026-12-24 about 20:25 VN, before any run)
`onemodel` suggested that the members' differences carry the profit. Their weights are fixed: A (whale flow) 0.4, B (options) 0.4, D (Coinbase premium) 0.2. Never tested: weights that change with each member's own recent result.
Each group's paper result per 4 h bar = its positions decided two bars earlier x the last open-to-open return, minus 2 bps x turnover: known at the decision. Window 90 days, the fixed weights until 60 days are known. New weights are scaled so that they sum to 1; the engine's vol target does the rest.
| row | weights |
|---|---|
| REF = K12C | fixed 0.4 / 0.4 / 0.2 |
| HED | fixed x exp(0.3 x trailing Sharpe, clipped to +-3) |
| HALF | a group whose trailing result is negative counts half |
| RP | fixed / trailing volatility |
Harness and draws of `realcombo` (Bybit, bot delay, slipping stops, 2 bps beyond; trend x1.0, dips x1.2 with C2).
Rule: mean paired gain >= 0.10 %/month with t >= 3, positive in >= 3 of 4 years, mean worst year not lower, yearly DD not higher by more than 0.5; the best mean worst year wins. The most recent year can veto (gain > 0, t >= 2). No other row.
