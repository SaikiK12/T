# PREREG: `people_patient_fwd`. The rehearsal of the protected waiting order, January to March 2027

- **Registry id:** R1440. **Family:** micro. **Method:** M660 (parents M657, M659; rounds R1436, R1439).
- **Owner's request (29 December 2026):** "voit si ya pas une autre règle qui réglerait les downfall de ta propre méthode genre forge là". This is the step R1439's page ordered after PAYS.
- **Status:** page written on 29 December 2026, before the first day it reads exists.

## What is already known
- [R1439](../people_patient_v1/FINDINGS.md), read once on 121 winter days: +1.91 dollars a day on 2,000, t 3.02. Its price was 0 to 1 second old. Replayed after the read, the winter's gain is flat up to a steady half second and gone at one second (Ether in 2026 kept half of it).
- 1 October to 27 December 2026, days already read, with this page's rule: +5.84 a day, t 4.0, worst day −22 ([output](results/past.txt)). No price of Lighter was recorded by the second then: every hedge is at the close of its minute; hedged at Binance, 5.51. Bitcoin's part comes from days that served to build the rule. A second program written from the page alone gives the same figures.
- **The payers are leaving.** People's trades, Bitcoin: 285 million dollars a day in November 2025, 2 to 2.5 in the autumn of 2026. The gain has not followed yet; nobody knows why, or for how long.
- No other venue found where an ordinary account may post such an order (29 December: Grvt, KuCoin, Bitget, WhiteBIT, Bybit, OKX, Phemex reserve it to approved makers).

