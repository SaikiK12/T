# R596 / M624 `vol_cost_v1`: on Hyperliquid's volatility contract, what does one side cost, crossing or waiting?

Follows [R595](../vol_week_v1/FINDINGS.md): a 30-day volatility index falls from Thursday to Saturday and rises from Saturday to Monday, real contracts leave it in their price (+343 bp a week on Bitfinex, t 5.56; about 300 now), and crossing the book four times a week at 55 bp takes two thirds of it. The calendar is known; **the cost decides whether there is anything for the owner.**

## The contract
`mkts:BVIV` on Hyperliquid (bitcoin's 30-day volatility, Volmex's index, listed 2026-09-21). One look on 2026-12-24: half the spread 40 bp, 136,000 dollars traded in 24 hours, 165,000 open. Fees: 9 bp to cross, 3 bp to wait (base rates 4.5 and 1.5, doubled by the deployer's share of 1.0; [fees](https://hyperliquid.gitbook.io/hyperliquid-docs/trading/fees), formula for `deployerFeeScale` ≥ 1). Crossing: about 49 bp a side.

## What is recorded (`python scripts/run_vol_cost.py record`)
At each cycle of the lab (seven a day at most): the best prices, the average price of an order of 1,000 dollars on each side; and every minute with a trade since the last call (high, low, volume). Into `journal/`, appended, not looked at before the dates below; the recorder prints counts only.

## What is computed
For each record, both sides, 1,000 dollars, against the middle of the book at that moment:
- **crossing:** the average price through the book, with the fee;
- **waiting:** an order at the best price of its own side for twelve hours. It is served once the traded minutes that lie wholly beyond its price add up to 1,000 dollars; if not, it crosses at the first record after the twelve hours whose book holds the order.
  Counting every minute that goes beyond the price, even partly, is easier and flatters waiting: it is printed beside and decides nothing.
The cost of a side is the mean of the sale's and the purchase's: a general rise or fall of the index cancels. Means by day, error with days two apart taken as linked. A record with no such record within twelve hours after its wait, or whose own book does not hold 1,000 dollars, is left out of both.

The venue's minute bars say what its raw trades say: 121 minutes of 40 other contracts compared on 2026-12-24, volume and count the same in 121, high and low in 120; and the 93 minutes of this contract with one trade have the same high and low, so a bar does not carry the price before it.

## The answer
On the cost of waiting, C, and its error e, against 35 bp a side (four sides would then take 140 of about 300 bp a week):
- **CHEAP:** C + 1.65 e ≤ 35. **DEAR:** C − 1.65 e > 35. **UNDECIDED:** the rest.
- Look 1 on what the journal held before 2027-01-25, with at least 60 records on 20 days; look 2 before 2027-04-05, with 200 on 60 days, only if look 1 is UNDECIDED. If they are too few, the look takes the first later day with enough. Each look is computed once; the program refuses a second time. Beside, no word: crossing, share of orders served, cost when served and when not.

**Expected** ([design](results/design.txt), on Bitfinex's index of 2025-2026, already read): waiting costs 38 bp if an order is served only when the makers' own price reaches it, 67 if their price must go through it, 15 if passing orders also serve half of them at once. Error 9 to 13 bp after 30 days, 5 to 7 after 100; a little more in truth, because an order not served will cross up to four hours after its twelve, not at once. So waiting is worth it only if people who are in a hurry trade there.

**What follows.** CHEAP: a paper lane of the calendar with waiting orders placed in the twelve hours before each time of the rule, on its own frozen page, before any money. DEAR: the calendar is closed on this contract unless its book narrows to 25 bp. UNDECIDED after look 2: DEAR for our purpose.

## What it cannot say
Whether this contract leaves the week in its price: that is read on its own page, not before 2027-01-20. Our own order would stand in the queue and be seen; one minute's bar does not tell who traded; a record is missing when no session runs.

## Forecast
Look 1 answers CHEAP 0.12, DEAR 0.40. C above the cost of crossing 0.45. At least half of the waiting orders served 0.70.
