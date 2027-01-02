# PREREG: `resting_ns_v1` (R1426). R1422's waiting orders on trade.xyz's index, commodity and FX contracts

- **Registry id:** R1426. **Family:** calendar. **Method:** M648 (parents M644, M520; rounds R1422, R464).
- **Written:** 2026-12-28 (UTC), before any waiting order was simulated on these 14 markets. Never edited after the freeze.

**In plain words.** Waiting 2% away from the fair price paid on the share contracts while New York is shut (R1422). The Sunday fade of the 14 markets whose own exchange also shuts at the week-end was NULL (R464). The waiting order is a different hour: it can be filled on Saturday, not only at the reopen. If the payer is "someone in a hurry while nobody can hedge", these markets must pay too. If the payer is the share book alone, they must not.

## What has already been seen
- R464 opened the Sunday fade of these 14 markets, week-ends of May to 6 November 2026. No waiting order was simulated.
- R1422's rule, costs and account are copied unchanged, so the share result is the comparison, not a fit.
- Week-ends from 13 November 2026 stay shut: R1416 has not opened their prices.

## The rule
R1422's, on `experiments/xyzns_wknd_v1/universe.csv`:
- Fair price: last trade before Saturday 00:00 UTC, moved by the median of these 14.
- From Saturday 00:00 to Monday 00:00 UTC, every four hours, buy 200 bp under and sell 200 bp above. Filled when the bar trades 5 bp beyond. First fill of a contract on a side ends that side.
- Exit: last trade before Monday 04:00 UTC. Cost 7.85 bp a fill. Account: 15% of the capital a fill, the first 19.
- GOLD pays the standard fee; the 7.85 already sits above a growth-mode round trip, and a line without GOLD is printed.

## The answer
One number a week-end, bp of capital after costs, 0 without a fill. Asked once of the 24 plain week-ends R464 opened, Fridays 1 May to 6 November 2026. A week-end needs 5 contracts alive.
- **PAYS:** mean above zero at the one-sided 5% bar of Student's law. **LOSES:** mean zero or less. **UNDECIDED:** anything else.

Printed with no word: costs twice, filled only 20 bp beyond, orders at 50 and 100 bp, without GOLD, each contract, each week-end.

These week-ends are not new: R464 read their Sunday fade. PAYS would say the waiting order works on these markets too, not that the week-end return is confirmed again.

## Power and forecast
Calendar family: 13% of decided tests pass (`scripts/base_rates.py`, 2026-12-28). Against: R464 NULL on the Sunday fade of the same markets; FX and indices rarely move 200 bp in a week-end. For: copper gave its Sunday move back 16 times of 16, and a 2% wait can fill before Sunday. All real 0.08, half 0.20, a quarter 0.22, none 0.50: **P(PAYS) = 0.12, P(LOSES) = 0.40.**

## It failed because
1. These markets rarely travel 200 bp while their exchange is shut, so the account is empty. 2. They travel and do not come back: the move is the reopen, not a push. 3. GOLD's standard fee eats a thin gain. 4. 24 week-ends cannot tell 20 bp from 0.

## What each word changes
- **PAYS:** a forward page on week-ends from January 2027, read with R1425. No stake.
- **UNDECIDED:** left as a description. No second look on these week-ends.
- **LOSES:** the waiting order stays a share-book rule. The 14 markets stay closed at this distance.

No stake. No week-end from 13 November 2026 is opened.
