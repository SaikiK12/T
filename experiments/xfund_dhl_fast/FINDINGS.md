# FINDINGS: xfund_dhl_fast (R521), look 1

**FAIL at 30 scored days, by the frozen rule: the mean of fund_book is −0.33 bp a day (≤ 0).** The verdict is final. It releases and
stops nothing: the December mapping planned no stake on this read, and R520's own looks (90 and 180 days) go on. Two facts stand
beside the word FAIL:
- **The pair pays less than cash before any cost.** Funding alone made 0.99 bp a day, against 1.21 for the 3-month bill.
- **The FAIL itself comes from an assumed charge.** The 40 opening legs had no recorded price, so the frozen code charged each one its
  default of 21 bp. At the average cost measured on the later trades (9.95 bp), the same rule would have said NOT YET (t 0.13).

- **Registry row:** R521 (trials: 1; the row stays RUNNING / PENDING, rows are not edited; the verdict is here).
- **Reproduce:** `python scripts/read_xfund_dhl_fast.py`, run once on 2026-12-22 at 09:20 UTC (PREREG sha256 3c10eb83…; the five
  frozen inputs match their hashes). Journal at that time: 30 scored days, 2026-11-23 to 2026-12-22 (27 on time, 3 late).
- **Every number below:** [`R521_look1_table.txt`](../../docs/reviews/december_reads/R521_look1_table.txt).
- **Not blind.** The critic of R527 had shown this lane at −0.49 bp a day on 23 days
  ([critic_r527](../../docs/reviews/room_20261215/critic_r527.md)). The rule was frozen a month before.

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
- The book inherits its 20 pairs on the first live day and is charged for them as entries, which is right. No order book was recorded
  for those 40 legs, so all took the default 21 bp. That makes 21.0 bp of capital on day 1, 53% of all the costs of the 30 days.
- On the 70 later legs with a record, the measured cost with fees is 11.2 bp on Deribit and 8.7 on Hyperliquid.
- The Kraken lane (R510) recorded 38 of its 40 opening legs, so its PASS does not lean on this default.

## The plan's power was wrong, and I should have seen it
The PREREG gave a power of 0.67 at 30 days. It slid 30-day windows over a book already open, so no window paid an opening. Redone on
R519's book to 2026-09-30 (seen data, 236 windows), with the frozen decision code:

| Charged on day 1 | PASS at 30 days | FAIL at 30 days | PASS at 45 days |
|---|---|---|---|
| Nothing (the PREREG's calibration) | 0.65 | 0.03 | 0.77 |
| The book opened at 7 bp a leg | 0.30 | 0.08 | 0.50 |
| The book opened at 21 bp a leg (what the code charged) | 0.03 | 0.36 | 0.09 |

So as charged, this read could almost not pass even if the gap were at its historical level, and it failed one time in three. **The
FAIL is weak evidence about the gap.** What does speak is the level.

## The level
- R519's reported book, rebuilt on the same seen data to 2026-09-30: funding 1.65 bp a day, net 1.23 at 7 bp a leg; 1.87 in 2023, 1.42
  in 2024, 0.69 in 2025, 1.18 in 2026. **At its historical level the pair pays about what cash pays, before the risk of losing a
  venue.** The 30 forward days are below that.
- Only leverage could lift it above cash, and SLOT2 (`docs/reviews/open_questions.md`) sets 1x as the safe level for now.

## What this changes
- **Money:** nothing. No stake was planned on Deribit, and stake 1 stays Kraken + Hyperliquid.
- **R520 goes on** at no cost. Its 90-day look carries the same opening charge, spread over 90 days (0.23 bp a day).
- **Any fast read still to be designed** charges the opening and the default penalties in its power simulation (L125).

## What could invalidate this
- Thirty days of one funding regime, 20 pairs that share the Hyperliquid leg.
- The re-calibration uses seen data and adds the opening as one number on day 1; it says what the rule could do, not what the gap is.
- The average of the later legs may not be the cost of the opening ones: the coins differ.

## Forecast
F013 (2026-11-24), "R521 passes at its read", P 0.30: resolved no (F554).
