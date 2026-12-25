# PREREG: `xyzbal_fwd2` (R1416). The week-end book on American shares, registered again after the platform changed its hours, with a guard for the day the public can trade shares at week-ends

- **Registry id:** R1416. **Family:** calendar. **Method:** M563 (parents M515, M639; rounds R462, R530, R1400, R1415).
- **Written:** 2026-12-25 (UTC). Never edited after the freeze. The week-ends of 11 and 18 December had passed; no price, move or result of a week-end since 13 November 2026 has been opened, only their count and costs.

**In plain words.** Contracts on American shares trade all week-end on Hyperliquid while New York is shut. R530 buys on Sunday evening those that fell most against the others, sells those that rose most, and closes three hours later. It has run on paper since 4 December. On 11 December the platform moved the hour at which outside prices come back for some of its contracts, and R530's own page says what to do then: start again. The same day a private American market began to quote shares all week-end. If the crowd goes there, the gain dies. This page keeps R530's rule, counts again from the change, and adds one guard before any stake.

## What changed, copied from the records (read 2026-12-25)
1. **R530's own clause** ([page](../xyzbal_fwd/PREREG.md), lines 185-186): "If trade.xyz changes its closed-market oracle (the 30-minute EMA), its US-stock hours or its discovery bounds, the weekends after the change are reported separately and the lane is re-registered."
2. **trade.xyz, 11 December** ([entry](https://docs.trade.xyz/perpetuals/changelog/market-parameters/12-11.md)): "External and Internal session hours have been updated for select equity markets to reflect changes in overnight external pricing availability." Of R530's 76 contracts, five (KORU, PURRDAT, QNT, SOXL, USAR) get outside prices back on Sunday at 21:15 New York instead of 20:05; two (LYTE, TWST) no longer get any before Monday 04:00. The other 69 keep 20:05.
3. **Bruce ATS** (a private market for American shares, open to brokers): "Beginning December 11, 2026, Bruce ATS will extend its existing Sunday-to-Monday overnight session by opening at 8:00 p.m. ET on Friday instead of Sunday" ([its announcement, copied by Markets Media](https://www.marketsmedia.com/bruce-markets-launches-first-continuous-weekend-u-s-equities-trading/)). Robinhood, a shareholder, "will begin internal testing as they prepare to launch weekend trading to all customers in the coming weeks" (same page); the press says January. No volume is published for the first week-end.
4. **So far the platform's books have not moved:** the width for 1,000 dollars at week-ends, against week nights, is 0.92 of what it was before 11 December, on two week-ends, costs only ([output](../xyzwinter_v1/results/bruce_cost.txt)).

## What this does to the lanes beside it
- **R530** is stopped after the week-end of 4 December, without a word. Its robot still writes the trades every morning, and a daily `status.json` with its own count: that file, the robot's logs and its word are void and are not opened, since they would show this lane's week-ends before their look.
- **R1415** (amounts by size) was frozen this same day on R530's trades. Its page gives no word if R530 is registered again; its look is never run. Its question is asked here, unchanged.
- **R463** (every move of 50 bp, no median) has the same clause. It is stopped too, without a word, and is not registered again: this lane is the better version of its question. Its robot's files are not opened either.
- **R1411** (three week-end books in equal parts) goes on with the same trades and its own dates of week-ends; its look 1 is run after this lane's look at 20, its look 2 after the one at 30.

## The rule
R530's, without a change: 76 contracts, move from Friday 20:00 to Sunday 19:00 New York less the median, bought at −50 bp or less, sold at +50 or more, equal amounts on each side, in at Sunday 19:00, out at 22:00, each trade's recorded cost. R530's robot goes on writing the trades every morning; this page reads them. No contract is dropped.

- **First week-end:** Friday 11 December 2026. The week-end of 4 December stays with R530, which is stopped there, without a word.
- **Looks:** R530's decision, same program, on the week-ends counted from 11 December: 15 traded week-ends (Friday 23 April 2027: NULL if the mean is zero or less), 20 (4 June: PASS at p < 0.01, with the mean above zero at twice the costs and without the best three), 30 (27 August: PASS at p < 0.04, or NULL).
- **One run a look:** `python scripts/run_xyzbal_fwd2.py look`. It refuses before a look, a second time, when a Friday of the calendar is not scored, and when the trades do not give back each week-end's net. A look that does not decide prints CONTINUE and no figure.

## The guard: it can only stop a stake
- **The opening** is the first Friday from which customers of Robinhood, or of another broker with more than a million funded accounts, can trade single American shares through the whole week-end. The day it is seen (searched once a month and before each look), one line goes into `opening.csv` (friday, url, quote, read_on) and is committed before any look.
- **Its number:** the mean net of the week-ends since that Friday, among those the deciding look counts.
- **STILL:** at least 8 week-ends, mean above zero, t at or above the one-sided 10% bar of Student's law (1.41 for 8). **GONE:** at least 8, mean zero or less. **UNSURE:** anything else. **NONE:** nobody has opened by the last week-end counted.
- **What follows a PASS at 20:** with STILL or NONE, a small stake is discussed. With GONE, none. With UNSURE, no stake before the second reading (`guard`, once, at 30 week-ends). A stake placed under NONE stops at the opening, until that reading.
- **The second reading:** STILL, the stake is discussed; GONE, none; UNSURE, no stake without a new page.
- **What follows a PASS at 30:** STILL or NONE, discussed; GONE, none; UNSURE, or an opening after it, no stake without a new page.

## Also printed, with a word that does not decide the stake
- **Amounts by size** (R1415's question): SIZE, EQUAL or UNDECIDED, by R1415's own code. Amounts stay equal unless the word is SIZE.
- Without a word: the figure without the seven contracts of 11 December, each week-end, the small account of 2,000 euros.

## Power, from the 40 week-ends already read ([output](results/design.txt)): +39.1 bp of the amount held, deviation 36
| Share of the gain left | PASS | NULL or stopped | Guard on 8 week-ends: STILL / UNSURE / GONE | On 17 |
|---|---|---|---|---|
| all | 100% | 0% | 95 / 5 / 0 | 100 / 0 / 0 |
| half | 90% | 10% | 58 / 36 / 6 | 82 / 16 / 1 |
| a quarter | 43% | 57% | 28 / 50 / 22 | 42 / 44 / 13 |
| none | 6% | 94% | 11 / 41 / 49 | 11 / 38 / 51 |

**What it cannot see:** week-ends are drawn one by one, so a gain that fades month after month is not in this table; a guard on 8 week-ends lets a dead gain through one time in nine; a PASS made by week-ends before the opening is caught by the guard only.

## What it is worth
On 2,000 euros, one contract at most 0.15 of the capital: 1.87 euros a day last summer, 0.82 last winter, cash 0.24 ([R1400](../xyzwinter_v1/FINDINGS.md)). Half of it would be the right hope.

## Forecasts, before any read
- P(PASS) 0.33: R530's last figure was 0.40; the new market takes the difference. The family passes 14% of the time; the two reads on different winters and summers lift it.
- P(STILL, given a PASS and an opening before June) 0.60. P(SIZE) 0.42.

## It failed because…
1. Robinhood opened in January, its market makers quoted every share all week-end, and the push was gone by March.
2. trade.xyz plugged Bruce's prices into its reference: no crowd price at all at week-ends. That changes the oracle: this lane stops and gives no word.
3. The gain of the first months was luck of a restless year.
4. Costs: the platform ends its reduced fees.
5. The recorder of books stops for weeks: R530's program then charges 10 bp a fill.

## Stop rules
Nothing is retuned. trade.xyz's list of changes is read before every look. The lane stops at the last week-end before the change, gives no word and runs no look, if for more than ten of the 76 contracts in all since this page the platform changes how its reference price is made while New York is shut, takes an outside price at week-ends, moves or removes the return of outside prices on Sunday evening, or changes its week-end bounds. Fewer contracts: named in the FINDINGS, and the lane goes on. **This is looser than R530's clause, which any change of hours sets off; it is chosen before any read, because small lists change often.** No order, no money.
