# PREREG: `people_norun_v1`. One repair for a waiting order: nobody stands where the market is running to. Does it pay on months never opened?

- **Registry id:** R1438. **Family:** micro. **Method:** M658 (parents M657, M656; rounds R1436, R1437, R1434).

**Asked by the owner** (29 December 2026): "voit si ya pas une autre règle qui réglerait les downfall de ta propre méthode… forge là". In technical words: name the state of the market in which the method loses, and make the order absent in that state.

**What it is for (rule 24).** All true: 1 to 3 euros a day on 2,000 euros, on Paradex, from the spring of 2027, after a reading of coming days. If the repair works, it also enters every other rule of the lab that leaves orders waiting.

## The mechanism
- **Why it loses (days already seen, [output](results/tries.txt)).** An order that waits is priced on a price two seconds old. The lots that lose, 20 bp from the price, saw the fair price go 41 bp further before the resale, and were sold 25 bp under it. The winners: 11 bp in our favour, 4 bp under. Lots taken when Bitcoin had already gone 20 bp or more toward the order in five minutes lose together (258 lots, −7.7 bp a dollar, 56% won); the others gain (385 lots, +13.2, 80%) ([output](results/seen.txt)). *Assumed, not seen:* people sell in a run because the price is already lower, and it goes on.
- **The repair, one number, taken from the order itself:** no order on a side while the market has gone **further than the order's own distance** toward it in five minutes. Theory: Cartea, Jaimungal and Ricci's market maker who ignores the short-term drift "is driven out of the market" ([search summary, not read in full](https://ora.ox.ac.uk/objects/uuid:32248d98-3e1a-499a-ae2f-8cddd64beb4c/files/mfad4d8e1e746ae46c316870ff219aa74)). No measure of such a withdrawal was found.
- **It is no general law.** On Kraken's lots of closed accounts (R1434) the run pays: 237 of 247 dollars came after a run of 30 bp or more, because the price is set at the moment of the hand-over, after the run. On week-end orders (R1422 to R1424): no difference. Small coins of Paradex (SOL, ZEC): it halves a loss and leaves a loss.
- The order, who can post it, who pays, the fees: [R1436's page](../people_only_v1/PREREG.md). What the two reads said: [R1436](../people_only_v1/FINDINGS.md) UNDECIDED, [R1437](../people_far_v1/FINDINGS.md) TOO FEW.
- **Seen before in the lab** (`seen_rounds.py --pages run resting toxic`; `"waiting order" momentum`): the idea is in the dossier (`c_micro_maker.md:35-38`, "steps back from the side it does not") from memory of a book; never measured on an order far from the price.

## What the seen days say (nothing here is evidence)
Bitcoin, 1 September to 27 December 2026 ([output](results/seen.txt)): +3.48 dollars a day, t 2.82, worst day −16, against +1.62, t 0.97, worst day −134 without the repair. **The repair earns all of it in December (−199 becomes +86; 5 December alone is half of the difference); the three other months lose 65 dollars by it.** Before this rule, seven thresholds at four distances were tried (28 pairs, one, five and fifteen minutes): at 10, 20 and 30 bp all did better than the order always there, though 10 bp still loses; at 50 bp several did worse. The pair kept here, 20 and 20, came after. September at 20 bp: Ether +2.6 becomes +5.9, Bitcoin +8.7 becomes +7.7.

## The rule
1. **Contracts:** `BTC-USD-PERP` and `ETH-USD-PERP`, each on its own. **Fair price, service, resale, fee, one lot a side at a time, 2,000 dollars a lot:** R1436's points 1, 3, 4 and 5, the average of the resale weighted by dollars, as in its program. Distance: **20 bp**, always.
2. **The repair:** at a trade of second S, with B Binance spot's close, no buy when B(S − 2) ÷ B(S − 302) − 1 is under −20 bp; no sale when it is above +20 bp. A lot already taken is sold as before. Second S is the whole second in which the trade prints. The dollars printed in the second after the one that served us count, whatever the market did in it.
3. **Hours:** orders wait from 00:10:00 to 23:20:00 UTC, so that every day stands alone (no trade of another day is used).

## The answer
**One read: every third day from 1 October 2025 to 30 March 2026, 61 days, both contracts summed by day, empty days counted.** The day of the crash of 10 October 2025 is one of them, by the calendar. No price of these months was ever opened here; numbers of trades by type were, over ten minutes at 18 hours ([R1437](../people_far_v1/PREREG.md) and 29 December). The private copy was being made while this page was written; it prints counts of files only. A critic and a second program (every number of the seen days found again) spoke before the freeze.
- **PAYS:** 1.2 dollars a day or more, t ≥ 2, the total above zero without the five best lots, and also without the best day. **TOO SMALL:** the same under 1.2. **LOSES:** t ≤ −2, or a day that loses 400 dollars. **TOO FEW:** under 20 lots. **UNDECIDED:** the rest.
- **The repair, a second word:** the same order always there, day by day, against it. **HELPS:** difference t ≥ 2; **HARMS:** t ≤ −2; else **NOT SEEN**. The five worst days are printed side by side.
- Beside, no word: 30 bp; 500 dollars; five seconds old; sold after 60 seconds; every sale 5 bp worse; the worst of the covering trades; each coin; by month.
- **What follows.** PAYS: the same page read again on 30 December 2026 to 31 March 2027, then a trial with the smallest real orders, the owner's act, after `lab.money.decide`. UNDECIDED with 1.2 dollars a day or more: no stake, the same page on the same coming days. Anything else: no stake and no more time on it (LOSES alone disproves it). HELPS: every new page on waiting orders carries the repair or says why not.

## What can make it wrong
- **Another age of the venue:** 5 to 50 times more trades than in the autumn of 2026, more makers near the price. The people of that time may have hoped for a gift of tokens. A gain then is no promise for 2027.
- The queue is not seen: a maker at 19 bp takes the income.
- In a crash the venue's own mark can leave Binance's price; the ten-minute ratio runs behind. A missing minute keeps the last mark known; days with more than five such minutes are printed.
- Fees are today's (0.5 bp waiting, 0 for people), not those of the time.
- Up to four lots at once (two coins, two sides): 4,000 dollars net at most on 2,000 of capital, for about a minute.

## Power and forecast
- Bitcoin's 118 seen days drawn 61 at a time ([output](results/power.txt)): as they were PAYS 0.63; half the gain 0.05. The repair HELPS 0.04: half of its gain is one day out of 118, and one great day gives a t of about 1 by itself. **NOT SEEN is the likely word even if the repair works.** Hence the lines beside: the five worst days, and the lots taken during a run against the others.
- Family micro 1 of 10; two reads on this venue, none paid. **PAYS 0.10, TOO SMALL 0.06, LOSES 0.14, TOO FEW 0.06, UNDECIDED 0.64; the repair HELPS 0.06, HARMS 0.04.**
- **It failed because**, written before: (1) nobody printed 20 bp away when makers were many; (2) the crash opened gaps inside five minutes, before the repair saw them; (3) the autumn's gain was December's luck; (4) the mark left Binance's price; (5) Ether's resale costs more.
