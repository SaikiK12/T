# FINDINGS: xfund_dhl_fast (R521), look 1

**FAIL at 30 scored days, by the frozen rule: the mean of fund_book is −0.33 bp a day (≤ 0).** The verdict is final. It releases and
stops nothing: the December mapping planned no stake on this read, and R520's own looks (90 and 180 days) go on.
- **The pair pays less than cash before any cost.** Funding alone made 0.99 bp a day, against 1.21 for the 3-month bill.
- **Computed after the verdict, and it changes nothing:** 42 legs had no recorded price and took the code's default of 21 bp (40 at the
  opening, 2 exits on 18 December). At the average cost of the 70 recorded legs (9.95 bp) the rule would have said NOT YET (t 0.13).
  No reading of these 30 days says PASS.

- **Registry row:** R521 (trials: 1; the row stays RUNNING / PENDING, rows are not edited; the verdict is here).
- **Reproduce:** `python scripts/read_xfund_dhl_fast.py`, run once on 2026-12-22 at 09:20 UTC (PREREG sha256 3c10eb83…; the five
  frozen inputs match their hashes). Journal at that time: 30 scored days, 2026-11-23 to 2026-12-22 (27 on time, 3 late).
- **Every number below:** [`R521_look1_table.txt`](../../docs/reviews/december_reads/R521_look1_table.txt).
- **Not a clean forward test.** On 15 December a critic had shown this lane at −0.49 bp a day on the first 23 of these 30 days
  ([critic_r527](../../docs/reviews/room_20261215/critic_r527.md)). The rule was frozen before, but a FAIL was to be expected.

## Numbers (bp of two-leg capital a day, at 1x)
| Series | Mean | NW t (lag 5) | Cumulative | Positive days | Worst / best day | Skew |
|---|---|---|---|---|---|---|
| **fund_book (decides)** | **−0.33** | −0.44 | −0.10% | 19 of 30 | −20.3 / +2.7 | −4.12 |
| **net_book (guard)** | **−0.11** | −0.06 | −0.03% | 14 of 30 | −26.7 / +23.0 | −0.08 |
| net_book, measured costs doubled | −1.42 | −0.61 | −0.43% | 13 of 30 | −37.8 / +23.0 | −0.51 |
| Funding, before costs | 0.99 | 4.40 | +0.30% | 24 of 30 | −3.4 / +2.7 | −1.61 |
| Cost | 1.32 | | 0.39% | | 21.0 on day 1 | |
| Price legs and fill gap | 0.22 | 0.13 | +0.07% | 15 of 30 | −23.3 / +21.3 | −0.05 |

- **On 2,000 €:** the net is −0.02 € a day, funding alone 0.20 €, cash 0.24 €.
- **Without day 1,** fund_book is +0.36 bp a day: still under a third of cash.
- **By ten days, fund_book:** −1.76, +0.65, +0.13. Funding fell from 1.14 to 0.72.
- **Thirty days hold no full calendar month,** so there is no worst month and no best-month share.

## The opening charge
- The book inherits its 20 pairs on the first live day and is charged for them as entries, which is right. That day was decided late,
  so no order book was recorded for those 40 legs and all took the default 21 bp: 21.0 bp of capital on day 1, 53% of all the costs of
  the 30 days (56% with the two exits). `experiments/xfund_dhl_fwd/DEVIATIONS.md` had noted on 23 November that this default works
  against the lane.
- On the 70 later legs with a record, the measured cost with fees is 11.2 bp on Deribit and 8.7 on Hyperliquid.
- The Kraken lane (R510) recorded 38 of its 40 opening legs, so its PASS does not lean on this default.

## The plan's power left out the opening
The PREREG gave a power of 0.67 at 30 days. It slid 30-day windows over a book already open, so no window paid an opening. The figure
reproduces (0.65); the opening was missing. Redone on R519's book to 2026-09-30 (seen data, 236 windows), with the frozen decision code:

| Charged on day 1 | PASS at 30 days | FAIL at 30 days | PASS at 45 days |
|---|---|---|---|
| Nothing (the PREREG's calibration) | 0.65 | 0.03 | 0.77 |
| The book opened at 7 bp a leg | 0.30 | 0.08 | 0.50 |
| The book opened at 9.95 bp a leg (the measured average) | 0.17 | 0.14 | 0.36 |
| The book opened at 21 bp a leg (what the code charged) | 0.03 | 0.36 | 0.09 |

So as charged, this read could almost not pass even with the gap at its historical level, and it would fail about one time in three; at
the measured cost, one in seven. The verdict word says little about the gap. The level below says more.

## The level
- R519's reported book, rebuilt on the same seen data to 2026-09-30: funding 1.65 bp a day, net 1.23 at 7 bp a leg; 1.87 in 2023, 1.42
  in 2024, 0.69 in 2025, 1.18 in 2026. That is about today's cash (the bill was not the same each year), before the risk of losing a
  venue.
- **The gap per pair has fallen more than these figures show.** The historical book filled 12.2 of its 20 slots on average; the forward
  book fills all 20. Per 20 full slots, funding was 2.70 bp a day over the history (5.18, 3.28, 1.65 and 2.11 by year), and 0.99 in the
  30 days: less than half of 2026's own level.
- At 1x I see no reading in which this pair beats cash today. More leverage is not an answer yet (SLOT2,
  `docs/reviews/open_questions.md`).

## What this changes
- **Money:** nothing. No stake was planned on Deribit, and stake 1 stays Kraken + Hyperliquid.
- **R520 goes on** as paper. Its 90-day look carries the same assumed charge, spread over 90 days (0.23 bp a day against the lane).
- **Any fast read still to be designed** charges the opening and the default penalties in its power simulation (L125).

## What could invalidate this
- Thirty days of one funding regime, 20 pairs that share the Hyperliquid leg; 23 of the days partly seen before the read.
- The 42 defaulted legs: their true cost is unknown.
- The re-calibration uses seen data and adds the opening as one number on day 1; it says what the rule could do, not what the gap is.
- The average of the later legs may not be the cost of the opening ones: the coins differ.

## Forecast
F013 (2026-11-24), "R521 passes at its read", P 0.30: resolved no (F554).

## Critic
Haiku, 2026-12-22 (`docs/reviews/room_20261222/morning_room.md`): every figure of the table rebuilt with its own code (its skews differ in the
second decimal, another estimator). Applied: the two exits, the measured-cost row, the filled slots, the days already seen, the note of
23 November. The verdict was never in question.
