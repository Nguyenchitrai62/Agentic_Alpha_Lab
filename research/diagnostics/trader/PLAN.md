# A network that decides itself how much of a trend position to hold (registered 2026-12-25 12:45 VN, before any data was built)
Owner: a hand-written exit rule proves little; what is needed is a model that enters and leaves sensibly, with as little hand logic as possible.
What exists: the trend part's direction and size come from six models, its adding / reducing / leaving from rules. Earlier learned traders (v214 value RL, v257 / v282 PPO) learned from the majors' few hundred positions. New here: 77 coins and four clocks as experience, minute data summed to half hours as input, and training straight on the money made after fees, no value estimates and no labels.
## Network
At every 4 h open and for every coin it says a share a of the position the trend signal asks for: 0 = stay out or leave, between = smaller, above 1 = larger. No threshold, no rule about profit, loss or waiting time; it sees the past and its own earlier shares follow from its memory.
Input per bar, all known at the open: 8 half-hour returns, ranges, volumes and taker shares of the last bar (scaled by the coin's 60-day sigma); returns over 1, 3, 7, 28 days; sigma against its own past; the same bar and day of the majors' mean; the trend signal now and its last change; hour of the day.
GRU, two layers of 128, over the coin's own history. Mirrored copies (all directions and the signal turned round) in training and the mean of both in use, so that it cannot learn "coins went up".
Aim in training: mean minus lambda / 2 x variance of  signal x a x next return - 4 bps x |change of position|, all in risk units; lambda is the value that makes "always 1" the best constant (from the training rows), so the network departs from 1 only for what it sees.
Experience: 77 coins, trend signal for them = mean of the signs of the 3, 7, 14, 28 day returns; for the five majors besides that the real signal of the trend part where it exists before the anchor (its forecasts are walk-forward), weight 4. A flag tells the two apart.
Walk-forward: for each anchor only bars that end 7 days before it; the last 180 days of them choose the number of passes (1 to 12), they are not used for the weights. Two independent trainings of three seeds.
## Rows (K12S on Bybit, realistic frictions, 5 paired draws, selection years)
T1: a between 0 and 1 (enter, hold, reduce, leave). T2: a between 0 and 1.5. The stop-loss and take-profit orders stay on every position as a safety net.
In the engine the share multiplies the wanted size at the entry and at every later bar; a share below 0.1 means out (the exchange's minimum order needs some such value). The once-a-day pause and the size band of the old rules are switched off for changes the network asks for, except that changes below 10 % of the full size are not sent.
Controls for a row that passes: a constant share equal to its mean, and its shares with whole days shuffled inside the year.
Pass: in both trainings gain >= 0.10 %/month over K12S with t >= 3; mean of the two: better in >= 3 of 4 years, worst year not lower, yearly DD not more than 0.5 higher; ahead of both controls. Then the most recent year once.
If it fails, what is closed is this network with these inputs, not learned exits.

## Found on the way: fewer hand rules (12:45 VN; the networks are still training, none of their results is known)
The runner reproduces K12S exactly with the old rules and a share of 1 (row X). Row E0, meant only as a control (share always 1, but without the "one size change a day" pause and with a 10 % band in place of max(3 %, 40 %)), earns 4.56 against 4.16 %/month: by year +0.26 -0.09 +0.60 +0.83, t 16.8, worst year 1.78 -> 2.05, yearly DD 15.7 -> 16.5.
It was not registered as a candidate, so it gets its own test now. The t compares draws of the same history and says nothing about luck in time.
### Follow-up F (registered now)
Rows: the freed execution with a band of 5, 10, 20 % (F05, F10 = E0, F20). At most one limit order per coin, clock and 4 h bar in all of them.
1. Choice on the selection years by the project's robust rule: DD (yearly and full) <= 20, no losing year, better than K12S in >= 3 of 4 years, then the highest worst year. It must sit on a plateau: the other two rows gain >= 0.15 as well.
2. The chosen row with maker 0.04 %, taker 0.07 % (cost stress, K12S under the same) still gains >= 0.15. More orders must not live on the low fee.
3. Then once: the most recent year: gain > 0 with t >= 2, DD not more than 1 point higher; and the 75 unseen days (trend part alone, Bybit): not worse than the old rules by more than 1 point.
All passed -> paper bot next to K12S. The networks T1 / T2 are judged as registered, and besides against E0, since only that difference is theirs.
The owner's executable rule of 2026-09-28 (no continuous rebalancing) was written for a human or a slow bot; the bot now acts within seconds and still sends discrete limit orders only. MANUAL is not touched.

### F, steps 1 and 2 (written 13:00 VN, before the most recent year was opened)
| row | %/month | gain by year 2021 .. 2024 | worst year | yearly / full DD | trend orders per clock, 4 years |
|---|---|---|---|---|---|
| K12S, old rules | 4.16 | | 1.78 | 15.7 / 15.0 | about 2,950 |
| F05 | 4.54 | +0.26 -0.14 +0.64 +0.80 | 2.04 | 16.5 / 16.0 | about 11,650 |
| F10 | 4.56 | +0.26 -0.09 +0.60 +0.83 | 2.05 | 16.5 / 15.9 | about 8,500 |
| **F20** | 4.52 | +0.28 -0.02 +0.43 +0.77 | **2.07** | 16.0 / 15.6 | about 5,450 |
A plateau; F20 is chosen (highest worst year). At double maker and 0.07 % taker fees F20 still gains +0.37 (t 13; 4.09 against 3.72). Steps 1 and 2 PASS.

### F, step 3 (opened once, 13:03 VN): the most recent year passes, the 75 unseen days do not
| | old rules | F20 | |
|---|---|---|---|
| most recent year, K12S | 3.84 %/month, DD 12.4 | **4.23**, 12.6 | +0.39, t 4.9: pass |
| 75 unseen days, trend part alone | +14.52 %, DD 5.8 | +12.78 %, DD 6.1 | -1.74 points, 1 allowed: **FAIL** |
| 75 unseen days, K12S / G2S | -2.94 / -9.21 % | -4.91 / -10.84 % | |
Not adopted, no paper bot, K12S stays as it is. The evidence is five years for it and eleven weeks against it; only new data can decide, so `scripts/prospective_g2.py` scores it as K12SF next to K12S. No further variant of these rules is to be tried on the old data.

## Networks T1 / T2, first generation: FAIL (13:42 VN; two trainings each, most recent year not opened)
| row (against K12S 4.16) | %/month | gain by year 2021 .. 2024 | worst year | yearly DD |
|---|---|---|---|---|
| T1 (0 to 1), training 1 / 2 | 3.85 / 3.86 | -0.86 -0.12 -0.36 +0.11 / -0.76 -0.07 -0.19 -0.16 | 0.92 / 1.03 | 16.0 / 16.7 |
| T2 (0 to 1.5), training 1 / 2 | 3.69 / 3.53 | -1.26 -0.45 -0.41 +0.30 / -1.12 -1.12 -0.83 +0.61 | 0.53 / 0.66 | 18.4 / 22.5 |
Against E0 (the same freed execution, share 1: 4.56) the networks themselves cost 0.7 to 1.0 %/month. The controls are not run, nothing passed.
Why, from the training log (gross Sharpe of the real signal per bar, always 1 -> network, T1 training 1 / 2):
- 2021: 1.25 -> 0.47 / 0.58. No real signal exists before that year; the network knew only the stand-in signal (sign of past returns) on 77 coins. What it learned there is wrong for the real one.
- 2022: about half a year of the real signal: it stays at "always 0.9".
- 2023: 1.78 -> 1.91 / 1.82 and 2024: 1.70 -> 1.88 / 1.84 (T2: 2.01 / 1.85 and 1.96 / 1.82): with one to two years of the real signal it does get better per unit of risk in both years and in every training, but it holds less (mean share 0.59 in 2023), so it earns less in the account.
What is closed: this network taught by the stand-in signal. What stays open: teaching it with real forecasts for many coins (the walk-forward 77-coin forecaster of v316 can supply them from 2021 on), judged at equal risk. That is a new registration.

# Generation 2: taught by real forecasts for many coins (registered 2026-12-25 13:44 VN, before the signal was built)
Teacher signal: v316's pooled forecaster unchanged (three tree models for 3 / 7 / 14 days on the majors with their history plus the 2020 alt universe, delisted coins included), fitted anew every quarter from 2020-10-01 on rows whose labels end before the quarter minus its embargo (84 + 60 bars), forecasting every coin in the quarter after; alt rows thinned to every third bar.
Signal per coin as the trend part builds its own (v94.weights_ls: forecast / 0.5 cut at 1, no long against a falling and no short against a rising ribbon, changed once a day), in risk units. So about a year of honest forecasts on about 70 coins exists before the first anchor.
Network, inputs, aim, embargo, validation, two trainings of three seeds: as generation 1; only the stand-in signal is replaced, the real signal of the majors keeps weight 4 and its flag.
Equal risk: generation 1 earned more per unit of risk in 2023-24 and less in the account because it held less. The shares of an anchor are multiplied by one constant so that the signal times share has the same root mean square as the signal alone over the last 365 days before the anchor (known then, real signal if it exists there, else the teacher on the majors), at most 1.5.
Rows: N = shares 0 to 1.5 with that constant; H = half way between N and 1 (shrunk). Engine as F20 (20 % band), so the network is compared with K12S and, for its own merit, with F20.
Pass, both trainings: gain over F20 >= 0.10 %/month, t >= 3; mean of the two better in >= 3 of 4 years, worst year not lower, yearly DD not more than 0.5 higher than F20; ahead of a constant share and of day-shuffled shares. Then the most recent year once, then the 75 unseen days need live inputs first.
If the teacher signal itself has no edge on the coins (mean result per bar <= 0 before the first anchor or over 2021-2025), the network is not trained.

## Generation 2: result (14:30 VN), FAILS its gate, most recent year not opened
Teacher: signal x next return per bar +0.026 sigma on the majors before the first anchor, +0.002 +0.003 +0.026 +0.017 in 2021 .. 2024.
| row (selection years) | %/month | against K12S (4.16) | against F20 (4.52), t | by year against F20 | worst year | yearly DD |
|---|---|---|---|---|---|---|
| N, training 1 / 2 | 4.57 / 4.54 | +0.41 / +0.38 | +0.05, 1.1 / +0.02, 0.9 | 0.00 +0.02 +0.39 -0.23 / +0.22 +0.46 -0.29 -0.34 | 2.07 / 2.28 | 17.2 / 15.9 |
| H, training 1 / 2 | 4.62 / 4.55 | +0.46 / +0.39 | +0.10, 5.2 / +0.03, 1.0 | -0.05 +0.02 +0.41 0.00 / +0.05 +0.21 -0.06 -0.09 | 2.02 / 2.12 | 16.6 / 15.9 |
The real teacher removes the damage of generation 1 (2021: -0.8 -> +0.3 / +0.5 against K12S), but what is left is the freed execution. The network itself is worth nothing that two trainings agree on (their shares correlate 0.5 to 0.9 and gain in different years).
Closed: a network that reads the coin's own prices, volumes and taker shares. Not tested: the same with the state of the market (options, funding, open interest, positioning), see `market_state`.
