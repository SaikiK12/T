# PREREG: `resting_served` (R1430). Would R1425's waiting orders really have been served?

- **Registry id:** R1430. **Family:** infra. **Method:** M653 (parents M647, M649; rounds R1425, R1427).
- **Written:** 2026-12-28 (UTC), three days before the first closure it covers; no trade it will read exists yet. Never edited after the freeze.

**What it is for.** R1425 is the lab's best lead. Its weakest point is that a four-hour candle says "filled" without saying how much was traded past the order. On Kraken's real trades, one candle fill in four would not have been served in full (R1427). Without this check no stake can be proposed in June.

## The rule
- **Trades:** every public trade of trade.xyz's share contracts while New York is shut, heard live since 31 December 2026 (`claude-xyz-trades.yml`, branch `claude/xyz-trades-data`; checked on three of Hyperliquid's coin contracts, BTC, ETH and HYPE, against the venue's own candles: same sizes, same number of trades; on the shares only the counts were looked at).
- **Orders:** exactly R1425's, found again by its own program, with their price in dollars. If one closure's account differs from R1425's own file by more than a hundredth of a bp, nothing is written.
- **Served:** in the order's own four-hour bar, trades strictly beyond its price, on the side that would have hit it, add up to **700 dollars or more** (30% of 2,000 euros). Whoever trades beyond a price has first emptied it, so our place in the queue does not matter.
- An order not served counts as never placed: its gain, good or bad, is taken away.
- **A closure counts** if 95% of the minutes of every bar with a fill were heard; without a fill it gives 0, as in R1425. Under fifteen closures: no word, and nothing is written.

## The answer, once, right after R1425's look (from 8 June 2027)
**SERVED:** the mean account of the closures heard, with served orders only, is above zero at the one-sided 5% bar of Student's law. **NOT PROVEN:** anything else. Printed with no word: the share of orders served, the account as R1425 counts it on the same closures, each closure.

## What it changes
- **SERVED** is asked, on top of R1425's PAYS and of the money rule, before a stake is proposed to the owner. **NOT PROVEN:** no stake on R1425, whatever its word.
- Nobody opens a trades file before.

## Blind zones, written before
1. Our own order changes the book: others may step in front of it. Nothing recorded can show that. 2. Taking away an order not served also takes away its place in the count: the next one might have been tried. 3. If the trades beyond the order are one single large push, we are served and the price goes on against us: that is counted, as R1425 does. 4. Up to twelve minutes of a bar unheard. 5. The count is too strict on two sides: a buyer who crossed under our purchase would have met us first, and trades at our very price may have reached our place; both are left out. 6. If the orders not served are mostly the winners, NOT PROVEN is likely even after a PAYS: that is the question.

## Forecast
R1425 passes with 0.43. After a PAYS, with a quarter of the orders not served at random, the critic's made-up closures say SERVED 75 to 90% of the time; 13 to 52% if the ones not served are the winners. Fewer than fifteen closures heard: 1 chance in 10. **P(SERVED) = 0.27.**
