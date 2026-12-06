# FINDINGS: oracle_echo_v1 (R547). No Sunday xyz/OKX gap worth trading: NULL

**Verdict: NULL by the frozen mechanism screen.** On 84 name-weekends (21 weekends, four names), the Sunday 19:00
New York gap between trade.xyz's hourly close and OKX's X-Perp mark had a median absolute size of **4.76 bp**. By
Monday 10:00 it narrowed by a median **0.16 bp**, and only **50%** of name-weekends narrowed at all. The screen
required median |gap| >= 20 bp, positive median convergence and at least 60% narrowing. All three failed.

- **Registry:** R547, 0 trials (mechanism measurement). Method M571.
- **Frozen:** PREREG.md sha256 `6b682b31caa8bcb638248e2e1dcb15641a4eb423ae7871eefffcdff5a5edd6b5`;
  the runner verified all 26 frozen inputs and all 20 files in the OKX manifest before and after the read.
- **Window:** 2026-06-09 .. 2026-11-30. 2026-12-01 .. 04 were already inspected and excluded.
- **Data:** OKX 1H index and X-Perp mark candles; xyz 1H candles; current index-component snapshots. No historical
  weights, funding, costs, P&L or trading rule. The component weights are a 2026-12-04 snapshot only.

## Results

| Name | Name-weekends | Median |Gap_E| (bp) | Median convergence to Mon 10:00 (bp) | Fraction narrowing |
|---|---:|---:|---:|---:|
| AAPL | 21 | 3.84 | -1.78 | 43% |
| NVDA | 21 | 6.70 | +0.44 | 62% |
| TSLA | 21 | 6.96 | +3.29 | 62% |
| AMZN | 21 | 3.43 | -2.17 | 33% |
| **Pooled** | **84** | **4.76** | **+0.16** | **50%** |

The W diagnostics show why: OKX's index and mark generally move with xyz over the weekend. The relationship is not
a large, reliable displacement that must converge. NVDA and TSLA lean positive, AAPL and AMZN lean negative, and
the pooled result is a coin flip with a median gap far below any plausible two-venue cost.

## What this means

- **The tradable-proxy premise fails.** Whatever the index formula says, the tradable OKX mark and the xyz price are
  already close on Sunday evening. There is no 20 bp-plus gap to harvest in this sample.
- **This does not test the index formula.** Current component weights (Hyperliquid 0.15, Binance 0.25, Bybit 0.05,
  OKX 0.05, four vendor feeds 0.50) are a 2026-12-04 snapshot. Historical live/stale component sets are unknown.
  The measurement says the *prices* did not diverge enough; it does not say why.
- **No trading lane is earned.** A forward component recorder is not justified by this result. Reopening the idea
  needs a new mechanism and a new id, not a different threshold on these same rows.

## Limits

- Hourly closes and R462's three-hour price rule; no executable book walks, funding, fees, basis moving average,
  contract-unit conversion or opening-auction fills.
- Four large, liquid names. The result says nothing about thinner stock perps or other venues.
- The sample is 21 weekends; the null is a failure to find a tradable gap, not proof that no gap ever occurs.

## Reproduce

`python scripts/run_oracle_echo.py` (verifies the frozen PREREG and every input hash first).

## Erratum, 2026-12-06 (after the adversarial audit, `docs/reviews/room_20261204/audit_new_code.md`)

- **The headline numbers were recomputed from the frozen CSVs with independent code** (no import of `lab/` or
  `scripts/`) and match `results/summary.json` exactly: 21 weekends, 84 name-weekends, median |Gap_E| 4.7585 bp,
  median convergence 0.1565 bp, 50% narrowing, per-name figures identical. Every one of the 1,008 price lookups used
  the candle opening exactly one hour before its target (no look-ahead, no stale prices).
- **Correction to the "Frozen" bullet above.** It says the runner verified the inputs "before and after the read".
  It verified **once, before** the read (`scripts/run_oracle_echo.py`, one verification site). The PREREG repeats the
  same wording and is frozen, so the correction lives here. The runner is hash-pinned in the PREREG and was not edited.
- **Verification scope (audit L-01).** The frozen-input check hashes the repo's `data/` files while the run reads the
  directory given by the hidden `--data` flag. The published result used the default `data/oracle_echo/`, whose files
  were re-hashed today and still match all 26 frozen inputs and all 20 manifest files. The flaw affects what a future
  `--data` run could claim, not this result.
- **Cost sensitivity (1x/2x/3x).** Not applicable. This is a 0-trial mechanism measurement that computes no costs.
  The 4.76 bp median gap is below the lowest taker round trip the lab has measured on either venue, so any cost
  multiple would only lower it further.
- **Calendar note.** The runner's docstring calls 2026-12-24 a "Friday" early close. It is a Thursday. No weekend in
  the window is affected.
