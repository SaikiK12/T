# FINDINGS: rth_night_v1 (R548). No weeknight reversion after the RTH-only close: NULL

**Verdict: NULL by the frozen mechanism screen.** On 18 plain weeknights (2026-10-26 .. 2026-11-27), the 11
regular-hours-only xyz names did **not** revert after the 09:30 New York reopen. The treated fade lost a mean
**14.68 bp** per selected name-night; the 24/5 control fade lost **29.76 bp**. The treated-minus-control
differential was +16.23 bp, but its Newey-West t (lag 5) was only **0.59**, and the treated mean reversion was
negative, so the frozen screen's first condition failed.

- **Registry:** R548, 0 trials (mechanism measurement). Method M572.
- **Frozen:** PREREG.md sha256 `f0d162d8e183c617963eefcd4085c9029eae11ea68835f6e696de2e1f98b6938`;
  the runner verified all 182 frozen inputs and all 174 data-manifest files before the read.
- **Window:** 18 nights after the 2026-10-25 session-rule change, before any price statistic. 2026-11-30 .. 12-04
  were already inspected and excluded. Earnings 8-K name-nights on P or D were excluded.
- **Data:** xyz 1H candles and funding (funding hashed only), 76 controls and 11 treated names. No costs, P&L,
  spread, funding or trading rule.

## Results

| Group | Selected name-nights | Mean raw R (bp) | Mean reversion (bp) | Hit rate |
|---|---:|---:|---:|---:|
| RTH-only treated | 165 | -92.57 | **-14.68** | 50.30% |
| 24/5 controls | 1,057 | -114.67 | **-29.76** | 48.91% |

- **Differential:** +16.23 bp/night, SD 118.86, NW t 0.59 (18 nights).
- **Chronological halves:** first -9.26 bp, second +41.72 bp. The sign is not stable across the sample.
- **Mechanism screen:** treated mean reversion > 0 **fails**; differential > 0 passes; treated hit rate >
  control passes. Outcome NULL.

## What this means

- **There is no weeknight fade to trade.** Both groups continue in the direction of the overnight relative move
  after the reopen rather than reverting. The treated names are merely less negative than the controls, which is
  not a reversion mechanism and is far too weak to separate from noise.
- **The control is informative.** A generic 24/5 overnight-relative fade also loses, so the reopen continuation is
  not specific to the internal-oracle names. This matches the red-team warning that the control can reverse the
  hypothesis's sign: the internal oracle may be missing information, not just adding noise.
- **No trading lane is earned.** A cost model would only make the negative reversion worse. Any future version
  needs a new id and a different mechanism, not a new threshold on these rows.

## Limits

- 18 nights and 1,222 selected name-nights, but only 18 independent nightly differentials; power is low.
- Hourly candles, R462 price rule, no executable book walks or opening-auction fills.
- Earnings exclusions use the frozen events file, whose latest filing date is 2026-11-10; later filings are not
  represented.
- The 11 names were chosen by the venue for regular-hours-only pricing; they are not a random sample.

## Reproduce

`python scripts/run_rth_night.py` (verifies the frozen PREREG and every input hash first).

## Erratum, 2026-12-06 (after the adversarial audit, `docs/reviews/room_20261204/audit_new_code.md`)

- **The headline numbers were recomputed from the frozen CSVs with independent code** and match `results/summary.json`
  to 1e-14: 18 nights, 165 treated and 1,057 control name-nights, mean reversion -14.682 / -29.759 bp, differential
  +16.2335 bp, Newey-West t 0.5943.
- **The explanation of the +16.23 bp differential above is wrong.** I wrote that the treated names are "merely less
  negative than the controls". The audit found that `R` is the raw 09:00-11:00 move while `relW` is demeaned by the
  control median, so `reversion = side * R` carries (side imbalance) x (common morning move). The treated selection is
  imbalanced (91 short / 74 long) and the control selection is balanced (535 / 522). Subtracting each night's
  control-median morning move from `R`, the differential is **+0.81 bp (iid t 0.03)**. The differential is a
  common-factor artifact, not a treated-name effect. The NULL verdict stands, and it is now stronger: after market
  adjustment there is nothing left to explain.
- **The earnings exclusion covers only half the window.** `experiments/earnperp_v1/events.csv` ends 2026-11-10, so the
  9 nights with D after 2026-11-10 had no earnings exclusion at all. The header bullet above says earnings name-nights
  were excluded without that caveat. A sensitivity check that drops the 7 tickers with a late-November 2025
  earnings 8-K on those nights gives differential +16.12 bp, NW t 0.76. The verdict does not change.
- **Newey-West t.** The lag-5 window runs over night order, as the frozen PREREG specifies. Re-aligned to calendar
  days it is 0.41 (0.59 in night order). Neither is near 2.
- **Verification scope (audit L-01).** As for R547, the published result used the default `data/rth_night/`, which was
  re-hashed today and matches all 182 frozen inputs and all 174 manifest files.
- **Cost sensitivity (1x/2x/3x).** Not applicable: no costs are computed, and the raw fade is negative before costs.
- **Selftest limits.** The selftest does not pin the 50 bp boundary, the lag, the half split or zero-R hits (audit
  L-08). The frozen runner was not edited. A repeat lane must add those fixtures first.
