# Dip ladder spaced by a volatility FORECAST (registered 2026-12-24 08:55 VN, before any run)
Why: the ladder depth, take-profit and stop use sig4 = the 60-day std of 4h returns, which ignores the current volatility and the hour of day. `fcast` showed volatility is the one thing we can forecast. A plain EWMA (`oc_ewmasig`, vectorised
screen) did not help; a fitted forecast with the hour of day was never tried in the full engine.
Forecast: log Garman-Klass volatility of the next 4h bar, ridge on the log volatility of the last 1, 6, 42, 180 bars, sine / cosine of the bar's hour (24 h and 12 h) and a weekend flag; pooled over the 5 coins; refit at each yearly anchor
on bars that ended at least one day before it; times one constant so that the median of forecast / sig4 is 1 on the training rows. Known at the open of the bar it is used for (last input = the bar that just closed).
Rows, everything else exactly G2, 4 clocks, engine_user, gate costs: H1 = ladder sigma is the forecast; H2 = geometric mean of the forecast and sig4. Only the sleeve sigma changes (hook `sig4_sleeve`): the book, the flush counter and the size agents
keep sig4.
Choice on 2021-2024 anchors by the AGENTS.md robust rule. Adopted for paper only if it is picked AND its mean at the same drawdown (scaled) beats G2; then the most recent year is scored once. G2 must reproduce 5.60 / W 2.59.
