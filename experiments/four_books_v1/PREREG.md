# R599 / M627 `four_books_v1`: four books that do not look alike, on the same money, on weeks nobody has read

- **Registry id:** R599. **Family:** portfolio
- The owner on 2026-12-24: is there nothing better than 3 € a day "qui ne serait pas régi [par] la chance"? One book is mostly chance for a year. Four books paid by different people, whose weeks are not linked, are less so. This page asks whether the four together pay, not which one.

## What the lab already knows
- Each book has its own lane, already frozen, and its own reader: carry on Kraken + Hyperliquid (R569's fixed rule, 20 pairs, twice the written cost), the week-end purchase of volatility on Bitfinex (R597), the slow trend on bitcoin and ether at Kraken (R574), the sale of a week's insurance on four coins at Deribit (R593). None can answer soon alone: R597's own power at its first look is 36 to 64% for a true net of 67 to 130 bp a week, R574 cannot prove anything by its own page.
- Mixing was tried before on other things: signals whose costs ate everything (R186, R187), and three flow books that were alike (R228, R253: choosing the shares by calculation added nothing). MIX1 (register) measured the sale with the trend only. No page had fixed shares for these four, nor a date to read them together.
- **On weeks already read** ([mixtures](../vol_week_v1/results/mix_carry.txt), [design](results/design.txt)), the links between their weeks go from −0.27 to +0.27. Every book was chosen on part of these weeks, so their gains are too good; the links are not what they were chosen for. The carry of the table is R508's file (same rule and cost as R569's), 6.9 bp a day of its own capital; the lab now expects 1.33 (error 0.86), and Kiro's page saw it fall to 3 to 4 from July 2026. The trend earned 21 bp a week at its share since December 2025 and 6 since December 2024.

| shares of the capital: carry 50%, week-end 23%, trend 52%, sale 69% | bp a day | € a day on 2,000 | worst week, € | largest fall, € |
|---|---|---|---|---|
| December 2025 to September 2026, Kraken + Hyperliquid's carry (41 weeks) | 10.84 (less cash +9.63, t 2.40) | 2.17 | −54 | 121 |
| December 2024 to September 2026, four venues' carry (94 weeks) | 9.00 (less cash +7.79, t 2.96) | 1.80 | −89 | 120 |
| cash | 1.21 | 0.24 | | |

Shape, in the same order: weeks above zero 71% and 70%, skew of weeks +1.4 and +1.8; months above zero 100% (of 10) and 86% (of 22), worst month +5 and −35 €, best month 31% and 18% of the total.

## Who pays
Carry: leveraged buyers, through funding formulas that differ. Week-end: whoever quotes the volatility contract from an index whose Saturday to Monday rise is written in its recipe. Trend: nobody is forced; the weakest of the four, kept because it gains in long moves, when the sale loses. Sale: buyers of a week's insurance. **Barrier:** small sizes, four venues, odd contracts.

## The rule
Each book as its own page writes it; nothing is chosen, refitted or left out here. **Shares fixed now:** carry 0.50 of the capital (limited by its money, not by its swings), and week-end 0.23, trend 0.52, sale 0.69, so that each of these three moves by about 100 bp of the capital a week on weeks already read. They add up to 1.94 times the capital: the four are held at once on the same money. The money at rest is counted as earning nothing, and a full week of the 3-month bill (8.47 bp) is taken off.

**Can the same money hold them?** Not proven, and no word below says so.

| | money to post for one euro held | share x money | proof |
|---|---|---|---|
| carry | 1.00 | 0.50 | one euro for one, the lab's rule (R280) |
| week-end | 0.50 | 0.12 | the venue asks 5% (its public table, read 2026-12-24); the contracts once fell 41% inside a week-end |
| trend | 0.25 | 0.13 | assumed |
| sale and its hedge | 0.35 | 0.24 | assumed; the venue's margin page to be read before any stake |

