# R1417: the copper contract's week-end move, given back at the Sunday reopening?

- **Registry id:** R1417. **Family:** calendar. **Method:** M640 (parents M520, M515; rounds R464, R462, R1400).
- **Question.** On trade.xyz's copper contract, does selling a rise (buying a fall) of the closed week-end, two or three hours before New York's futures reopen, and closing four hours later, pay after costs on week-ends nobody here has opened?
- **What it is for.** One trade on about three week-ends in four. If the gain already seen is all true, 2,000 dollars bring about 1.27 a day at one time the capital (58 bp x 23 trades in 30 week-ends / 7 days), 0.63 if half of it is, beside 0.24 of cash; an account at Hyperliquid is open to a French resident; the answer comes today, and a paper test on live books can follow at once.

## 0. What the lab knows
- [R464](../xyzns_wknd_v1/PREREG.md) read fourteen contracts together (indices, metals, energy, currencies) from May to November 2026: nothing, +2.7 bp a trade. Its file by contract, looked at today, says that copper gave the move back on 16 week-ends of 16 where it had moved by 25 bp or more: +59.5 bp from an hour before the reopening to two hours after (t 6.6). No page had named it: the round's word was given for the sum.
- **Copper was picked because it is the best of fourteen.** The next ones have t 2.4 (yen, three trades), 1.4 (platinum), 1.3 (silver); crude oil −0.4. The odds that the best of fourteen contracts without any effect shows t 6.6 on 16 trades are under one in ten thousand; that the true gain is smaller than the seen one is nearly sure. The 20 bp threshold and the seen line of section 5 use the same weeks as R464: they confirm nothing a second time.
- The same rule on the platform's American shares, relative to their median, held on 18 week-ends never read ([R1400](../xyzwinter_v1/FINDINGS.md)).
- Searched: `seen_rounds.py --pages copper weekend`: R464 and closed-market tables; no lane on copper alone.

## 1. Mechanism
- **The rule** (platform's page on commodities, copied on 25 December 2026): "The Relayer derives external prices for commodities 23/5, from Sunday 6:00 PM ET to Friday 5:00 PM ET". Between the two, the reference follows the contract's own book. Copper follows New York's futures (H, K, N, U, Z).
- **Who pays (assumed):** those who push the contract while nobody can hedge it. Gold and silver now have a deep market at week-ends (since 24 July and 11 September 2026); no page found says the same of copper.
- **What could make it false:** the week-end move is news, the futures open where the contract is; this is what oil does (part given back: about none).
- **What the read cannot show:** the books of January to April (costs are assumed from November and December), the size that could be traded.

## 2. Data
Hyperliquid's public four-hour candles of `xyz:COPPER` (hourly ones no longer reach these months). First candle 14 January 2026. Only dates and counts of the unread months were looked at. R517 fetched candles of contracts listed on several platforms and may have held copper's; no page has read a week-end of these months. **Unread: the 13 Fridays from 16 January to 10 April 2026.** From 17 April on: seen. From 13 November 2026 on: not opened, kept for a page on live books.

## 3. Rule (one trial)
- **Move:** from Friday 20:00 UTC to Sunday 20:00 UTC, last trades. On Good Friday (3 April) New York was shut: the move starts on Thursday at 20:00 UTC.
- **Trade:** if the move is 20 bp or more, take the other side at the first price after Sunday 20:00 UTC; close at the first price after Monday 00:00 UTC. Same amount each time.
- **A bar without a deal:** a week-end where one of the four bars used has no trade is not traded. Bars of four hours cannot say how late their first trade came; the read prints the number of trades of the entry and exit bars. On the seen weeks (hourly bars, 18 trades) the first price after the hour stood 0.4 bp from the last before, 22 trades at least in that hour.
- **Whole or nothing:** if a week-end of the thirteen has no price, nothing is read.
- **Winter clock:** on the seven Sundays up to 1 March the futures shut at 22:00 UTC on Friday and reopen at 23:00 UTC on Sunday, so the move holds two hours of open market, and the exit comes one hour after the reopening instead of two. The rule is not adjusted for it; it should cost a little of the gain.
- **Costs:** 8 bp there and back (fee 0.9 bp a side in the platform's reduced regime, on for this contract since 9 January; book there and back on the last six Sundays: 1.7 to 3.1 bp for 1,000 dollars, 3.9 to 6.2 for 10,000). Shown at 16 and 24. Payments between holders over four hours are left out (under 4 bp on every seen week-end).
- **Clocks looked at on seen weeks:** four (start Friday 20:00 or Saturday 00:00, end Monday 00:00 or 04:00), t 4.3 to 6.1. This one had the highest; the exact hours were not searched further.

## 4. Decision
- **HOLDS:** mean net gain above zero with p ≤ 0.05 (one-sided, all draws of the signs), and still above zero without the best trade.
- **FADED:** mean net gain at or below zero.
- **UNDECIDED:** anything else, or fewer than six trades.
- HOLDS opens a page on live books, not a stake. FADED or UNDECIDED: no other clock, no other threshold on these months; copper goes back to the register with its numbers.

## 5. Power and forecasts
Seen, same clock: 30 week-ends, 23 trades, +58 bp net, deviation 51; first half +79 before costs, second half +52 ([design](results/design.txt)). January and February 2026 were rough months for metals: the table also has twice the deviation.

| share of the seen gain | HOLDS, usual deviation | HOLDS, twice the deviation |
|---|---|---|
| all | 98% | 58% |
| half | 58% | 20% |
| a quarter | 21% | 8% |
| none | 3% | 3% |

- **P(HOLDS) = 0.35** (some real gain 0.7, half of the seen one, power 0.58 in calm months and 0.20 in rough ones; 0.3 of nothing), P(FADED) = 0.20. Family (calendar) 14%; lifted by one piece of evidence: the same mechanism held on unread weeks for shares (R1400). The 16 of 16 is what picked copper, so it lifts nothing.
- **It failed because…** (1) the winter storm in metals was news, not pushes; (2) the contract was one to twelve weeks old and its crowd was different; (3) the best of fourteen shrank; (4) two hours of open market in the move; (5) the last trade before 20:00 UTC was old and nobody could deal there.

## 6. What could invalidate a good result
The read goes back to a contract zero to twelve weeks old: its word is about that market. Two or three week-ends of the metals storm; candles' prices that were not dealable; costs of the first months larger than 8 bp. The read prints every week-end, the worst, the best, and the gain without the best.

`python scripts/run_copper_weekend.py read` runs once.
