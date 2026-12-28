# PREREG: `resting_weekend_v1` (R1422). Orders left waiting far from the price while New York is shut: do they pay more than the order of Sunday evening?

- **Registry id:** R1422. **Family:** calendar. **Method:** M644 (parents M628, M643; rounds R1400, R1416, R1419, R1421).
- **Written:** 2026-12-28 (UTC), before any waiting order was simulated on a week-end outside the learning ones. Never edited after the freeze.

**In plain words.** The main bet waits until Sunday evening, then buys what fell too much and sells what rose too much. This one leaves orders in the book all week-end, 2% away from where the contract should be. Whoever is in a hurry on a day when nobody can hedge runs into them. What is filled is closed on Monday at 04:00 UTC, as in the main bet.

## The thesis
- **Who pays, and why must they:** someone who wants out, or is liquidated, while the share's own market is shut; the book is thin and nobody can hedge ([dossier](../../docs/methods/calendar_weekend.md), rung d, "not done"). The order that waits is paid for standing there.
- **What the thesis forbids:** the same orders must not pay while New York is open, when a move of 2% is mostly news. The control below asks it.
- **The formula I had written first said no.** If the relative price wandered without coming back before Sunday, an order at X would earn ρ·X a fill (ρ, the share given back: 0.2 to 0.3), and the Sunday order ρ·E[move | move ≥ 50 bp] = ρ·150: more. The learning weeks refused its premise: moves already come back during the week-end (four-hour closes 200 to 400 bp from the middle contract give back 62 bp by Sunday evening, t 2.8, last lines of the [tries](results/tries.txt)), and candles hold short excursions that closes do not show.

