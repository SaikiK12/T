# PREREG: x_thinbook_v1. Thin-coin Kraken funding rebuilt from public order events; were the gaps there out of time?

Freeze with `lab.prereg.freeze()` after the calibration (fit days only) and power steps, before any validation-day
statistic, any out-of-time request and any carry or out-of-time gap statistic. Never edited afterwards; a changed
idea is a new lane.

- **Registry id:** R927
- **Owner (single writer):** the THINBOOK unit (Kiro, wave 12), branch `kiro/w12-thinbook`.
- **Date registered (UTC):** 2026-12-23
- **Methods:** M1318 (order-event rebuild of Kraken's impact-mid premium and hourly rate, with the frozen gate),
  M1319 (out-of-time persistent-gap test T1), M1320 (label T2: R275-direction gross carry and sign persistence of D).
- **Forecasts:** F942-F945 written to `registry/forecasts.csv` in the freeze commit. Lane family `carry`.
- **Paper only:** public data; nothing here places an order or touches keys.

## Why
CARRY_KHL's paying half sits in thin Kraken coins (R508: 97% of the return from coins under $100k a day). R920
(`experiments/x_krakenhist_v1/FINDINGS.md`) and R925 (`experiments/x_thinhist_v1/FINDINGS.md`) could not rebuild
thin-coin funding from free candles (R925 validation daily corr -0.075). Kraken's rate is the trimmed mean of 60
minutely premiums of the impact mid over the real-time index, divided by n (24 before 2026-06-02). On a thin book the
impact mid needs the book. Kraken's public history API serves order events for 2024-2025 with bounded since/before.

**Question.** Rebuilt from order events, does thin-coin funding match the published rates? If so, did thin coins carry
large persistent Kraken-minus-Hyperliquid gaps out of time (2024-2025)?

## Step 1: static facts (read live, sha256 in `data/thin_book_20261223/fetch_log.jsonl` and below)
- Spec text (captures in `data/kraken_hist_20261223/docs`, R920's, read-only): "Premium values calculated from
  minutely perpetual contract prices (60 observations) using an Impact Mid are recorded versus the Real Time Platform
  Ticker. The Impact Mid is the median of the average entry price market-selling x value of contracts and
  market-buying x value of contracts ... The Average Premium is calculated as the average of the mid 30 values".
  "For current contract-specific Impact Mid values see our API's Instruments Endpoint."
- **Impact size is published** per contract as `impactMidSize` (base units) in
  `https://futures.kraken.com/derivatives/api/v3/instruments`. Captures held in `data/thin_book_20261223/docs`: live
  (2026-12-23T17:04Z, sha256 b39ff1af...) and Wayback 2024-02-09, 2024-03-15, 2024-06-13, 2025-07-10, 2025-10-09,
  2026-04-30, 2026-05-08. Every capture to 2026-05-08 reads fundingRateCoefficient 24 and maxRelativeFundingRate
  0.0025; the live one reads 8 and 0.005 (R920's regime change, confirmed by the venue's own field). Sizes change
  often (PF_SANDUSD 330 -> 11,250 -> 30,000 -> 63,000 SAND). Rule: the latest capture at or before the window, else the
  earliest after (`scripts/run_x_thinbook.py impact_size`).

## Step 2: calibration (seen data, fit days only; `scripts/run_x_thinbook.py calib` -> `calibration.json`)
- **Contracts** (`design.json`): CARRY_KHL contracts with a Kraken bar before 2025-06-01 and 2026-01..05 median daily
  Kraken USD volume under $250k (59 eligible); 10 at evenly spaced volume ranks. **Budget deviation:** the calibration
  fetch reached about 14 minutes of the ~30-minute request budget after 52 windows (0.2k-80k events per 90-minute
  window) and was stopped. The lane keeps the **6 thinnest of the 10**: PF_CATIUSD ($66/day), PF_RSRUSD ($3.0k),
  PF_BRETTUSD ($7.7k), PF_SANDUSD ($19.9k), PF_SNXUSD ($35.9k), PF_RUNEUSD ($60.5k; 2 of its 10 windows). All are
  under R508's $100k a day.
- **Days and hours:** day k = 2026-01-05 + 15k (k = 0..9), measured hour H at (5k + 12) mod 24 UTC; fit = even k,
  validation = odd k. Window [H - 30 min, H + 60 min) of order events (all pages, cap 80) plus the 1m `spot` index
  candles. Windows capped at 80 pages are excluded (RSR 2026-04-05, SAND 2026-03-06, both fit days).
- **Rebuild (`lab/thinbook.py`):** resting Post/Limit orders from OrderPlaced, OrderUpdated (new order; partial_fill
  sets the remaining quantity, full_fill removes), OrderCancelled; an OrderEditRejected reveals an order resting from
  before; a crossed top drops the staler order. At each minute start of hour H: impact mid = mean of the average
  sell and buy price of `mult x impactMidSize`; premium = impact mid / index open - 1; rate = clamp(trimmed mean of the
  minutely premiums (middle half) / 24, +-0.25%), compared with the published Kraken rate of panel hour H + 1 h (lag 0)
  or H + 2 h (lag 1). Panel rows filtered on `hour` and `settle_ms` < 2026-06-02.
- **Variants (126):** warm-up 10/20/30 min x measured minutes 20/30/60 x size multiplier 0 (plain mid), 0.5, 1, 2 x
  strict or partial fill x lag 0/1. **Rule (written in the script before the first run):** lowest fit-day MAE among
  variants with warm-up + measured minutes <= 50 (the out-of-time budget).
- **Fit-day result (23 windows, 5 coins + RUNE):** chosen **warm 20, measure 30, size 0.5 x impactMidSize, strict,
  lag 0**: corr -0.07, MAE 13.1 bp/day (published mean absolute deviation 11.3), ME +4.5, sign of D 0.74. Best of all
  variants by MAE: corr -0.14. The plain mid (size 0) has the best fit corr: 0.74 at panel hour H + 1 h (MAE 16.3),
  0.67 at H, 0.71 at H + 2 h (diagnostic, 15 cells).
- **Warm-up check (fit day 2026-02-04, BRETT and CATI, 12-hour warm-up fetched):** warm-ups of 10 min to 12 h give the
  same book (6 and 7 resting orders) and the same rate (BRETT +9.6 vs published -56.8 bp/day; CATI +13.7 vs -12.6).
  The miss is not a warm-up artifact: the public book's impact mid sits on the other side of the chart index from
  the premium the published rate implies.

## Frozen method and gate (T0)
- **Method (M1318):** the chosen variant above, unchanged.
- **T0 (decisive for the lane):** on validation windows of thin coin-days (trailing 30-day median Kraken USD volume,
  days d-30..d-1, < $250k), pooled: corr of rebuilt vs published rate (bp/day) >= 0.90 **and** sign of D (rebuilt
  minus HL vs published minus HL, HL's published rate at the same panel hour) right on >= 85%. Reported, not gating:
  the same metrics for the plain mid (size 0, measure 60) and size 1 partial (measure 60).
- **If T0 fails, the lane stops at T0:** no out-of-time request; FINDINGS says the paying half cannot be rebuilt from
  public order events either.

## Out-of-time sample (fetched only if T0 passes; every request ends before 2025-12-17)
- The 6 contracts; 3-week blocks starting 2024-01-08, 2024-08-19, 2025-03-31, 2025-11-10 (every 32 weeks; the last
  ends 2025-11-30), kept when the block starts at least 30 days after the contract's first Kraken bar: 19 coin-blocks.
- In each block: measured hours on days 0, 3, ..., 18, hour (5j + 12) mod 24 on the j-th (7 per block, 133 windows),
  window [H - 20 min, H + 30 min). Impact size from the capture rule. Stop at 15 minutes of requests; the read uses
  complete coin-blocks only. Read once.

## Tests
- **T1 (M1319):** D_j = (rate_K - rate_HL) x 24 x 1e4 bp/day at each sampled panel hour (Kraken rebuilt out of time,
  HL published, panel rows < 2025-12-17 on `hour` and `settle_ms`). Block statistic S = mean over end days 15 and 18
  of |mean of D over the samples in (e - 14, e]| (the trailing 14-day mean on the sampled design). Level L = mean of S
  over coin-blocks. Comparator: the same S on published Kraken minus HL at the same design's hours on the 2026 seen
  blocks (2025-12-17 + 21k, k = 0..6; 42 coin-blocks). **Pass:** L_oot >= 0.5 L_2026 and the 95% bootstrap CI of L_oot
  (resampling coin-blocks) lies above the sign-flip noise floor of L_oot (500 flips of the sampled D signs).
- **Power (`power.json`, 2026 published comparator, seen data):** L_2026 = 33.7 bp/day (95% CI 18.1-53.7), sign-flip
  floor 27.4 (97.5% 34.2), sd(S) 60.2; MDE80 of the out-of-time level over 19 coin-blocks 38.6 bp/day, above the pass
  bar 0.5 x L_2026 = 16.9 and of the same order as the floor. **T1 cannot decide on this budget: even if T0 passed it is
  reported as a label, not a decisive test.** The sampled design's level is mostly hourly noise on these coins.
- **T2 (M1320, label):** on the out-of-time blocks, R275-direction gross carry per sampled hour (the funding earned
  short the higher-rate leg, sign of the trailing mean D at the sample) and the share of consecutive samples where D
  keeps its sign; reported at 7/14/21 bp per leg as a statement of the cost bar only (no cost model is exact on
  sampled hours).

## Trials
Calibration 126 variants + 15 alignment cells + 30 warm-up cells (diagnostic) + T0 3 cells = 174; T1/T2 add their
cells only if run.

## Forecasts (written in the freeze commit)
- F942 (R927-T0): the frozen variant passes the gate on validation thin coin-days: p = 0.03.
- F943 (R927-T1): T0 passes and T1 passes by its rule: p = 0.01.
- F944 (R927-T0-sign): the sign-of-D criterion alone (>= 0.85) holds for the frozen variant on validation: p = 0.30.
- F945 (R927-T0-mid): the plain-mid sensitivity reaches validation corr >= 0.90: p = 0.10.

## Data rule
Rows before 2026-10-01 only. Calibration requests start at or after 2025-12-17 and end at or before 2026-06-02;
out-of-time requests end at or before 2025-12-17; both are checked at request time (`scripts/thinbook_fetch.py
bounds_ok`) and the 1m index pages refuse any candle at or after the bound. Raw pages gzipped, sha256 per page in
`data/thin_book_20261223/fetch_log.jsonl`, manifest `data/thin_book_20261223/manifest.json`, provenance
`docs/provenance/thin_book_20261223.json`. R920's and R925's code is used read-only.

## Frozen inputs (sha256)
- `lab/thinbook.py` b26bdcd2ba1b4c83779a5e092870cac429230a5fd56e95fcee4704ed7a6363cc
- `scripts/run_x_thinbook.py` 1a1810be44298755c60ac44f40fd55c17569a801ac24997c2f9b16d7b9b2d0ae
- `scripts/thinbook_fetch.py` bbbd7ffd3117a6e26212cbb8c50b52fad3de6498ceadd99747d7e4b6840c57d0
- `experiments/x_thinbook_v1/design.json` edce3f92a2bcf6278118c6507c625c4e7a3773b73759d65b77f062b368a52e76
- `experiments/x_thinbook_v1/calibration.json` 9278b573faac5f7e2a2b6b7977fa48dbef6aeaee33b10579594fc654a9688cf6
- `experiments/x_thinbook_v1/power.json` c867adc9eacfb886554b83daeabc7ce4cf934abc156f2b9c10b5b6c402e6e375
