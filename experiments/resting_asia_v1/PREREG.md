# PREREG: `resting_asia_v1` (R1426). Orders left waiting on Asian shares, the nights Seoul, Tokyo and Hong Kong sleep

- **Registry id:** R1426. **Family:** calendar. **Method:** M648 (parents M644, M526; rounds R1422, R468).
- **Written:** 2026-12-28 (UTC), before the autumn prices were fetched. Read once. Never edited after the freeze.

**What it is for.** The week-end rule (R1422) says yes on 33 closures and must wait until June to be judged again, because New York shuts once a week. Asian shares trade on the same platform and their exchanges shut four weekday nights a week. If the same rule pays there, the next answer comes in about three months instead of six, from other shares on other days. If all of it is true: 1 to 8 euros a day on 2,000, on a platform the owner can use.

**What the lab knew.** R468 sold what had risen and bought what had fallen at the *end* of these nights: +88 bp from April to August, +9 from September to 10 November, middle trade zero. So the autumn is known to be poor for the neighbouring idea. Nobody has looked at the path inside those nights, which is what fills a waiting order. In the learning nights the two ideas share little (correlation by night 0.17).

## Why it could pay, and why not
Someone in a hurry at two in the morning in Seoul pays whoever waits, as at week-ends. **But New York is open for part of the night, and it knows things about chips.** R1422's own control, the same orders while New York is open, lost. The bet is that a Korean or Chinese share seen from its middle neighbour moves by pushes more than by news. Barrier: small sizes, thin books.

## The rule: R1422's, with the orders renewed every hour instead of every four
- **Contracts:** trade.xyz's shares of Seoul (SKHX, SMSN, HYUNDAI), Tokyo (SOFTBANK, KIOXIA), Hong Kong (MINIMAX, ZHIPU), Shanghai (GIGADEV). CAMBRICON is left out: crossing its book costs 119 bp. Alive seven days before midnight of the evening, with a trade in the hour before the close.
- **Night:** Monday to Thursday evenings, home exchange open that day and the next. From the last outside price on [the platform's own pages](https://docs.trade.xyz/perpetuals/markets/stocks/korea.md) (Seoul 11:00 UTC, Tokyo 15:00, Hong Kong 08:00, Shanghai 07:00) to its return (midnight, 23:00, 01:00, 01:00).
- **Fair price:** the price at the home close, moved by the middle contract's move since that hour (no move when fewer than three have a price). **Orders:** 200 bp under it to buy, 200 above to sell (distances are differences of logarithms), placed again every hour; at the last trade if the price is already past. First fill of each side of each contract.
- **Filled** when a trade goes 5 bp past the order in an hour with 3,000 dollars traded or more. **Closed** at the last trade before 01:00 UTC (Seoul, Tokyo) or 03:00 (Hong Kong, Shanghai): about an hour into the session, R468's clock.
- **Money:** 15% of the capital a fill, no hedge. **Cost of a fill:** two fees of 0.9 bp and the dear tenth of the books recorded since 13 November at 1,000 dollars: SKHX 2.8 bp, SMSN 3.3, ZHIPU 7.2, MINIMAX 10.9, HYUNDAI 11.5, KIOXIA 11.7, GIGADEV 21.9, SOFTBANK 29.5.

## The answer
One number a night, bp of capital after costs, 0 without a fill, on **41 nights from 31 August to 9 November 2026** (holidays leave some contracts out).
**PAYS:** mean above zero at the one-sided 5% bar of Student's law. **LOSES:** mean zero or less. **UNDECIDED:** anything else.
The program stops before any price is used if an hour is missing for one of the eight contracts (99% of the hours, the first included).
Printed with no word: no fair price (the price at the close alone), costs twice, an ideal hedge, 20 and 50 bp beyond, 300 bp, without the two best contracts, Korea alone, both halves, each contract.

## What the learning nights say ([output](results/design.txt))
Forty-eight nights, 8 June to 27 August 2026: +77 bp a night (t 3.5, deviation 153), 71% above zero, worst −437, six fills a night, at most seven one way. **Weak points seen before the read:** without the middle contract, orders around the price at the close give nothing (+0.4, t 0.0), and other fair prices give less (the mean of all or the middle of the others +69, the mean of the same exchange +45, half the middle's move +22): the whole gain comes from that one choice. ZHIPU and MINIMAX make two thirds of it (+27 without them, t 1.9); SKHX, the largest contract by far, loses; asking 50 bp beyond the order leaves +37 (t 1.4); orders renewed every four hours +48 (t 1.5).
On prices without any return ([the real hours with their direction drawn at random](results/null_world.txt), 60 draws): −2 bp, PAYS 5% of the time, never the +77.
**Tries on the learning nights:** 12 (three fair prices: none, the middle contract, New York's Korea and Japan funds; four distances) and the variants printed. The numbers kept are R1422's, but not its clock: with R1422's four hours this page would start from t 1.5.

## Power and forecast
Drawn from the 29 learning nights with six contracts or more (the read has seven a night), for 41: all the gain real, PAYS 90%; half, 46%; a quarter, 20%; none, 5% (LOSES 50%). All 0.08, half 0.17, a quarter 0.25, none 0.50: **P(PAYS) = 0.23, P(LOSES) = 0.32.** The critic says 0.22. Family's base rate 13%; what lifts it is a close rule paying on two other sets of dates.

## It failed because (written before)
1. New York knew: the push was news. 2. The summer was the season of two new Hong Kong listings. 3. The last price of the hour is not a price anyone could sell at (SOFTBANK trades 900 dollars an hour). 4. The middle of eight contracts from four countries is a poor fair price. 5. R468's autumn: nothing comes back any more.

## What each word changes
- **PAYS:** a forward page from 1 February 2027 (R469 keeps the nights before), one order a side as in R1425, read after about 45 nights, and Lighter's same contracts as a check. **UNDECIDED:** same page only if the mean is above 25 bp a night. **LOSES:** waiting orders stay a week-end matter; the register says so.
No stake from this page.
