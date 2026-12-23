# Proximity placement of dip bids (registered 2026-12-24 02:00 VN, before any run) - a SAFETY rule, not an alpha idea
Why: on 2026-10-12 the PC died with 76 dip bids resting on the (paper) exchange. They all filled during the outage: 3.8x equity of naked longs, no stop.
A live account would have been wiped out. Rule: a dip bid is sent only while the last price is within K sigma of it (sigma = the ladder's own 4h sigma), else it is
withdrawn. If the machine dies in a quiet market, almost nothing rests.
Cost to measure: a rung is lost when the price travelled more than K sigma in the ~1-2 minutes the bot needs. Conservative model: the bid counts as
resting at fill minute f only if the CLOSE of minute f-2 was <= level x (1 + K x sigma); a missed rung is never bought later.
Rows: N05 (K = 0.5), N10 (K = 1.0), N15 (K = 1.5); reference G2. Also reported: gross notional of the bids resting at a random minute (mean, p99, max).
Decision (fixed): take the SMALLEST K whose 5-year mean return loses <= 0.15 pp/month and whose full 5y max DD rises <= 0.5 pp vs G2. No return-based choice.
