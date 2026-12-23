# R810 x_timing_v1: no gauge times the carry; cocarry and volatility management are REVERSED on G10

Run once on 2026-12-23, 03:00:42 to 03:01:03 UTC (`results/`), after the freeze (commit 0fa804669, PREREG sha256
79a0100c) and the runner commit 9e0a16009 (runner sha256 893ad0fb in `decision.json`). 1,982 input files, last row
used 2026-09-30 23:00 UTC; every read went through a pyarrow filter `t < 2026-10-01` (`results/inputs.csv`). No crash,
no rerun. Forecasts F430-F432 (T1 0.15, T2 0.05, T3 0.05): none passed, so all three resolve 0 (F433-F435).

## The static book (CARRY_KHL, Kraken long / HL short, R275's rule, K 20)
2025-12-31 to 2026-09-29 (273 days), 108 coins with both venues, 137 trades, all Kraken-long, 20.0 pairs held on
average (the book is always full), 2.0 legs a day. Own net 2.40 / 2.05 / 1.70 bp/day at 1x/2x/3x against a bill of
1.03 (stake's bar 1.52). The 2x net falls through the year: 2.67 (January), 2.31 (March), 3.81 (June), 0.83 (August),
0.51 (September).

**Direction matters more than any gauge (descriptive, post hoc).** On the days R630 also read (2026-03-17..09-29),
this one-direction book earns 1.84 bp/day at 2x; R630's R275 on the same pair, both directions (67 Kraken-long and 64
HL-long trades), earns 4.41. More than half of that pair's carry came from coins where Kraken's funding sat above
Hyperliquid's (HL long, Kraken short), outside the design gap.

## Gate 0 (Holm over T1, T2, T3; family alpha 0.05)
| Test | Sample | Estimate | t (df) | p | Holm p | Verdict |
|---|---|---:|---:|---:|---:|---|
| **T1 M1230** below-floor share -> next-month gap change | KHL panel, 853 coin-months, 107 coins, 8 months | −0.28 bp/day per sd (se 0.80) | −0.35 (7) | 0.74 | 0.74 | NULL0 |
| **T2 M1231** cocarry -> next-month carry | G10, 65 months (2021-04..2026-08) | **+1.13** bp/day per sd (se 0.37) | +3.04 (63) | 0.0035 | 0.0069 | NULL0, **REVERSED** |
| **T3 M1238** managed minus static at 2x | G10, 1,917 days, 63 months (2021-07..) | **−0.72** bp/day | −3.49 (62) | 0.0009 | 0.0026 | NULL0, **REVERSED** |

Reported with the primaries (decide nothing):
- T1 without the gap control: −0.41 (t −0.42). The gap control's coefficient is −0.69: a coin's gap gives back about
  70% of its level the next month. Per-coin next-month carry, mean gap minus a round trip over 30 days: −0.18 / −1.12
  / −2.05 bp/day at 1x/2x/3x (the slope is the same at every cost). Mean below-floor share of the panel coins by month:
  0.37 (Jan), 0.53 (Feb), 0.51 (Mar), 0.39, 0.30, 0.41, 0.30, 0.25 (Aug).
- T2 on KHL: +0.23 per sd (t 0.47, 8 months), the same wrong sign; mean cocarry 0.03 on KHL against 0.13 on G10.
- T3 at 1x / 3x on G10: −0.58 (t −2.68) / −0.87 (t −4.32). Own net at 2x: managed 0.64, static 1.36, bill 1.01.
  Weights: mean 1.07, at the 2x cap on 28.5% of pair-days.
- T3 on KHL (182 days, 6 months, from 2026-04-01): +0.57 / +0.25 / −0.06 bp/day at 1x/2x/3x (t 0.84 / 0.42 / −0.12);
  managed 2x net 2.13 against static 1.88 and bill 1.04; weights mean 1.29, never at the cap.

## What the gauges did
- **T1 (M1230).** The standardized slope is −0.013 sd of the within-month gap change (sd 21.6 bp/day), with a 95%
  interval of about −0.10 to +0.07 sd (t with 7 df): effects above the 0.11-0.27 sd MDE are ruled out, so this is a
  clean null, not an underpowered one. The below-floor share is already in the gap (the HL leg pays less in those hours);
  it does not add news about next month's change once the gap's own mean reversion is counted.