## The page before the test
1. **Question.** Does the order still earn on days that do not exist yet, at a steady 300 ms, hedged at Lighter's own prices?
2. **Mechanism.** "RPI orders are guaranteed by the matching engine to match only against Retail Taker orders", which "are subject to a `300ms` speed bump" ([rule](https://docs.paradex.trade/trading/rpi), read again 29 December 2026). The person pays for speed and comfort, once when we open and once when we close.
3. **Barrier.** Two accounts, a robot awake all day with a loop under half a second, and small sums: about 9,000 dollars served a day.
4. **Size.** Between 0.5 and 2 dollars a day (R1439's critic); 5.8 if the autumn goes on. Cash: 0.28.
5. **What it is for (rule 24).** 0.4 to 5 euros a day on 2,000, from April 2027 at the earliest (mid-February if the first look is enough), on Paradex and Lighter. Neither lists France among the countries it refuses. No account has been tried.
6. **Cheapest decisive observation.** This read.

## The rule
R1439's rule and costs, unchanged, on `BTC-USD-PERP` and `ETH-USD-PERP` of Paradex, each coin and UTC day alone, 00:10 to 23:20. Two things are new.
- **The price of the order.** Fair price at a person's trade = Binance spot's last trade 300 ms or more before it (its last closed second where no trade was copied), times the ten-minute mean of Paradex's mark over Binance (as in R1436).
- **The hedge.** At Lighter's best price at the end of the second that starts two seconds after the one of the service: the bid when we sell, the ask when we buy, as recorded every second by our own [recorder](../../scripts/record_lighter_best.py) (branch `claude/lighter-best-data`); 2 bp worse when under 2,000 dollars rest there; no other cost (fee 0 on a standard account). In an hour the recorder missed: the close, on Lighter, of the minute that holds that second, or of the first later minute with a trade, 1 bp worse. A later hedge can flatter (in autumn it paid a little more), so PAYS has two more conditions below. What is left at 23:20 leaves the same way.

For memory, the rest: **empty,** an order to buy 20 bp under the fair price and one to sell 20 bp above, 2,000 dollars each; **holding,** an order 2 bp from the fair price on the closing side for all the coins held, the other side at 20 bp for what is missing to 2,000 dollars; a remainder under 50 dollars counts as empty and stays in what is missing to 2,000. **Served** when a person's trade (`RPI`) prints strictly beyond our price, for the people's dollars printed beyond it within one second, up to our size; then nothing for one second. **Costs** on Paradex: 0.5 bp of the dollars traded; what is left at 23:20 leaves at the mark, 15 bp worse. Capital 2,000 dollars, half on each venue.

## The two looks
Gains of both coins added by day. Look 1: 1 January to 14 February 2027 (45 days), from 16 February. Look 2, only after CONTINUE: 1 January to 31 March (90 days), from 2 April. After PAYS, once: the 28 days that follow the look (`then`). `python scripts/run_people_fwd.py fetch`, then `git archive origin/claude/lighter-best-data | tar -x -C data/lighter_best`, then `look 1` or `look 2`. Before that, `fetch` and `count` only: they print counts.

| Word, tried in this order | Look 1 | Look 2 |
|---|---|---|
| LOSES | t ≤ −2, or a day at −200 dollars or worse | the same |
| TOO FEW | under 40 services: CONTINUE | under 75 services |
| PAYS | t ≥ 2.8, at least 1.2 dollars a day, above zero without its five best days; at least 1.2 also with the hedge at Binance's price of the same second; at least half of the services hedged at a recorded price of Lighter | the same with t ≥ 2 |
| TOO SMALL | – | t ≥ 2 and under 1.2 dollars a day |
| otherwise | CONTINUE | UNDECIDED |

**Stop.** A change of Paradex's rule for these orders or their fee, or the end of one of the two contracts, is written in `change.csv` (`date,url,quote,read_on`): the window ends the day before. Under 45 days, no word.

**Beside, without a word:** the same services hedged at Binance; a price 0, 500 and 1,000 ms old; half of the printed size; only what printed 2 bp beyond; a hedge at 5 bp each way; each coin; by month; people's dollars by month.

## What follows
- **PAYS:** no stake before all of this. (1) The 28 days after the look, read once by `then`, give at least 1.2 dollars a day. (2) Our real loop is measured from the machine that would trade, Binance to Paradex and the hedge's order to Lighter: at most 400 ms nineteen times in twenty for the first, two seconds for the second. (3) `lab.money.decide` on the daily gains of R1439's 121 days, of the look and of the 28 days, with an imagined worst loss of 12% of the capital: a lot of 2,000 dollars without its hedge in a fall like 10 October 2025. Real orders hold one coin at a time, so never two lots. (4) Then the smallest real orders, the owner's act.
- **Not in the 12%:** a venue that fails keeps what lies there, half of the capital. It is said to the owner beside any stake.
- **UNDECIDED or TOO SMALL:** no stake, no third window on this rule. **LOSES, TOO FEW:** closed.

## Power and forecast
- Made-up windows from the 88 autumn days ([output](results/power.txt)). PAYS by the last look: 99% of the time if the gain is as in autumn (57% at look 1), 50% with half of it, 15% with a quarter, 2.5% with none (LOSES 19%); a recorder that fails is not in these figures. If the gain stops in mid-February, look 1 still says PAYS 57% of the time: that is why the 28 days after are asked.
- As in autumn 2 chances in 10, half 3, a quarter 2, nothing 3: PAYS 0.39. The family's base rate is 2 in 12, the venue is emptying and the recorder can fail; the critic says 0.30: **PAYS 0.30, UNDECIDED 0.47, LOSES 0.10, TOO FEW 0.07, TOO SMALL 0.04, no word 0.02.** PAYS already at look 1: 0.12.

## It failed because
1. People left Paradex: too few services, or only informed ones.
2. The autumn's 5.8 was the gain of days that built the rule; the true one is near the winter's.
3. Other makers came nearer than 20 bp: people are served before reaching us.
4. Lighter's price a few seconds after a burst is worse than Binance's: the hedge costs what the order earns.
5. One day like 10 October 2025, with Lighter stopped, breaks the count.

## What this read cannot say
Whether our order would be first (it is counted only beyond our price), what our presence changes, whether our loop holds 300 ms, whether an order to Lighter is served at the recorded price (a standard account's order waits 300 ms there), and whether both venues accept a French resident.
