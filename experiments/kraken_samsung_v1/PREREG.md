# SAMSUNG1: Samsung's contract sold on Kraken and bought on trade.xyz, for the payment (R1409)

- **Registry id:** R1409. **Family:** carry. **Method:** M634 (parents M530, M468; rounds R475, R508, R547).
- **Date:** 2026-12-25, before any payment or price of this Kraken contract after 30 September is opened. **Trials:** 1.

## Question
On Kraken, buyers of the Samsung contract paid sellers 29 bp a day in September 2026, while on trade.xyz (Hyperliquid) buyers of the same share were paid 4. **Did that gap go on in October and November, and does it pay after the costs of both books?** The opposite: a listing month's excess (the contract opened on 3 September), closed since.

## What the lab had seen
- R547 read the same trade on nine American shares (0.41 bp a day, FAIL: the gap changed sign in July) and, as a pilot, eight contracts of the open files to 15 November; there Kraken's buyers paid more in October (gap 22% a year) and November (17%).
- **Samsung was left out of both,** because the two platforms name it differently (`PF_SAMSUNGUSD`, `xyz:SMSN`). Found today while looking for tokenised shares (KXSTOCK1).
- **September is opened** ([`results/seen.txt`](results/seen.txt)): the gap was +34 bp of one leg a day, above zero on 88% of days, +25.5 without its three best days; the rule below made +13.4 bp of the capital a day in 25 days (2.69 € on 2,000 €), one trade, prices +27 bp, UNDECIDED on three weeks.
- Seen on this pair after 30 September: trade.xyz's side only (its four-hour prices, R468 and R406's nights). Kraken's side: today's order book, open interest and volume (sizes).

## Mechanism
- **Rule of the payment** ([Kraken, contracts for clients of the European Economic Area](https://support.kraken.com/articles/perpetual-contract-specifications-for-clients-in-the-eea), read 2026-12-25, updated 18 December): the hour's mean premium of the contract over its index, divided by 8, paid hourly, at most 0.5% an hour, no interest term. The index of Samsung is Pyth's, day and night.
- 29 bp a day means a premium of 10 bp all day. In September it was 1.0 to 1.4 bp an hour when Seoul was shut and about 0.5 when it was open; four hours at the 50 bp cap made a quarter of the sum.
- **Who pays:** buyers with borrowed money who want Samsung on a regulated European platform. On hours when both traded, Kraken's price stood 4 bp above trade.xyz's in the middle, so little has to come back.
- **What keeps others out (assumed):** size. Selling 1,000 dollars costs 16 bp of spread, 5,000 costs 67.

## Rule
1. Each day at 16:00 UTC: g = sum of the hourly gaps (Kraken's rate less trade.xyz's) over seven days, by day; an hour missing on either side is left out, and under 144 hours nothing is decided.
2. **In** when seven days of the seen gap pay the round trip (45.3 bp of one leg): Kraken sold and trade.xyz bought if g is above zero, the reverse if under.
3. **Out** when the gap in our favour is under 2.42 bp a day, cash on the money of both legs.
4. Fill: the first hour, from 16:00 on, in which both contracts traded, at its last prices. Open at the end: closed at the last common hour, charged.
5. Capital: half in each leg.

**Costs, there and back, one leg of 1,000 dollars:** Kraken 2 × (5 fee + 16 book), the mean of six hourly records of 25 December, a holiday; trade.xyz 2 × (0.9 + 0.75), records since 13 November. The critic would charge 80 bp in all, with the conversion of the money: the output prints twice the costs.

## Window and words
1 October to 10 November 2026, 41 days, read once (payments from 22 September for the first decision). It stops before the nights R469 keeps sealed and before 18 November. Kraken's rows after 30 September are kept for R569's coins; this contract is not one of them.
- **ABSENT,** read first: payments and prices together at or under cash (1.21 bp of the capital a day).
- **PAYS:** net of everything, closing included, above cash, six blocks (five weeks and the last six days, by their means, so that the closing cost is inside), Student 5% one-sided.
- **UNDECIDED** otherwise.

## Power ([`results/power.txt`](results/power.txt); September's days drawn in blocks of three, its price gap redrawn each hour)
| Gap, against September's | PAYS | UNDECIDED | ABSENT |
|---|---|---|---|
| the same | 99% | 1% | 0% |
| half | 32% | 63% | 4% |
| a quarter | 1% | 55% | 43% |
| nothing | 0% | 34% | 65% |

## Forecast
Carry passes 45% here; the neighbours' gap grew in October; a contract's first month is often its best (EARLY1). P(PAYS) 0.38; P(net above cash, whatever the word) 0.65; P(ABSENT) 0.20. (First 0.42 and 0.68; the critic said 0.33.)

## It failed because (written before)
1. The gap was the listing month's.
2. Market makers came: open interest is 1.4 million dollars today.
3. A few hours at the cap make the sum, and they come when nobody can fill.
4. trade.xyz's buyers began to pay too.
5. Prices of a contract that trades 37,000 dollars a day are its bid or its ask, so the entry flatters or hurts by 16 bp.

## Next step by word
- **PAYS:** the days from 19 November to 24 December, then paper on both books with Kraken's recorder; each axis of proof (margin, access, tax, venue) as a row, before any stake is discussed. No money on this word alone.
- **UNDECIDED:** the same later days, once, as a second look at 5%.
- **ABSENT:** the row closes for Samsung; Kraken's other contracts keep R547's word.
