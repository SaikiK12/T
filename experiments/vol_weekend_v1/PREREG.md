# R597 / M625 `vol_weekend_v1`: buying volatility for the week-end only, on weeks nobody has read

- **Registry id:** R597. **Family:** calendar
- The owner on 2026-12-24, after R595's 3.51 € a day: "base toi dessus j'imagine ou voit pk ta eu un aussi bon truc".

## What the lab already knows
Bitfinex's perpetuals BVIV and EVIV follow an index of 30-day implied volatility (bitcoin, ether). The index falls from Thursday to Saturday and rises from Saturday to Monday, because quiet week-end days leave its window: this is its recipe, not an opinion ([the formula](../vol_week_v1/results/formula.txt)). The makers copy the index and the payments charge only the contract's distance to it, so nobody charges the buyer for a rise that is known ([R595](../vol_week_v1/FINDINGS.md): before costs t 5.56, after four crossings a week t 1.99).

**This page keeps one of the two halves: bought on Saturday, sold on Monday.** On R595's 130 weeks ([after the read](../vol_week_v1/results/weekend.txt)), contracts at the middle of the book, payments counted, bp a week:

| | both halves | the week-end alone |
|---|---|---|
| before costs | +343 | +201 (t 5.34) |
| after costs, 55 bp a side (R595's) | +123 (t 1.99) | +91 (t 2.41) = 13.0 a day, 2.60 € on 2,000 € |
| after costs, 44 and 50 bp a side (books of 2026-12-24) | +155 | +107 (t 2.84); 2024 +188, 2025 +89, 2026 +49 (t 0.82) |
| worst week | -2,082 | -790 at 55 bp |
| skew | under zero | +2.2 |

**Why it is only a description.** The half was chosen after the read. One week (2024-08-03) is a fifth of the total, the five best half of it. The hours that the years before the contracts prefer (Saturday 12:00 to Monday 20:00) give +66 (t 1.65) here. The gain falls by year, and the last 26 week-ends (April to September 2026) gave +76 before costs (t 1.30) and -18 after.

**Left aside: the return of volatility to its mean.** On Deribit's index from March 2022 to March 2024, a rule that refits every month and weighs the expected move against 50 bp a side ([program](results/policy.py), [output](results/policy.txt)) earns less with the return added to the week than with the week alone (BTC +66 to +69 against +81 bp a day, ETH +27 to +36 against +42; differences within the noise), and -1 to +21 with the return alone (no t above 1).

## The rule
Each Saturday from 2026-10-03, 09:00 UTC (first quote within ten minutes): buy, half on BVIV and half on EVIV, no borrowing. Sell on Monday, 09:00 UTC. No condition, nothing refitted. Prices are the middle of Bitfinex's book; the buyer pays or receives the six payments between the two hours, as in R595.
**Cost:** what 1,000 dollars cost against the middle in the first book recorded from 09:00 to 10:00 on each of the two days ([recorder](../../scripts/record_vol_books.py), hourly on GitHub since 2026-12-24); 200 bp when the book shown does not hold the order; a week without the two records takes the mean of the others (the first twelve weeks among them). A week is left out for both contracts when one of them has no quote at one of the two hours, or shows the same middle at both (a halted contract).

**Barrier:** thin trading (R595: 69 and 51 dollars for the middle day), an odd contract, 90 bp to go in and out. **Capacity:** the books of 2026-12-24 show about 15,000 dollars a side within 1% on each contract.

## The answer
A week's gain moves by about 430 bp by chance, so a year of new weeks cannot decide on its own a net of about 70. Most of that chance is the index's, whose week-end has been seen for 287 weeks (+263 bp, t 9.05); what the contract gives up against it moves by 160 only. Hence two measures, both used:
- **new weeks:** the mean of the rule on weeks from 2026-10-03, before and after costs;
- **long estimate:** Deribit's index over its last 156 week-ends ([past weeks](results/index_weeks.csv), then new ones), less what the contracts give up against it on the new weeks (payments included), less the recorded cost. A week left out for the contracts still counts for the index. Its error adds the three errors as if independent.

Errors take weeks up to two apart as linked. Two looks: 39 week-ends to 2027-06-26, read from **2027-07-05**; 78 to 2028-03-25, read from **2028-04-03**, only if the first is UNDECIDED. Each is read once; the program refuses a second time or an earlier day. It also refuses, and shows nothing, if fewer than half of the week-ends have both contracts, or a recorded cost on each: the look then waits for a page that says why.
- **PAYS:** before costs, t ≥ 2 on the new weeks; after costs, a mean above zero on the new weeks; and a long estimate with t ≥ 2.4 at look 1, 2.0 at look 2.
- **ABSENT:** after costs, both means at or under zero.
- **UNDECIDED:** the rest.

Beside, no word: costs twice; each contract; the other half of R595's week; the contracts less the index; the same week-ends on Hyperliquid's BVIV, 1,000 dollars bought and sold through the recorded book with 9 bp of fee a side, before its payments.

**Power** ([design](results/design.txt), weeks of R595 drawn four in a row; the contract gives up 39 bp; chance of PAYS at look 1, then by look 2):

| true net, bp a week | cost of the two crossings | look 1 | by look 2 |
|---|---|---|---|
| +244 | 47 | 97% | 100% |
| +130 | 94 | 59% | 70% |
| +114 | 47 | 64% | 84% |
| +67 | 94 | 36% | 38% |
| 0 | 94 | 12% | 12% |
| -94 | 94 | 1% | 1% |

So it decides if the index keeps its past or if the cost halves; at 2026's level and today's cost it would probably stay UNDECIDED. A false PAYS has 12% at a true net of exactly zero, because the long estimate reuses past weeks: PAYS buys a small stake through the lab's gate, never more.

## What follows
PAYS: the case for a small stake goes to the money gate with the measured cost, no borrowing. ABSENT: the week is closed on these contracts. If R596 (waiting orders on Hyperliquid) says CHEAP, that cost goes on its own page.

## It failed because (written before)
1. The week-end's rise kept shrinking (2024 +375 on the index, 2025 +228, 2026 +152): options now price quiet week-ends better, or bitcoin trades more on them.
2. A maker learnt the week and quotes above the index on Saturdays: seen in "what the contracts give up".
3. The books widen on Saturday mornings, when nobody trades.
4. Bitfinex closes a contract: its later weeks are left out and listed, and with fewer than half of the week-ends nothing is read.
5. One crash of volatility on a Sunday: -1,000 bp or more in a week.

## What it cannot say
Whether a real order would be filled at the book shown; whether the makers would move once someone buys every Saturday; anything after the venue fails. Weeks from October to December 2026 are already past but unread: Bitfinex's prices of these weeks have not been opened by the lab.

## Forecast
Family calendar: 2 PASS of 14 decided, 14%. What lifts it: the same half before costs at t 5.34 on the contracts and 9.05 on the index, and a cause that is a rule. What lowers it: the last half-year pays its costs and no more. True net expected about +40, so a chance of PAYS between the last lines of the table. **PAYS by look 2: 0.25; at look 1: 0.20. Before costs, t ≥ 2 on the new weeks at look 1: 0.45. Recorded cost of the two crossings above 94 bp at look 1: 0.50.**
