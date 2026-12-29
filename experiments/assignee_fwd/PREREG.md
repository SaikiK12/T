# PREREG: `assignee_fwd` (R1435). The volunteer on Bitcoin and Ether alone, with an ask that follows the competition, on days that do not exist yet

- **Registry id:** R1435. **Family:** infra. **Method:** M656 (parents M656; rounds R1434).

**What it is for (rule 24).** If true, 0 to 2 euros a day on 2,000 euros from April 2027, on Kraken's derivatives account: 2.2 dollars on spent days, 0.9 without the five best lots, 1.1 if the edge is halved. A few good days carry it: 19% of days gain. Still to be known by then: whether a French account sees the program ([terms](https://www.kraken.com/legal/eea-terms) of 16 December 2026 describe it).

## Where it comes from
[R1434](../assignee_v1/FINDINGS.md) read PAYS, narrowly: +3.27 dollars a day, t 2.09, on the autumn of 2026. The mechanism, the queue and the charges are copied on [its page](../assignee_v1/PREREG.md). Two things were seen after that read, so they need new days:
- **BTC and ETH made 84% of the gain.** Their books are deep: the resale costs nothing on average. On the small coins it eats the discount.
- **On the 80 worst hours of the year before, the same resale left nothing measurable at 23 bp,** and one day (19 August) decides. The mean gap is +20 bp there against −2 and +2 in our two windows.

**What was tried on spent days, all of it:**
1. *An ask that rises with the rush.* Eight things known two seconds before a lot (the lag of the mark, its fall over 10, 30 and 60 seconds, the range, the dollars closed, the volume, the lot's size): none ranks the coming gap the same way in the three samples ([table](results/state.txt)). **Dropped.**
2. *An ask that follows the competition.* One version, its two numbers (28 days, 5 bp) set before the look: +2.23 dollars a day, t 2.60, against +2.70, t 2.17 for 23 bp all along ([output](results/rehearsal.txt)). **It earned less than changing nothing,** and in December a third of it (40 dollars against 117). It takes half the lots at 23 bp a dollar instead of 14, so it stands bad luck better: +1.26 against +0.80 with fees twice, +0.30 against −1.09 when every sale is 20 bp worse. **Kept for that,** and because the queue is the one thing that is sure to move; 23 bp all along is printed beside it at the look.

## The rule
R1434's program, imported unchanged (lots, queue, honest mark at 25 bp, sale 5 seconds after at real trades covering three times our dollars, 10 bp of fees, 2,000 dollars a lot, 4,000 held), with two changes:
1. **Contracts:** `PF_XBTUSD` and `PF_ETHUSD` only.
2. **The ask of the week,** chosen every Monday 00:00 UTC among 20, 23, 26, 30, 35, 40, 50 and 60 bp, one for both contracts and both sides:

   ask = the k that maximises Σ over the present lots of the 28 days before: dollars left at k × (k − 10 − 5).

   "Dollars left at k" counts each lot up to the lot's cap (2,000; 5,000 in the side run) and ignores the limit on dollars held; on a tie, the lowest k. 10 is the fees and 5 the gap a careful volunteer expects, in bp. No lot in 28 days: 60. The robot would know every term on Monday.
3. **The first days,** 30 December to 3 January, use the ask of Monday 28 December, drawn from the lots of 30 November to 27 December: already determined today.
4. **Two sentences of the parent page made exact:** the dollars that open an hour or a minute (20,000) are Kraken's liquidated volume × 83,613 for BTC and 2,688.4 for ETH, whatever the price of the day; `side` is the side of the member's own position (Buy: we receive a long and sell it).

**Window:** 30 December 2026 00:00 to 31 March 2027 24:00 UTC, 92 days. Nothing of it exists at the freeze. **Read once, from 2 April 2027:** `python scripts/run_assignee_fwd.py fetch` then `look`, which stops if the page or a program has changed since the freeze. Kraken keeps every trade public for more than a year, so no recorder is needed. `count` may be run any time: asks, lots and dollars by week, never a price after a lot.

## The answer (R1434's own words, t by day, empty days counted)
- **PAYS:** 1.2 dollars a day or more, t ≥ 2, above zero without the five best lots and without the best day. **TOO SMALL:** the same under 1.2. **LOSES:** t ≤ −2, or one day that loses 400 dollars. **TOO FEW:** under 20 lots. **UNDECIDED:** the rest.
- Beside, no word: 23 bp all along; 5,000 dollars a lot and 10,000 held; 1, 30, 120 seconds; present up to 50 bp; always present; fees twice; sales 20 bp worse; without the pieces nobody took; by month.
- **PAYS says nothing about a great rush** unless one came. On last year's 80 worst hours the resale left nothing at 23 bp; this rule was not played there, since it needs the four weeks before.
- **PAYS leads to `lab.money.decide`,** which sets the size, and only with two more yeses: the program is open to the owner's account, and a robot has shown on paper that it answers in under 5 seconds. Otherwise the money stays in cash.

## Stops, read before the look
- Kraken changes the order of the queue, the 250 bp ceiling, the taker charge or the pool: the days from the change on are left out, and under 45 days there is no word. The changes are read once a month on [Kraken's list](https://docs.kraken.com/exchange/changelog.md) and written in `change.csv` (`date,url,quote,read_on`).
- Hours absent from Kraken's hourly record are counted and printed on the look's first line. A trade missing inside a present hour cannot be seen.

## Power and forecast
A second program written from the page alone gave the same 13 asks, 46 lots and +2.23. Read without the cap in "dollars left", the page would have given +2.74, t 2.20: seen after the choice, not taken.

The 13 weeks of the rehearsal, drawn whole, through the program's own `word` ([output](results/power.txt)): PAYS 0.78 if the edge and the lots stay, 0.31 if the lots are halved, 0.30 if the edge is halved, 0.06 if both, 0.01 with no edge.
- November made 62% of the rehearsal and December a third of November: the race goes on, and the first line (edge and lots both stay) is in sample. The six lines get the same weight: **PAYS 0.24, TOO SMALL 0.05, TOO FEW 0.12, LOSES 0.03, UNDECIDED 0.56.**
- **It failed because,** written before: (1) members cut their asks until nothing over 20 bp is left; (2) a great rush came and the resale cost 20 bp or more; (3) the autumn's gain was one good November; (4) too few lots; (5) Kraken changed the rule.

## What can make it wrong
- The guide lets Kraken change the 75 and 250 bp without a line in its list of changes.
- Members see each other's fills and would answer a newcomer; the record cannot show it.
- The guide says a fill can be under one's minimum when the pool cannot pay; we count the full ask.
- "Present" is judged up to two seconds before the lot; the request to Kraken takes time, and it is free to refuse one.
- Its days are shared with other lanes that read Kraken's prices: a coincidence of a good quarter would lift them together.