- **T2 (M1231).** High comovement of the held coins' signed gaps comes before **more** carry, not less. Post hoc
  (`results/posthoc.json`): with last month's carry as a control the slope is +0.82 (t 2.22); without 2021 it is +1.39
  (t 1.94, 56 months). Comovement here marks a common, market-wide funding driver (leverage demand across coins), which
  persists; low comovement marks coin-specific spikes, which revert within days (EDGESURVIVAL's 5-7 day episodes). No
  Lou-Polk crowding signature is visible in this carry.
- **T3 (M1238).** Inverse-variance scaling loses −0.61 bp/day on timing and −0.19 on resizing costs (post hoc, days
  with a weight). The reason is the mechanism Moreira-Muir rely on running the other way: a pair's next-month net rises
  with its realized variance (+0.55 bp/day per log unit of variance, pair-demeaned, t 3.19 month-clustered, 496
  pair-months). Carry pays most in turbulent months, so scaling down in them cuts the payment. This matches Cederburg et
  al.'s real-time result (no gain) and goes further: a cost here.

## Allocator form (descriptive, KHL book, next-30-day net per one sd of the gauge, Newey-West 30 lags)
| Gauge | n days | 1x | 2x | 3x |
|---|---:|---:|---:|---:|
| M1230 below-floor share of held coins (30 d) | 224 | +0.13 (se 0.24) | +0.17 (se 0.25) | +0.22 (se 0.27) |
| M1231 cocarry (30 d) | 218 | −0.16 (se 0.20) | −0.16 (se 0.21) | −0.15 (se 0.23) |
| M1238 log realized variance (30 d) | 205 | +0.16 (se 0.23) | +0.19 (se 0.25) | +0.21 (se 0.27) |
None is distinguishable from zero (|t| < 0.9); the prior shift `lab/allocator.py` should take from these gauges is 0.

## M1234 and M1237: monitor specifications only (power in the PREREG; no statistic computed)
- **M1234** (gap after BTC rallies): one predictor shared by all coins, so the unit of evidence is the month: 8 KHL
  months give an MDE of 1.16 sd; 17 months by 2027-06-30 give 0.72 sd (power 0.30 at ATLAS-E's 0.39 sd); 0.8 power at
  0.39 sd needs 52 months. Monitor: on the first day of each month, record BTC's 60-day log return (Kraken PF_XBTUSD
  daily mark) and the KHL book's next-month 2x net; read once 52 months exist, or earlier only if the owner accepts an
  MDE of 0.6 sd.
- **M1237** (funding-liquidity stress index): no stress day in the KHL window, so no unwind to predict. Monitor: daily
  cross-venue funding dispersion of the KHL coins, Deribit DVOL, Aave USDC borrow rate; z-score each by expanding window;
  log the days the mean z exceeds 2 and the book's next-7-day net; a test needs at least 10 such episodes.

## Checks
- `tests/test_x_timing.py` (16 tests): OLS HC1 by hand (slope 0.8, se sqrt(0.0648)), CR1 with singleton clusters equals
  HC1, Newey-West lag 0 equals HC0, Holm by hand, t p-value, expanding z by hand, the 30-day forward mean, the floor rule
  at the boundary (1.25e-5 is not below), mean pairwise correlation and its sign flip, cocarry and weights unchanged
  when the future is replaced, a managed weight capped at 2 with the resizing cost by hand (14 bp x 1 x 2 legs x 10
  pairs / 40 = 7 bp of capital at 2x), the real-time constant against its formula, the book's Kraken-only entries
  against R275's two directions, and the reader dropping rows at and after 2026-10-01 inside pyarrow.
- G10's static books are R630's published rows (`experiments/x_dynscreen_v1/results/`), which R630 checked against
  R565's published book (daily correlation 0.96-0.99 on nine of ten pairs). The KHL book is new; its two-direction
  sibling (R630's K4) is the second source for the period they share, and the direction split above is the difference.
- Not checked: the KHL gaps against Kraken's or Hyperliquid's own published funding pages (the pool's provenance is
  the source); the below-floor rule against HL's docs beyond ATLAS-E's check.

## Implementation notes (decided before the run)
- Months: an hourly HL settlement belongs to its timestamp's month; a daily gap y[d] (settlements in (d-1, d]) belongs
  to the month of day d-1; a book row d (interval d to d+1) to the month of day d. The T2 gauge for month m is read on
  the last calendar day of m (the PREREG's wording), one day earlier than the information allows.
- T3: on G10, pairs without a defined weight count as zero difference in the daily mean over pairs present (the
  PREREG's literal rule); post hoc, the split above uses only days with a weight.
- R630's runner (`scripts/run_x_dynscreen.py` `read_rows`) loads a whole file and drops rows at and after 2026-10-01
  afterwards; this lane replaces that reader with a pyarrow filter (same rows used, none loaded beyond the cut).

## What this closes and what it does not
- **Closed at gate 0:** M1230 at this definition (monthly share, next-month gap change); M1231 as a crowding warning
  (the sign is the opposite); M1238 as a real-time inverse-variance scaler on R275 books.
- **Not closed:** cocarry as a positive prior shift (REVERSED here, on G10 and in-sample: a forward read on KHL would
  have to confirm a sign nobody predicted); variance as a positive scaler (the mechanism regression suggests it, but it
  was not a pre-registered rule); the two-direction KHL book, which the gauges were not run on.
- Multiplicity: 12 trials (9 pre-registered + 3 post-hoc regressions) against 9,786,598 program trials. T2's and T3's
  reversals clear Holm within the lane; neither would clear a program-wide bar.
