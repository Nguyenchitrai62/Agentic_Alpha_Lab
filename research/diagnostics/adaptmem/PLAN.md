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

## Result (selection years, realistic bot execution, 5 paired draws)
| row | %/month | gain | t | worst year | yearly DD |
|---|---|---|---|---|---|
| K12C | 3.777 | | | 1.585 | 16.1 |
| HED | 3.867 | +0.090 | 2.1 | 1.591 | 16.2 |
| HALF | 3.752 | -0.025 | -1.1 | 1.572 | 16.2 |
| RP | 3.751 | -0.026 | -3.2 | 1.569 | 16.1 |
CLOSED: HED misses both the size (0.10) and the t (3) of the rule; the most recent year is not opened. The weights hardly move (sd 0.04-0.06): 90-day results do not tell which member will be right.

## Yield on idle margin (`idle.py`, an assumption, not a back-test of the yield)
A share of the equity in a yield-bearing dollar token that counts as margin (USDe on Bybit: 5.25-7 % a year shown during 2026, collateral value 90-100 % depending on the source; it fell to about 0.95 on Bybit in the crash of 2025-10-10). At a cautious 4 % a year, K12C over five years: 3.87 -> 3.97 (30 %), 4.04 (50 %),
4.15 %/month (80 %); drawdown 16.0 -> 17.1 / 17.8 / 18.9 if the token slips 5 % at the worst moment. It needs no forecasting skill, but it adds the risk that the token itself fails, which no candle shows. A choice for the owner when real money starts; nothing is switched on.
