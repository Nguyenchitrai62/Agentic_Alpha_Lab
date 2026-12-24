# Second round of new profit sources (registered 2026-12-24 10:55 VN, before any result)
Known before registration: only data sizes, today's vault list and mean funding per stock perp (looked at 10:44, whole sample; so C1 is not blind to the average gold funding).
Gate, selection period: net Sharpe >= 1.0; >= 75 % of the years positive (samples under two years: t >= 2 instead); above the 95th percentile of its control. A row that passes opens its confirmation period once and needs Sharpe >= 0.5 there.
No further variants of a closed row today. A pass leads to a paper ledger only, no live orders.

| id | source | rule | selection / confirmation | control |
|---|---|---|---|---|
| H1 | copy public Hyperliquid vaults | every 28 days: vaults with equity >= 100k USD and age >= 120 days, top 10 by Sharpe over the past 120 days, equal weight, 10 % of each period's gain goes to the leader. Signal uses points up to the date, results start at the first later point | 2024-01 .. 2025-09 / 2025-10 .. 2026-12 | 1000 draws of 10 random eligible vaults |
| H2 | HLP vault alone | hold | same | none (first two rules) |
| X1 | funding gap Binance / Bybit, same coin | Mondays: 10 coins of the 40 most traded with the largest absolute 7-day funding gap; long where funding is lower, short where higher; actual funding (LABELLED); 0.075 % per leg and side | 2021-09-24 .. 2025-09-23 / after | none |
| C1 | gold funding | short XAUUSDT perp, long PAXGUSDT perp, equal size, actual funding (LABELLED), price difference included, 0.055 % per leg and side, re-hedged monthly | first half of XAU history / second half | none |
| L1 | decay of leveraged ETFs | short both TQQQ and SQQQ, SOXL and SOXS, UPRO and SPXU (those stored), half each, back to equal size every Friday; 5.5 bps a side; no funding income | 2011-2023 / 2024-2025 | none |
| D1 | dips of stock / ETF perps while the US market is shut | the 30 most traded names of the past 5 days; every 4h window starting 22, 02, 06 UTC and all weekend windows: bids at 3 and 4 sigma below the window open (sigma = std of the past 30 window returns of the same class), take profit 1 sigma, stop 8 sigma, else market exit at the window end. 1h bars: no take profit in the fill hour, stop first. Maker 0.02 %, taker 0.055 %, 1 bp funding against us. 2.5 % of equity per bid | before 2026-08-15 / after | same rule with random fill windows' returns (long at the open of random windows of the same names) |
| D2 | same dips, windows with the US market open | 10, 14, 18 UTC on weekdays | same | same |
Vaults were downloaded if their largest absolute profit or loss was above 10,000 USD (closed ones included).

## Results (selection periods)
| id | result | verdict |
|---|---|---|
| C1 | +1.04 %/month on one leg, funding +13.7 % a year net, price difference -0.5; Sharpe 1.82 but t 1.27 over 177 days | CLOSED (needed t >= 2) |
| L1 | 0.36 %/month, Sharpe 0.64, 12 of 13 years positive, most of it in 2020 and 2022 | CLOSED (Sharpe) |
| D1 | 689 fills, -3.9 bps each, Sharpe -0.38 | CLOSED |
| D2 | 180 fills, -13.0 bps each, Sharpe -0.45 | CLOSED |
| X1 | gross 0.58, net -0.14 %/month, 1 of 4 years positive | CLOSED: fees eat the gap |
| H1 | top 10 vaults -3.47 %/month, Sharpe -0.43; all eligible -4.72; information coefficient -0.02 | CLOSED: past Sharpe does not carry over, several vaults go to zero |
| H2 | selection 2.41 %/month, Sharpe 3.29; confirmation opened once: 1.26 %/month, Sharpe 1.49, t 1.65, DD 0.8 (28-day points) | PASSES the gate, weak in practice (below) |

H2 in practice (`hlpmix.py`, descriptive): two intervals (October 2025, January-February 2026) make nearly all of the confirmation profit; without them 0.07 %/month from 2025-10 to 2026-09. Last three quarters: -0.4 / 0.8 / 2.1 %. HLP was never below
zero by more than rounding in G2's ten worst intervals (correlation -0.17), but every share moved from G2 to HLP lowers the profit (G2 alone 4.63, 25 % HLP 3.89, 50 % 3.11 %/month from 2025-10) while Sharpe rises 2.23 / 2.41 / 2.60. Money in the vault
cannot be margin elsewhere; platform risk (JELLY 2025-03, POPCAT 2025-11) is not in these numbers. Use: a possible place for idle money, not a profit engine. No ledger needed: the vault's history is public and can be scored later.
