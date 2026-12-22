# FINDINGS: big_trend_v1 (R573): PASS on the years before 2020, and the gain has shrunk since

Read once on 2026-12-22, after the freeze of the same day (commit e2d886fd1). `results/decision.json` (with the sha256 of every file read), `results/days.csv`.

## Correction, the same day (read this first)
**These years were not new to the lab.** The other agent (Kiro) had tested a close rule eleven hours earlier: R800, `origin/kiro/campaign-1:experiments/e_tsmom_long/FINDINGS.md`, the sign of the move of 20, 60 and 120
days, on Bitcoin (Bitstamp) and other coins, 2013-2019. It passed there too (7.4 bp a day over an always-long book, t 3.6). My register named that result (row CONVEX1) the same morning; the protocol of R573 says
"never opened here", and that is false. Only the first 14 months of the 98 (to the end of 2012) had been read by nobody here, and they could not be traded at size.
- **What stands:** the figures below, computed as frozen. R573 confirms R800 with another rule and other code. It is not a second, independent proof.
- **What changes:** the size to expect. R800's rule came from the literature and was not chosen on recent years, so its recent years say more than mine. **From May 2021 to September 2026 its timing adds
  0.6 bp a day at twice the costs (t 0.5), 0.9 in its long and short form (t 0.4): nothing that can be told from zero.** R573's rule, picked on those years, adds 0.68% a month there (t 1.4).
- **So from here I expect from almost nothing to 2.6 bp a day, not 1.3 to 2.6.**

## The answer
Following the move of the last 7, 14, 28 and 56 days on Bitcoin and Ether, long or short, made **10.3 bp of capital a day after costs from 29 November 2011 to December 2019 (98 months, Sharpe 2.1)**, on
years I had not opened (see the correction). It adds 1.66% a month to always holding the same coins at the same risk (t 2.54, needed 1.66). The word is PASS.
**It is not 10 bp a day from now on.** The same rule made 6.3 a day in 2020-2021, 2.8 in 2022-2024 and 2.2 since 2025, and one month, June 2026, made 80% of that last figure (0.5 a day without it; 2025 alone lost
0.7). On 2,000 €, 2.2 to 2.8 bp is 0.44 to 0.55 € a day. The positions take a sixth of the capital on average; if the rest is placed at the bill's rate, that comes on top, and the gain over cash is 0.39 to 0.51 €
a day. A PASS opens a paper lane, no money. It is a replication of a published result on the same coin and years, not a discovery.

## By year first (net at 1x, % of capital)
| 2011 (from 29 Nov.) | 12 | 13 | 14 | 15 | 16 | 17 | 18 | 19 | *20* | *21* | *22* | *23* | *24* | *25* | *26 (to Sept.)* |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| +1 | +33 | **+122** | +4 | +27 | +18 | +65 | +16 | +17 | *+31* | *+11* | *+2* | *+13* | *+16* | *−2* | *+16* |

In italics: the same code on years already seen (with a flat 6 bp a day for being long; M590, with the funding really charged, gives +30, +9, +3, +15, +16, −1, +18). 2013 is 40% of the gain of the unseen years, 2017 another 21%. Without 2013 the book still makes 7.0 a day and adds 1.56% a month to holding (t 2.8); without both, 5.2 and
1.45% (t 2.9).

