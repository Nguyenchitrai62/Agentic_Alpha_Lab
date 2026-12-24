# Third round: few trades, large profit per trade (registered 2026-12-24 12:10 VN, before any result)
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
