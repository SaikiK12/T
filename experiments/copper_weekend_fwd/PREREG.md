# R1418: copper's week-end move faded on the recorded books, from 13 November 2026

- **Registry id:** R1418. **Family:** calendar. **Method:** M640 (parents M520, M515; rounds R464, R1417).
- **Question.** On trade.xyz's own books, does selling a week-end rise of the copper contract (buying a fall) at 16:00 New York on Sunday, and closing at 20:00, pay after the recorded costs?
- **What it is for.** On 2,000 dollars at one time the capital: 1.27 a day if the calm weeks are the truth, 0.63 with half of it, beside 0.24 of cash. First answer about the beginning of March 2027. An account at Hyperliquid is open to a French resident.

## 0. What the lab knows
- [R464](../xyzns_wknd_v1/PREREG.md)'s weeks: copper, the best of fourteen contracts, +58 bp net on 23 trades of 30 week-ends (April to November 2026, deviation 51). [R1417](../copper_weekend_v1/FINDINGS.md), 13 week-ends never read before (January to April 2026): +43 on 11 trades, deviation 155, p 0.20, **UNDECIDED**; two trades made it.
- All 43 week-ends together: +53 net on 34 trades, deviation 95. They chose the rule, so they are no evidence of their own.
- **Mechanism (the platform's page, copied in R1417):** outside prices from Sunday 18:00 to Friday 17:00 New York; between the two the reference follows the contract's own book. Who pays (assumed): those who push the contract while nobody can hedge it.
- Books of 13 November to 20 December exist and were opened for their times and costs only. **Counted, not looked at: 5 trades on the first 6 week-ends.**

## 1. Rule (one trial)
- **Clock, New York:** the move goes from the record of Friday 16:00 to that of Sunday 16:00; in on Sunday at 16:00, out at 20:00. The record is the first complete one in the hour (the robot writes at about seven minutes past; a line with an empty price or cost is passed over). On the seen weeks this is the clock of R1417 in summer; in winter it follows the futures, one hour later in UTC.
- **Trade:** a move of 20 bp or more between the middles of the book; the other side of it; 5,000 dollars.
- **Gain:** from middle to middle, less the recorded cost of 5,000 dollars in and out (`buy_5000_bp`, `sell_5000_bp`, walked through the platform's book from its middle), less the fee of the day (0.9 bp a side in the reduced regime, 9 if the platform's file of the day is missing or the regime ends). Payments between holders over four hours are left out (under 4 bp seen).
- **Left out:** week-ends whose Friday is a holiday of New York's futures (25 December, 1 January, 26 March), and those without one of the three records; the latter are named in the output. The week-end of 27 November is kept (futures shut early that Friday).

## 2. Looks
`python scripts/run_copper_fwd.py count` prints how many trades exist, nothing else.
- **Look 1, the first 12 trades** (about the beginning of March 2027). PASS: mean net above zero, p ≤ 0.02 (one-sided, all draws of the signs up to 16 trades, 200,000 draws at 24), still above zero without the best trade. STOP: mean at or below zero. Else CONTINUE.
- **Look 2, the first 24 trades** (about the end of June 2027), only after CONTINUE. PASS at p ≤ 0.04; STOP; else UNDECIDED, and copper is left.
- A PASS opens the talk on a small real stake, with the money rules of AGENTS.md; it is not one.

## 3. When it stops by itself
Read before each look: trade.xyz's list of changes, and whether the CME opened copper at week-ends (it did for gold on 24 July and silver on 11 September 2026). If the hours of copper's outside price change, or if copper's futures trade at week-ends, the first Friday touched goes into `change.csv` (friday, url, quote), committed before the look, and the week-ends from there on are not read by any look; if that leaves a look short, there is no word.

## 4. Power and forecasts
Draws from the weeks already read ([table](results/design.txt)):

| share of the gain | calm weeks (deviation 51): PASS by 12 / by 24 | all 43 week-ends (95): by 12 / by 24 |
|---|---|---|
| all | 99 / 100% | 43 / 85% |
| half | 49 / 90% | 16 / 37% |
| a quarter | 12 / 39% | 4 / 12% |
| none | 1 / 3% | 1 / 2% |

- **P(PASS by look 2) = 0.38**, P(PASS at look 1) = 0.22, P(STOP) = 0.30. Weights: all of the gain 0.15, half 0.35, a quarter 0.20, none 0.30; the two columns in equal parts give 0.42 and 0.24; shaded a little, because the calm weeks are the ones that picked copper. Family (calendar) 14%; lifted by R1400 (same mechanism, unread weeks) and by R1417's mean.
- **Blind zone:** in agitated months half of the gain is seen one time in three.
- **It failed because…** (1) copper was picked among fourteen; (2) a metals storm decided the first look; (3) others now fade it (the return was +79 before costs in the first half of the seen weeks, +52 in the second); (4) the futures open at week-ends; (5) the record of seven past the hour is not the price of the order.

## 5. What could invalidate a good result
One week-end of a storm (the word asks that it hold without the best trade); an order larger than 5,000 dollars; a stake of one time the capital loses 1.4% of it on the worst week-end seen, and nothing says that the worst has been seen.
