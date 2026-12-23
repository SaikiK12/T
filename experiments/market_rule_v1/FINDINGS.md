# FINDINGS: market_rule_v1 (R577): no proof that a rule holds the stock market better than holding it (OPEN); holding paid 1.9 bp a day over bills on average, 1.4 once compounded

*Read by a critic with its own code on 2026-12-23; its points are applied. The largest: the years that share nothing with the choice were missing from this page (section 2).*

Read once on 2026-12-23, after the freeze of the same day (commit b12dca690). `results/decision.json`, `results/printed.txt`. Dollars, dividends in, before fund fee and tax. A gain is a difference of yearly Sharpe, after 0.10% per unit changed.

## 1. The payer: what holding paid, July 1991 to September 2026
bp a calendar day over the bill: *mean* is the sum of the daily gains over the days (the unit of the yield table, with its error); *compounded* is what somebody who never touches the money ends with. They differ by half the variance, which is nothing for a carry and a quarter of the wage here.

| Market | Mean (error) | Compounded | € a day on 2,000 €, compounded | Growth a year | Deepest fall | Months up | Worst, best month | Skew | Yearly Sharpe |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| United States | 2.68 (0.84) | 2.22 | 0.44 | 11.2% | 55% | 65% | −17%, +14% | −0.6 | 0.54 |
| Europe | 1.96 (0.83) | 1.51 | 0.30 | 8.3% | 62% | 61% | −22%, +17% | −0.5 | 0.39 |
| Japan | 0.97 (0.99) | 0.34 | 0.07 | 3.8% | 60% | 55% | −16%, +17% | +0.2 | 0.16 |
| Asia-Pacific without Japan | 2.00 (0.77) | 1.62 | 0.32 | 8.8% | 62% | 61% | −26%, +20% | −0.4 | 0.43 |
| **Mean of the four** | **1.90 (0.69)** | **1.42** | **0.28** | | | | | | |

- **Anybody can hold it, and its wage is the fall.** In 35 years each market lost about half or more at least twice (Japan three times) and took two to nine years to come back. Japan was still under its level of July 1991 in November 2012, dividends included.
- Beside it: the bill pays 1.21 bp a day today; the funding carry 1.69 ± 0.70 bp a day in all once cut for its uncertainty, 0.47 over the bill (`docs/reviews/eur_base_20261223.md`; its own forward record is higher, R510). The carry's days are small, but a venue that fails can take nearly
  all that sits there (`docs/reviews/venue_hazard_c3_20261223.md`).
- From now on, expect less than the past: a premium of 3 to 4% a year (assumed) is 0.8 to 1.1 bp a day.

## 2. The test: does a rule hold it better?
**Pick:** in the market when the index is above the mean of its last 200 closes (`average200`), United States 1927-1999: +0.301 of yearly Sharpe (t 2.6). **Read once** on the four markets: **+0.051, error 0.109, t 0.5: OPEN.** A gain up to 0.23 may still hide; so may a loss.
**In the years that share no month with the choice (2000 to 2026, the four markets): +0.015, error 0.121; −0.085 without 2008.**

| | United States from 2000 | Europe from 1991 | Japan from 1991 | Asia-Pacific from 1991 |
|---|---:|---:|---:|---:|
| Gain of `average200` | −0.02 | +0.09 | −0.10 | +0.24 |
| The same from 2000 | −0.02 | +0.17 | −0.27 | +0.19 |
| Held, bp a day over the bill (mean) | 2.23 | 1.96 | 0.97 | 2.00 |
| Under the rule | 1.27 | 1.58 | 0.23 | 2.03 |
| Deepest fall, held | 55% | 62% | 60% | 62% |
| Under the rule | 32% | 25% | 59% | 23% |

- **By period:** 1991-1999 +0.17 (three markets), 2000-2012 +0.10, **2013-2026 −0.13**. Without 2008: −0.03.
- **All eight rules are below zero in 2013-2026** (−0.04 to −0.16), whatever they did before. The best of the full window beside the pick are the two rules on ten month-ends (`faber` +0.108, `faber_vol` +0.110, t 1.0 each): not findings, they were not picked.
- The word does not change without charge (+0.113) nor at 0.30% a unit (−0.074), but the sign does: the 200-day rule trades too much. The mean of the three markets other than the United States is +0.07, so it is not "in the United States only".
- **What the drawing shows.** The rule goes flat in the long falls (2001-2003, 2008) and misses each rebound (2009, 2020). It is the payoff of an insurance: it pays when a fall lasts many months, and costs at each short one. All of its lead dates from
  before 2010. Since January 2010 one dollar under the rule made 4.2 in the United States against 9.3 held, 2.0 against 3.3 in Europe, 1.0 against 4.0 in Japan, 1.9 against 2.6 in Asia-Pacific.
- **What it buys is calm, more than foresight** (a formula, read after the verdict: `experiments/rulebook_v1/FINDINGS.md`, last section; `scripts/learnability.py out`). The days out were 1.4 to 2.2 times wilder than the days in. A rule out a quarter of the time that knows nothing of the mean needs 1.5
  to gain nothing. In the United States it kept 66% of the gain and bore 36% of the squared moves (√0.36 = 0.60): +0.040 before its trades, −0.02 after. Knowledge of the mean was worth something in Europe and Asia-Pacific over the whole read, and nothing or less in three of the four since 2013.
- **Twice the market** (the form sold as a daily leveraged fund), from 1991. Always held: growth 15.5% a year in the United States with a fall of 87%, 9.6% in Europe (89%), −0.7% in Japan (94%), 11.0% in Asia-Pacific (89%). Above the 200-day mean only: 12.7% (fall 60%), 11.0% (49%), −0.3% (91%), 15.3%
  (44%). No verdict.

## What could make it wrong
1. Four markets fall together: the error counts it, but 26 to 35 years hold three long falls. One more or one less changes the sign.
2. Dollars: a euro holder sees another path (the dollar's moves come on top, both ways).
3. These are the markets that lasted. A country that closed its market is not in the files.
4. The pick was made on years known to everybody; it is the read elsewhere that counts, and Europe and Japan of 1991-1999 moved with America.
5. The printed column "held" (share of the time in the market) runs to the end of the data in every period row, not to the end of the period: do not read it for 1991-1999 and 2000-2012. No gain uses it.
6. A second, separate code gives the same four gains to three decimals, and the same growth, falls and bp a day for holding. The falls under the rule were recomputed from the runner's own days in and out.

## What it changes
- The rulebook: "not decided; hold, and choose the size by the fall you can bear". The trend rule cut the deepest fall by 42%, 60% and 63% in three markets and not in Japan, and it took part of the gain in three of the four.
- The yield table gets a line for the stock market, compounded beside the mean. The carry is judged beside it: less per day, small daily moves, a venue's failure as its fall.
- No order, no stake: buying a fund is the owner's act. Forecasts: F614 no (0.15), F615 yes (0.65), F616 yes (0.85).