## The table
| | Months | bp a day at 1x / 2x / 3x | Sharpe | Adds to holding, a month | t | Skew, months | Worst month | Best month | Best month's share |
|---|---|---|---|---|---|---|---|---|---|
| **Bitcoin and Ether (decides): PASS** | 98 | 10.3 / 10.0 / 9.7 | 2.14 | **+1.66%** | **2.54** | +2.3 | −6.1% | +36.3% | 12% |
| — Bitcoin alone | 98 | 9.3 / 9.1 / 8.8 | 2.02 | +1.13% | 1.96 | +2.4 | −5.9% | +36.3% | 13% |
| — Ether alone (from May 2016) | 44 | 5.9 / 5.8 / 5.6 | 1.61 | +1.56% | 2.25 | +1.7 | −5.1% | +18.6% | 23% |
| Ten other coins (from 2013; not in the decision) | 78 | 5.2 / 4.9 / 4.6 | 0.96 | +1.42% | 2.17 | +2.1 | −6.2% | +23.8% | 20% |
| Never short, coins held, no funding, 25 bp a fill | 98 | 10.3 | 2.46 | +1.02% | 2.38 | +2.6 | −4.9% | +36.6% | 12% |
| Always long, same sizing by volatility (13.9% a year against the book's 17.5%), same charge | 98 | 5.4 | 1.41 | | | | | | |

- **Up days 52%, up months 56%.** The gain comes from few months: small losses, rare large gains.
- **The short side made 0.3 a day of the 10.3.** Before 2020 this was a rule to be in or out, not to sell short.
- **Written again from the raw hours, in plain loops, with no line of this repo:** 10.24 a day, the same years to a point.

## Measured after the verdict (nothing depends on it)
| Period | bp a day | Sharpe | Adds to holding, a month | t |
|---|---|---|---|---|
| Nov. 2011 to 2015 | 12.5 | 2.5 | 1.49% | 2.2 |
| 2016 to 2019 | 8.0 | 1.7 | 1.76% | 1.9 |
| *2020-2021* | *6.3* | *1.5* | *0.45%* | *0.6* |
| *2022-2024* | *2.8* | *0.7* | *0.71%* | *1.0* |
| *2025 to Sept. 2026* | *2.2* | *0.6* | *0.53%* | *0.6* |
| *2022 on, together* | *2.6* | *0.7* | *0.77%* | *1.4* |

- **Costs of the time:** at 25, 50 and 100 bp a fill instead of 7, the book makes 9.6, 8.7 and 6.8 a day and adds 1.46% (t 2.2), 1.18% (1.8) and 0.63% (1.0). Bitstamp charged up to 50 bp in its first years
  (assumed). The word would still have been PASS up to 59 bp a fill, and OPEN at 100.
- **2012 could not have been traded at size:** Bitstamp's median day was worth about 7,000 USD in 2012, one million in 2013. 2011 and 2012 are 11% of the gain.
- **Without selling short, since 2025:** 0.3 a day. The short side made 2.1 of the 2.2 bp a day since 2025, most of it in February and June 2026 (seen data).
- **It has to be done every day.** Before 2020, once a week or a day late changed nothing (10.0 and 10.1). *Since 2022: 1.2 once a week (0.5 to 2.0 by the weekday chosen) and 1.7 a day late, against 2.6.*
  What is left of the edge sits in the first days. Steps of a tenth of the capital change nothing (2.7).
- **What a year can do from here** (blocks of 14 seen days): a year is above zero 7 to 8 times in 10 at the seen size, 6 in 10 at half of it; a fall of more than 15% comes in one year out of 5 to 7.
- **Over the 15 years** (seen and unseen): 7.3 a day, largest fall −13.9% with gains compounded (from March 2024 to 27 January 2026), longest wait for a new high 815 days (to June 2026); the ten best months of 178 make 53% of the gain.
- **Size has no cap.** The book held 1.1 times the capital in April 2016 (Bitcoin alone, after a quiet month) and more than half of it on 113 days, which made 22% of the gain. Capped at half the capital it would
  have made 9.8 a day (t 2.5), at a quarter 8.1 (t 2.4) (critic's figures).

## What could make this wrong
- **Not blind.** That Bitcoin rose a hundredfold before 2020 was known to everyone, and papers had published this kind of rule on the same years. The decision takes holding out for that reason.
- **The rule was chosen on 2020-2026** among 14 variants, and those are the years where it adds least.
- **One market.** Bitcoin decides alone until May 2016. Its large moves of 2013 are thin and one venue's.
- **A number near the edge.** If one such rule in ten is real, a t of 2.54 leaves at least 27 to 55% that nothing is there (Harvey's two bounds, exp(−t²/2) and −e·p·ln p); with my own prior (70% real), 2 to 5%.
- **The wear:** each of the five periods above makes less than the one before (the years do not: 2013, 2017, 2020 and 2026 beat the year before them). The data cannot say whether it stops before zero.
- **Prints:** three of the twenty best days before 2020 lean on a lone print; filled an hour or two later, or at the median of the night's hours, the book makes 10.0 to 10.1 a day (t 2.4 to 2.5).
- **Not priced:** a venue's failure (both venues used here were hacked in those years, from memory), tax.

## Forecasts
F576, PASS at 0.41: yes. F577, KILLED at 0.21: no.

## What follows
- A forward paper lane with the same frozen rule (R574), read on its dates.
- What a forward lane cannot do: at a Sharpe of 0.6, one year gives t 0.6. It checks fills, funding and losses; it does not prove the edge. The case for the edge is the 15 years above.
- The same book inside a prop firm's rules (PROP4), since the shape is the one those tickets pay for.

A Haiku critic rewrote the book from the raw hours (identical to the last digit), found no look-ahead, and asked for twelve corrections; they are in the text above.
