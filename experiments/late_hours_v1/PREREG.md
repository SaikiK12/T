# R1419: the week-end return on ten shares the main test left out, May to October 2026, never read

- **Registry id:** R1419. **Family:** calendar. **Method:** M641 (parents M515, M563; rounds R462, R530, R1400, R1416).
- **Question.** The bet that leads the lab (sell the share contracts that rose more than the others over the closed week-end, buy those that rose less, close after the Sunday reopening) was seen on trade.xyz's 76 contracts. Ten more American share contracts lived the same week-ends and nobody here has opened them. Do they give their week-end move back too?
- **What it is for.** Not a stake: their books cost 15 to 27 bp there and back (two of them over 100), so they add about 0.1 € a day at best. It is evidence on the bet that would carry money (R1416, answer in June or August 2027), on names that played no part in the rule, and it answers today.

## 0. What the lab knows
- [R462](../xyzwknd_v1/FINDINGS.md) read the 76 contracts from 1 May to 6 November 2026, [R1400](../xyzwinter_v1/FINDINGS.md) the same ones last winter (HOLDS), [R465](../ltwknd_v1/FINDINGS.md) 50 of them on Lighter; R1416 waits on them from 11 December.
- **Why these ten were left out.** R462's list, made on 11 November 2026, took the contracts whose outside price then came back on Sunday 20:05. On 25 October the platform had moved these ten ("External and Internal session period updated", its change page 10/25; hours now: Monday to Friday, 4:00 to 20:00). The page does not write the old hours. **Assumed: Sunday 20:00, like the others.** Two signs agree and neither proves it, no price or direction looked at: before 25 October trades jump around Sunday 20:00 on nine of the ten ([counts](results/hours.txt)), and the size of the gap between contract and reference widens in the hour after 20:00 on eight ([size only](results/clock.txt)); but both also happen on some of them after the change, on two Sundays.
- Searched: `seen_rounds.py --pages` and the lists of every week-end lane: none holds BB, BIRD, BOT, BX, DKNG, EBAY, NCLD, SHAZ, URNM or ZM.
- Kin that failed: the same fade on 14 contracts that are not shares (R464, nothing).

## 1. Mechanism
- **The rule** (platform's page on equities, 25 December 2026): from Friday 20:00 to Sunday 20:05 New York the reference follows the contract's own book; then outside prices return.
- **Who pays (assumed):** those who push one thin contract while nobody can hedge it. A thinner contract should drift more, and give back at least as much.
- **What could make it false:** these books were so thin that the platform itself gave up on their night price: the "return" may take longer than four hours, or the night price may be as poor as the contract's. And the assumed hour may be wrong.

## 2. Data
Four-hour candles of Hyperliquid, the ten contracts to 9 November 2026 (`data/xyz_4h/late.parquet`, fetched on 25 December, only first dates and counts printed) and R462's 76 on weeks already read. First candle: DKNG 25 March, BIRD 16 April, URNM 29 January, BX, EBAY and ZM 4 and 5 May, BB 26 May, BOT 26 June, SHAZ 6 July, NCLD 6 August. Survivors only: a contract removed before December is not in the list.

## 3. Rule (one trial)
- **Week-ends:** R462's plain ones, Fridays from 1 May to 16 October 2026: the last before the change of hours.
- **Move:** from Friday 20:00 to Sunday 20:00 New York, last trades, less the middle move of R462's list over the same hours. **Trade:** 50 bp or more apart (R530's threshold), the other side, from the next trade after Sunday 20:00 to the last one before midnight, less the middle contract's own move over those hours (the hedge). A contract counts from seven days after its first candle and only with a trade in each bar used.
- R1400 used the same bars; there the two sides were balanced. Here one side may be empty (four or five trades a week-end), so each trade is set against the middle contract instead.
- **A week-end's number:** the mean of its trades.

## 4. Decision
- **THERE:** the mean above zero before costs, one-sided Student at 5%, week-end by week-end. **ABSENT:** the mean at or under zero. **UNDECIDED:** the rest, or under 12 traded week-ends.
- Beside, no word on the main bet: **PAYS** if the same test passes after each contract's own cost (widths of November and December, fee included, plus 4 bp for the hedge) on the eight contracts that cost 40 bp or less.
- **What each word changes.** THERE: the ten join a second paper book from January, at their new hour (Monday 04:00), as a separate page. ABSENT: said beside the main bet wherever its number is quoted, with the doubt on the hour; its page keeps its rule and its forecast. UNDECIDED: nothing changes.

## 5. Power and forecasts
The same rule on R462's 76, weeks already read: +35.6 bp a week-end before costs (t 4.6, deviation 35, 21 week-ends), and ten contracts drawn from them with these ten start dates ([design](results/design.txt), 1,000 draws):

| share of the seen return | THERE | UNDECIDED | ABSENT |
|---|---|---|---|
| all | 58% | 37% | 5% |
| half | 34% | 51% | 15% |
| none, the straight line taken out (+5 bp stay) | 10% | 52% | 38% |
| no effect, the sign of each week-end drawn at random | 5% | 47% | 48% |

- **P(THERE) = 0.38** (the return exists on these names 0.8, at three quarters of the seen size, power 0.46; else 0.07). **P(ABSENT) = 0.18. P(PAYS) = 0.08.** Family (calendar) 14%; lifted by one piece of evidence: the same names' neighbours held on winter weeks never read (R1400).
- **It failed because…** (1) ten names make a loud mean; (2) one contract (BB, BIRD) with a story makes the sum; (3) the outside price of these names was too poor to bring them back in four hours; (4) the old hours were not Sunday 20:00; (5) a first trade after 20:00 already near the return.

## 6. What could invalidate a good result
The same Sundays as R462's: the return may have been a feature of that summer, so this is fresh in names, not in time. The median of the 76 is used as the hedge at no price impact. The read prints every trade, every contract, the worst and best week-ends, the mean without the best week-end and without the contract that brings the largest sum.

`python scripts/run_late_hours.py read` runs once.
