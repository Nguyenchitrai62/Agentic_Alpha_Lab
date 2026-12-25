# Which hand-written rules of the dip ladder earn their place? Judged on coins that never chose them (registered 2026-12-25 17:20 VN, before any run)
Sister of `rules_alts` for the other half of the system. The ladder's target (1 sigma), stop (4 sigma on 5-minute closes, 8 sigma backstop), holding time (to the end of the 4 h bar) and depths (2.5 to 5 sigma) were picked on the five majors.
Fills: every coin of the 77 (alts on clocks 0 and 2, majors on all four), Binance 1m candles, 2021-09-24 on; bids from minute 16, 2 bps beyond for entry and target, stops sold half-way to the next minute's low, gate fees, 1 bp funding when 00 / 08 / 16 UTC is crossed. Depths 2.0 .. 5.0; results in sigma of the coin, cut to +-6 as for the network, equal weight per fill, no network, no agents.
One change each against the rules in use (target 1, stop 4, to the bar's end), same fills at 2.5 .. 5 sigma:
target 0.5, 1.5, 2, none | stop 2, 6, backstop only | held 4 h or 8 h beyond the bar's end. That is nine.
Judged on the 72 other coins, years from 24 September 2021 .. 2024; the year from 2025-09-24 only confirms.
A variant beats the rule in use if the paired gain per fill is > 0 with t >= 3 (days as clusters), in all four years, and in the confirming year. It then gets one run in the engine on the majors (selection years, most recent year, 75 days) and must not lose in the latter two.
Reported besides, no decision: the plain result per depth and year on the 72 coins and on the majors, that is, whether the ladder itself works elsewhere.

## Result on single fills (17:22 VN; 119,446 fills of 2.5 to 5 sigma on 72 coins, 21,824 on the majors)
| change | 72 coins: gain, t | by year 2021 .. 24 | last year | majors: gain, t | all years there |
|---|---|---|---|---|---|
| target 0.5 | -0.054, -2.8 | | -0.084 | -0.071, -4.0 | |
| target 1.5 / 2 / none | +0.023 / +0.034 / +0.038, t 1.5 / 1.3 / 0.9 | 2021 negative | + | +0.022 / +0.033 / +0.043 | 2021, 22 negative |
| stop 2 | -0.064, -3.8 | negative in all | -0.048 | -0.075, -4.8 | negative in all |
| **stop 6** | **+0.051, 3.1** | +0.053 +0.033 +0.056 +0.065 | +0.017 | +0.040, 3.0 | positive in all |
| **backstop at 8 only** | **+0.067, 3.1** | +0.067 +0.056 +0.064 +0.085 | +0.020 | +0.054, 3.3 | positive in all |
| held 4 h / 8 h longer | +0.013 / -0.001, t 0.4 / 0.0 | mixed | + | +0.021 / -0.009 | mixed |
Two PASS. The ladder as it is earns +0.019 (t 0.3) on the 72 coins and +0.100 (t 2.0) on the majors: the edge of the plain ladder is not general, which is a warning of its own.
## Engine run on the majors (details written 17:30 VN, before the run)
S6 = close stop at 6 sigma, BO = no close stop, only the 8 sigma exchange stop; both on K12S. The risk budget keeps counting 4 sigma per rung, so the same rungs are taken as today. The stop is still an attached market stop on every rung.
Asked for: most recent year and 75 unseen days not worse than K12S (as registered), and because a wider stop means larger single losses, yearly DD at most 1 point higher in the selection years and in the most recent year. If both variants meet this, the one with the higher worst year. It then replaces the stop in a paper bot next to K12S; K12S itself keeps running unchanged.

## Engine on the majors: result (17:36 VN), neither is adopted
| K12S with | selection years, yearly DD | by year | most recent year, DD | 75 unseen days, DD | mean dip there |
|---|---|---|---|---|---|
| stop 4 (in use) | 4.16, 15.7 | 1.78 2.73 3.68 8.59 | 3.84, 12.4 | -2.94 %, 12.6 | -49.5 bps |
| S6 | 4.26, 15.9 | +0.08 +0.02 +0.36 -0.06 | 3.86, 13.1 | **-3.42 %**, 12.8 | -48.4 bps |
| BO | 4.54, **17.3** | +0.27 -0.09 +1.34 -0.01 | 3.90, 13.1 | **-3.48 %**, 12.7 | -48.3 bps |
S6 was asked not to be worse in the 75 days and is, by 0.5 points; BO also breaks the drawdown limit. Both stay out of the paper bots. S6 goes on the daily score as K12S6.
For the next test of this kind: "not worse" without a margin turns down about half of all small true gains, since one replay of 75 days carries noise of that size. The margin has to be written before the run; it is not added afterwards here.
What stays from this study: early targets and tight stops cost money on every group of coins and in every year; the stop in use is on the tight side; the value at stake in the account is small (0.0 to 0.1 %/month). And the plain ladder has no clear edge on other coins (+0.019 sigma, t 0.3, against +0.100, t 2.0 on the majors).
