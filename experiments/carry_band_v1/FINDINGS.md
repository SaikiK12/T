# R565 carry_band_v1: PASS. The gain is real on this sample, and it is not the calculation that makes it

Run once on 2026-12-22, about 07:08 UTC (`results/`), after its freeze of the same day. 14 venue pairs, 203 coins, to
2026-09-30. Forecasts: F508 (PASS, 0.27) yes; F505 (HARM, 0.08) no; F506 (T1 above 0, 0.68) yes.

## The decision (band minus fixed, bp of capital a day, 2x costs)
| | mean | t by month | needs | |
|---|---:|---:|---:|---|
| **T2, ten pairs without Kraken, 67 months (decides)** | **+0.23** | **2.13** | 2.00 | PASS |
| T1, four Kraken pairs, May to September 2026 | +1.86 | 4.78 | above 0 | 5 months |

## The yield (net, bp of capital a day; the bill pays 1.21)
| Book | 1x | 2x | 3x | sd a day | skew (2x) | days above 0 | worst month (2x, bp) | best month's share |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Kraken pairs, fixed | 7.38 | 6.91 | 6.43 | 13.4 | 0.02 | 73% | +153 | 29% |
| **Kraken pairs, band** | 9.71 | **8.77** | 7.83 | 13.9 | −0.10 | 80% | +203 | 27% |
| Other pairs, fixed | 1.84 | 1.47 | 1.10 | 7.7 | −4.11 | 63% | −215 | 9% |
| **Other pairs, band** | 1.91 | **1.69** | 1.48 | 6.5 | +0.83 | 65% | −50 | 7% |

- On Kraken + Hyperliquid, the pair a French client can hold: 4.39 to 4.85 at 2x from May to September, so **+0.46 bp a
  day, 0.09 € on 2,000 €**; September alone −1.01. On the whole 228 days +0.54, t 1.49.
- By year on the other pairs: +0.31, +0.48, +0.31, **−0.26 (2024)**, +0.21, +0.37. Above 0 in 66% of the months; the best
  month (February 2022) holds 36% of the sum. On the five months after development, +0.18.

## What pays (read after the verdict, on the same spent days; no decision)
Twelve hand-set variants, same engine, same days (exploration, script not kept in the repo). At 2x costs, minus the fixed rule:

| Rule | Kraken pairs | Other pairs | legs a day, Kraken / others |
|---|---:|---:|---:|
| Computed band (R565) | +1.86 | +0.23 | 5.4 / 1.2 |
| 14-day mean, leave only when the gap turns 5% a year against us | +0.05 | +0.25 (t 3.2) | 2.4 / 1.0 |
| Fast mean (weight 0.3 a day), 5% in, 2.5% out | +1.67 | −0.43 | 5.8 / 4.4 |
| **Fast mean, enter at 7 bp a day, leave at −3** | +1.80 (t 2.8) | +0.25 (t 3.7) | 4.9 / 1.1 |

- **Two plain ideas carry it.** On Kraken, where gaps are large and move quickly, read the gap faster. Elsewhere, where they
  are small, stop paying to leave: the band makes 36% fewer trades (on Kraken it makes 75% more), and at 1x costs its gain there is only +0.07 (t 0.6).
- **The monthly calculation adds nothing** over one hand-set pair of thresholds for all fourteen pairs (−0.02 and +0.07). Those
  numbers were picked after seeing the fits, so this is a hypothesis for fresh coins, not a result.

## What could invalidate it
- **A few days weigh a lot.** Without its ten best days T1 falls to +0.15 (t 0.3) and T2 to +0.05 (t 0.6). Any noisy series falls so: a
  normal one with the same mean and deviation gives 0.29 and 0.15. Without the ten best and the ten worst, +1.81 (t 3.0) and +0.19 (t 2.8).
  Leaving out any one month, T2 keeps t between 1.92 and 2.42: the PASS sits on its bar.
- **R568 (2026-12-22)** then read the hand-set version at zero on 659 coins Kraken does not list.
- **Margin is not in the yield.** Funding is paid on the current value of a leg, as here; but a leg whose price rises five times (SEI,
  Gate + Hyperliquid) needs margin moved from the other venue on the way, and no cost is charged for it.
- **One day late:** T1 keeps +1.03 (t 1.9) and T2 loses everything (0.00). Decisions must go in within the hour.
- Without Binance, on six pairs, T2 is +0.09 (t 1.1): the general gain leans on Binance's pairs.
- Without the three best coins T2 is 0.00: a small gain, spread thin.
- T2's t is just over its bar. With t 2.13 the best case for the null is still about 1 in 4 at even odds (−e·p·ln p =
  0.33), so this alone moves no money.
- Both windows had been read for the fixed rule. Capital here is one unit a leg with no leverage; venue failure is not in it.
- PREREG section 6 says "the five pairs without Binance"; there are six (three with Deribit, three among Gate, Hyperliquid and
  KuCoin). A counting slip in the text; the code ran all six.

## What it buys
As frozen: a forward paper lane of the rule on Kraken + Hyperliquid, no stake. Its power is poor (a gain of 0.5 bp a day against a
daily noise of 11 needs years), so the next step is a test on coins nobody has read with this rule (register CEQ5), and the
forward lane follows only if that passes.
