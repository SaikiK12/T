# PREREG: `twin_weekend_fwd2` (R1404). The week-end gap between near-twin contracts, at the prices one could really take

- **Registry id:** R1404. **Family:** calendar. **Method:** M631 (parents M630; rounds R1402, R1403).
- **Written:** 2026-12-25 (UTC). Six of its week-ends are already on the recorder's branch; only their hours and costs were looked at ([output](results/check.txt)). Never edited after the freeze.
- **Replaces R1403**, frozen minutes earlier with a failing test in its test file and withdrawn before any read. The rule, the looks and the forecast are the same, word for word.

**In plain words.** The S&P 500 and the Nasdaq, the two oils, platinum and palladium, the euro and the yen: each pair moves nearly together. Their markets shut from Friday to Sunday evening, while contracts on them go on trading at Hyperliquid (trade.xyz). On Sunday, two hours before the reopening (one for the currencies), buy the one that lags, sell the one that leads; close two hours after it (three). A robot has recorded the real books every hour since November 2026, so every price here is one somebody was offering.

## What the lab already has
- **R1402** ([findings](../twin_weekend_v1/FINDINGS.md)): UNDECIDED on 26 unread week-ends (+3.8 bp after costs, error 5.6). Gold and silver lost; the four pairs of this page gained +23.3 on 12 unread week-ends, a cut chosen after the read. On all 36 week-ends read: +12.5 (t 4.3); on the last 18, from 10 July to 6 November, **+4.2 (t 2.0)**. The return fades.
- **Hour by hour**, on trade.xyz's hourly candles of the 17 week-ends from 5 June to 25 September, already read: nothing comes back before the reopening (the four pairs, in at 16:00 and out at 18:00 New York: −0.5 bp after costs), the return is there one hour after it (+5.5 at 19:00, +6.8 at 20:00, +7.2 at midnight). So the rule follows New York's clock, not UTC's.
- **Not read here:** R459 (oil on Lighter), R463, R467 and R530 (shares), R479 (weekly payments of indices and metals, last read from 15 May 2027). This page's output gives pairs only, never one contract's move or payment.
- Searched on 2026-12-25 (`seen_rounds.py --pages`, terms listed in R1402): nobody else took these pairs across a week-end.

## The mechanism
Copied from the venue's pages in [R1402](../twin_weekend_v1/PREREG.md): while the market is shut the reference follows the contract's own book; at the reopening it returns to the outside price "on the next tick". News moves both contracts of a pair; an order pushes one. **Who pays:** those who push one contract alone when nobody can hedge it. **What can end it:** a market that no longer shuts. Gold and silver are left out for that reason (CME, 24 July and 11 September 2026), which R1402 had written before its read.

