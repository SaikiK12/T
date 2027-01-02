# PREREG: `resting_okx_fwd` (R1429). One waiting purchase and one waiting sale at a time, on OKX Europe

- **Registry id:** R1429. **Family:** calendar. **Method:** M651 (parents M647, M649; rounds R1425, R1427, R442).
- **Written:** 2026-12-28 (UTC). No path of an OKX share contract inside a week-end has ever been opened here (only dollars traded, dates and the cost of the book); R442 read their payments and daily closes to 10 November, for a carry. One look. Never edited after the freeze.

**What it is for.** R1425 asks on trade.xyz whether orders left waiting while New York is shut pay. A French resident may not get an account there; OKX Europe says that its X-Perps are open in the whole European Economic Area, France included, after an identity check and an appropriateness test ([guide](https://www.okx.com/en-eu/learn/what-are-x-perps-guide-for-european-traders)). R1427 showed that Kraken's list is too short and too quiet. OKX Europe has 51 of R462's 76 names. If all of it is true: about 3 euros a day on 2,000.

## The rule: R1425's, unchanged
On each side one order, 200 bp from the fair price, on the contract that is fewest usual steps away; one line net at most; 30% of the capital a line at 5 times leverage; served 5 bp past the order in a four-hour bar of 3,000 dollars or more; closed at the last trade before 04:00 UTC on the day the overnight market is back. ([R1425's page](../resting_fwd/PREREG.md) has every word of it, and its program is the one that runs.)
- **Contracts:** the 51 of [the list](universe.csv), made on 28 December from R462's names and OKX's own list. Later listings do not enter, nor a new code given to an old name. A robot copies their candles twice a day (`share_4h/` on the branch `claude/okx-xperp-data`; nobody opens it before the look), so a contract that OKX has closed by then is still read up to its last day, and named.
- **Cost, by contract:** 2 bp to wait and 5 to cross ([OKX Europe's standard account](https://www.okx.com/en-eu/x-perps)), and half the spread for 1,000 dollars: the third quartile of 32 books recorded at week-ends and on Monday mornings since 11 November (3 to 43 bp, middle 30). **Left out:** the payments between holders (funding), never measured there at week-ends, and the change between euros and dollars. Both are counted before any stake.
- **Closures:** Fridays from 3 July 2026 (first with ten contracts a week old) to 4 June 2027: **49**. The first 26 are past.

## The answer
One number a closure, bp of capital after costs, 0 without a fill. **One look, from 8 June 2027, after R1425's look** (from 1 September 2027 without waiting for it).
- **PAYS:** mean above zero at the one-sided 5% bar of Student's law, **and** the 23 closures from January 2027, alone, at a t of 1 or more. **LOSES:** mean zero or less. **UNDECIDED:** anything else. Fewer than ten contracts alive on one closure, or no order served at all: no word.
- Printed with no word: costs twice, 20 bp beyond, without the five best contracts, the closures of 2026 and those of 2027, and every step above 3,000 bp between two bars. Candles are asked with OKX's own correction for share splits.
- An error of the network, or a contract whose first days are missing, stops the program before anything is written: that is not a look.

**What it is not.** The closures to 6 November are the dates on which R1425's rule was chosen, on another platform: there OKX is a second book, not a second date. Those of 2027 are new for the rule, and the same as R1425's. So a PAYS says "the bet also lives on a platform the owner may use"; the proof of the bet itself is R1425's.

## What the past says
trade.xyz's own bars, already read, for OKX's names from the week each opened there, at OKX's costs, 19 closures from 3 July to 6 November ([output](results/design.txt)): +140 bp a closure (t 2.3, deviation 261), 74% above zero, worst −167, best +944, +95 without the best, +32 without its five best contracts. OKX's week-ends are thinner than trade.xyz's, so fewer orders will be served than in this figure. On Kraken, thinner too, half of what trade.xyz's bars promised was left (R1427).

## Power and forecast
Drawn from those 19, for 49 closures and with the condition on 2027: all of the gain real, PAYS 99%; half, 51%; a quarter, 14%; none, 2% (LOSES 52%). All real in 2026 and nothing in 2027, 12%; half and nothing, 8%.
All 0.08, half 0.27, a quarter 0.25, half in 2026 and nothing after 0.15, none 0.25: **P(PAYS) = 0.27, P(LOSES) = 0.20.** The critic says 0.27 and 0.28, before the condition was made harder.

## It failed because (written before)
1. Nobody trades there at week-ends, so few orders are served. 2. The book of Monday 04:00 is wider than the one recorded later in the morning. 3. The gain of the autumn was one season. 4. Those who quote on OKX follow trade.xyz and never leave a push on the book. 5. Bruce ATS and Robinhood quote American shares at week-ends from January.

## What each word changes
- **PAYS:** a card for this platform, with `lab.money.decide()` and R1425's imagined worst closure; the owner is told what the account asks for. **UNDECIDED:** R1425's word stands alone. **LOSES:** no waiting order on OKX Europe at week-ends.
- OKX's rules for France are read again before any stake: the press speaks of a French change on such contracts in December 2026, whose text was not found.

No stake from this page.
