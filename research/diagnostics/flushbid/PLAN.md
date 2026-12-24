# A bid that follows the price and only fills in a one-minute crash (registered 2026-12-24 about 21:10 VN, before any run)
Facts behind it: the dip edge sits in flushes of one or two minutes (`near4p`; `fast4p`: fast flush +67 bps per fill, slow drift +2). Today's bids are fixed for four hours below the bar's open, so they also fill when the price only creeps down. `fast4p` withdrew such bids; nobody tested a bid that is
moved every minute. Bot only (five orders amended once a minute).
Rule for each of BTC ETH SOL BNB XRP: at the close of minute m a buy limit is set at close(m) x (1 - d), alive for the next minute only, then set again. d = c x sigma, sigma = standard deviation of the last 360 four-hour returns known at the current bar's open. Filled when the next minute's low is
2 bps below it (maker 0.02 %). Take-profit limit at the bid + d / 2 (maker), valid from the minute after the fill, filled only on a trade 2 bps beyond. Stop at the bid - 2 d (market 0.055 %, filled half-way to the minute's low); if the fill minute itself reaches the stop, it is a stop. Otherwise sold
at market 60 minutes after the fill (0.055 % + 2 bps). No new bid in a coin while it holds one. Funding 1 bp when a settlement is crossed.
Variants (only these): c = 0.5, 0.75, 1.0. Prices: Bybit 1m (Binance before the listing); Binance 1m as second venue; Binance 2020-01 .. 2021-09 as years never used for this.
Gate on 2021-09-24 .. 2025-09-23, Bybit: mean net result per fill > 0 in every one of the four years, t over UTC days >= 3, at least 40 fills a year, and the same sign on Binance and in 2020-21. Of the variants that pass, the one with the highest t. Then, as a separate step written before its run, it is
added to K12C as a sleeve. The most recent year and the 75 unseen days stay closed until then. A latency row (the bid uses the close of minute m-1) is reported for the chosen variant.

## Result: CLOSED, decisively
Net per fill on the selection years, Bybit: c 0.5 -19.9 bps (t -10.1), c 0.75 -23.5 (-6.7), c 1.0 -22.5 (-3.5); every year negative, every coin negative, Binance the same, 2020-21 worse (-26 to -36). Win rate 74-76 %, but the 20-23 % of stops cost more than the profits. One minute later: worse. No later data opened.
A one-minute crash is not a bargain by itself; the four-hour ladder earns because it sits deeper than the whole move, not because of speed.
