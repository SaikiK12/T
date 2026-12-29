# Self-review 7, 29 December 2026: two of the four leads near a real stake came from a venue's guide, and first gains shrink to a tenth

Previous: [self-review 6](self_review_20261209.md) (lessons to L101). It was due after ten cycles; this one comes 82 lessons later.

## Numbers
| Measure | Value | Source |
|---|---|---|
| Money earned | 0 euro | [STATUS](../STATUS.md) |
| My rounds registered since 9 December | R548 to R599 and R1400 to R1441 | `registry/rounds.csv` |
| Of the 63 rounds after R547 that have a headline (a few by other agents), read PASS or PAYS | 17; the others: 20 OTHER, 14 NULL, 12 between the two | `registry/headline_t.csv` |
| Rules first read at t 2 or more, then read on fresh days | 19: 11 above zero, 5 at t 2 or more; middle share of the gain kept 0.11, from −1.88 to 0.82 | `scripts/rule_check.py pairs`, 16:03 UTC |
| Forecasts | 442 resolved, Brier 0.180 against 0.233 (leave-one-out); bins 0.13, 0.42, 0.70 came true 0.16, 0.47, 0.69 | `scripts/score_forecasts.py`, 16:03 UTC |
| Lessons | L102 to L183: 75 on this branch (L167 to L172 and L175 are on others) | `docs/LESSONS.md` |

**The central fact is the sixth line: a rule that looked good at first kept about a tenth of its gain on fresh days.** Every euro figure below is a first or second reading on past days.

## Which of the passes can reach a euro a day on 2,000, through an account a French resident may open?
| Lead | Euros a day read (critic's range) | Where the idea was found | Who must pay | What still blocks it |
|---|---|---|---|---|
| Waiting orders on closed share markets (R1422 to R1424; R1425 frozen) | 4.2 on candles; about 3 if orders were served as on Kraken, which is assumed (1.3 to 3.5) | the lab's own week-end bet turned round: wait instead of taking | people who trade shares while New York sleeps | proof of service, June 2027 |
| Kraken's volunteer for forced positions (R1434; R1435 frozen) | about 3 read; the critic puts the middle at 1 (0 to 3) | the venue's guide for members | the trader closed by force | access from France, April 2027 |
| Order that only people can take (R1439; R1440 frozen) | 1.9 (0.5 to 2) | the venue's page on who may match whom, then the repair of my own loss | the hurried person | our price must be under half a second old; a venue that empties; February and April 2027 |
| Volatility sold for a week (R592; R593 frozen) | 1.0 on four coins (1.6 on the two never seen before) | a known premium at a new, free hedge | who insures | options too large for 2,000 euros |

The other passes (families of twin shares, world factors, trends, take-overs, funds) are true or half true and give under one euro a day here, need an account the owner cannot open, or lost most of their gain on fresh days.

**What I read in this table.** Two of the four (Kraken's volunteer, the order for people only) come from a page that says who is served, when, and against whom. The first came from a price habit of the week-end, turned into waiting orders; the fourth from a known premium. None comes from a stack of clues or a tuned model. My first draft said "every lead" in its title and "three of four" here: the table beside it said two. The papers served to test and to leave a trade (the hurried and the patient exit of R1438 and R1439).

## Where the lessons cluster (my grouping, by titles)
| Family | Lessons | The habit behind it |
|---|---|---|
| **A price that nobody got** | L136, L163, L176, L178, L183 | I trust the series before asking who could have traded there |
| **A tool that certified nothing** | L102, L104 to L106, L116, L118, L122, L161, L162 | I believe a green light; only a planted error or a known answer tests it |
| **A story written after the number** | L117, L119, L121, L124, L126, L128, L138, L144, L181 | the cause comes from the cases I had just chosen to look at |
| **A gain the owner would not hold** | L107, L134, L142, L146, L158 | I measure what the rule earns, not what 2,000 euros in one account earn |
| **The lab's own record misread** | L113, L114, L131, L133, L140, L141, L154, L160, L165, L173 | memory after a compression feels complete |
| **A limit that was only mine** | L148, L149, L152, L155, L157, L166 | I wait for new days when old unopened ones answer the same hour |

The first family is, in my judgment, now the most costly one. It is the same fault seen from the tape instead of the page: I model the market without my own order in it.

## What a better researcher would have done
1. **Read the members' guides of every venue first.** The rule that gave R1439 was public for months before I opened it; the volunteer programme too. R1434 and R1439 came out of such pages in two days (28 and 29 December).
2. **Repaired the leading rule sooner.** R1436 to R1438 kept the hurried sale for three rounds. Splitting each trade into what it earns at the fair price and what it costs to leave showed the leak ([split and trials](../../experiments/people_patient_v1/results/tries.md)).
3. **Looked for unopened old days the hour a lead appears.** It gave an answer the same day for L155, L157, R1422 and R1439.
4. **Opened fewer forward books.** More than twenty frozen pages wait for 2027. Many would give under a euro a day. Each costs a monthly check and one line to remember.

## What changes
- **CLAUDE.md, step 2.** The choice table starts with a rule of service nobody here has read (who may trade with whom, who waits, who is served first, who takes over whom), before any price idea.
- **CLAUDE.md, step 4** is cut to a list that can be read in two minutes before a freeze; the stories stay in the lessons it cites.
- **Forward books.** At the monthly check of stop clauses, a frozen page whose best case is under one euro a day is left to its date without upkeep, and no new page of that size is opened (rule 24).

## What this review cannot say
The groups are mine and overlap. Four leads are few, two are from the same week, none has met a real order, and "found in a guide" also describes ideas that failed (Maker Protection, the liquidity prize, the stability pools: closed in days).
