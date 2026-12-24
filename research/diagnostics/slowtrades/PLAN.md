# Third round: few trades, large profit per trade (registered 2026-12-24 about 11:30 VN, before any result)
Reason: 14 tests today showed real effects smaller than the fees. These rules hold days to weeks. They come from the public literature with their usual parameters; nothing is tuned here. Honest limit: the rules were published before or during the selection
years, so 2010-2023 is not blind; 2024-2025 is the test that counts.
Costs: 0.055 % + 0.05 % slippage per side, longs pay 0.03 % per calendar day, shorts receive nothing. Signals from the daily bar are filled at the same close (stock perps trade on after 16:00 New York; the extra 0.05 % covers the minutes of delay);
the same rule filled at the NEXT OPEN is reported and must keep Sharpe >= 0.7.
Gate, selection: net Sharpe >= 1.0, >= 75 % of the years positive, above the 95th percentile of 1000 circular shifts of its own positions. Confirmation opened once: Sharpe >= 0.5 and positive. No variants of a closed row today. A pass leads to a paper ledger only.

| id | rule | selection / confirmation |
|---|---|---|
| I1 | SPY QQQ IWM SMH EWY EWJ, 1/6 of equity each: buy when (close - low) / (high - low) < 0.2, sell when > 0.8 or after 10 days | 2010-2023 / 2024-2025 |
| I2 | same funds: buy when the 2-day RSI < 10 and the close is above its 200-day mean, sell when the close is above its 5-day mean or after 10 days | same |
| T1 | SPY and QQQ, half each: hold from the close of the last-but-one trading day of the month to the close of the third day of the next | same |
| V1 | short UVXY at 20 % of equity, reset weekly, only while VIX < VIX3M at the close | 2012-2023 / 2024-2025 |
| G1 | stocks (163 perp names; survivorship noted): opening gap above 5 % either way with volume above 3 times its 20-day mean and a close beyond the open in the gap's direction; trade that direction for 20 days, hedged with SPY, 5 % of equity each, at most 20 | 2010-2023 / 2024-2025; control: random names on the same days |
| U1 | coins with a scheduled unlock of >= 2 % of the unlocked supply on one day (DefiLlama schedules): short from 14 days before to the day of the unlock, BTC hedge, 10 % each, at most 10, stop at +50 % | 2021-09 .. 2025-09-23 / after; control: random coins on the same dates |

## Results (selection periods)
| id | result | verdict |
|---|---|---|
| I1 | 0.39 %/month, Sharpe 0.46 (shifts 95 %: -0.23), next open 0.08 | CLOSED |
| I2 | -0.04 %/month, Sharpe -0.05 | CLOSED |
| T1 | -0.05 %/month, Sharpe -0.04 | CLOSED |
| V1 | 1.52 %/month, Sharpe 0.97 (needed 1.0; shifts 95 %: 0.95), next open 1.11, DD 24.6, 83 % of years positive | FAILS by 0.03, not opened on its own |
| G1 | 0.09 %/month, Sharpe 0.16, 1,088 events | CLOSED |
| U1 | 483 trades, +0.65 % each (t 0.75), Sharpe 0.23, profit from one year only | CLOSED |

## Added P1: the basket (registered 2026-12-24 about 11:45 VN, before opening 2024 and later for any stock row)
Every stock row tested today whose selection Sharpe was positive goes in, good or bad, none dropped: V1, L1 (TQQQ/SQQQ and SOXL/SOXS; the third pair has no perp), I1, G1. Each is scaled to the same volatility measured on 2012-2023, the basket to 8 % yearly
volatility on the same years. It is an overlay on G2 in one margin account (no capital taken from G2). This opens the later years of V1, L1, I1 and G1 once, as a basket; a single row must not be picked from the result.
Test A 2024-01-01 .. 2025-12-31: Sharpe >= 0.5. Test B 2026-01-01 .. 2026-12-22: positive. Test C, G2 + basket against G2 alone, 2024-01-01 .. 2026-09-23: higher Sharpe, higher monthly profit, DD not more than 1 point higher. All three needed.

## P1 result (opened once)
Selection 2012-2023 Sharpe 1.04, 0.67 %/month. A 2024-2025: Sharpe 0.17, 0.09 %/month: FAILS. B 2026: +12.6 %, Sharpe 1.09: passes. C 2024-01 .. 2026-09: G2 5.94 %/month, Sharpe 2.85, DD 13.7; with the basket 6.45, 2.92, 14.4; correlation -0.04: passes.
All three were needed, so P1 is CLOSED. The gain in C comes from 2025-2026 only. V1, L1, I1 and G1 have no unused past data left; only data after 2026-12-24 can judge them.
