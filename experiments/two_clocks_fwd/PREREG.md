# TWOCLK1 on nights that had no part in its choice (R1406)

- **Registry id:** R1406. **Family:** settle. **Method:** M632 (parents R1405, R468; rounds R1402, R1404).
- **Date:** 2026-12-25, written after R1405's read and its critic, before any price of these nights is opened. **Trials:** 1 (one rule, three looks at growing data; the levels add up to 5.5%).

## Question
R1405 read 103 nights to 29 September 2026: the distance that opens during New York's day between a Seoul contract and its New York line was given back once Seoul opened (+26.4 bp a night after costs, t 3.33, word PAYS). All of it came from Korea's fund `EWY` against Samsung `SMSN` and SK hynix `SKHX` (92 nights, +35.0, t 4.43; from June, 53 nights, +22.6, t 2.57). SK hynix's own receipt gave −4.8. **Choosing the fund came after the read.** Does the fund's pair pay on nights nobody looked at, and at prices one could really take?

## Rule: R1405's, the fund alone, nothing changed
1. Seoul trading day D, previous one P, a New York session in between. Anchor 08:00 UTC of P; decision and entry 20:00 UTC of the day before D; exit 04:00 UTC of D. The hours stay in UTC when New York leaves summer time on 1 November (its close moves to 21:00).
2. One dollar over all legs: `EWY` against `SMSN` and `SKHX`, shares fitted by least squares on the last 180 weekday candles of four hours before the anchor (`run_two_clocks.legs`, frozen).
3. Distance under 15 bp: no trade. Else against it.

## Data and looks
| Look | Read from | Nights added | Prices | One-sided level |
|---|---|---|---|---|
| 1 | 2026-12-25 | openings of 1 October to 10 November 2026: 27 | next trade after the hour (candles), costs as in R1405 (3.7 bp) | 1% |
| 2 | 2027-02-09 | 17 November to 5 February: 54 | recorded quotes, 5,000 dollars | 2% |
| 3 | 2027-05-11 | 8 February to 30 April: 55 | recorded quotes | 2.5% |

- **Recorded quotes:** the robot's hourly books. The distance is read between the middles of two records; the entry pays the cost of 5,000 dollars in that same record, the taker fee of the day and the hourly payments; the exit takes the 04:00 record, or the first later one that has every leg, however late (a halt is kept until it can be sold, never dropped). Presence and costs checked today, no price: 27 openings of 27 since 17 November have the three records; there and back 3.8 bp in the middle, 4.5 at most.
- **Left out of look 1:** the payments between contracts (the exchange's payments after 22 October belong to R278's sealed window; they were 0.0 bp on average in R1405).
- **Not read before look 2:** any record after 12 November (R469 reads the same Seoul contracts until 1 February).
- **Already known on look 1's nights:** R468 faded each Asian contract's own night move in September to November 10: Korea −13.0 bp (p 0.69). The distance to the fund was never computed.
- Holidays of Seoul and New York as listed in the runner; the looks stop before the closures whose date is not published yet.

## Decision
Mean of all nights so far, after costs, weeks as blocks, Student's bar at the look's level.
- **PAYS:** above the bar. **FADED:** from look 2, a mean at or under zero. Otherwise **CONTINUE**, and **UNDECIDED** at look 3. At least ten nights for a word.
- **PAYS at look 2 or 3** (quotes included): the paper book is proven at gate 1; next, small real orders are proposed to the owner under AGENTS.md rule 6, through `lab.gate.go_real()`. **PAYS at look 1 alone** gives no money: candles do not prove a fill. After a PAYS the next look is still read, by its own level, and it is the later word that counts. FADED closes the pair.

## Power (`results/power.txt`, the runner's own words, noise of R1405's nights from June, 60 bp a night)
| True gain a night | PAYS by look 1 | by look 2 | by look 3 | FADED |
|---|---|---|---|---|
| 22.6 (June to September) | 20% | 71% | 93% | 0% |
| 11.3 (half) | 5% | 27% | 46% | 10% |
| 0 | 1% | 3% | 4% | 60% |

Look 1 will most often say CONTINUE, whatever the truth. A mean at or under zero there has about 60% of chances if nothing is left before costs, about 6% if June to September lives on.

## Forecast
The parent's t of 2.57 from June, shrunk by half as usual, and a gain that weakened from spring: true gain about 8 to 12 bp. **P(PAYS at a look) 0.40; P(look 1's mean above zero) 0.72; P(PAYS at look 1) 0.07.**

## It failed because (written before)
1. The gain was the spring's; the exchange's makers have since learned to follow the fund at night.
2. After 1 November the hour is wrong by one: New York still trades at 20:00 UTC.
3. Quotes at the hour are fine for 5,000 dollars, but the candles' next trade was on the good side of the spread.
4. The fund holds other companies; their news carried autumn.
5. A strike or a halt in Seoul, one night of several hundred points.
