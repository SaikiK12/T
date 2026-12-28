# PREREG: `resting_kraken_v1` (R1427). Would our waiting orders have been served? The week-end rule on Kraken, with its real books and every real trade

- **Registry id:** R1427. **Family:** calendar. **Method:** M649 (parent M644; rounds R1422, R547).
- **Written:** 2026-12-28 (UTC). No price of Kraken's week-ends has been opened before (only its costs and its dollars traded). Read once. Never edited after the freeze.

**What it is for.** R1422 says that orders left 2% away while New York is shut paid on trade.xyz. Its weakest point: a four-hour candle says that the price went there, not that somebody would have traded *with us*. Kraken publishes what trade.xyz does not: a picture of its book every five minutes and each trade since the contracts began, with its size. The same rule can be judged on orders that real trades would have reached, and closed at a price somebody was really paying. It is also a platform open to French residents. If all of it is true: 0.6 euro a day on 2,000 at 15% of the capital a fill, 1.1 at 30%.

**It is a second book, not second dates:** the same week-ends as R1422, the same news, traders who look at both screens.

## The rule: R1422's
- **Contracts:** R462's names that Kraken lists, from a week after their opening: TSLA, NVDA, MSTR, HOOD, GOOGL, CRCL, AAPL (February), SPCX (June), AMZN, COIN, META (August), NBIS, SKHY, SNDK, SOXL, INTC, MU (September), EWY, MRVL, AMD, PLTR, EWZ (October). At least five with a book on Saturday at 00:00.
- **Week-end:** Saturday 00:00 to Monday 00:00 UTC, plain week-ends, Fridays from 13 February to 6 November 2026: **33**.
- **Fair price:** the middle of the contract's book at Saturday 00:00, moved by the middle contract's move since (middles of the books; the last picture before each hour, at most an hour old; without one a contract keeps its last middle for the others and places no order itself).
- **Orders:** 200 bp under it to buy, 200 above to sell (differences of logarithms), placed again every four hours. When the price is already past, the order joins the best price of its own side.
- **Served** when, within those four hours, trades more than 5 bp past the order add up to **1,000 dollars or more**, counting only those who cross towards it (sellers for our purchase, buyers for our sale): with our better price there, they would have met us first. First time of each side of each contract. One line of the owner's book is about 700 dollars.
- **Closed** in the first picture from Monday 04:00 UTC on that holds 1,000 dollars on both sides, at Kraken's price for 1,000 dollars. If none comes for a day, the fill is left out and counted. **Fees:** 2 bp to wait, 5 to cross ([Kraken Pro](https://www.kraken.com/pro/fees)).
- **Money:** 15% of the capital a fill, the first 19 fills of a week-end (by window, then by name), no hedge. Funding is left out of the word and printed beside it.

## The answer
One number a week-end, bp of capital after costs, 0 without a fill. **PAYS:** mean above zero at the one-sided 5% bar of Student's law. **LOSES:** mean zero or less. **UNDECIDED:** anything else.
**Second number, no word:** of the orders that a four-hour candle would call filled, the share that 1,000 dollars could really have reached in that window. It says what a candle is worth **on Kraken**, not on trade.xyz, where R1422 counted more than 3,000 dollars in the hour of 180 of its 192 autumn fills. Also printed: fees twice, with funding, every trade counted whoever crossed, only where 5,000 dollars went past, without the three best contracts, before and since August.

## What was looked at before
- The program ran on six windows of 48 hours with New York **open**, Tuesdays from 15 September to 20 October 2026 ([output](results/control.txt)): −68 bp a fill before fees; three quarters of the orders that a candle would call filled could have been reached by 1,000 dollars. No week-end was fetched.
- **On made-up markets without any return** ([output](results/null_world.txt)), half a spread of 4 or 30 bp, 24 markets: −28 and −32 bp a week-end, never PAYS. That is 35 bp a fill, more than the costs: an order counted only when 1,000 dollars went past it is one the price has already left behind. The measure is severe, not neutral.
- **Tries:** none on Kraken's week-ends. 200 bp, 15%, 19 fills are R1422's.

## Power and forecast
trade.xyz's own prices, read in R1422, for these names and dates, at Kraken's measured costs (37 bp before August, 15 since): +23 bp a week-end (t 1.6, deviation 85, 121 fills), +44 on the 13 since August ([output](results/power.txt)). With that gain, PAYS 48% and LOSES 5%; with half of it, 18% and 21%; with none, 4% and 50%; with 60 bp, 99%. Kraken's thinner book may push prices further (more gain) or have nobody there (fewer fills).
More than trade.xyz 0.10, the same 0.30, half 0.30, none 0.30: **P(PAYS) = 0.30, P(LOSES) = 0.24** (the critic: 0.28 and 0.25). P(1,000 dollars could reach at least half of the candle's fills) = 0.50.

## It failed because (written before)
1. Nobody trades there at week-ends before April: too few fills. 2. The large names that Kraken lists come back less than the small ones that made R1422. 3. Those who quote on Kraken copy trade.xyz's price, so the push never shows. 4. The book of Monday 04:00 is wide and eats the gain. 5. Three week-ends make everything, as in R1422.

## What each word changes
- **PAYS:** the rule goes to Kraken's forward week-ends with one order a side, on its own page. **UNDECIDED:** nothing changes. **LOSES:** no waiting order on Kraken at week-ends, and R1425's card says that a second book did not confirm it.
No stake from this page.
