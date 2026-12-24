# FINDINGS: one_account_v1 (R598), look 1. The rent written in the formula is not the rent paid: gold's two contracts, held against each other from January to September 2026, lost 0.25 € a day on 2,000 €

**Word of look 1: NOT.** PREREG `8ae47da3…`, frozen and pushed in 7d3d68715 and 2654fb7a0 before the read; [output](results/look1.txt).

| PAXG sold, xyz:GOLD bought, two dollars of each per dollar of capital, 269 days | bp of capital |
|---|---|
| received on PAXG | +1,000 |
| paid on xyz:GOLD | -1,278 |
| prices | +12 |
| costs | -70 |
| **net** | **-336: -1.25 a day, -0.25 € on 2,000 €** (error 0.94, t -1.33; costs twice -1.51; cash +1.21) |

## Why
- **The rent holds only when the contract trades at its reference.** PAXG was at its written 10.95% a year in 65% of the hours and xyz:GOLD at its 5.475% in 54%. On average PAXG's buyers paid 6.7% a year (4.2 points under their rent) and xyz:GOLD's 8.4% (2.9 over): both sides moved against the rule, PAXG's more.
- **Two months made the loss:** January and February 2026 gave -360 of the -278 before prices and costs. The seven others add to +83, about 0.4 bp a day on capital, under cash too.
- **The part that worked is the margin.** At the worst instant (2026-01-29) 59% of the capital still stood above the maintenance margin, and on 4-hour closes the two prices never stood more than 115 bp further apart than at entry. On these 269 days one unified account carried the pair at two dollars a leg; what lacked was a gap to collect.
- **The other way round is under cash too:** buying PAXG and selling xyz:GOLD gives +278 - 12 - 70 = +196 bp in 269 days, 0.73 a day (t about 0.8). It was not the rule, the side is chosen after the read, and its margin was not checked.

## What it means
- The formula gives the rent of a contract that trades at its reference; it is neither a forecast nor a floor (PAXG paid less than its rent in a third of the hours, and its buyers were paid in 14%). A pair needs the premium of each contract as an input, not only its m and c. R518 had found a gap on such pairs and lost it to the costs of trading; here, with two crossings in nine months, the gap itself is missing.
- The gold pair is closed in this design (static, side set by the formula). Looks 2 and 3 stay as frozen: look 2 will most likely repeat it; look 3 reads the six shares, whose only sample (SNDK) had no gap.
- **Open, not tested:** a side chosen by the last days' payments. On shares the frozen page counts 10 bp for the two books, not 17.5. It needs its own page and months nobody has read (after 2026-11-20).

## What could invalidate it
1. One pair, nine months, one of them the rush on gold of January 2026.
2. Payments are counted on the last 4-hour close, not the venue's reference price; how far they part was not measured; a 1% error on the price moves the payments by 1%.
3. Costs come from order books of November and December 2026, not from January.
4. The margin figure takes PAXG at its high and GOLD at its low of the same four hours: harsher than any instant.

A second program, written from the page alone, gives the same table to the second decimal. A critic read this page: eight findings, all corrected.

## Forecasts
F781 (PAYS, 0.45): no. F782 (NOT, 0.25): yes. I leaned to the written rule; reasons 1 and 2 of "It failed because" were the right ones.

Note: the stamp "22:10Z" of F781-F784 is a typing error; they were written and pushed at 21:54 UTC (2654fb7a0), before the read.
