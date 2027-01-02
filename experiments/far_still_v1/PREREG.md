# PREREG: `far_still_v1` (R1447). On three week-ends nobody here has read, are those who wait far from the fair price still paid?

- **Registry id:** R1447. **Family:** calendar. **Method:** M667 (parents M644, M647; rounds R1422, R1425).
- **Written:** 2026-12-31 (UTC). Never edited after the freeze. **Trials:** 1 (one distance, one cost, one read).
- **Owner:** « Ta vrm rien d'autre à faire ou le faire plus vite ? », then « Vas-y alors » (31 December).

**In plain words.** While New York is shut, contracts on American shares go on trading at trade.xyz. People in a hurry push one contract away from the others. Whoever had an order waiting there buys too low or sells too high, and is paid on Monday when the price comes back. This is our best lead (R1425); its answer comes in June 2027. The lead before it died because its gain had been falling from quarter to quarter and we looked too late (L190). A free copy of every real trade of the platform, with both sides, was found today. It lets us ask now whether the gain was still there in November.

## What is known, on closures that chose the rule ([output](results/past.txt), [real trades](results/served.txt))
- 49 closures, December 2025 to 8 November 2026: +167 bp a fill after costs, t 9.3, 94% of closures above zero. By quarter: +300, +147, +192, +116, +182.
- Small accounts that really waited there with 300 to 20,000 dollars, their real fees and their own way out included: +116 bp of those dollars, 68% of 5,409 above zero.
- R1425's own orders, replayed on these real trades: 244 of 265 would have found 700 dollars or more beyond their price (R1430's question, asked on the past).

## The three closures
Saturdays 14, 21 and 28 November 2026, to Monday 04:00 UTC. No price of these hours has been opened here. The later ones stay closed: 5 December is the first counted by R1411, and those from 11 December belong to R1416. R1404, R1408 (pairs) and R479 (payments between holders) also cover these days with frozen programs: their files are not opened, nothing printed here names a contract or a pair, and a mean over all contracts is a hint about them, not their measure.

## The measure
- **Trades:** `scripts/fetch_xyz_fills.py`: every fill of the 76 contracts of R1425, from [Hydromancer's copy](https://huggingface.co/datasets/Hydromancer/hyperliquid-reservoir) (CC BY 4.0). Account names become numbers.
- **Contracts:** those with a trade in the four hours before Saturday 00:00 UTC. A contract's move is counted from its last trade before that hour.
- **Fair price:** the middle contract's move, at the end of the minute before the trade.
- **A far fill:** someone's waiting order, reached at 200 bp or more on the good side of the fair price, before Monday 00:00 UTC.
- **Its gain:** from its price to the contract's last trade before Monday 04:00 UTC, less 7.85 bp.
- One value a contract and side: the first four hours in which such a fill exists, weighted by dollars. A closure's value is the plain mean of these; a closure without any gives 0.

## The word, once: `python scripts/run_far_still.py fetch`, then `read`
- **STILL PAID:** the mean of the three closures is 75 bp or more (under half of the past), and at least two of three are above zero.
- **GONE:** the mean is zero or less.
- **LESS:** anything else.

Drawn from the closures since April: with all of the gain left, STILL PAID 90 times of 100; with half, 51; a quarter, 27; none, 13 (and then GONE 51). Printed without a word: each closure, and what small accounts earned: those that waited with 300 to 20,000 dollars at 150 bp or more from the fair price, up to Monday 04:00 UTC, this being at least 45% of all they traded in the closure; their result is their whole closure on all contracts after their real fees, what they still hold counted at the last trade, over the dollars they waited with.

## What it changes
- **No stake comes from this read, whatever the word:** R1425 (June) and R1444 decide, on their own closures.
- **GONE:** the lead leaves the top of the list today, and the owner is told not to expect June. **LESS:** the same is said with its number. **STILL PAID:** the robot that would place the orders is written before June, so that nothing is lost after a pass.

## Blind zones
1. Three closures: half of the gain could be gone and the word still be STILL PAID one time in two. 2. These are other people's fills: ours would stand behind or beside them. 3. The mean of all contracts is not R1425's account, which holds the two orders nearest to being reached. 4. One rough or calm month is one draw: the three follow each other. 5. A contract dead before Saturday is left out.

## Forecast
Quarters do not fall (+116 last summer, +182 in October). Weights: all of the gain left 0.35, half 0.35, a quarter 0.15, none 0.15. **P(STILL PAID) 0.55, P(LESS) 0.28, P(GONE) 0.17.**

## It failed because…
1. Others found the same free copy and the same orders: the far prices are now quoted. 2. November was calm: too few pushes. 3. Outside prices came back at week-ends (Bruce, 11 December: after these three). 4. A piece of news on one large contract. 5. The copy lacks hours: the read refuses.
