# Calibrated price forecast for the 5 majors (registered 2026-12-24 08:30 VN, before any score of it was computed)
Why: the pipeline outputs order weights only. The owner asks for a price prediction. This adds, at every closed 4h bar and for 1, 3 and 7 days ahead: a price range (5 / 10 / 25 / 50 / 75 / 90 / 95 %
quantiles) and P(up), each with its measured quality. It is information for a human; it places no order and changes no bot.
Known before registering: on 75 days (2026-10-09..12-23) the book weights had IC 0.09 / 0.12 / 0.28 at 1 / 3 / 7 days. Those days are therefore NOT a clean test of direction, only of the ranges.
Data: 4h Binance perp candles from 2020-01; walk-forward (out-of-sample) book weights from 2021-09-24 (0.8 x O1 + 0.2 x D2, clock 0). Forecast made at close t, target = close(t+h) / close(t).
Refit every 91 days on an expanding window; a training row is used only if its target ended at least 1 day before the refit. Coins pooled.
Ranges: R0 = trailing 30-day volatility x sqrt(h) x empirical quantiles of the past standardised returns. R1 = HAR regression of the log realised volatility of the next h bars on the log range-based volatility of
the last 1, 6, 42, 180 bars (ridge 1.0), again x empirical standardised quantiles. Quantiles from the training window only.
Direction: D0 = past up-rate (one number). D1 = logistic regression on the book weight (scaled by its past std). D2 = D1 + the 7, 30 and 90 day returns over their volatility. L2 with C = 0.1.
Selection years 2022-09-24 .. 2025-09-23 (the first member year is needed for fitting D1 / D2; ranges also on 2021-22). All scores by year.
Gate, per horizon: range R1 is adopted if its mean pinball loss is below R0 in the pooled selection years and in at least 3 of 4 years, and its 80 % interval covers 76-84 % pooled; if only the coverage holds for R0, R0 is
adopted. Direction is adopted if the Brier skill over D0 is > 0 with the lower 5 % bound of a week-block bootstrap > 0, and > 0 in at least 2 of 3 years; else the page must say "no measurable direction edge" at that horizon.
The chosen rows are scored ONCE on 2025-09-24 .. 2026-09-23 and on 2026-09-24 .. 2026-11-23 (ranges). Numbers are shown to the owner whatever they are.

## Selection years: result (2026-12-24 08:4x VN)
- Ranges: R1 (HAR) PASSES at 1, 3 and 7 days: pinball 80.98 / 143.81 / 228.68 bp against 82.40 / 144.97 / 230.51 for R0, better in 4 / 3 / 3 of 4 years; 80 % interval covers 81.2 / 81.1 / 82.4 %. The gain is small (1-2 %).
- Direction: D1 and D2 FAIL at every horizon (Brier skill +0.01 / +0.01 / -0.19 % and -0.13 / -0.39 / -0.86 %). P(up) from the pipeline is not better than the base rate. Not scored on the last year.
- Timing check: the gross return of weight x bar(t+k) is smooth over k = -1..3, so the weights do not contain the next bar. Their correlation with the next 1 / 3 / 7 day return is positive in all four years (0.02-0.12) while the
  sign is right about 50 % of the time: the book earns from the size of the moves it holds, not from being right more often.
## Amendment A (POST-HOC: written after seeing those correlations; so the selection years only fit it, they do not prove it)
E1 = expected standardised return over h = b x (book weight / its past std), least squares through zero, same walk-forward. Score = out-of-sample R2 against "zero drift". Shown to the owner only if on the selection years
R2 > 0 with a 5 % block-bootstrap bound > 0 or R2 > 0 in all 3 years, AND R2 > 0 on 2025-09-24 .. 2026-09-23 (scored once, together with R1). Real evidence = the prospective log.

## Outcome (2026-12-24)
- E1 (post-hoc) FAILS: R2 +0.39 / +0.41 / +0.48 % but negative in 2022-23 at every horizon and the 5 % bound is below 0. Not scored on the last year, not shown.
- R1 ranges, scored once:
| horizon | share of outcomes inside the 80 % range, last year | 2026-09-24..11-23 | pinball R1 / R0 last year (bp) | mean width last year |
|---|---|---|---|---|
| 1 day | 80.4 % | 80.4 % | 61.5 / 62.9 | 6.4 % |
| 3 days | 84.1 % | 78.9 % | 109.2 / 111.0 | 11.7 % |
| 7 days | 84.9 % | 76.4 % | 178.8 / 181.8 | 18.9 % |
On the two unseen months R1 is level with R0 at 3 and 7 days (101.7 / 101.6, 176.5 / 176.0): the ranges are honest, the improvement over plain 30-day volatility is small.
- DEPLOYED as information: `backend/price_forecast.py` (each 4h cycle, stored before the outcome exists, scored live), `/api/forecast`, panel "Khoảng giá dự báo". No order or bot uses it.
  The live copy fits on the stored candles (since 2021-06) and refits every 91 days.
