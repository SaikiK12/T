# PREREG: `weekend_size_fwd` (R1415). In the week-end book, does an amount in proportion to the size of the move beat the same amount everywhere?

- **Registry id:** R1415. **Family:** calendar. **Method:** M639 (parents M563, M628; rounds R462, R530, R1400).
- **Written:** 2026-12-25 (UTC). Never edited after the freeze. R530's journal is not opened before R530 has given its own last word.

**In plain words.** On Hyperliquid, contracts on American stocks drift alone all week-end. R530 buys on Sunday evening those that fell most against the others, sells those that rose most, for three hours, with the same amount in each. On the forty week-ends already read, the largest moves gave back the most. So the same trades could be held with more money where the move is larger. R530 is running on paper; this page asks its question on the same week-ends and costs no extra waiting.

## What the lab already has
- The rule and its evidence: [R462](../xyzwknd_v1/FINDINGS.md), [R530's page](../xyzbal_fwd/PREREG.md), [R1400](../xyzwinter_v1/FINDINGS.md). R462 read four thresholds of the move, never amounts in proportion. Searched on 2026-12-25 (`seen_rounds.py --pages`: weekend weighted; weekend proportional): no round.
- **From the field:** reversal books weighted by the size of the return are the older form of this trade; Drechsler, Moreira and Savov write that their method differs from Nagel (2012) "in that we focus on large stocks and opt for decile sorting instead of weighting by returns" ([conference paper](https://conference.nber.org/conf_papers/f103855/f103855.pdf), page read 2026-12-25). Nagel's own formula was not re-read: assumed.

## The mechanism, in one formula
Let rel be the move of one contract from Friday 20:00 to Sunday 19:00 New York, less the median move (bp). If a part β of it is given back by 22:00 and c is the cost there and back (bp), one euro in that contract earns β·|rel| − c. The amounts that earn most for a given sum of squares are in proportion to that, so close to |rel| when c is small. Against it: a large move is also more often news, which stays.

Measured on the seen trades, before costs ([output](results/design.txt)): 30 bp for moves of 50 to 75 bp (276 trades), 26 for 75 to 100, 36 for 100 to 150, 90 for 150 to 250, 103 above (84 trades).

## The rule
R530's trades, sides, hours and recorded costs, unchanged. For each week-end that R530 counts as traded:
- **equal** = (mean net of the bought + mean net of the sold) / 2: R530's own number;
- **by size** = the same with means weighted by |rel|, each side apart.
- **The number that decides** is by size less equal, in bp of the gross amount, one a week-end.

## When it is read, and the word
Once, by `python scripts/run_weekend_size.py look`, on the day R530's status is PASS or NULL (its looks: 15 week-ends for a stop, about 16 April 2027; 20, about 21 May; 30, about 20 August). It uses the week-ends of R530's deciding look, no more. The program refuses before, refuses a second time, and stops if the trades do not give back R530's own net on each week-end. If R530 is stopped or registered again under its own stop rules (a change of trade.xyz), this page reads nothing after the change and gives no word, whatever the status file says: the stake keeps equal amounts.
- **SIZE:** mean difference above zero, with t at or above the one-sided 5% bar of Student's law (1.73 for 20).
- **EQUAL:** the mean difference is zero or less.
- **UNDECIDED:** anything else.

Printed with no word: both books, both books inside a small account (one contract at most 0.15 of the capital, 2.9 times in all), without the best and the best three week-ends, each week-end.

## Power, from the seen week-ends ([output](results/design.txt))
| Sample | Week-ends | Equal | By size | Difference (deviation, t) |
|---|---|---|---|---|
| May to September 2026 | 18 | +47.5 | +62.0 | +14.5 (20, 3.1) |
| October, November | 6 | +22.2 | +33.4 | +11.2 (15, 1.8) |
| Last winter, next trade after the hour | 16 | +35.8 | +44.9 | +9.0 (19, 1.9) |
| Together | 40 | +39.1 | +50.9 | +11.8 (18, 4.1) |

Drawn again, 20 week-ends: all of it real, SIZE 90%, EQUAL 0%; half, 40% and 7%; none, 4% and 51%. With 15: 79%, 30%, 4%; with 30: 98%, 53%, 4%.
**What it cannot see:** half the difference gets its word less than one time in two. The t together is flattered: six ways of sharing were looked at the same hour (equal at 50, 100 and 150 bp; by size; by size capped at 200; the top quarter), and this one was kept for its formula and because it adds no trade ([the six](results/ways.txt)).

## Yield
On 2,000 €, inside the small account: 2.04 € a day for equal and 2.42 for by size over the forty week-ends, before any shrinking; at the next trade after the hour, 1.87 and 2.25 for the summer, 0.82 and 0.93 for the winter. (45 week-ends a year; both sides hold the same amount, bounded by the side with fewer contracts.) Cash: 0.24. So about 0.1 to 0.6 € a day more, on the lead nearest to a stake. The larger effect of the test shows only when the account is not at its limit of 0.15 a contract.

## What each word changes
- **SIZE:** if R530 passes, the stake put to the owner is by size.
- **EQUAL:** the stake keeps equal amounts, and the formula above is closed for this trade.
- **UNDECIDED:** the stake keeps equal amounts.
- A PASS or NULL of R530 is not touched by anything here.

## Forecast
All of it 0.40, half 0.35, none 0.25: **P(SIZE) = 0.48, P(EQUAL) = 0.16.** What lifts it above the family's 14%: the same sign in three separate samples, and a formula written with it.

## It failed because (written before)
1. The largest moves have the widest books: the design takes 7.85 bp for all, R530's journal has each trade's own cost.
2. One contract with news carries a side: by size puts most money on it.
3. Fewer large moves in quiet weeks: the two books are then the same.
4. R530 stops at 15 week-ends: the difference is read on few, and no stake follows.
5. The week-ends end where R530's own gain decides: if the difference follows the level, the read leans low after a stop and high after a PASS.

## Data
R530's `trades.csv`, `weekends.csv` and `status.json`; nothing is fetched. Trials: 1. Frozen inputs: `inputs.json`.
