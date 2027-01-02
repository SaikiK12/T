# PREREG: `people_patient_v1`. The waiting order, protected at once and closed by waiting

- **Registry id:** R1439. **Family:** micro. **Method:** M659 (parents M657, M658; rounds R1436, R1437, R1438).
- **Owner's request (29 December 2026):** "voit si ya pas une autre règle qui réglerait les downfall de ta propre méthode genre forge là".
- **Status:** page written on 29 December 2026, before any price of the days it reads was opened.

## What is already known
- [R1436](../people_only_v1/FINDINGS.md), [R1437](../people_far_v1/FINDINGS.md) and [R1438](../people_norun_v1/FINDINGS.md): an order of 2,000 dollars that only people can take, 20 bp from the fair price, sold back within seconds. Undecided, too few, undecided; each time a few days take the gain back.
- **Where the loss is made** (days already read, [split and trials](results/tries.md)): on Bitcoin in autumn, with a price 200 ms old, a lot taken 4 to 20 bp from the fair price is still worth that distance 5 seconds, 5 minutes and 30 minutes later (at 30 and 50 bp it loses 5 and then gains it back). The hurried sale costs about 11 bp a lot at 20 bp. An older price costs more.
- Resting an order on one venue and hedging it on another is old (the lab's own [R497](../gatemaker_v1/FINDINGS.md) and [R702](../c_zerofee_hedge_v1/PREREG.md)). What was not tried here: an order robots cannot take, hedged where the fee is zero, and closed by a second such order.

## The page before the test
1. **Question.** Does the same order, hedged at once and closed by waiting, earn a net gain on days nobody has opened, and does it cut the losses?
2. **Mechanism.** "RPI orders are guaranteed by the matching engine to match only against Retail Taker orders" and those wait "300ms" ([rule](https://docs.paradex.trade/trading/rpi), read 29 December 2026). The person pays for speed and comfort. Until now we paid the same toll when leaving. Now a person pays it at both ends, and the hedge carries the price in between.
3. **Barrier.** Two accounts, a robot that runs all day with a price under a second old, and small sums: about 6,000 dollars served a day on seen days.
4. **Size.** Seen days: +4.4 dollars a day on Bitcoin in autumn 2026 (t 4.2), +2.0 on both coins in winter 2025-2026 (t 1.7), of which Ether 0.3 (t 0.2). Halved: 1 to 2 dollars a day on 2,000. Cash: 0.28.
5. **What it is for (rule 24).** If all of it holds, 1 to 4 euros a day on 2,000, at the earliest after a rehearsal in the first quarter of 2027, on two venues whose public lists of refused countries do not name France (Paradex, Lighter). No account has been tried.
6. **Cheapest decisive observation.** This read.

## The rule
On `BTC-USD-PERP` and `ETH-USD-PERP` of Paradex, each coin and each UTC day alone, from 00:10 to 23:20:
- **Fair price** in second S: Binance spot's last trade of second S−1, times the average over ten minutes of Paradex's mark over Binance, as in R1436.
- **Empty:** an order to buy 20 bp under it and one to sell 20 bp above, 2,000 dollars each. **Holding a lot:** an order 2 bp from the fair price on the side that closes, for all the coins held; the other side stays at 20 bp for what is missing to 2,000 dollars at the fair price. A remainder worth under 50 dollars counts as empty and goes with the next lot; no order under 50 dollars.
- **Served** when a person's trade (`RPI`) prints strictly beyond our price: for the people's dollars printed beyond it within one second, up to our size. After a service, nothing on either side for one second.
- **Hedge:** the opposite position, same quantity, at Binance's last price of second S+2, so 2 to 3 seconds after the service. Each closing service closes it the same way.
- **Left at 23:20:** leaves at Paradex's mark, 15 bp worse (the hurried sale cost 11), and the hedge at Binance's price.
- **Costs,** on the dollars of each service and of what is left at 23:20: 0.5 bp of maker fee on Paradex; 1 bp on the hedge (Lighter: fee 0 on a standard account, [fees](https://docs.lighter.xyz/trading/trading-fees); six looks at its book on 29 December: 0.0 to 0.6 bp each way for 2,000 dollars). Funding is left out: at most a few hours a day are held, and hedged.
- Capital 2,000 dollars, half on each venue: a lot is twice the money of its side.

## The read, once
**The word** is given by Bitcoin and Ether together on the 121 days of 1 October 2025 to 31 March 2026 that R1438 left out: the only days never opened on which the whole rule can be replayed. The gains of both coins are added by day. **Beside, without a word of its own:** Ether alone on 241 days of 2026 (1 April to 31 August, 1 October to 27 December), which PAYS asks to be above zero. Bitcoin's 2026 days are spent. `python scripts/run_people_patient.py read`.

| Word | When |
|---|---|
| TOO FEW | under 100 services |
| LOSES | t ≤ −2, or a day at −200 dollars or worse |
| TOO SMALL | t ≥ 2 and under 1.2 dollars a day |
| PAYS | t ≥ 2, at least 1.2 dollars a day, above zero without its five best days, and Ether alone in 2026 above zero |
| UNDECIDED | the rest |

Tried in that order. **Second word, on the losses:** CUT when the average of its five worst days is at most half that of the same first order sold in a hurry without a hedge (R1436's sale, same price a second old, both sides always there); its total is at least that order's, and the first word is neither TOO FEW nor LOSES; otherwise NOT CUT. A hedge takes most of the price risk away by itself, so CUT is likely: it says the losses are smaller, not that the rule earns.

**Beside, without a word:** hedge 4 and 10 seconds after; our price 2 seconds old; opening at 15 and 30 bp; closing at 10 bp; hedge at 2 and 5 bp each way; 500 dollars a lot; each coin; by month; the difference with the hurried sale.

## What follows
- **PAYS:** no stake yet. A rehearsal from January to 31 March 2027 on its own page: the same rule with the hedge at Lighter's recorded prices and our real delay. Then the smallest real orders, the owner's act, after `lab.money.decide`.
- **UNDECIDED with at least 1.2 dollars a day:** the same rehearsal, no stake.
- **Anything else:** no stake and no more time. Only LOSES disproves.
- **CUT:** each later page on a waiting order names the hedge and the patient close as a rival, or says why it cannot be had. **No word lets us skip the delay:** PAYS rests on a price at most one second old, which our own loop has never been measured to give.

## Power and forecast
- Made-up reads of 121 days from the 61 seen winter days ([output](results/power.txt)): PAYS 75% of the time if the gain is as seen, 11% if it is half, never with none (LOSES 7%). Ether's own condition is left out. **A half-sized gain would most likely read UNDECIDED:** the rehearsal of early 2027 would then decide, not this read.
- Base rate of the family: 1 pass in 11. The rule comes from the days that gave it: some three hundred cells were printed on them, and the closing distance, the size of the lot and the charge at 23:20 were picked there ([tries](results/tries.md)).
- **PAYS 0.15, TOO SMALL 0.04, UNDECIDED 0.71, LOSES 0.08, TOO FEW 0.02; CUT 0.72.** (As seen 2 chances in 10, half 4, nothing 4.) What lifts PAYS above the base rate: both seen samples, a year apart, are above zero, and so are all neighbouring settings with a fresh price and a hedge at 2 bp or less.

## It failed because
1. The hedge at Binance's price does not exist: on 10 October 2025 or a day like it, Lighter was stopped or far from Binance. The replay cannot see it.
2. A price under one second old is not what our robot has. At two seconds the seen winter loses 4.4 dollars a day, and nothing was measured between one and two.
3. The gain comes from a few wild days (best day of autumn: 98 dollars of 519; the seen winter is at zero without its five best).
4. The people's trades go down, or other makers come closer than 20 bp.
5. Ether on Paradex is too thin: the lot stays, and leaves at 23:20 at a loss.

## What this read cannot say
Whether our order would really have been first (it is counted only beyond our price), what our presence changes, the delay of a real loop, Lighter's real price at each hedge, and whether both venues accept a French resident.