## The rule
- **Week-ends:** Friday and Monday are full days in New York. **Contracts:** R462's 76, from seven days after the first candle, with a trade in the four-hour bar that ends on Saturday 00:00 UTC; at least 5.
- **Fair price** of a contract: its last trade before Saturday 00:00 UTC, moved by the median move of all these contracts since then.
- **Orders:** from Saturday 00:00 to Monday 00:00 UTC, every four hours, one order to buy 200 bp under the fair price and one to sell 200 bp above, set from the last closes. If the price is already beyond, the order waits at the last price. The first fill of a contract on a side ends that side.
- **Fill:** the bar traded at least 5 bp beyond the order; filled at the order's price.
- **No hedge:** the middle contract cannot be bought, and the data hold no index contract. An ideal hedge (the middle contract's move from the end of the bar of the fill, 4 bp more) is printed only. **Exit:** last trade before Monday 04:00 UTC.
- **Cost:** 7.85 bp in and out, R530's figure, though the entry waits and should cost less.
- **Account:** 15% of the capital in each fill, the first 19 of a week-end (2.85 of contracts per euro, the main bet's size).
- Funding is left out.

## The answer
One number a week-end, bp of capital: no hedge, after costs, 0 on a week-end without a fill. Asked once of **26 week-ends** that the simulation has not seen: 18 from 5 December 2025 to 24 April 2026, 8 from 18 September to 6 November 2026.
- **PAYS:** mean above zero at the one-sided 5% bar of Student's law. **LOSES:** mean zero or less. **UNDECIDED:** anything else.

Printed with no word: the ideal hedge, costs twice, filled only when traded 20 or 50 bp beyond, orders at 300 bp, without the five best contracts or the three best week-ends, the main bet on the same account, both periods, each week-end.

**These week-ends are not new to the bet.** The Sunday gain on them has been read (R1400, R1419, R1421 the same day: good last winter, nothing since September), and on the learning ones the two rules' weeks are linked (correlation 0.35). So PAYS would say "this way of entering works too", not "the return is confirmed again".

## On the 16 learning week-ends, 1 May to 11 September 2026 ([output](results/design.txt))

| Same account of 2,000 euros, after costs | bp of capital a week-end | t | deviation | worst | € a day |
|---|---|---|---|---|---|
| **waiting orders at 200 bp, no hedge** | **+160** | 1.9 | 338 | −506 | 3.95 |
| the same with an ideal hedge | +147 | 2.5 | 231 | −409 | 3.61 |
| costs twice | +142 | 1.7 | 337 | −529 | 3.49 |
| filled only 20 bp beyond; 50 | +158; +104 | 1.8; 1.1 | 362; 377 | −447; −500 | 3.90; 2.56 |
| orders at 300 bp | +209 | 2.4 | 343 | −190 | 5.15 |
| **without its five best contracts** | +119 | 1.4 | 330 | −509 | 2.93 |
| **without its three best week-ends** | +54 | 0.8 | 238 | −506 | 1.33 |
| main bet, by size | +93 | 3.1 | 119 | −180 | 2.30 |
| control: New York open, Monday 20:00 to Wednesday 20:00; Tuesday to Thursday | −267; −217 | −0.9; −0.7 | 1,178; 1,136 | −2,516; −2,679 | −6.58; −5.36 |

331 fills; with the ideal hedge 66% are above zero and the worst is −1,764 bp. For its swings the waiting order is worse than the main bet; it earned more per euro of capital, which is what a small account lacks. The control leans the way the thesis asks and does not show it: without the two worst windows of each its sign turns (a critic's count, not saved). Cash: 0.24 € a day.

**Tried before writing, counted ([saved](results/tries.txt)):** six distances on hourly candles (50 to 500 bp, eleven week-ends from June), four on four-hour candles, both ways of placing again (one hour, four hours), three depths of fill. Every distance paid before costs. 200 was kept because it fills the account (21 fills a week-end), not because it paid most.

## Power
Drawn again by 26 from the learning week-ends: all of the gain real, PAYS 80%; half, 32%; a quarter, 13%; none, 4% (LOSES 51%). **What it cannot see:** last winter had 10 to 28 contracts, so fewer fills and a smaller gain than the draws suppose; a gain cut in half is missed two times in three.

## Forecast
Calendar family: 14%. For: the main bet's return exists before costs on 26 week-ends of last winter and spring, and the control leans the right way. Against: several tries on 16 week-ends, a gain that rests on three of them, large names last winter, nothing in the main bet since September. All real 0.15, half 0.35, a quarter 0.25, none 0.25: **P(PAYS) = 0.28, P(LOSES) = 0.23; P(more than the main bet on the same week-ends, on average) = 0.50, a guess.**

## It failed because (written before)
1. A few liquidations of the summer made the gain. 2. Large names of last winter do not run 2% away on a closed day. 3. The one bad fill (−1,764 bp) comes every few months and I have seen it once. 4. In autumn, news did come at week-ends and ran over the orders. 5. The candles show prints that a waiting order of 300 dollars would not have caught.

## What the simulation cannot show
- **The queue is not the trouble** (an order at a better price is served before the trade that went 5 bp beyond it), but our own order could have changed what followed.
- **Margin for waiting orders:** Hyperliquid checks margin when an order opens and again when it is matched ([page](https://hyperliquid.gitbook.io/hyperliquid-docs/hypercore/order-book.md)); whether all the waiting orders tie it up together is not written there. With 76 contracts there are 152 of them, 23 times the capital: if they do, 2,000 euros can keep only a tenth of them waiting. **Assumed not, and to be settled before any stake.**
- **Requests:** 12 rounds of up to 152 orders a week-end; the allowance is 10,000 requests, then one per dollar traded ([page](https://hyperliquid.gitbook.io/hyperliquid-docs/for-developers/api/rate-limits-and-user-limits.md)). It needs a program, run by the owner.

## What each word changes
- **PAYS:** a second page is frozen the same day on the main bet's own forward week-ends (from 11 December 2026), read after R1416, and the margin of waiting orders is read from the platform's own answers first. No stake from this page.
- **UNDECIDED:** the same second page, with a chance written from the mean of these 26 only.
- **LOSES:** rung d is closed at this distance and pace; the main bet keeps its Sunday order.
