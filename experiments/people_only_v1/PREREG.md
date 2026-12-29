# PREREG: `people_only_v1`. On Paradex some orders can only be taken by people. What does a small one keep on Bitcoin?

- **Registry id:** R1436. **Family:** micro. **Method:** M657 (parents M432, M475; rounds R865, R1434).

**What it is for (rule 24).** All true, 1.5 to 5 euros a day on 2,000 euros (September without its best day: 5.6 dollars; its first weeks: 1.7), from the spring of 2027, on Paradex, used from a wallet; its [exclusion list](https://www.paradex.trade/restricted-persons) (read 29 December 2026) names the United States, Canada and sanctioned territories, not France. The European status of its contracts was not checked.

## The mechanism, copied
- "RPI orders are guaranteed by the matching engine to match only against Retail Taker orders, and are never eligible to match against regular API orders… Retail Taker orders are subject to a `300ms` speed bump" ([rule](https://docs.paradex.trade/trading/rpi), read 29 December 2026). They wait only; at one price they come after every other order.
- **Who can post:** "Set `instruction="RPI"` in your order parameters". The page names no approval. Bybit, Phemex and OKX reserve such orders to approved makers. *Assumed open: only a first order proves it.*
- **Fees:** 0 to 0.5 bp for the one who waits (0.5 since 6 November, [change](https://docs.paradex.trade/releases/changelog/2026/11/6.md)), 0 for a person who takes, by API too with an interactive key ([fees](https://docs.paradex.trade/trading/trading-fees)). So we buy as a maker and sell back as a person.
- **Who pays, and why:** a person who sends a market order when the good prices are gone. **What keeps others out:** little. The venue has shrunk (4.6 million dollars a day on 28 December): too small for the large makers, enough for 2,000 dollars.
- Every public trade says whether a retail taker took an RPI order (`trade_type`), on which side, and when.
- **Seen before in the lab** (`seen_rounds.py --pages RPI retail maker`: `web_mm_fees.md`, `c_maker_lat_v1/PREREG.md`, `DIRECTION.md`, `VENUE_STRUCTURE.md`, `c_leadlag_v1/PREREG.md`): Paradex as a venue where taking is free (M292, M475), what Binance's and Bybit's RPI orders lose (M432, M436, untested). What the one who posts them on Paradex keeps: never measured.

## What the seen data taught (September 2026, spent; nothing here is evidence)
- On Kraken, 10 to 16 September, market orders left 15 bp to those who waited, five minutes later; the robots' immediate orders took 4 from them ([pilot](../maker_shield_v1/FINDINGS.md)). Hence the search for a place where only people can take.
- On Paradex, 36 coins, RPI orders kept 1.6 bp after five minutes (error by day 0.4), and 2.0 after thirty: no news in what people do. Close to the price a robot two seconds late keeps nothing. **Far from it, it does:** 20 bp away on Bitcoin, about nine lots a day come back.
- **Most of them begin on 21 September, 11:51 UTC:** 124 lots that day, 11 in the two weeks before, then 35, 26, 18, 21, 3, 5, 12, 16 and 1 a day. **It fades:** the last five days together lost 3 dollars. No written rule changed. The likely story, not proven: the close makers withdrew, and people met the one left at about 26 bp (23 to 40), for orders of 10 to 2,000 dollars.
- Other coins: sold back in real trades, ETH gives nothing sure, the small ones lose (nobody to sell to). Bitcoin alone is kept. Six coins, six distances, three delays, two sizes and two waits were looked at.

**Rehearsal of the rule below on 7 to 30 September** ([output](results/rehearsal.txt)): +9.33 dollars a day, t 2.12, 272 lots, 86% won, worst day −10, best +95 (21 September, 42% of the gain). It chose 20 bp each week. A rule built on these days flatters itself there. Sold back at the worst of the trades that cover it instead of their average: −0.85 a day. The gain needs an ordinary sale.

## The rule
1. **Contract:** `BTC-USD-PERP`. **Fair price** at a trade of second S: Binance spot's close of the second S − 2, times the mean, over the last ten minutes' opens (the current minute's included), of Paradex's mark ÷ Binance's close one second before that open.
2. **Our orders:** one buy and one sale, RPI, k bp from the fair price. **k, chosen each Monday 00:00 UTC** among 6, 10, 15, 20, 30, 50: the one whose lots of the 28 days before (from 1 September at the earliest), already sold back, kept the most dollars by points 3 to 5. Equal: the smallest k. None kept anything: 50. A second or a minute without a price keeps the last one known.
3. **Served** when an RPI trade prints strictly beyond our price: the dollars of the RPI trades of that side printed beyond that same price in the second that follows (1.000 included), up to 2,000. At our price.
4. **Sold back** from 5 seconds after the first trade that served us, as a person, at the average price (weighted by bitcoins) of the public trades of the same side (RPI, FILL, LIQUIDATION) until three times our dollars are covered, the last trade counted whole. Not covered in the 30 minutes that follow: the worst of them; none: 500 bp lost. The trades of 28 December serve only to sell what was bought on the 27th. **One lot a side at a time: the side waits again only after the last trade of its resale** (or after the 30 minutes).
5. **Gain of a lot** = dollars × (price move in our favour − 0.5 bp).

## The answer
One read of 1 October to 27 December 2026, 88 days, empty days counted; t by day. No trade price of this window has been opened (numbers of trades of ten days only).
- **PAYS:** 1.2 dollars a day or more, t ≥ 2, and the total still above zero without the five best lots, and also without the best day (two separate counts), **and 1.2 dollars a day or more over the last 28 days**. **STOPPED:** all of it but the last condition. **TOO SMALL:** the same under 1.2. **LOSES:** t ≤ −2, or one day that loses 400 dollars. **TOO FEW:** under 20 lots. **UNDECIDED:** the rest.
- Beside, no word: always 10, 20 or 30 bp; 500 dollars a lot; the fair price 1 or 5 seconds old; sold after 60 seconds; every sale 5 bp worse; every lot sold at the worst of the trades that cover it; by month; the largest hours.
- **PAYS opens a trial with real orders of the smallest size:** the only way to see the queue, and to prove that an ordinary account may post. It is the owner's act, after `lab.money.decide`. It is not a stake. Another replay would prove nothing more.

## What can make it wrong
- **The queue is not seen.** A trade printed beyond our price proves that no better order stood there, not that nobody would have moved nearer because of us. One maker who steps in at 19 bp takes the whole income, and this replay would still show it.
- The makers can come back in a minute, or the venue empty itself: 2.6 to 7.5 million dollars a day of Bitcoin at the start of September, 0.4 to 1.6 at its end, all orders reserved to people.
- Our resale uses the prices others got; three times our dollars take several minutes. The gain is a price move in part.
- Binance's price is a stranger's; when Paradex's own price leaves it for ten minutes, "far" is not far. The resale in real trades catches that, the choice of k does not.
- Paradex's [terms](https://www.paradex.trade/terms-of-service) hold a general clause against robots that gather data. This program reads only the public interface that its documentation offers to programs and AI assistants ([limits](https://docs.paradex.trade/api/general-information/rate-limits/api): 1,500 requests a minute), and publishes no price.
- A venue can fail with the money in it. Nothing here measures that.

## Power and forecast
- September's days drawn over 88 days through the program's own words ([output](results/power.txt)). They are the days that suggested the rule, drawn as if they did not follow each other: an upper bound.
  - As in September: PAYS 1.00. Without the 21st and half the gain a dollar: 0.83. Without the 21st and a quarter of the lots: 0.48. Only the first two weeks' days: 0.72. No gain a dollar: 0.01.
  - Alive for 14 days, then nothing: STOPPED 0.70, PAYS 0.00. Only days like the last five of September: PAYS 0.00.
- Family micro 1 of 10 (9%). Lifted by: a payer named by the venue's own rule, a resale in real trades, 86% won. Lowered by: a cell chosen among many, one day in 42% of the gain, the fade at the end of September. **PAYS 0.20, STOPPED 0.12, TOO SMALL 0.05, LOSES 0.05, TOO FEW 0.10, UNDECIDED 0.48.**
- **It failed because**, written before: (1) the makers came back in October; (2) people stopped coming; (3) the last maker moved from 25 to 12 bp and Monday's choice runs behind; (4) Bitcoin moved during the minutes of the resale; (5) Paradex's price drifted from Binance's.
- A second program, written from this page alone, gave the rehearsal's numbers to the cent before the choice of k was repaired; a critic found the three faults repaired here (a fragile choice of k, a gain that could be dead and still pass, the queue).
