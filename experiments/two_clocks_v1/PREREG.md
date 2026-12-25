# TWOCLK1: a Korean share priced by two clocks (R1405)

- **Registry id:** R1405. **Family:** settle. **Method:** M632 (parents M526, M631; rounds R468, R1402, R1400).
- **Date:** 2026-12-25, written before any gain of this pair is computed. **Trials:** 1 (one rule, one decision); everything else printed is description.

## Question
SK hynix has two contracts on trade.xyz that never close: `SKHX` on the Seoul share and `SKHY` on its New York receipt (a tenth of a share, on Nasdaq since 10 July 2026). Korea's fund `EWY` (New York) stands the same way beside the Seoul shares that make most of it, Samsung (`SMSN`) and SK hynix. Seoul trades 00:00 to 06:30 UTC; New York's day comes while Seoul sleeps. When the two contracts part during New York's day, is the distance given back once Seoul opens?

## What the lab and the field know
- `scripts/seen_rounds.py --pages SKHX SKHY`: only the unit problem of a pair Kraken/trade.xyz (L093). `ADR premium`: no page. The pair is new here.
- R468 faded each Asian contract's **own** move over its closed night: Korea +54.5 bp from April to August (p 0.12), −13.0 from September to November (p 0.69). Most of a night's move is news.
- R1402: over a closed week-end the common move is news and stays; the move of one twin against the other mostly came back at the reopening, except between gold and silver. This page asks it of week nights.
- Known of the direction, from the press, before this page: the receipt's premium over Seoul went from 14% (10 July) to 51% (14 July) and back to 39% (15 July), 16 to 51% over its first two weeks ([Korea Times](https://www.koreatimes.co.kr/economy/20260727/koreans-can-buy-sk-hynix-shares-at-home-why-pay-more-for-its-adrs), [Herald](https://mbiz.heraldcorp.com/article/10817183)). **Those days are left out**: the pair starts with the opening of 30 July, the day after conversion both ways began.

## Mechanism and barrier
- **Who pays (assumed):** New York's buyers move the receipt or the fund; the Seoul contract follows only as far as its own traders push it, since its price source is asleep. Whoever crossed the spread in the lagging contract sold too low or bought too high.
- **Why it could fail:** the premium itself is a price that moves for good. Receipts become Seoul shares freely, the other way only within a limit, so nothing forces the distance to close. Market makers hold both contracts and may already price Seoul's opening.
- **Who else could take it:** anyone on Hyperliquid; the two books carry millions a day. A gap that survives must be a mistake of forecast, not of access.

## Rule
1. For each Seoul trading day D whose previous trading day is P, with a New York session in between:
   anchor = last trade before 08:00 UTC of P; decision = last trades before 20:00 UTC of the day before D; exit = next trade after 04:00 UTC of D.
2. Combination of one dollar over all legs: `SKHY` +1/2, `SKHX` −1/2; `EWY` against `SMSN` and `SKHX`, shares fitted by least squares, no intercept, on the logarithmic returns of the last 180 four-hour candles that end on a weekday at or before the anchor (60 at least; candles without a trade are dropped), then any share under zero set to zero, then all weights divided by the sum of their sizes.
3. Distance = the weights times the logarithmic moves from anchor to decision, bp. The gain uses simple returns. Under 15 bp: no trade. Else trade against it, from the next trade after 20:00 UTC to the next trade after 04:00 UTC.
4. Gain after costs = gain − payments between the contracts (each hour's published rate) − costs. A side costs half the spread at 5,000 dollars (medians of the books recorded 16 November to 18 December 2026: 0.5 to 1.1 bp) plus the fee of 0.9 bp: 3.05 bp there and back for the receipt, 3.69 on average for the fund (each leg charged by that night's weight). Spreads of spring were not recorded: twice the cost is part of the decision.
5. A night's gain is the mean of the pairs that traded. Openings: 17 March to 29 September 2026 for the fund, 30 July on for the receipt. Seoul's and New York's holidays as listed in the runner.

## Decision (one read)
Error of the mean night with calendar weeks as blocks; bar = Student's one-sided 5% with weeks − 1 degrees.
- **PAYS:** after costs and payments at the bar, and above zero at twice the costs.
- **RETURNS:** before costs at the bar, not PAYS.
- **ABSENT:** after costs, under zero at the bar (looked at before RETURNS).
- **UNDECIDED:** the rest.

**Then:** PAYS or RETURNS: a forward page on the quotes recorded every hour since 11 November, read after R469 (from 2027-02-01), with 1 October to 10 November as a second sample there. UNDECIDED: one row in the register, forward only if the mean is above 5 bp. ABSENT: closed for this rung. No money on any word.

## Power (`results/design.txt`, the runner's own decision code, signs drawn at random by week)
120 trades on 103 nights in 29 weeks; distance 62 to 66 bp in mean size; error of the mean night about 7 bp.

| Share of the distance given back | Mean a night after costs | PAYS | RETURNS |
|---|---|---|---|
| none | −3.6 | 2% | 3% |
| 10% | +2.9 | 12% | 11% |
| 20% | +10.0 | 38% | 21% |
| 30% | +17.1 | 77% | 14% |

Blind zone: a share under about 20%, still worth up to 10 bp a night, will most often read UNDECIDED.

## Forecast
Settlement family 43% of 7 decided; own reading lower, since makers hold both legs and R468's night faded away: P(real share ≥ 20%) 0.25. **P(PAYS) 0.17, P(PAYS or RETURNS) 0.24, P(ABSENT) 0.08.**

## It failed because (written before)
1. The premium moved for good in New York and Seoul followed only in part.
2. The perp of Seoul was already where Seoul opened.
3. The fund holds forty other companies: its distance is their news.
4. Two or three nights of spring carry the sum.
5. The last trade at 20:00 UTC is stale on `SMSN`.

## Reported, not decided on
Each pair; which leg moved; months; Mondays; entry at 00:00 UTC; distances of 30 bp and more; without the three best nights; every trade.