That is 0.99 of the capital, spread over five venues, with nothing left to move from one to the other in a bad hour. **And the sale is too small for 2,000 €:** the least that can be sold is 0.01 bitcoin, 0.1 ether, 10 SOL and 1,000 XRP, or 491, 156, 611 and 811 dollars at the prices of 2026-12-24, while the share gives each coin about 345 €. All four need about 4,000 €. Euros on 2,000 are a scale, not an offer.

## The answer
Weeks run from Saturday to Friday. Each book's mean is taken over its own weeks after 2026-09-30, as its own lane left them:

| | look 1, from **2027-07-05** | look 2, from **2028-04-05**, only after GO ON |
|---|---|---|
| carry (R569's file) | to 2027-06-30, about 38 weeks | the same weeks |
| week-end (R597's code) | to 2027-06-26, 39 | to 2028-03-25, 78 |
| trend (R574's file) | 2026-12-24 to 2027-03-31, 13 | to 2027-12-15, 50 |
| sale (R593's file, or its code if it stopped at its first look) | to 2027-06-18, 38 | to 2028-03-17, 77 |

The four means times their shares, less cash, over the error of that sum (what each week adds, weeks up to two apart linked) give t. If the trend's own lane has stopped at its first look, the trend counts as zero in the weeks after it. The program refuses an earlier day, a second reading, too few weeks (30, 20, 10 and 30; then 30, 40, 40 and 60), and any look before the four lanes have read by themselves.
- **PAYS:** t ≥ 2.0 at look 1 or t ≥ 1.5 at look 2, **and** the sum of the other three above zero without the book that gave most.
- **STOP** (look 1): t ≤ −1. **GO ON** (look 1): the rest.
- **GONE** (look 2): the sum, less cash, at or under zero. **UNDECIDED:** the rest.

Beside, no word: a quarter each; every book alone; the common weeks' worst, best, skew and largest fall.

**Chance of each word** (weeks already read drawn four in a row, the carry's apart). Two readings of "the size seen": since December 2025 with Kraken + Hyperliquid's carry, and since December 2024 with the four venues', in which the trend gave three times less:

| true size | PAYS at 1 | by look 2 | STOP | UNDECIDED | GONE |
|---|---|---|---|---|---|
| the size seen | 61 / 44% | 98 / 92% | 0 / 0% | 2 / 7% | 0 / 0% |
| half | 15 / 9% | 53 / 39% | 4 / 6% | 39 / 47% | 4 / 8% |
| a quarter | 4 / 3% | 17 / 13% | 14 / 16% | 49 / 47% | 21 / 24% |
| only cash | 2 / 2% | 6 / 6% | 24 / 23% | 38 / 39% | 32 / 32% |
| nothing | 1 / 1% | 3 / 3% | 33 / 32% | 27 / 27% | 38 / 39% |

**Blind zone:** a rare loss that these weeks do not hold (a venue that fails, a fall like November 2022, which would have cost the sale alone about a fifth of what it covers on SOL). A quarter of the size seen, still above cash, will most often read UNDECIDED or GONE.

## What follows
PAYS: the case for a small stake in the four together goes to the lab's money gate, with each venue's margin read on its page and the smallest orders above; the word belongs to the whole, never to one book. STOP or GONE: these four are not a living together, whatever one of them says. Until then, no stake rests on the table above.

## It failed because (written before)
1. The gains were the best of what was looked at, and half or more goes away: the week-end fell each year (R597), the carry shrank from January to July 2026.
2. The trend's nine good months were luck (its years 2024 and 2025 lost).
3. The four are linked when it matters: a crash hits the sale, the carry's thin coins and the venues in the same hour. The weeks read hold October 2025, not a venue's end.
4. A lane stops or lacks weeks, and the look waits.
5. The sum is one book in disguise (guarded by the second condition).

## Forecasts
Belief on the true size: as seen 0.20, half 0.35, a quarter 0.25, no more than cash 0.20. **F787, PAYS at look 1: 0.15. F788, PAYS by look 2: 0.34** (0.40 by the mean of the two tables; lowered, as no portfolio test of the lab has passed, 0 of 8). **F789, STOP at look 1: 0.10.**

A Sonnet critic read the page and the code before the freeze and wrote the two rows of the table again with its own program: same figures. Its six repairs are applied.
