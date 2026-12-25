# R1411 / M636 `weekend_pool_v1`: three week-end books held together, on week-ends nobody has read

- **Registry id:** R1411. **Family:** portfolio. **Method:** M636 (parents M563, M631, M633; rounds R530, R1404, R1408).
- Three frozen paper books trade the same idea on different things: while New York is shut, a price drifts away from its relatives and comes back around the reopening. Each has its own page and its own looks. If only half of what was seen is real, by its last look each says PAYS 92% of the time (shares), 40 to 69% (twins: half of their last 18 week-ends, or of all 36) and 6 to 50% (funds: costs of 6 or of 4 bp), says its own page. The money, if it ever comes, would hold the three at once. This page asks the question of the money: does the sum pay?

## What the lab already knows
- The books, each unchanged: **shares** (R530: trade.xyz's American share contracts against their median, Sunday 19:00 to 22:00 New York), **twins** (R1404: four pairs of near-twins on trade.xyz, Sunday 16:00 to 20:00), **funds** (R1408: funds worth two or three times a share against that share, on trade.xyz and Lighter, eight hours before the reopening to the reopening).
- A sum of weak books answers sooner than any of them (L153; R599 did it for four other books; its week-end book is volatility, not these).
- No portfolio test of the lab has passed (0 of 8).
- **On week-ends already read** ([figures](results/power.txt)), before costs, in bp of all legs: shares +49.0 (24 week-ends), twins +16.1 (39), funds +18.1 (22, on MEXC). The 19 week-ends the three share: twins move against shares (−0.56) and funds (−0.23), funds and shares are not linked (+0.04). Few week-ends: the bill below is also written with no link at all.

## Who pays
Whoever pushes a thin contract while its real market is shut, and cannot wait for Sunday night. **Barrier:** small books (1,000 to 5,000 dollars a leg), a Sunday evening's attention.

## The rule
**A week-end's number is a third of each book's own net,** in bp of all its legs, after its own fees, recorded books and payments, as its own program computes it; zero for a book that did not trade. Every Friday from 2026-12-04 counts, holidays included. Equal amounts were not chosen for their result: no other share was tried.

| | look 1, from **2027-06-01** | look 2, from **2027-08-31**, only after CONTINUE |
|---|---|---|
| last Friday | 2027-05-07 (23 Fridays) | 2027-08-06 (36) |
| read before it, by themselves | R530's 20th week-end (21 May); look 2 of R1404 and of R1408 (11 May) | R530's 30th (20 August); their looks 3 (10 August) |
| level, one side | 1.5% | 3.5% |

A book whose own page has given its last word (shares: PASS or NULL; twins: PAYS, FADED or UNDECIDED; funds: FADED or UNDECIDED, since that page reads on after a PAYS) has nothing left to read: it still counts here, week-end by week-end, whatever it said. The program refuses an earlier day, a second reading, a missing record of either venue on the last Monday, a share book that has not scored its 18 (then 28) week-ends.
- **PAYS:** t (Student) over the level, **and** the mean of twins and funds, without the shares, above zero.
- **FADED:** the mean at or under zero, at either look. It stops.
- **CONTINUE** (look 1), **UNDECIDED** (look 2): the rest.

Beside, no word: each book alone, the sum without each, the links, every week-end; euros a day with all legs at 5 times the capital.

**Chance of each word** (each book's read week-ends drawn at random, its mean set to the size said; costs there and back 8, 4 and 5 bp; the shares' holidays left empty; the runner's own decision; 1,000 draws, so about 2 points of error):

| true size | net a week-end | € a day on 2,000 | PAYS at look 1 | by look 2 | FADED by look 2 | UNDECIDED |
|---|---|---|---|---|---|---|
| as seen (49, 16, 18 bp) | +18.8 | 2.68 | 100% | 100% | 0% | 0% |
| half | +6.9 | 0.99 | 62% | 92% | 0% | 7% |
| the latest sizes (52, 8, 12) | +15.3 | 2.18 | 99% | 100% | 0% | 0% |
| half the latest | +5.2 | 0.74 | 30% | 56% | 2% | 43% |
| a quarter of as seen | +1.0 | 0.14 | 3% | 8% | 41% | 50% |
| costs just covered | +0.1 | 0.01 | 1% | 5% | 59% | 36% |
| nothing | −4.9 | −0.70 | 0% | 0% | 100% | 0% |

The latest sizes are those since August 2026 (shares, funds) and of the last 18 week-ends (twins). At half of them twins and funds pay about their costs, and the second condition stops the word half of the time. That is wanted.

**What it cannot see:** a loss these week-ends do not hold (a merger or a war read on Sunday by one share only; a contract halted for days). Shares make about two thirds of the sum's swings (65% with no link between the books) and most of its gain: a PAYS is a word on the three together, never on twins or funds alone. All three sit on trade.xyz: a failure of that one venue is not in any figure.

## What follows
PAYS: the case for a small stake in the three together goes to the lab's money gate, with the margins read on the venue's page. FADED: no stake in the three as a whole, whatever one of them says; a book that passed by itself keeps its own case. Nothing is staked on this page before then.

## It failed because (written before)
1. The sizes seen were the best of what was looked at; a quarter is left, and costs eat it.
2. Traders have learned: more volume on Sunday, smaller drifts.
3. One Sunday of real news on one share costs months of the sum.
4. The books recorded every hour hide a wider price at the minute of the trade.
5. A recorder stops and a book counts zeros.

## Forecasts
Belief on the true size: as seen or the latest 0.07, half 0.13, half the latest 0.18, a quarter 0.30, nothing 0.32. The table then gives PAYS 0.21 at look 1 and 0.31 by look 2, FADED 0.45. **F827, PAYS at look 1: 0.18. F828, PAYS by look 2: 0.27** (lowered for a family that has never passed). **F829, FADED by look 2: 0.44.**

A Sonnet critic read the page and the code before the freeze. Its first point was serious: the program could have opened week-ends the fund book still kept closed for its next look. Its second program, written from the page, gave 60% and 91% where this one gives 62% and 92% (half), and 3% and 9% against 3% and 8% (a quarter).
