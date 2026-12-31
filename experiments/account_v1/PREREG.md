# PREREG: `account_v1`. The account of 2,000 dollars: one protected piece, and the door for the others

- **Registry id:** R1444. **Family:** portfolio. **Method:** M664 (parents M647, M660, M662; rounds R1425, R1440, R1442).
- **Owner's words (31 December 2026):** "sois sûr que la façon dont tu le fais sera la meilleure et que la chose que tu as choisi soit la meilleure." (30 December) "que ça soit toi et toi-même qui trouve en fait le meilleur truc."
- **Status:** written on 31 December 2026, before the first closure it reads exists. No price of these contracts after 9 November 2026 has been read.

## The choice, and the error it corrects
On 30 December the lab chose to judge week-end orders and people-only orders together, "14 chances in 100 against 10 alone". That compared two different imagined losses. With each account's own ([output](results/power.txt); made-up years from the 42 closures already read; the scenarios and their weights are my guesses; no queue, no rival, no change of rules in them, so the forecast below is lower):

| Account | Imagined worst week | Chance to pass the money rule by the 39th closure | Mean gain over the scenarios |
|---|---|---|---|
| week-end orders at 5x a line, [R1425](../resting_fwd/PREREG.md) | 12% | 17 in 100 | +2.30 $ a day |
| **week-end orders at 8x a line: this page** | **7.5%** | **26 in 100** | **+2.21** |
| the same and people-only orders, one lot of 1,000 at a time | 13.5% | 19 | +2.56 |
| the same, two lots at a time (what [R1440](../people_patient_fwd/PREREG.md)'s program allows) | 19.5% | 9 | +2.56 |

- **Why the second piece hurts the proof.** The money rule adds one imagined loss L to n results of mean μ and swing σ: t ≈ (nμ − L)/√(nσ² + L²). A piece pays for its own L after L/μ weeks: 4 for the week-end orders (150 dollars, 35 a closure), 16 for the people-only orders (120, 7.5), and their own page lasts 13.
- **The door.** Another piece enters this account by a new page, after its own page says PAYS and only if this t rises with its μ, σ and L. Until then it stays on its own page.
- **Why 8x.** A line is isolated: it can lose its margin, no more. At 8x that is 3.75% of the account instead of 6%. On the 42 closures the gain hardly moves (35.2 dollars a closure against 36.5), the worst goes from −111 to −66, three lines of 209 are lost whole instead of one, never two in a closure. At 10x ten are lost, two of them in one closure: too near. **8x and its 7.5% were chosen on these same days,** and it is the smaller imagined loss that lifts 17 to 26, not a larger gain: the read is on other days.

## The rule
R1425's, run by its frozen program, with one change. In words: while New York is shut, on trade.xyz's 76 share contracts, every four hours, one waiting purchase and one waiting sale 200 bp from the fair price (the middle contract's move), on the contract nearest to its order for its usual step; served 5 bp beyond with 3,000 dollars traded in the bar; out at the last trade before the reopening; 7.85 bp a line; 600 dollars a line, 14 lines at most.
**The change:** each line isolated at **8x**. It ends, and its 75 dollars are lost, when the price goes 750 bp against it (1/8, less the 5% the venue keeps on a contract of 10x at most; 16 of the 76 allow 20x and would hold longer: not counted). At most 1,050 dollars of margin.

## The read
Closures from 1 January 2027. **Look 1: 23 closures, to 4 June, from 8 June 2027, after R1425's look. Look 2: 39 closures, to 24 September, from 1 October 2027,** only after GO ON, and not after a LOSES of R1425. `python scripts/run_weekend_account.py look 1`, then `look 2`.

| Word, tried in this order | Look 1 | Look 2 |
|---|---|---|
| none | under 10 contracts alive on a closure | the same |
| LOSES | mean at zero or under | the same |
| PAYS | `lab.money.decide` passes, imagined worst closure 7.5% (two lines lost whole, as in R1425) | the same |
| otherwise | GO ON | NOT YET |

- One closure is one result, as in R1425, so the imagined loss is added once; it is already two lost lines. Read the other way (the closure's fills as linked results, the loss counted twice, 15%), 26 chances in 100 become 10.
- If R1425 never speaks ("the platform stops: no look"), this page reads alone from 1 October 2027.
- After a change of trade.xyz's rules written in R1425's `change.csv`, PAYS also asks a gain on the closures since.
- **The same trades as R1425, not a second proof.** R1425 asks "is it above zero?"; this page asks "may money follow?". Its look 2 covers the "13 more closures" R1425 allows itself after UNDECIDED, and three more: there will be no other page on them.
- **Beside, without a word:** costs twice; 5x; 10x; by month; the lines lost whole; the gain without the five best closures (rule 27: shown, it refuses nothing); cash.

## Known before
The same program on the 42 closures already read ([output](results/past.txt)): +5.02 dollars a day, 74% above zero, worst −66, two red months of twelve; without the five best +2.30. **Not a forecast:** these weeks chose the rule; all 42 are plain week-ends (the read has long ones too, 5 of the first 23, for which R1424 was read apart); June and October 2026 are 53% of the total; the queue at the price is not counted (R1430 measures it on real trades: the past gain fell from 196 to 126 bp with it).

## Chances and forecast
By the page's own words: PAYS 93% if the whole past gain stays, 51% with 70% of it, 18% with half, 3% with a quarter, 0.3% with nothing; LOSES 63% with nothing. Weighted: PAYS 26%, LOSES 21%, NOT YET 54%. The queue, a rival, a platform that changes its rules are not in it, and the lab's record on whole accounts is 0 pass in 8.
**PAYS 0.17 (0.05 at look 1), LOSES 0.24, NOT YET 0.53, no word 0.06.** The critic who read the page and the program: 0.16, 0.24, 0.54, 0.06.

## What follows
- **PAYS:** not a stake by itself. First: R1430's read on real trades still gives a gain; the right of a French resident to use trade.xyz is settled on its own page; then the owner's act, at most 2,000 dollars, these sizes. What lies on the platform is lost if the platform fails: that is not in the 7.5%.
- **GO ON:** nothing changes until look 2. **NOT YET:** no stake; a longer read is a new page. **LOSES:** closed.

## It failed because
1. The gain kept only a fraction of its past, as first gains do (median 14% over the lab's 20 rules read again).
2. trade.xyz or a large broker opened real week-end prices; the hurried went there.
3. Our orders were never first at their price.
4. Three lines lost whole on the same Saturday: 7.5% was too small an imagined loss.
5. A true gain of half the past one: 39 closures do not show it. Known: the word is then NOT YET.

## What this read cannot say
Whether our orders would have been served before others; what the account earns after tax; whether the venue accepts a French resident.
