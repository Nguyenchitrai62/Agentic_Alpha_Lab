# Profit sources that do not predict BTC (registered 2026-12-24, before any result was seen)
Five sources side by side, same yardstick: daily net returns at gross 1, %/month, Sharpe, drawdown, yearly returns, correlation with G2 where the dates overlap. A row goes on to a paper ledger only if on its SELECTION period the net Sharpe is
>= 1.0, >= 75 % of the years are positive, it beats its control, and on the CONFIRMATION period (opened once, only for rows that passed) the net Sharpe is >= 0.5. Everything else is closed. No further variants of a closed row today.
| id | source | rule | selection / confirmation |
|---|---|---|---|
| E1 | exchange announcements | short every coin named in a Binance spot "will delist" notice, 7 days | to 2025-09-23 / after |
| E2 | | short coins that newly get the Monitoring Tag, 7 days | same |
| E3 | | short coins named in "will list" notices that already have a perp, 7 days | same |
| O1 | US stocks / ETFs, overnight | each day rank ~190 names (existing in 2015) by the trailing 60-day mean of (overnight - intraday) return; long the top fifth, short the bottom fifth from the close to the next open | 2010-2023 / 2024-01 .. 2025-12; then the real perps of 2026 |
| O2 | | O1 plus the opposite position from the open to the close | same |
| W1 | stock perps at the weekend | return from the Friday close (21:00 UTC) to Monday 00:00 UTC, minus the cross-section mean; position AGAINST it until Monday 15:00 UTC, equal weights by rank | first half of the weekends / second half |
| N1 | news and flushes | G2 dip fills (21.5k): is the result worse when the headlines of the 2 hours BEFORE the fill are in the top fifth of that hour of the week (trailing 90 days)? | to 2025-09-23 / after |
| F1 | funding (LABELLED: actual funding, against the project's rule that shorts receive nothing) | weekly, among the 60 most traded perps, the 10 with the highest trailing 7-day funding: long spot, short perp | to 2025-09-23 / after |
Costs. E: entry at the open of the first 4h bar that starts >= 5 minutes after the notice; 0.055 % + 0.10 % slippage per side, BTC hedge of equal size at 0.055 %; funding max(actual, 0.01 % per 8 h) against us; stop +50 %; per event 10 % of
the equity, at most 10 at once. O: 2 bps in, 5.5 bps out (gate); 2 + 2 and 5.5 + 5.5 reported. W: 5.5 bps per side. F: 0.31 % per round trip of the pair, basis moves ignored. Controls: E = the same number of random coins older than 90 days on
the same dates (40 draws, 95th percentile of the mean); O = names ranked at random (20 draws); W = none (sign test over weekends); N = fills shuffled within the month; F = none.
Known weaknesses, written down now: the stock list comes from memory and Yahoo has no dead tickers (BBBYQ etc. may be missing), so level returns of long rows are flattered, long-minus-short rows less; Yahoo's open is the official auction, not a
perp price; the stock perps exist only since 2025-12.

## Results so far (selection periods)
| id | result | verdict |
|---|---|---|
| O1 | gross 3.1 bps a day (random names: 95 % below 0.25), net at gate costs -0.94 %/month, Sharpe -1.9; even at 2 + 2 bps -0.21 | CLOSED: real, smaller than the fees |
| O2 | -2.17 %/month, Sharpe -2.5 | CLOSED |
| F1 | gross 0.98, net 0.23 %/month, Sharpe 1.27, DD 7.0, years -0.2 / -1.5 / 12.7 / 0.2 | CLOSED (2 of 4 years positive) |
| N1 | fills after heavy news +12.2 bps, otherwise +22.6; difference -10.4, 31st percentile of shuffles, sign 3 / 1 by year. Decision time = start of the 4h window, because the stored fills carry only the exit time (deviation) | CLOSED |
Descriptive (`shock.py`): 113 BTC shocks above 5 sigma in an hour; headlines run at 0.86x normal in the hour before, 1.25x in the hour itself, 1.75x in the hour after. No reliable continuation or reversal afterwards. News source: The Block
(Cointelegraph's sitemap was re-stamped in August 2026, so its times are useless).
| E1 | 23 trades in four years (many names have no liquid perp), mean +6.5 % per trade against +1.0 % at the controls' 95th percentile, 0.28 %/month, Sharpe 0.47 | CLOSED: probably real, far too rare |
| E2 | not testable: the notices sit in the general news list, which the exchange throttles | NOT RUN |
| E3 | 24 trades, mean +6.1 % (controls' 95 %: 4.2), 0.26 %/month, Sharpe 0.38 | CLOSED: too rare |

## Added source M1 (registered 2026-12-24 10:25 VN, before its run)
Trend on other asset classes that trade as perps on the same exchange: SPY QQQ IWM SMH EWY EWJ FXI GLD SLV USO UNG XLE. Position = mean of the signs of the 21 / 63 / 252-day returns, scaled to 10 % yearly volatility per instrument (60 days, cap
2 x), equal risk, portfolio at 1 / 12 each times a constant that gives 15 % yearly volatility on 2010-2013 only; decided on Friday's close, held from the next close. Cost 5.5 bps per side, longs pay 5 % a year, shorts get nothing. Selection 2014-2023,
confirmation 2024-2025. Control: the same with buy-and-hold signs. Same gate; one row, no variants.

## Final results of the round
| M1 | cross-asset trend 2014-2023: -0.20 %/month, Sharpe -0.10, DD 34.9 (buy and hold after the same costs: 0.02) | CLOSED |
| W1 | first 22 weekends: +13.4 bps net each (t 0.44), Sharpe 0.68, 59 % positive, IC -0.05; only 8 names until March | CLOSED |
Nothing passed its selection gate, so no confirmation period was opened: 2024-2025 stocks, coins after 2025-09-23 and the last 23 weekends are still unused.
Worth remembering: exchange notices (E1, E3) earned about 6 % per trade, above random coins, but happen about a dozen times a year together. The stock / ETF / commodity perps (274 on Binance, about 340 on Bybit) are a new, liquid market; stored 1h klines and
funding since 2025-12 are in data/raw/newsources_20261224.
