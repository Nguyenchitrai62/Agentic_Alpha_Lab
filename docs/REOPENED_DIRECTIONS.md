# Closed too quickly? Review of 2026-12-25 (asked for by the owner)

`docs/CLOSED_DIRECTIONS.md` holds 432 entries, 274 of them closed. Only about 28 of the closed ones mention a trained model (keyword count); most of the
others are one to three hand-written rules on one signal ("above its 90 % level: halve"). Such a test rejects the rule, not the information in the signal.

## Reopened, in this order (weak years 2021-2023 first)
| # | direction | what was tried | why that was shallow | the real test |
|---|---|---|---|---|
| 1 | entering, holding, leaving the trend part | about 12 price rules (break-even, partial, decay, hold cap, bank, early exit), value RL and PPO on the majors only | fixed thresholds; the agents saw a few hundred positions | `trader`: a network trained on money after fees, 77 coins. First generation FAILED (3.5-3.9 against 4.16 %/month): a stand-in signal taught it wrong habits; with 1-2 years of the real signal it improved the return per risk in 2023 and 2024. Generation 2 (real forecasts for 77 coins as teacher): repairs 2021, adds +0.02 to +0.10 over the freed execution, not adopted |
| 2 | market state: DVOL, option term structure, funding, basis, open interest, long / short ratio, breadth, spillover, stablecoins, premium | about 25 gates, each alone, each a cut-off that halves the book | the same information was never put together; many had the right sign in 4-5 of 5 years but were too small alone | `trader` with these as extra inputs, if #1 shows any skill; otherwise a network that sets the size of trend part and dips. DONE (`market_state`): 5.30 / 5.19 against 4.52 %/month in 2021-2025, but 3.83 / 3.97 against 4.23 in the most recent year and worse in the 75 unseen days: not adopted, control row K12SM on the daily score |
| 3 | where to put the dip bids (depth, take-profit, stop together) | about 30 rules on spacing, depth, stops; networks chose size, take-profit or holding time, one at a time | depth, target and stop belong together; the fixed 2.5-5 sigma ladder was never questioned by a network | one network that forecasts the whole path after a possible bid and places the bids itself. First version (`bidnet`): positive in every year, t 2.4, too thin |
| 4 | withdrawing a bid while the price creeps into it (`fast4p`) | three speed cut-offs; helped in the last year and the unseen days | closed on return / DD by 0.004 against a size control | becomes part of #3 (the network sees the minutes before the fill) |
| 5 | order flow by order size (`rawnets/FLOW`) | one transformer on the majors | skill rose with the years of data (-0.11, 0.03, 0.06, 0.10); never trained on all coins | pooled over 77 coins with taker share; part of the inputs of #1 |

## Stay closed
- Tested in several ways or by trained networks more than once: short bids on rips, cross-sectional ranking, one big model, option selling, pairs of the majors (rejected by clean data), hedged dips, 1 h / 2 h / 8 h / daily ladders next to K12S, volatility forecasts for the spacing.
- Against the owner's rules: anything outside crypto or the five majors, other exchanges.
- Plain arithmetic, not information: more leverage, clocks, rebalancing, fee tiers.

## Rule from now on
A closure names exactly what was tested. "Direction closed" needs at least one trained model on pooled data, or a clean period that rejects it.