## The rule
- **Pairs, amounts per dollar** (R1402's, unchanged): S&P 500 0.63 / Nasdaq 0.37; WTI 0.48 / Brent 0.52; platinum 0.51 / palladium 0.49; euro 0.61 / yen 0.39, bought or sold together, the yen being quoted the other way round.
- **Clock, New York:** the records of the hours Friday 20, Sunday 16 and Sunday 20 (the first of each hour, usually seven minutes past): Saturday 01, Sunday 21 and Monday 01 UTC in winter, one hour earlier in summer time.
- **Gap:** first leg's move times its amount, minus the second's (plus, for the yen), from Friday to Sunday 16 h; middles of the books, moves in logs.
- **Cost seen:** at Sunday 16 h, for each leg, the day's taker fee twice plus the cost of a purchase and of a sale of 5,000 dollars; weighed by the amounts.
- **Trade:** gap of twice the cost seen or more. Both legs at once, at the price of a 5,000 dollar order in that same record, fee added.
- **Exit:** Sunday 20 h, the same way. A closing order of 5,000 dollars with no price in the record (the book is too thin, or the record is missing): both legs wait for the first of the five next hours where both have one. None: the trade has no number and is counted.
- **Funding:** the hourly rate shown in each record from the entry hour to the last one before the exit; a missing record counts for zero.
- **A week-end's number:** the plain mean of its trades' nets, in bp of a pair's amount. A week-end with no trade leaves the mean, but counts in the yield per day.
- Not traded: a pair without its middles of Friday, or without the four costs of Sunday 16 h.

## The looks
Week-ends from Friday 13 November 2026. One-sided bars of Student's law. False alarms over the three looks: 5% when drawn from the last 18 week-ends, 2% from the 36, **11% if the returns had the opposite skew** (rare large losses, as gold and silver had).

| Look | Week-ends | Last one | Read from | Level |
|---|---|---|---|---|
| 1 | 13 | 5 February 2027 | 9 February 2027 | 1% |
| 2 | 26 | 7 May 2027 | 11 May 2027 | 2% |
| 3 | 39 | 6 August 2027 | 10 August 2027 | 3.5% |

- **PAYS:** ten traded week-ends or more and the mean net passes the look's bar.
- **FADED:** from look 2, a mean net at or under zero.
- **CONTINUE** at looks 1 and 2, **UNDECIDED** at look 3, otherwise.

A look runs only if the one before said CONTINUE, and only when the last week-end's records are on the branch. PAYS and FADED end the test.

Printed with no word: the pairs without records, the yield per day beside cash, middles alone, funding, costs twice, the gap read an hour earlier, the exit four hours later, each pair, without each pair, every trade.

## Power ([output](results/power.txt))

| Part that is real | of the last 18 week-ends (+4.2) | of the 36 read (+12.5) |
|---|---|---|
| all | PAYS 89% (23% at look 1) | 100% |
| half | 40% | 69% |
| a quarter | 17% | 21% |
| none | 5% | 2% |

**Blind:** a return of 2 bp a week-end, which still beats cash at 5 times the capital, says PAYS only four times in ten.

## Yield if it is what was seen last
The +4.2 is a cut chosen after a read, and 12 of its 18 week-ends are those that wrote the rule. 4.2 bp of the amount, 52 week-ends a year: 0.60 bp a day. With pairs for 5 times the capital: 3.0 bp of capital, **0.60 € a day on 2,000 €** (standard error 0.30); for 10 times, 1.20 €; cash 0.24 €, lost if the money sleeps on the platform. Half is the honest expectation: 0.30 to 0.60 €. The interest is elsewhere: four hours a week, hedged, and on the oils and the indices, which trade 30 to 60 million dollars in those hours, the sum can grow with the capital. Platinum, palladium, the euro and the yen trade 0.04 to 0.6 million: small sums only.
**Not simulated:** the margin at 5 or 10 times the capital (the venue allows 20 to 50 times on the oils and the indices; platinum and palladium hold their margin apart), two legs filled at the same second, the venue's access from France.

## Forecast
Family calendar: 14% of its rounds passed. What lifts it: the return sits exactly in the hour of the reopening, on pairs read separately. Against: gold and silver failed, the cut came after a read, the return fades. All 0.20, half 0.30, a quarter 0.15, none 0.35: **P(PAYS by the last look) = 0.34.**

## What each word changes
- **PAYS:** a paper ticket each Sunday at the live book for the weeks to come, and the file goes to the money gate (`lab.gate`). No stake from this page alone.
- **FADED or UNDECIDED:** the pairs are closed at this rule.

## It failed because (written before)
1. The return was the spring's: oil at war, and market makers have come since.
2. In winter nothing was read: all the learning weeks but two had summer time.
3. The gap at 16 h is a stale quote on a thin contract; the 5,000 dollar cost hides it.
4. The CME or trade.xyz's sources open the week-end on one of the pairs.

## Data
`claude/xyz-books-data` (`books/`, `markets/`), recorded hourly by `.github/workflows/claude-xyz-books.yml`; nothing else. Fetch the branch, then `python scripts/run_twin_fwd.py look 1|2|3`, each once. Trials: 1, on top of R1402's 31. Frozen inputs: `inputs.json`.
