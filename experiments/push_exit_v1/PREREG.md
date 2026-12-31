# PREREG: `push_exit_v1` (R1450). What it really costs R1449's robot to get out

- **Registry id:** R1450. **Family:** micro. **Method:** M670 (parents M669, M668; rounds R1449, R1448).
- **Written:** 2026-12-31 (UTC). Never edited after the freeze. **Trials:** 0, a cost is measured, no rule is chosen. One read.
- **Owner:** « Ok bah vas-y fais tout ça » (31 December), to my proposal to record the books where the robot would get out.

**In plain words.** [R1449](../catch_push_v1/FINDINGS.md) closes every order at the coin's last trade and counts 12 bp for everything. Its first blind zone is that nobody can sell at a last trade on a small coin. I had proposed to record the books from January. The free copy the lab already uses holds them: twenty levels a side, every minute, since 15 December 2025. So the answer comes today.

**What it is for (rule 24).** It replaces an assumed number under a lead of 2.56 euros a day on 2,000 (82 days that did not choose the rule; cash 0.24). If the way out is too dear the lead is dead before April, and nobody writes the robot.

## The measure (nothing free)
- **Orders:** all those R1449's frozen program calls served and whose way out falls on 15 December 2025 to 20 December 2026: 3,687 on the period that chose the rule, 1,320 on the 82 days. The program must return its own gains to the hundredth of a bp.
- **Book:** the first photograph of the coin's book in the two minutes after the hour of the way out ([Hydromancer's copy](https://huggingface.co/datasets/Hydromancer/hyperliquid-reservoir), CC BY 4.0, `orderbooks_perps`). A purchase is sold to the waiting buyers, a sale is bought back from the waiting sellers, level after level, for the coins bought with 50 dollars; beyond the twenty levels the rest goes at the last one.
- **Fees:** 1.5 bp in (waiting), 4.5 bp out (taking), on the money of each leg ([page](https://hyperliquid.gitbook.io/hyperliquid-docs/trading/fees), base rate, read today).
- **Cost of an order:** its gain at the last trade before any cost, less its gain at the book after fees, in bp of the way in.
- Without a photograph the order keeps R1449's count and is left out of the mean; under 95% of orders priced, no word.

## One word
The mean cost over all orders, line of 50: **AS COUNTED** at 12 bp or less; **DEARER** above 12 and up to 36; **TOO DEAR** above 36 (three times the count, the stop I gave the owner).
- AS COUNTED or DEARER: the figures at the book replace the old ones in the notebook and on every page that quotes them, and R1449's second look is told with both. A PAYS there that fails at the book (t under 1.75) gives no robot.
- TOO DEAR: the lead leaves the notebook; the frozen second look is still read, and gives no robot.
- Printed beside, without a word: the account of R1449 at the book on both periods, by month and by quarter, lines of 200 and 1,000, purchases and sales, the spread.
- `python scripts/run_push_exit.py books PART PARTS`, then `read`, once.

## What was seen first
One day (2 June 2026), counts and clocks only: 15 books of 15, photographed 4 to 77 ms after the hour, best buyer under best seller, twenty levels a side. No cost, no spread, no price.

## Blind zones
1. The way in: the robot is assumed first at its price (R1449 asks 700 dollars beyond). 2. A photograph is not an order: someone may leave before ours arrives. 3. Forty orders the same hour are on different coins; those of others doing the same are not in the past. 4. The four hours were chosen with last trades; no other way out is tried here.

## Forecast
Half a spread of 5 to 20 bp on coins ranked 11 to 190, plus 6 of fees: 11 to 26. AS COUNTED 0.20 (F1232), **DEARER 0.70** (F1233), TOO DEAR 0.10 (F1234). The 82 days still earn 2 euros a day or more at the book: 0.60 (F1235).
