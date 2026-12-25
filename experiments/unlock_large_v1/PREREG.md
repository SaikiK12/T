# R1412 / M637 `unlock_large_v1`: sell a coin the week before insiders receive more than a day's volume, bitcoin bought against it

- **Registry id:** R1412. **Family:** events. **Method:** M637 (parents M057, M156; rounds R181, R265, R266, R286).
- When a team or its first investors receive a large packet of tokens on a known date, the price falls in the seven days before it. The old test of all such dates passed on seen data, then failed on reserved ones. The dates where the packet is **large against the contract's
  daily volume** were a variant of it, never judged by themselves. This page judges them on dates nobody has read, on paper, by count: the first 20, then the first 45.

## What the lab already knows
- **R265**, all insider cliffs of at least 1% of the maximum supply, 2021 to 30 September 2026: +3.24% an event (t 3.19, 422 events). **R286**, 57 reserved events of every size: **−3.45%** (t −0.87). Of those, the October 2026 part (window already read) was split by size on 25 December with this page's program: 4 large, +7.7% on average (22.4, 4.5, 3.9 and −0.0), 20 smaller, +1.4%. The 4 of 2020 and the 38 of MEXC are not split.
- **The large ones** (at least 0.82 day of volume, the threshold R181 had set before R265): 131 of the 422. Coin sold, bitcoin bought, 40 bp off for both legs, payments left out: **+6.19% an event, deviation 12.3, above zero in each year from 2021 to 2026.** From 0.2 to 0.82 day: +1.33 (t 1.2). Under 0.2: +1.85 (t 0.7).
- **It is the date, not the coin's slide** (25 December, same seen data, the 130 of them whose daily closes are kept): the same coins, in their other weeks within 120 days, gave the seller +0.10%; event less ordinary week +6.15 (t 5.2 by weeks). The gain comes on each of the seven days before the date (+0.4 to +1.6% a day),
  little in the two weeks before them (+0.14 a day), nothing in the two weeks after (+0.03 a day). 37 of 44 coins above zero; one vote per coin +8.1%; without the three best coins +5.2%; sold a day late +5.3%.
- **Why it may be less than that:** the threshold and the seven days were found on these same years. DefiLlama corrects its calendar afterwards: of the 29 dates from 3 November to 24 December in the copy of 20 October, today's copy keeps 26 (25 with the same amount), drops 3, one of them large (STABLE, 8 December), and has 2 that the old one lacked.
  A date written down after the tokens moved is not one a seller could have known. Here every date comes from a copy eight days old at least.
