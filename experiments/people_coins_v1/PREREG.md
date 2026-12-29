# PREREG: `people_coins_v1`. The protected waiting order on six other coins, October to December 2026

- **Registry id:** R1441. **Family:** micro. **Method:** M661 (parents M657, M659, M660; rounds R1436, R1439, R1440).
- **Owner's words:** "voit si ya pas une autre règle qui réglerait les downfall de ta propre méthode genre forge là" (29 December 2026); standing rule 2, widen a lead as soon as it appears.
- **Status:** page written on 29 December 2026. For these six coins, only numbers of trades and dollars traded by month have been seen after 30 September.

## What is already known
- [R1439](../people_patient_v1/FINDINGS.md): Bitcoin and Ether, 121 winter days never opened, +1.91 dollars a day, t 3.02. Its follow-up, [R1440](../people_patient_fwd/PREREG.md), waits for January 2027.
- September 2026, all coins, was opened as the pilot of R1436. The rule of R1440 replayed there on the six coins, unchanged: +4.52 dollars a day, t 2.7, worst day −19.8; SOL gives half of it (+2.34, t 3.9); HYPE a third, on the seven days that follow its listing on Binance spot; ZEC nothing ([output](results/pilot.txt)). Without HYPE, 3.1. A second program written from the page alone gives the same figures. A price one second old does as well there as a price 300 ms old: these markets are slow. The hedge's cost is what matters: at 5 bp each way 1.58 is left.
- Dollars traded a day on Paradex, all trades, thousands: SOL 115 in September, then 107, 93 and 35; HYPE 155, then 81, 39, 25; ZEC 71, then 85, 66, 16; XRP 34, then 74, 4, 4; BNB 185, then 853, 5, 4; PAXG 1,971, then 745, 14, 3. The venue is emptying.
- The lab's search (`seen_rounds.py --pages Paradex SOL`) finds no other test of these coins there.

## The page before the test
1. **Question.** Is the gain a habit of the venue's people, or something of Bitcoin and Ether alone?
2. **Mechanism.** The same rule for every contract: these orders "match only against Retail Taker orders", which wait 300 ms ([rule](https://docs.paradex.trade/trading/rpi), read 29 December 2026). The person who sells at once in a thin book pays the distance.
3. **Barrier.** Sums too small for a firm: 8,800 dollars served a day in September.
4. **Size.** A third to six tenths of September, as the dollars traded: 1.5 to 2.7 dollars a day (assumed).
5. **What it is for (rule 24).** If true, about 1 to 2.3 euros a day more beside R1440, from April 2027, on Paradex and Lighter; the word counts every coin's lot, up to about 5,000 dollars held at once in September (each side backed on its own venue), which 2,000 euros carry only with leverage. If false, R1440 keeps two coins and nobody adds the others.
6. **Cheapest decisive observation.** This read: free public data, one hour.

## The rule
The rule of [R1440](../people_patient_fwd/PREREG.md), its program imported unchanged, on SOL, HYPE, ZEC, BNB, XRP and PAXG: the crypto contracts of Paradex, Bitcoin and Ether apart, that people traded for at least 9,000 dollars a day in September, have a Binance spot pair and cost less than 3 bp to hedge on Lighter. Each coin and UTC day alone, 00:10 to 23:20.
- **Fair price** at a person's trade: Binance spot's last trade 300 ms or more before it (the close of its last whole second where no copied trade falls after it), times the ten-minute mean of Paradex's mark over Binance (a missing mark: the last known).
- **Empty,** an order to buy 20 bp under and one to sell 20 bp above, 2,000 dollars each. **Holding,** an order 2 bp from the fair price on the closing side for all the coins held, the other side at 20 bp for what is missing to 2,000 dollars. A remainder under 50 dollars counts as empty, and no order under 50 dollars is sent.
- **Served** when a person's trade (`RPI`) prints strictly beyond our price, for the people's dollars printed beyond it within one second, up to our size; then nothing until that second is over.
- **Hedge** at Binance spot's close of the second that starts two seconds after the one of the service, **2 bp worse** each way. Lighter's half cost for 2,000 dollars, four looks on 29 December: SOL 0.3 to 0.9 bp, HYPE 0.7 to 1.8, ZEC 0.9 to 1.3, BNB 0.6 to 1.6, XRP 0.8 to 1.1, PAXG 0.8 to 2.8.
- **Costs** on Paradex: 0.5 bp of the dollars traded; what is left at 23:20 leaves at the mark, 15 bp worse, and its hedge at Binance's second 23:20:00.

## The single read
1 October to 27 December 2026, 88 days, the gains of the six coins added by day. `python scripts/run_people_coins.py fetch` (counts only), then `read`, once.

| Word, tried in this order | When |
|---|---|
| LOSES | t ≤ −2, or a day at −200 dollars or worse |
| TOO FEW | under 75 services |
| UNDECIDED | t < 2 |
| TOO SMALL | under 1.2 dollars a day |
| PAYS | above zero without its five best days, and above zero without its best coin |
| UNDECIDED | otherwise |

**Beside, without a word:** each coin; by month; without the best coin; the largest sum held at once; prices 0, 500 and 1,000 ms old; a hedge at 5 bp, or ten seconds after; half of the printed size; only what printed 2 bp beyond; the hedge at the close of Lighter's own minute.

## What follows
- **PAYS:** a sister rehearsal of R1440 on these coins, with Lighter's prices recorded, frozen before the first day it reads. No stake: money waits for R1440's own conditions. That page must cap the lots held at once at what 2,000 dollars can carry; the sum held is given for that.
- **UNDECIDED or TOO SMALL:** nothing is added to R1440; no second window on these coins. **LOSES, TOO FEW:** closed.

## Power and forecast
- Made-up windows from September ([output](results/power.txt)): PAYS 99% of the time at September's gain, 79% at six tenths of it, 34% at a third, 2% at nothing (LOSES 4%). September gave the idea and its 30 days hold no large loss: an upper bound. The coins were chosen on September's dollars too. TOO FEW cannot be read there.
- September's gain 1 chance in 20, six tenths 2 in 10, a third 4 in 10, nothing 35 in 100: PAYS 0.35. The family's base rate is 2 in 12, the venue is emptying and the critic says 0.27: **PAYS 0.28, UNDECIDED 0.52, TOO SMALL 0.06, LOSES 0.08, TOO FEW 0.06.**

## It failed because
1. People left these small markets in November: too few services.
2. September was SOL's and HYPE's good month.
3. ZEC moved 5% in an hour with the lot unhedged for two seconds, or the mark ran away from Binance.
4. The order was served only by informed people.

## What this read cannot say
A PAYS rests on a hedge at Binance's price 2 bp worse: at 5 bp September leaves 1.58 dollars a day (t 1.0). SOL and a little noise are enough for the last condition. These are the weeks already read for Bitcoin and Ether (R1440's past): a new market, not a new season. Nor does it say whether we would be first, whether Lighter gives its displayed price after a burst, whether both venues accept a French resident, or whether people will still be there in April.
