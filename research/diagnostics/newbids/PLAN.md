# Two kinds of orders the system does not place today, each only when a network wants it (registered 2026-12-25 about 05:45 VN, before any data build or training)
Tuning what exists now moves results by less than the luck of a training (0.15-0.3 %/month). These two add trades. Same inputs, network, embargo, anchors and 77 coins as `rawnets` SEQ; majors only are traded; bot only (orders refreshed every minute).
- RIP: the mirror of the dip ladder. Sell limits 2.5 / 3 / 3.5 / 4 / 5 sigma ABOVE the bar's open from minute 16; buy back 1 sigma lower (limit), stop 4 sigma higher on 5-minute closes, 8-sigma backstop, otherwise closed at the next bar's open. Shorts receive no funding. Built by inverting prices (1 / p, taker share mirrored), returns converted
  back to those of a real short. Fixed rules for this side lost in every version (`oc_rips`); no network ever chose the moment.
- SHALLOW: dip bids at 2.0 sigma (the ladder starts at 2.5), exits as the ladder. As a fixed rung it raised the drawdown (`v401`). Trained on all depths 2.0 .. 5.0, judged on the 2.0 fills only.
Decision, fixed for both: an order is placed only while the forecast of its net result is above +0.10 sigma.
Every network is trained twice (two independent groups of three seeds, 8 epochs). Gate, on the fills of the five majors, 2021-09-24 .. 2025-09-23, for EACH of the two trainings: mean net result of the chosen fills > 0 in all four years, t >= 3 over UTC days, at least 100 chosen fills a year; and the chosen fills better than the rest in every year.
Pass -> the engine (with K12S, realistic execution) as a separate step registered before its run; fail -> closed. The most recent year is neither printed nor scored here.

## RIP: CLOSED at the gate
Every rip fill of the majors, by year: +0.04 -0.21 -0.05 -0.17 sigma. Chosen by the network (forecast above +0.10): training 1 +0.09 -0.18 -0.02 -0.29, training 2 +0.10 -0.12 -0.00 -0.30; all years -0.08 sigma, t -1.2. Rank correlation 0.19 / 0.10 / 0.06 / 0.04 and falling. Sharp rises carry on; the minutes before do not tell which ones turn.
Dips and rips are not mirror images: forced selling ends, buying does not have to.

## SHALLOW: CLOSED at the gate
2.0-sigma fills of the majors chosen by the network, mean net result by year: training 1 -0.02 -0.02 +0.17 +0.13 (t 2.1), training 2 -0.04 +0.01 +0.14 +0.12 (t 2.0); about 2,000 a year. Better than the rest in every year, so the ranking is real, but the gate asked for a profit in all four years and t >= 3 in both trainings.
Its forecasts are about 0.2 sigma too high at this depth (mean forecast 0.14-0.21, mean result -0.06 to 0.10), so the fixed bar of +0.10 let almost everything average in. Seen afterwards: the top fifth was positive in all four years (+0.05 +0.11 +0.21 +0.17). That is a bar chosen after looking and is not used. No engine run, no later data.
