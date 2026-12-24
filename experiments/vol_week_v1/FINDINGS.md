# R595 `vol_week_v1`: a real contract leaves the index's week in its price, and the cost of crossing takes most of it

**Answer by the frozen rule: UNDECIDED after costs (t 1.99 for a bar of 2), LEFT before costs (t 5.56).** Read once, 2026-12-24 ([protocol](PREREG.md), [output](results/run.txt), [after the read](results/after.txt)). Bitfinex's perpetuals on the 30-day implied volatility of bitcoin and ether, half on each: sold from Thursday 09:00 UTC to Saturday, held from Saturday to Monday, 129 weeks from April 2024 to September 2026.
A second program gives the same figures ([output](results/second.txt)).

| For 2,000 € of contracts | bp a week | bp a day | € a day | weeks above zero | worst week | best week |
|---|---|---|---|---|---|---|
| **after costs (55 bp a side, four sides a week)** | **+123** (t 1.99) | **+17.6** | **+3.51** | 58% | −416 € | +475 € |
| before costs | +343 (t 5.56) | +49.0 | | 74% | | |
| costs doubled | −97 | −13.9 | −2.77 | 48% | | |
| after costs, 2024 (39 weeks) | +275 (t 2.48) | | +7.9 | | | |
| after costs, 2025 (51) | +70 (t 0.66) | | +2.0 | | | |
| after costs, 2026 (39) | +45 (t 0.54) | +6.5 | +1.29 | 56% | | |
| cash | | 1.2 | 0.24 | | | |

Months after costs: 60% above zero, worst −1,822 bp, best +4,332 (27% of the total). The five best weeks make 49% of the total, and nothing is left without the thirteen best. Counted by months, t is 1.80 after costs and 4.91 before. The cost that leaves nothing: 86 bp a side.

## What it teaches
- **The makers follow the index and do not look ahead.** The index behind the contracts gives +385 bp a week, the contracts +343. Both halves of the week and both contracts show it (BVIV +168 and +181, EVIV +127 and +221, t 3.0 to 5.8). The payments change nothing (+346 without them).
- **The order of the days is what pays, not a side.** Started two days later the same rule gives −295; the seven starts go from −295 to +343, the best being the one chosen on Deribit's index. One unit short all week makes +27 on BVIV and −2 on EVIV before payments.
- **The index's week is older than the contracts:** Deribit's index gives +458 bp a week since April 2021 (t 9.73), every year between +295 and +632; about +300 in 2025 and 2026. So the gain before costs now is nearer 300 than 343.

## What weakens it
- **Nobody has shown that one can trade there.** The price is the middle of a robot's book. In a middle day 50 to 70 dollars change hands on a contract; only 12 and 32 weeks have a real trade within six hours of each of the three times. The largest quotes seen today hold 14,000 dollars at 44 and 50 bp from the middle; the 459 trades of 500 dollars or more on BVIV in 2026 were made 30 bp from it, the 81 on EVIV 52.
  The spreads of the past are not known.
- **A short of volatility can be ruined in a day.** Inside the two short days the index rose by 68% (5 February 2026) and 61% (9 October 2025) on bitcoin, and by 70% for a few minutes on ether (7 May 2026). At twice the money, three liquidations. The sum after costs fell by 4,841 bp at its worst: 968 € for 2,000 € of contracts.
- The days were chosen on years that include these; before April 2024 the same days came first, so the choice adds little.
- The last two years alone do not tell the gain after costs from zero.

## Consequence
No stake. The frozen page says: a paper lane on Hyperliquid's contract, where 136,000 dollars changed hands on 24 December 2026. What must be learned there is the cost, not the calendar: crossing eats two thirds of the gain, so the lane has to say what resting orders get. Register: VOLWEEK2.
