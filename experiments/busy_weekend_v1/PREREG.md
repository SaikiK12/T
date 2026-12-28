# PREREG: `busy_weekend_v1` (R1421). A formula of our own: does the number of trades tell which week-end moves will be given back?

- **Registry id:** R1421. **Family:** calendar. **Method:** M643 (parents M628, M563; rounds R1400, R1415, R1416, R1419).
- **Written:** 2026-12-28 (UTC), before the question was put to any week-end outside the learning ones. Never edited after the freeze.

**In plain words.** The main bet of the lab buys, on Sunday evening, the share contracts that fell too much while New York was shut, and sells those that rose too much. Part of a move is a push that nobody could answer, and comes back; part is news, and stays. The owner asked on 27 December for formulas of our own, drawn from our theses, and for more information behind each bet. This page writes one: it looks at how many trades made the move.

## The thesis, and the formula
- **Who pays** is unchanged: those who push a contract when nobody can hedge it ([dossier](../../docs/methods/calendar_weekend.md)). A push needs few hands. News brings many: the contract then trades more than it usually does. (Assumed, not read in a source: papers on ordinary shares find both signs.)
- **corrected move = relative move × √(usual trades ÷ trades of this week-end)**
  - relative move, in bp: the contract's move from Friday 20:00 to Sunday 20:00 New York, less the move of the week-end's middle contract;
  - usual trades: the middle four-hour bar of the seven days before; trades of this week-end: the average of its twelve four-hour bars; both without unit, one trade added to each so that none is zero;
  - the ratio is taken against the middle contract's own, and the correction stays between one half and two.
- The bet keeps its rule (R1416's, amounts by size): buy at 50 bp or more under the middle, sell at 50 or more above, half the money on each side, four hours. Only the move is replaced by the corrected move.

## What the lab already has
- The week-ends below have been read for the bet's gain (R462, R1400, R1419's page by month), never for its link with the number of trades. Searched on 2026-12-28 on the lab's pages: "Llorente" nothing; "Campbell, Grossman" one archived page on crypto; week-end and volume: three pages, on the volume of a possible opening and of funds.
- Amounts that follow the size of the move: +11.8 bp a week-end more than equal ones on weeks already read ([R1415's design](../weekend_size_fwd/results/design.txt)); under test in R1416.

## Where the formula comes from, counted
Learning week-ends only: 16 plain ones (Friday and Monday full days in New York), from 1 May to 11 September 2026, 28 to 68 of R462's 76 contracts, 794 contract-week-ends. Nine things were tried on what follows a move:

| Tried | Share of the move that stays, per unit of the thing (error by week-end) |
|---|---|
| age of the move: older pushes should already have come back | no: the best memory is the whole week-end; nothing heals before outside prices return |
| one large jump against many small steps | +0.7 (0.4) |
| straightness of the path | +0.6 (0.4) |
| the contract's usual swing | −0.06 (0.12) |
| usual trades alone; week-end trades alone; dollars alone | −0.05 (0.03); −0.01 (0.03); −0.02 (0.02) |
| **week-end trades over usual trades** | **+0.14 (0.07)**; the two parts taken apart have opposite signs and the same size, as a ratio asks |
| the same against the contract's own past week-ends | +0.10 (0.05) |

The best exponent was 0.48; one half is written. The link is weak in the first eight of these week-ends (+0.04, error 0.05) and strong in the last eight (+0.31, error 0.14): a reason for doubt. Another: without the added trade, one contract that crosses the 50 bp line on 1 May moves the t below from 1.8 to 3.1. All of it: [output](results/tries.txt).

## The answer
Asked once of the **26 other week-ends**: 18 from 5 December 2025 to 24 April 2026 (10 to 28 contracts) and 8 from 18 September to 6 November 2026 (68 to 76). The bars follow UTC: in New York's winter time (to 6 March, and on 1 and 6-8 November) the instants fall one hour earlier, as in R1400.
One number a week-end: the corrected book less today's rule, both by size, bp of the gross amount. A side that is empty makes that book zero.
- **HELPS:** the mean is above zero at the one-sided 5% bar of Student's law (1.71 with 26 week-ends).
- **NO HELP:** the mean is zero or less.
- **UNDECIDED:** anything else.

Costs are left out: both books turn over the same amount, at the same median cost (7.85 bp), except on a week-end where one book is empty and the other not (its cost is then not counted). Printed with no word: both periods, equal amounts, the interaction, today's trades cut in three by activity.

## Power ([output](results/design.txt))
On the learning week-ends the corrected book gave +52.6 bp before costs against +45.0: **+7.6 (t 1.83, deviation 17)**. Drawn again by 26:

| Part of the difference that is real | HELPS | NO HELP |
|---|---|---|
| all | 75% | 1% |
| half | 33% | 12% |
| none | 6% | 49% |

**What it cannot see:** a gain of 4 bp says HELPS one time in three. Last winter had few contracts, so its week-ends say less than their number.

## Yield if it is what was seen
+7.6 bp a week-end × 2.9 of contracts per euro × 45 week-ends: 2.7 bp of capital a day, **0.54 € a day on 2,000 € added to the main bet** (cash 0.24 €). At the shrunk size, half or less.

## Forecast
Calendar family: 14%. One of nine variables, t 1.8, absent from half of its own weeks: all real 0.12, half 0.28, none 0.60 gives **P(HELPS) = 0.22, P(NO HELP) = 0.33.**

## It failed because (written before)
1. The best of nine tries was noise. 2. Winter's few contracts are all busy names: the ratio says nothing. 3. Trades are counted in both halves of a wash (market makers renewing quotes), so the count measures machines. 4. A few contracts (KORU quiet, NET busy) made the link. 5. Since mid-September the bet itself gives little, so nothing can add to it.

## What each word changes
- **HELPS:** the corrected rule gets its own page on R1416's week-ends, read after R1416, as R1420 has. No stake comes from this page.
- **NO HELP or UNDECIDED:** the bet stays as it is. The number of trades is not tried again on these week-ends, and the dossier says that of nine pieces of information only the size of the move has kept its place.
