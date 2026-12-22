# FINDINGS: trend_age_v1 (R575, AGE1): currencies OPEN, coins NOT AGE

Read once on 2026-12-22, after the freeze of the same day (commit 322aee61e). `results/decision.json`, `results/fx.csv`, `results/coins.csv`. Units: b is the gain a month, in usual daily moves, lost or won each time
age doubles; a Sharpe here is the mean over the deviation of all market-months of the cell, one market followed at a time, before costs and interest. Checked by a Haiku critic, whose twelve points are answered below.

## The answer
| | b | Error | t | Needed | Word |
|---|---:|---:|---:|---:|---|
| **Currencies**, 20, 1973-2026, the month and the group held fixed | −0.34 | 0.25 | −1.36 | −1.73 | **OPEN** |
| **Coins**, 601, 2020-2026, the month and the volume held fixed | +0.08 | 0.15 | +0.49 | −1.66 | **NOT AGE** |

- **On coins, a contract of a few months does not trend better than one of several years.** A fall of 0.12 of yearly Sharpe or more per doubling of age is ruled out, for ages of two months to seven years. **The bound is thin:** the
  months decide, not the coins, and there are 79 of them. Without 2024 or without 2026 the word would be OPEN.
- **What following coins earned is their slide, not their trends.** All coin-months pooled, the yearly Sharpe is 0.22 in the first year of the contract, 0.18 in the second, 0.31 in the third, 0.22 after. With each coin's own slide taken
  out it is −0.01, −0.13, +0.07 and +0.06. Coin by coin, the median of the first year is 0.15 and the mean −0.06 (573 coins).
- **On currencies the numbers fall with age as the field described, but the proof is not there.** Each doubling of age goes with a yearly Sharpe lower by 0.22, near the 0.30 the field saw; the
  error is twice the one I had planned for.

| Years since the currency was freed | Months | Yearly Sharpe |
|---|---:|---:|
| 0 to 5 | 634 | 0.86 |
| 5 to 10 | 889 | 0.67 |
| 10 to 20 | 1,926 | 0.40 |
| 20 to 30 | 1,898 | 0.11 |
| 30 to 56 | 3,221 | 0.09 |

This table mixes age and date: most young months are of the 1970s and 1980s. The date fits as well as the age (1.3 before 1975, 0.9 to 1984, 0.4 to 1989, 0.1 to 0.4 to 2014, about zero since). The test separates them, and it is the test that
stays open.

## Read beside it (decides nothing)
| Currencies | b | t |
|---|---:|---:|
| Drift left in | −0.24 | −0.99 |
| No constant for the later group | −0.33 | −2.74 |
| One constant a market and one a month | −0.53 | −2.47 |
| Without the six held in a band | −0.31 | −1.29 |
| Without one currency, the lowest and the highest | −0.61 (New Zealand out), −0.26 (Canada out) | not computed |

- All point the same way, and none flips when a currency is removed. Two of them pass the limit, but they were not the frozen question: the second lets "emerging" answer for "young"; in the third, age and date
  move together inside each market, so only the bend of the logarithm is left to answer, and it proves nothing. No decade carries the result (b from −0.25 to −0.42 without each).
- **For coins** the same readings are at zero or without power: drift out +0.09 (t 0.44), volume not held +0.07 (t 0.45), one constant a coin −0.57 (error 0.51).

## Why the error was twice the plan
The made-up prices had no lasting difference between currencies. The real ones do: some trend for decades, others never (New Zealand −0.09 of yearly Sharpe). Split by group, the error is 0.13 from the rows alone, 0.16 by
month and 0.23 by currency; with each currency's own mean taken out the last falls to 0.12. New Zealand and Thailand make 57% of it. On coins the extra error is by month: 0.13 to 0.15 with a sign a month, against 0.06. **So the power promised was wrong.** Currencies: 68% promised for a true b of 0.26, 25% in
fact (30% at 0.30, 55% at 0.46, which is the field's 0.30 of yearly Sharpe at the deviation seen here, 5.3 a month and not 4.2). Coins: 93% promised for 0.17, 29% in fact, 51% for 0.26. A pass was unlikely even if age matters. The same error shows when each currency's real gains get one sign drawn at random, for ever (0.24): a check that hides
the answer and could have been made before the freeze (L132).

## What could make it wrong
1. Currencies: noon rates of the 1970s and of held currencies were not always traded; a price that moves by small steps looks like a trend. It would favour AGE.
2. The interest paid or earned while holding a currency is not counted; the drift correction is only a stand-in.
3. Coins: age is counted from the first hour on Binance futures, not from the coin's birth. An old coin listed late counts as young. It would hide AGE.
4. A coin's first 56 days are not seen (the PREREG says 76, which is wrong): nothing here speaks of the first two months.

## What it changes
- **No protocol on young coins is written.** "Arrive early" has now failed three ways here: funding gaps of new contracts (R570), the age of the venue (EARLY2), trends after the second month (this test). The first two months stay
  unread for trends.
- **Currencies stay open as knowledge, not as a trade:** the ones freed since 2022 (Egypt, Nigeria, Ethiopia, Argentina; assumed) are not open to a French client at a known cost, and the majors are at 0.1 of Sharpe.
- **R574 is not touched.** Its expected gain stays from almost nothing to 2.6 bp a day.
- Forecasts: F582 (0.30) no, F583 (0.15) no.
