# PREREG: `resting_futures_fwd` (R1453). The same orders on indices, metals and currencies, on the week-ends of 2027

- **Registry id:** R1453. **Family:** calendar. **Method:** M673 (parents M672, M647; rounds R1452, R1425).
- **Written:** 2026-12-31 (UTC), the day R1452 was read and before the first week-end it asks about. Never edited after the freeze. **Trials:** 1. One look.

**In plain words.** [R1452](../resting_futures_v1/FINDINGS.md): orders left 1% away on the S&P 500, the Nasdaq, metals and currencies while Chicago is shut passed their bar on twenty winter week-ends, narrowly, and most of the gain came from three of them. Its page promised this one before any closure of 2027 is opened.

## The rule
R1452's, word for word, but for the clock: **from Saturday 00:00 UTC** and no more from Friday 17:00 New York, because our recorder starts on Friday 23:00 UTC. It is also the clock of the share orders ([R1425](../resting_fwd/PREREG.md)).
- Eleven contracts of trade.xyz: SP500, XYZ100, JP225, GOLD, SILVER, PLATINUM, PALLADIUM, COPPER, EUR, GBP, JPY, each only if it traded in the hour before.
- Every four hours until Sunday 18:00 New York, from the last trade, one order to buy 100 bp under it and one to sell 100 bp above; the first fill of a side ends it. Served in the minutes that go more than 5 bp past, from the second minute on, once they have traded 1,000 dollars. Out at the last trade before Sunday 20:00.
- Half of the capital in each fill, eight fills at most. Cost in and out: 5 bp; gold 15; JP225, GBP, PALLADIUM 10.
- **Data:** `claude/xyz-minutes-data`, recorded each Monday since December 2026. A week-end counts only if nine of the eleven contracts are in its file and the recording reaches the last ten minutes. Saturdays 2 January to 5 June 2027: 23.

## The word
One number a week-end, bp of the capital after costs, 0 without a fill. **PAYS:** t at or above Student's one-sided 5% bar. **LOSES:** mean zero or less. Else **UNDECIDED.** Fewer than 18 whole week-ends: no word. **One look, from 8 June 2027, right after R1425's; from 1 September 2027 without waiting for it.**
- **PAYS:** a card with its size beside the share orders. **UNDECIDED:** one more page of the same length. **LOSES:** closed on these contracts.
- **Money** is another question: `lab.money.decide()` with an imagined worst week-end of 10%, two lines lost on a day like the silver crash. No stake from this page.
- Printed without a word: costs twice and three times, 20 bp past, 10,000 dollars in the minutes, 150 bp, the worst price of the last minute, without the two best contracts, without the three best week-ends. No line by contract: copper belongs to [R1418](../copper_weekend_fwd/PREREG.md) until its last look.

## What is known (all of it seen: it chose this rule)
| 49 week-ends, bp of the capital ([output](results/seen.txt)) | mean | t | halves | worst | € a day on 2,000 |
|---|---|---|---|---|---|
| **the rule** (2.1 fills, +55 each, 65% won) | **+56** | 5.0 | +51, +60 | −125 | 1.59 |
| winter 2025-26; April to November 2026 | +56; +56 | 3.2; 3.8 | | −41; −125 | 1.59; 1.59 |
| costs three times | +41 | 3.9 | +39, +43 | −160 | 1.17 |
| without the two best contracts | +34 | 3.5 | +31, +36 | −108 | 0.96 |
- **These are too kind.** Two clocks and four distances were looked at on these week-ends ([tries](results/tries.txt)). With the clock frozen beforehand, the winter gave +41, t 2.2, and not +56.
- **Beside the share orders** of the same 48 week-ends: correlation 0.14 ([output](results/beside_shares.txt)); in the eight worst week-ends of the shares these orders earned +26 on average. That is why it is worth a page: another payer on the same evenings, with the same money.
- **Were the orders served?** [Counted in every public trade](../resting_futures_v1/results/served.txt): for 38 of the 40 winter fills, 1,000 dollars or more traded beyond the order within the minute; the push itself lasted about a second.

## Power and forecast
Drawn from those 49, for 23 week-ends: all of the gain real, PAYS 98%; half, 52%; a quarter, 18%; none, 3% (LOSES 51%). All 0.10, half 0.45, a quarter 0.20, none 0.25: **P(PAYS) 0.38, P(LOSES) 0.18.** The critic says 0.45 and 0.18.

## It failed because (written before)
1. Someone else now quotes at week-ends: Bruce ATS since 11 December 2026, others from January. 2. The winter and the summer of 2026 were wild for metals; a calm spring gives no push. 3. Everyone sees a book with nothing in it 1% away. 4. One week-end of real news ran over four orders. 5. The venue starts to follow an outside price on Saturdays: its list of changes is read before the look, and a change is written in `change.csv` with its date (closures from that day get their own line, and PAYS needs them above zero).
