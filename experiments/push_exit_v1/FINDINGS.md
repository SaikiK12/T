# FINDINGS: `push_exit_v1` (R1450). Getting out costs nearly twice what R1449 counted, because of a few empty markets

**Word: DEARER** ([read](results/first.txt), 31 December 2026, once): 21.7 bp in and out on average over 5,007 orders, against 12 counted; the stop was 36. The order in the middle costs 9 to 10.

| Line of 50, 2,000 euros (cash 0.24 a day) | Period that chose the rule, from 15 December 2025 | 82 days, 30 September to 20 December 2026 |
|---|---|---|
| Orders priced in a book | 3,687 (99.9%) | 1,320 (100%) |
| Cost in and out: mean, median, dearest tenth from | 18.8, 9.6, 37 bp | 29.6, 9.0, 35 bp |
| Euros a day at the last trade, 12 bp | 5.00 | 2.56 |
| **Euros a day at the book** | **4.80** (t 4.07) | **1.91** (t 0.73) |
| Without the five best days | 3.23 | **−0.39** |
| Months | May 2026 turns red (−6) | +7, +3, +200, −53 |

- **Where it comes from.** Five orders of 5,007 make 41% of what exceeds 12 bp. The four dearest are one small coin on 8 and 9 December, a market whose buyers and sellers stood 40 to 70% apart for hours. Without the dearest hundredth the mean is 14. On the 82 days, 46 of the 53 euros lost against the old count are three orders.
- **Where the two sides stand more than 50 bp apart, an order earns nothing** on either period (341 orders, seen here, chosen by nobody before: a lead, not a result).
- **Larger lines.** At 200 a line the cost is 21 and 31 bp, at 1,000 it is 28 and 36: the book is deep enough 99.5% of the time, at a worse price.
- **What it changes.** The notebook and the state page carry the figures at the book. R1449's second look is told with both, and a PAYS there that fails at the book (t under 1.75) gives no robot. Nothing is staked.

## What could make this wrong
1. Only the way out is measured. The place in the queue at 8%, the funding of four hours and the margin of waiting orders are not. 2. The books are a third party's photographs (Hydromancer, CC BY 4.0), a median 38 ms after the hour; for the four dearest orders a fault of the feed is not ruled out, though the neighbouring hours look the same. 3. A critic's own program gives 18.8 and 29.6 bp, 4.80 and 1.93 euros (ties between orders of the same millisecond).

## Forecast
F1232 AS COUNTED 0.20 no; **F1233 DEARER 0.70 yes**; F1234 TOO DEAR 0.10 no; F1235, 2 euros a day or more on the 82 days, 0.60: **no** (1.91).