- **Two halves that pay less.** A coin's first three large dates gave +8.3% (77 events), the fourth and later ones +3.3% (53). Coins that Hyperliquid or Lighter lists today gave +5.1% (106), the others +11.3% (24): what a French resident can sell is the weaker part.
- **The size of the packet beyond the threshold says little.** The square-root law of impact (fall = Y × daily volatility × √(tokens ÷ daily volume)) fits Y near 0.5 on the 415 events, t 1.8, and explains 2% of the differences; the threshold does as well (t 3.5), and it was chosen on these data. Kept: the threshold, unchanged.
- **Outside:** Keyrock's study of 16,000 unlocks (December 2024): most push the price down, before the date more than after, the team's most of all ([page](https://keyrock.com/from-locked-to-liquidity-what-16000-token-unlocks-teach-us/), read through summaries). The seen gain did not fade after it: +5.7% in 2025, +7.3% in 2026.
- R862 (Kiro): on Kraken's 11 coins, buyers do not pay less before such dates.

## Who pays
Holders who sell late or stay, once the insiders and those who hedge them have sold ahead of a date everyone can read. **Barrier:** a coin whose whole daily volume is smaller than the packet cannot be sold by a fund of size; a leg of 200 to 500 dollars can. A sudden rise before the date (a squeeze) is the risk the
seller is paid for: the worst of the 131 lost 37%; among the smaller packets, one lost 139%.

## The rule
1. **The list.** For each day D, the last calendar copy dated D−8 or before: the copies of 20 October and 25 December 2026 ([events.csv](events.csv)), then the daily copies `unlock/<day>.csv` of `claude/xyz-books-data` ([recorder](../../scripts/record_unlock_calendar.py)). From 3 January 2027 a copy dated D−15 to D−8 must exist for every day, or nothing is read: a stopped recorder is not an empty calendar. An event is a coin and a day D on which cliffs of `insiders`
   and `privateSale` add up to at least 1% of the maximum supply, with a Binance USDT contract, 14 days or more after the last one kept on that contract. From **3 November 2026** on.
2. **Large:** tokens × price at the close of D−8 ÷ mean daily dollar volume of the contract from D−37 to D−8 (days with trades, 20 at least) **≥ 0.82**. A contract priced at more than three times or less than a third of the calendar's price is another coin: left out (the 35 dates of the October copy carry no price; R265 had checked their contracts). Every event of the list is kept in the results with what became of it; a contract without a single bar stops the read.
3. **The position:** at the close of D−7 (00:00 UTC), sell the coin's contract and buy bitcoin's for the same amount; undo both at the close of D. A contract that stops trading before is closed at its last traded close.
4. **An event's number:** −(coin's move) + (bitcoin's move) − 0.40% + payments settled on the two contracts after the sale and before the purchase (neither of the two midnights). Prices, volumes and payments: Binance's public files. Two legs at 20 bp there and back; twice and three times that are printed. Measured in December at 1,000 dollars on our recorded books, coin's leg only, both ways: on Hyperliquid, fees in, 13 bp for ONDO and 17 to 28 for PYTH, MON, CHIP and STABLE; on Lighter, which takes none, 45 for CAP and 70 for CTR.
5. **Looks:** at the first **20** large events, then at the first **45**; each once the month of the last one is over and its payments are published. If 45 have not come by 31 December 2028, look 2 reads what there is, 30 at least; under 30, no word.

- **PAYS:** t over the level (0.8% nominal at look 1, 2.8% at look 2, one side, Student on the number of weeks; error by weeks of D), **and** above zero: the mean of one vote per coin, the mean without the best coin, the mean of the events open to a French resident that day (Hyperliquid, Kraken or Lighter lists the coin on the day of the copy; for the October copy, on 25 December).
- **FADED:** mean at or under zero, at either look. It stops.
- **CONTINUE** (look 1), **UNDECIDED** (look 2): the rest. Look 2 is read only after CONTINUE.

`python scripts/run_unlock_large.py count` gives the number of large events so far, from volumes only. `git fetch origin claude/xyz-books-data` first, then `look 1`, `look 2`.

**How many there will be.** 29 dates from 3 November to 23 December, **3 large** (counted from volumes before the freeze; no price after the sale's day was looked at; a trial of `look 1` that day had downloaded November's bars and stopped at the count, before any gain). In 2027, in today's calendar and at today's volumes, 25, of which 17 open from France; coins listed from now on add to it. In 2025 and 2026 there were about 46 a year. So the 20th comes between
the spring and the autumn of 2027, the 45th between the end of 2027 and the end of 2028. Eleven of the 25 are one coin (STABLE, every month): hence one vote per coin. With the three already here, 15 of the 28 are a coin's fourth large date or later, against 41% of the seen ones: at the seen rates that mix would give +5.6%, not +6.2.

**Chance of each word** (whole weeks of the 131 seen events drawn at random, their mean moved, the program's own decision: [code](power.py), [figures](results/power.txt)):

| true gain an event | € a day on 2,000, 17 events a year | PAYS at 20 | PAYS by 45 | FADED | UNDECIDED |
|---|---|---|---|---|---|
| as seen, +6.19% | 1.15 | 48% | 93% | 1% | 6% |
| half, +3.10% | 0.58 | 17% | 49% | 13% | 39% |
| a third, +2.06% | 0.38 | 10% | 29% | 24% | 47% |
| a quarter, +1.55% | 0.29 | 7% | 21% | 32% | 47% |
| nothing | 0 | 2% | 5% | 62% | 33% |

€: 400 € sold and 400 € bought an event, a fifth of the money each; one event then swings by 49 € (one deviation), and the worst of the 131 would have lost 147 €. Cash: 0.24 € a day, earned beside it for the most part.

**What it cannot see:** a squeeze worse than any of the 131; a wider crossing on a thin coin the week everybody sells it (the three costs are printed, no book is recorded); a date moved less than eight days ahead.

## What follows
PAYS: the crossing cost of the coins open from France is measured on their books, then the case goes to the lab's money gate for a small stake, each event held to a size where a doubling of the coin costs less than a fifth of the money. FADED: the unlock sale is closed at every size. Nothing is staked before.

## It failed because (written before)
1. The threshold and the seven days were the best of what had been looked at, on the same years.
2. The seen calendar had been corrected afterwards; the dates one can really know pay less.
3. Everyone reads the calendar now; the fall comes earlier.
4. One squeeze costs the gain of ten events.
5. Too few large dates: fewer young coins, or volumes grown too big.

## Forecasts
Belief on the true gain: as seen 0.07, half 0.20, a quarter to a third 0.27, nothing 0.46. The table then gives PAYS 0.10 at look 1 and 0.25 by look 2, FADED 0.39. Lowered for R286's failure: **F830, PAYS at look 1: 0.08. F831, PAYS by look 2: 0.20. F832, FADED at either look: 0.42.** The family's own rate is 7%; what lifts it is the comparison with the same coins' ordinary weeks.

A Sonnet critic read the page and the program before the freeze: nine points. Seven are repaired (look 2 after any word, a stopped recorder read as an empty calendar, an empty copy kept for good, a payment of the next month, a failed read keeping its files, events dropped without a word, words that said more than the code); two are stated above (repeated dates pay less; the trial of `look 1`). The program gives back R265's 422 gains to 0.001 point; the tests catch 35 planted faults of 35.
