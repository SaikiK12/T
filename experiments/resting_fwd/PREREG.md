# PREREG: `resting_fwd` (R1425). One waiting purchase and one waiting sale at a time, on closures from January 2027

- **Registry id:** R1425. **Family:** calendar. **Method:** M647 (parents M644, M646; rounds R1422, R1423, R1424).
- **Written:** 2026-12-28 (UTC), the day R1422, R1423 and R1424 were read. Every closure it asks about is still to come. Never edited after the freeze.

**In plain words.** Orders left 2% away from the fair price while New York is shut have paid on 33 closures the rule had not seen. That rule asked for up to 152 orders at once, more margin than anyone may have, and nothing stopped nineteen purchases in a falling market. This one keeps **one purchase and one sale waiting**, on the two contracts most likely to be reached.

## The rule
- **Closure:** Saturday 00:00 to Monday 00:00 UTC; with the Friday or the Monday when New York keeps it as a holiday. Fridays from 1 January to 4 June 2027: 23 closures, 5 of them long.
- **Fair price** of a contract: its last trade before the closure, moved by the middle contract's move since (R1422). **Orders:** 200 bp under it to buy, 200 above to sell; at the last trade if the price is already past. Placed again every four hours.
- **Which contract (our own formula).** For each side, the one with the smallest *d / u*: *d* the distance the price must still go to reach the order, *u* the contract's usual four-hour step away from the middle one, average of the 28 days before (a step above 3,000 bp is a share split and is left out). It counts steps, not basis points: a nervous share 1% away is nearer than a quiet one at 0.5%.
- **How many.** On each side, one order less what is already held that way. Held one more purchase than sales: no more purchase waits, two sales do. So **the book is never more than one line one way**, even if everything is filled in the same second.
- **Size:** 30% of the capital a line, isolated, at 5 times leverage: 6% of the capital locked, and lost at most. Fourteen lines at most a closure, so that the next two orders always have their margin.
- **Filled** when a trade goes 5 bp past the order in a four-hour bar with 3,000 dollars traded or more. **Closed** at the last trade before 04:00 UTC on the day the overnight market is back. A move of 15% against a line ends it: the 6% are lost.
- **Cost:** 7.85 bp a fill. The funding is left out: on the past fills it was received, 0.9 bp a fill on average. **Contracts:** R462's 76 on trade.xyz, alive seven days before, with a trade in the bar before the closure.

## The answer
One number a closure, bp of capital after costs, 0 without a fill. **One look, from 8 June 2027, after R1416's look of that date.** If R1416 has given no word by 1 September 2027, this look no longer waits for it.
- **PAYS:** mean above zero at the one-sided 5% bar of Student's law. **LOSES:** mean zero or less. **UNDECIDED:** anything else.
- **Money is another question.** Only `lab.money.decide()` answers it, with **an imagined worst closure of 12%** (two lines lost whole in the same week-end; the worst of the past was 5.6%), written here before the first result. The failure of the platform itself is not in it: that is a limit on the money left there, for the card. After a PAYS it may be read again as closures come.

Printed with no word: costs twice, 20 bp beyond, three orders a side, without the five best contracts, both halves, without the best line, and Lighter with the same rule. R1423 had promised both books: Lighter is read, but does not decide, because half of the money there would cut the past gain by a third.

## What the past says (all of it seen: it chose this rule)
Forty-nine closures, December 2025 to November 2026 ([output](results/design.txt)): +196 bp a closure (t 4.8, deviation 287), 80% above zero, worst −557, skew +1.0. The 33 closures that did not choose the 200 bp: +174 (t 4.0). June 2026 alone is 30% of the total. First half +104, second +283. Costs twice +183; 20 bp beyond +151; without its five best contracts +134; without its best line (EWZ, October) +180. One contract drawn at random instead of the nearest: about a seventh.
**On prices without any return** (a critic's program, [output](results/critic/null_worlds.txt)): made-up minutes with half a spread of 0 to 30 bp say PAYS 0 to 4% of the time, and so do 3% of the draws of the real bars with their direction at random (R1422's rule: 46%). Half a spread of 60 bp would say it 44% of the time; the last trade before the exit and the next one are 10 bp apart on average.
**Tries on these closures:** about thirty (1 to 15 orders a side, 5 to 30% a line, limits on the net, 20 to 66 orders in all, random choice), written in `results/tries.txt`. So the 196 are flattered, by how much nobody can say.

## Power and forecast
Drawn from those 49, for 23 closures: all of the gain real, PAYS 96%; 70%, 77%; half, 48%; a quarter, 17%; none, 2% (LOSES 51%).
All 0.10, 70% 0.20, half 0.30, a quarter 0.20, none 0.20: **P(PAYS) = 0.43, P(LOSES) = 0.16.** The money rule passes on that day in 4% of cases, on 36 closures (September 2027) in 19%. The lab's measured survival of a gain is 0.15 to 0.18; the reason to be higher is two reads on dates the rule had not used (R1422, R1424), and the same on another book (R1423, R1422's own dates, so not a third proof). The critic who tried to break it says 0.38.

## It failed because (written before)
1. **Someone else now quotes at week-ends:** Bruce ATS since 11 December 2026, Robinhood perhaps from January. Every closure here comes after. 2. It was fading: the gain a fill fell from last winter to this autumn. 3. The nearest contract is the one with real news. 4. The four-hour candle says filled and the queue in front of us was longer: only 3,000 dollars are asked. 5. Everyone can read a book with nothing in it: another waiting order at 190 bp takes the trade. 6. June to October 2026 was a wild season for these shares.

## Stop and change
- The platform's own list of changes is read once a month and before the look. If it starts to follow outside prices during the closed days for more than ten of the 76, the first closed day goes into `change.csv` (first_closed_day,url,quote,read_on), committed before the look: closures from that day get their own line, and there is no PAYS unless their mean is above zero.
- Fewer than ten contracts alive on one closure: no word. The platform stops: no look.
- Minutes of each closed week-end are recorded from 4 January 2027 (`claude/xyz-minutes-data`). Nobody opens them before the look. Before any stake, a second program checks on them that the money past each order was there.

## What each word changes
- **PAYS:** a card with the money rule read at each closure; the owner is told, with the amounts. **UNDECIDED:** 13 more closures, same rule, one more look on a new page. **LOSES:** the family is closed at week-ends, and the main bet's page says so.

No stake from this page. No order of ours has ever been placed: the first thing real money would test is the queue.
