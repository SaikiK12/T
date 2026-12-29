# PREREG: `assignee_v1` (R1434). Kraken gives closed positions to volunteers at a discount. What does one small volunteer keep, if present only while the reference price is honest?

- **Registry id:** R1434. **Family:** infra. **Method:** M656 (parents M640, M654; rounds R700, R880, R1427, R1432).

**What it is for (rule 24).** All true, about one to a few euros a day on 2,000 euros, from the spring of 2027, on Kraken's derivatives account, open to a French resident after a questionnaire ([eligibility](https://support.kraken.com/articles/derivatives-eligibility-requirements-eea), page of 11 December 2026).

## The mechanism, copied
- An account that falls under its liquidation margin is first sold in the book. "If a liquidation order can't be fully filled, the remaining contracts go through assignment" ([process](https://support.kraken.com/articles/360022835671-equity-protection-process-derivatives), 16 November 2026).
- "Who can join: Any Derivatives account that accepts the Assignment Program terms" ([guide](https://docs.kraken.com/exchange/guides/futures/assignment-program), read 29 December 2026). The European terms define it too: "we assign some or all of your remaining open positions to another client who has previously agreed to receive assignments" ([terms](https://www.kraken.com/legal/eea-terms), 16 December 2026). *Not proven: that a French private account sees the switch in its settings; only the account's holder can look.*
- **The price:** mark × (1 − clamp(what the closed account can give, our minimum, 250 bp)). When it cannot give our minimum, Kraken's pool pays the difference (25.1 million dollars in it on 29 December, `GET /derivatives/api/v4/liquidity-pool`).
- **The queue:** "Groups are walked in ascending order of minimum"; inside a group, equal shares. Members choose their minimum **since 27 August 2026** ([changes](https://docs.kraken.com/exchange/changelog.md), 20 August 2026). Before that date every member got 75 bp or more, in equal shares. A gain made before it promises nothing after.
- **Charged** at the taker rate, 5 bp, and 5 bp to sell: 10 bp.
- **Who pays:** the closed account, then Kraken's pool. **Why they must:** the alternative is to break the winning side's positions.
- **Who is against us:** robots that ask 13 to 24 bp and take the ordinary flow. They have limits. In a rush their capacity runs out, and the dearer members are served.

## What the seen data taught (spent; nothing here is evidence)
Two weeks, 1 to 14 July 2026, and the hour of 10 October 2025, 21:00 UTC (ten coins).
- The discount is counted from the **mark**, and the mark can lie. In the crash hour a lot was really sold 492 bp under it on average: a volunteer always present, asking 60 bp for up to 1,000 dollars a lot, would have lost 1,927 dollars of 2,000.
- The lie shows **before** the lot: rank correlation 0.59 between the gap in the minute before and the gap five seconds after (121 lots), 0.30 in July (204).
- **Our own rule:** be present only while the last sales are within 25 bp of the mark. A preference can be switched on and off at any time. In the crash hour: 13 lots of 153 kept, +143 dollars; in July 87% of 78 lots gained, worst −1.2 dollars.

**A rehearsal on prices nobody had looked at.** The rule below, unchanged, on 27 August to 30 September 2026, the first weeks of the present queue: 141 lots on 30 days, 247,423 dollars taken, 71% won, **+7.09 dollars a day over 35 days, t 1.95: UNDECIDED** by its own words. Worst lot −32, worst day −35; +3.55 a day without the five best lots; **+0.02 with fees twice**; always present: −3.92. Sold after 1, 30 and 120 seconds: +1.88, +10.55, +14.57 ([output](results/rehearsal.txt)). A second program, written from this page alone, found the same 241 lots; its first reading of the dollars nobody took, left out, gave +8.00, t 2.32: the harsher reading is kept. The rule stays at 5 seconds: changing it now would be choosing on this look.

## The rule
Every number was set before any price after a lot of the window was opened.
1. **Contracts:** Kraken's perpetual contracts on coins, BTC and ETH included. Not read: shares, funds, metals, gas, reserved names (`lab/sealed.py`).
2. **Piece:** the assigned or unwound rows of one contract and side in one millisecond, that is one closed account shared out. **Lot:** pieces with no hole over one second. Read: the minutes with 20,000 dollars liquidated or more, in the coin-hours with 20,000 or more. The rest counts for nothing.
3. **Our ask:** 23 bp on BTC and ETH, 30 bp elsewhere, both sides. In each piece we get the assigned dollars printed more than 0.5 bp above our ask, plus all the unwound ones (nobody took them). When even the cheapest assigned row is dearer than us, the assigned rows within 1.5 bp of it are not ours either. Up to 2,000 dollars a lot, from the first piece on; never more than 4,000 dollars not yet sold: the lot is cut to what is left.
4. **Present** when the dollar-weighted gap of the last five book trades on the side we must hit, in the record's own order, 62 seconds or less and more than 2 seconds before the lot, is 25 bp or less. No such trade: absent.
5. **Sold** from 5 seconds after our own last piece, at the dollar-weighted average gap of the book trades on that side until three times our dollars are covered, the last trade counted whole; our dollars are free again at that trade. Not covered within 15 minutes of our last piece: the worst of them. None: 500 bp under the mark.
6. **Gain of a lot** = dollars × (ask − 10 − gap after) ÷ 10,000, the gap counted from the mark we bought against.

## The answer
One read of 1 October to 27 December 2026, 88 days, empty days counted. t by day.
- **PAYS:** 1.2 dollars a day or more, t ≥ 2, and still above zero without the five best lots and without the best day. **TOO SMALL:** the same under 1.2. **LOSES:** t ≤ −2, or one day that loses 400 dollars, a fifth of the account. **TOO FEW:** under 20 lots. **UNDECIDED:** the rest.
- Beside, no word: present up to 50 bp; always present; sold after 1, 30, 120 seconds; fees twice; every sale 20 bp worse; without the pieces nobody took; by month; by contract.
- **PAYS opens a forward read of the first quarter of 2027 with the same program** (Kraken keeps every trade public), then the money rule `lab.money.decide`. It is not a stake.

## What can make it wrong
- **The queue moves.** The dollar-weighted discount fell from 75 bp in July; 80 members who moved together asked 69 in September and 33 in December. If they keep cutting, nothing reaches us.
- **We choose the ask on this window's own queue** (sizes only), so the supply is a little flattered.
- The public record gives the time of the lot, not when a member learns of it; the program needs a robot that answers in under 5 seconds, day and night.
- Other members sell in the same seconds: their sales are in the prices, ours is not. Hence the three times.
- Switching off takes a request to Kraken; 2 seconds are allowed.
- **Paid in full?** The guide says a fill "can be below your minimum" when the closed account and the pool cannot cover it. We count the full ask. Printed discounts sit up to a few bp under round numbers (71 to 75 in July for 75).
- The minutes and hours read are chosen on their whole volume, part of which comes after the lot; a real member also takes the small lots left out.
- PAYS over a window without a crash says little about the crash. The seen hour of 2025 is the only look at it.
- Kraken can change the 75 and 250 bp "without a release", close the pool, or refuse a small account.
- Sealed lanes read Kraken's funding and daily prices of this window: this program prints none, only the gaps and gains of lots.

## Supply, power and forecast
- Supply, sizes only: 92 lots on BTC and ETH and 111 on the other coins pass the presence rule, 368,000 dollars before the limit on dollars held; 613 dollars in 88 days if all were sold at the mark. By month: 291, 200, 122.
- Power, from September's lots drawn by whole days and thinned to these counts, through the program's own `word`: PAYS 0.75 at September's edge (10 bp a dollar), 0.29 at half of it, 0.02 at none; expected t 2.6, error 1.6 dollars a day ([output](results/power.txt)).
- Prior: families infra 2 of 3 and micro 1 of 11; one rehearsal at t 1.96 on unseen prices; a queue that gets cheaper each month. **PAYS 0.33, TOO SMALL 0.01, LOSES 0.05, TOO FEW 0.00, UNDECIDED 0.61.**
- **It failed because**, written before: (1) the members cut their asks and the lots that reach us in December are the bad ones; (2) five seconds after a rush, the book is still thin; (3) fees of 10 bp eat a net of 10 bp a dollar; (4) one falling day; (5) too few lots in November and December.
