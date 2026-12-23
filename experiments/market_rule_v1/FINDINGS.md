# FINDINGS: market_rule_v1 (R577): no proof that a rule holds the stock market better than holding it (OPEN); holding paid 1.9 bp a day over bills

*Critic's reading: pending (2026-12-23 06:15 UTC). Figures below are checked by a second code only.*

Read once on 2026-12-23, after the freeze of the same day (commit b12dca690). `results/decision.json`, `results/printed.txt`. Dollars, dividends in, before fund fee and tax. A gain is a difference of yearly Sharpe, after 0.10% per unit changed.

## 1. The payer: what holding paid, July 1991 to September 2026
| Market | bp a calendar day over the bill (error) | € a day on 2,000 € | Growth a year | Deepest fall | Months up | Worst, best month | Yearly Sharpe |
|---|---:|---:|---:|---:|---:|---:|---:|
| United States | 2.68 (0.84) | 0.54 | 11.2% | 55% | 65% | −17%, +14% | 0.42 (from 2000) |
| Europe | 1.96 (0.83) | 0.39 | 8.3% | 62% | 61% | −22%, +17% | 0.39 |
| Japan | 0.97 (0.99) | 0.19 | 3.8% | 60% | 55% | −16%, +17% | 0.16 |
| Asia-Pacific without Japan | 2.00 (0.77) | 0.40 | 8.8% | 62% | 61% | −26%, +20% | 0.43 |
| **Mean of the four** | **1.90 (0.69)** | **0.38** | | | | | |

- **Anybody can hold it, and its wage is the fall.** In 35 years each market lost about half or more at least twice (Japan three times) and took two to nine years to come back. Japan was still under its level of July 1991 in November 2012, dividends included.
- Beside it: the bill pays 1.21 bp a day today; the funding carry 1.69 ± 0.70 bp a day in all once cut for its uncertainty, about 0.5 over the bill (`docs/reviews/allocator_20261222.md`; its own forward record is higher, R510), with small swings and a venue that can fail.
- From now on, expect less than the past: a premium of 3 to 4% a year (assumed) is 0.8 to 1.1 bp a day.

## 2. The test: does a rule hold it better?
**Pick:** in the market when the index is above the mean of its last 200 closes (`average200`), United States 1927-1999: +0.301 of yearly Sharpe (t 2.6). **Read once** on the four markets: **+0.051, error 0.109, t 0.5: OPEN.** A gain up to 0.23 may still hide; so may a loss.

| | United States from 2000 | Europe from 1991 | Japan from 1991 | Asia-Pacific from 1991 |
|---|---:|---:|---:|---:|
| Gain of `average200` | −0.02 | +0.09 | −0.10 | +0.24 |
| Held, bp a day over the bill | 2.23 | 1.96 | 0.97 | 2.00 |
| Under the rule | 1.27 | 1.58 | 0.23 | 2.03 |
| Deepest fall, held | 55% | 62% | 60% | 62% |
| Under the rule | 32% | 25% | 59% | 23% |

- **By period:** 1991-1999 +0.17 (three markets), 2000-2012 +0.10, **2013-2026 −0.13**. Without 2008: −0.03.
- **All eight rules are below zero in 2013-2026** (−0.04 to −0.16), whatever they did before. The best of the full window beside the pick are the two rules on ten month-ends (`faber` +0.108, `faber_vol` +0.110, t 1.0 each): not findings, they were not picked.
- The word does not change without charge (+0.113) nor at 0.30% a unit (−0.074), but the sign does: the 200-day rule trades too much. The mean of the three markets other than the United States is +0.07, so it is not "in the United States only".
- **What the drawing shows.** The rule goes flat in the long falls (2001-2003, 2008) and misses each rebound (2009, 2020). It is the payoff of an insurance: it pays when a fall lasts many months, and costs at each short one. All of its lead dates from
  before 2010. Since January 2010 one dollar under the rule made 4.2 in the United States against 9.3 held, 2.0 against 3.3 in Europe, 1.0 against 4.0 in Japan, 1.9 against 2.6 in Asia-Pacific.
- **Twice the market** (the form sold as a daily leveraged fund), always held: from 1991, growth 15.5% a year in the United States with a fall of 87%, 9.6% in Europe (89%), −0.7% in Japan (94%). Above the 200-day mean only: 12.7%, 11.0%, −0.3%. No verdict.

## What could make it wrong
1. Four markets fall together: the error counts it, but 26 to 35 years hold three long falls. One more or one less changes the sign.
2. Dollars: a euro holder sees another path (the dollar's moves come on top, both ways).
3. These are the markets that lasted. A country that closed its market is not in the files.
4. The pick was made on years known to everybody; it is the read elsewhere that counts, and Europe and Japan of 1991-1999 moved with America.
5. The printed column "held" (share of the time in the market) runs to the end of the data in every period row, not to the end of the period: do not read it for 1991-1999 and 2000-2012. No gain uses it.
6. A second, separate code gives the same four gains to three decimals, the same growth, falls and bp a day.

## What it changes
- The rulebook: "hold, and choose the size by the fall you can bear; a trend rule is not proven: it cut the fall by almost half or more in three markets of four, and took part of the gain in three".
- The yield table gets a line for the stock market. The carry is judged beside it: less per day, no fall of half.
- No order, no stake: buying a fund is the owner's act. Forecasts: F614 no (0.15), F615 yes (0.65), F616 yes (0.85).
