# PREREG: `resting_1x_fwd` (R1458). R1425's forward read with gross notional capped at 2,000 EUR

- **Registry id:** R1458. **Family:** calendar. **Method:** M678 (parents M677, M647; rounds R1457, R1425).
- **Written:** 2027-01-02 (UTC), before any 2027 closure exists in this lane. Never edited after the freeze. **Trials:** 1.
- **Look:** from 8 June 2027, after R1425's look of that date. This page reads no 2027 data before that look.

**In plain words.** R1425 leaves one waiting purchase and one waiting sale, 30% of capital a line, up to 14 lines. Net stays at most one line one way; gross can reach 4.2× until Monday. This companion keeps that rule and that size, and skips any fill that would push gross notional above 2,000 EUR.

## The rule
R1425's frozen program, unchanged: `scripts/run_resting_fwd.py:25` (`SHARE .30`, `LEVERAGE 5`, `MOST 14`) and `:51-73`. Size stays 30% of capital a fill, 600 EUR on 2,000 EUR.
- **Cap:** fills of a closure, in the frozen book's own order (bar, then emission), first come first served. Take a fill only if notionals still held plus 600 EUR are at most 2,000 EUR. Otherwise skip it. Never choose the best fills.
- **Held** until the frozen exit, or until the frozen 15% knock ends the line. A line that has ended frees its 600 EUR.
- **Account:** each taken fill still contributes `0.30 * (bare - 7.85)` bp of capital. A closure without a taken fill gives 0.
- The 700 dollar served filter of R1430 is printed beside and does not decide.

## The answer
One number a closure. **One look, from 8 June 2027, after R1425.** Same words as R1425:
- **PAYS:** mean above zero at the one-sided 5% bar of Student's law. **LOSES:** mean zero or less. **UNDECIDED:** anything else.
- Under ten contracts alive on one closure: no word. The platform stops: no look.

Printed with no word: costs twice and three times, without the five best closures, without the largest coin, the uncapped R1425 account on the same closures, cash at 0.24 EUR a day.

## What the opened past says (not a test)
On the 49 weekends already read, the capped candle book is +86.6 bp a weekend, t 3.57, +2.13 EUR a day ([power](results/power.txt)). The served capped book of R1457 is +1.76. Both windows chose the parent rule.

## Power and forecast
Drawn from those 49 capped candle weekends, mean kept in part, noise kept, 23 closures, seed 1458: all of the gain, PAYS 78%; 70%, 59%; half, 41%; a quarter, 18%; none, 4% (LOSES 50%).
Calendar family pass share 13% of decided rounds (`scripts/base_rates.py --family calendar`). Prior that the capped gain is real: **pi = 0.22**, below R1425's 0.43 because the cap was written after the leverage audit and the design weekends are the ones already read. Power at the decided look, if the in-sample mean is real: **0.78**. Alpha **0.05**.
**P(PASS) = pi·power + (1 − pi)·alpha = 0.22×0.78 + 0.78×0.05 = 0.21.**
P(LOSES) if nothing is left: 0.50.

## It failed because (written before)
1. The fills the cap skips were the ones that paid. 2. Bruce or another weekend quote takes the far prices in 2027. 3. Three lines of 600 EUR are too few when the weekend is quiet. 4. The candle says filled and 700 dollars were not there. 5. One closure of −552 bp, the worst of the opened capped book, comes again.

## Stop
R1425's `change.csv` and its platform-stop rule apply here too. No stake from this page. No order.
