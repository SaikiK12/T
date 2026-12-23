# PREREG: x_timing_v1, do observable state variables time the Kraken-long / Hyperliquid-short carry?

Freeze with `lab.prereg.freeze()` before running anything. After that this file is never edited.

- **Registry id:** R810
- **Owner (single writer):** Kiro unit TIMING, branch `kiro/w6-timing`
- **Date registered (UTC):** 2026-12-23

Method rows: M1230 (T1), M1231 (T2), M1238 (T3); M1234 and M1237 get a power read and a monitor specification only.
Gate-0 screen on seen data (rows before 2026-10-01). No reserved sample is read in this lane, pass or fail.

## Question
The wave-5 synthesis (`docs/reviews/campaign_state_20261222.md`, `docs/reviews/dynamic_strategy_20261222.md`) keeps
the trading rule static and puts the dynamics in a gauge that scales exposure or shifts the allocator's prior. Does
any of three gauges predict the carry of the Kraken-long / Hyperliquid-short design-gap book (CARRY_KHL) on seen data?
- **T1, M1230, Hyperliquid below-floor share:** a coin's share of HL hours paid below the 0.01%/8h floor in month m
  predicts the change of its Kraken/HL gap from month m to m+1 (the card's falsifier), predicted sign negative
  (more below-floor hours, then compression).
- **T2, M1231, cocarry:** abnormal comovement of the held coins' gaps at the end of month m predicts a lower carry in
  month m+1 (Lou-Polk comomentum), predicted sign negative.
- **T3, M1238, volatility-managed carry:** scaling the book by inverse past realized variance, with the scaling
  constant fitted in real time (Cederburg, O'Doherty, Wang and Yan 2020), earns more than the static book at 2x
  costs. Expected NULL.

## What is already known (built on, not re-tested)
- R630 `x_dynscreen_v1` (`docs/reviews/dynscreen_20261223.md`): BOCPD exit, adaptive conformal hold, discounted
  Thompson and the 60-day slow selection are all NULL0 against R275's static rule at 2x. Its runner
  (`scripts/run_x_dynscreen.py`) is reused here for the universe, gaps and the v3 engine. Its K4 read of R275 on
  kraken+hyperliquid (both directions, 2026-03-17..09-29) held 67 Kraken-long and 64 HL-long trades, so R275 on the
  pair is not the design-gap book; this lane restricts entries to Kraken-long / HL-short (below).
- POSTSTRESS R861 (post-stress entry NULL), EDGESURVIVAL (the hazard exit never fires), R565 Kalman band, R233
  regimes, R600 weekly selection: not repeated.
- ATLAS-E (`docs/reviews/method_atlas_econ_20261222.md`, `scripts/atlas_econ_checks.py`): HL main-dex below-floor share
  17% (2024), 41% (2025), 47% (2026-01..09). M1231 MDE 0.39 sd on 41 months; M1234 MDE 0.61 sd; M1237 too few unwinds.
- `scripts/run_x_dynscreen.py` `read_rows` loads a whole parquet file and then drops rows at or after 2026-10-01. This
  lane reads with a pyarrow filter `t < 2026-10-01` at read time instead (same rows, no reserved row loaded).

## Universe
- **KHL:** the 203 keys of `experiments/carry_band_v1/symbols.csv` (R565's) that map to both a Kraken contract and a
  Hyperliquid main-dex contract (`asset == key`, HL rows with empty `dex`): 108 coins. Kraken funding starts
  2025-12-17 in the pool (107 coins in 2026-01..08, 108 in 2026-09).
- **G10 (decision sample of T2 and T3, power below):** R630's ten pairs and its published R275 books
  (`experiments/x_dynscreen_v1/results/daily.csv.gz` columns `R275_*`, `trades.csv.gz` rows with book R275), 2021-03 to
  2026-09, 66 months. G10 gaps for T2 come from `scripts/run_x_dynscreen.py` `load_universe` + `gaps` on the same
  pairs, with the filtered reader.

## Data
- `data/allvenue_funding` (provenance `docs/provenance/allvenue_funding.json`): `kraken` and `hyperliquid` (and the
  G10 venues for T2's gaps) `bars/` and `funding/` parquet files, read with `filters=[("t", "<", 1790812800000)]`.
  Hyperliquid hourly settlements for T1 use `rate_per_hour` on rows with `interval_h == 1`, from each coin's first row.
- Cash: `experiments/a_wfcarry_v1/inputs/tbill_dtb3_20261221.csv` via `lab.vault_nav.tbill_daily_series` (as R630).
- Nothing is fetched. Inputs and row counts are listed in `results/inputs.csv` (no row at or after 2026-10-01).

## The static book (CARRY_KHL)
`lab.xfund_v3.Book(vset=[kraken, hyperliquid], lookback 14, threshold 0.05, slots K = 20)` (R275's rule: enter when the
14-day mean gap of the pair's widest direction is at least 5%/yr, exit when the held direction's 14-day mean falls under
2.5%/yr, v3 forced exits), with entries restricted to Kraken long / HL short (a candidate whose long leg is HL is
skipped). Start d0 = `window_start(u, vset, 14)`; replay to 2026-09-30. Costs c = 7, 14, 21 bp per leg per side
(1x/2x/3x; 2x = 14 bp is close to R510's measured 18 bp Kraken and 7.6 bp HL per leg-side). Daily net =
(gross - c x legs) / (2K) (`lab.xfund_v3.net`): bp a day per unit of leg notional, capital = 2K unit legs (1x).

## Feature lineage and point-in-time availability
| Feature / formula | Parent fields | Provider, units | Window and close rule | Available by decision time? | Vintage | Missing rule |
|---|---|---|---|---|---|---|
| y[d,c]: KHL gap (HL minus Kraken funding), bp/day | funding of both venues | allvenue_funding, fraction per settlement | settlements in (d-1, d] (`dyn.gaps`) | yes, at day d 00:00 | pool fetch 2026-12; point-in-time rows | NaN unless both venues settled that day |
| s[c,m]: HL below-floor share | HL `rate_per_hour`, `interval_h` | allvenue_funding, fraction per hour | hours of calendar month m; below = rate < 1.25e-5 - 1e-12 (`classify_hl_hours`) | yes, at the end of month m | as above | NaN under 600 hourly settlements in m |
| gap[c,m]: monthly mean gap | y | derived | days of month m | yes, end of m | inherits y | NaN under 20 observed days |
| cocarry[d]: mean pairwise correlation of held coins' signed gaps | y, held set | derived | days d-29..d; held set after day d's entries | yes | inherits y | NaN under 5 held coins with 20 observed days; a pair needs 15 joint days |
| RV[m]: book variance | the static book's daily gross / (2K) | derived | days of month m, ddof 1 | yes, end of m | inherits book | NaN under 15 days |
| w[m+1]: managed weight | RV, the book's daily gross | derived | real-time constant from days through the end of m | yes | inherits book | 1 until defined |
| z: expanding standardization | the gauge | derived | all gauge values to and including the decision point | yes | | NaN under 20 values |
The KHL coin list is R565's (current-survivor vintage of R525's keys, delisted contracts included where the pool holds
them). No missing value is filled with zero except as the engine already does for funding sums.

## Gauges and outcomes (closed list)
- **T1 (M1230), panel, decides on KHL.** For coin c and month m in 2026-01..2026-08: z1[c,m] = (s[c,m] - mean) / sd of
  all coin-month shares s of the 108 coins in months <= m (HL history from 2023-05; pooled expanding window). Outcome
  dgap[c,m+1] = gap[c,m+1] - gap[c,m]. OLS of dgap on z1 and gap[c,m] with month fixed effects; standard errors
  clustered by the outcome month (all coins share its calendar days: day clustering of a monthly outcome), CR1; p
  two-sided from Student t with G - 1 degrees of freedom (G months). Predicted sign negative. A constant cost per coin
  shifts the carry level and not the slope, so the per-coin next-month carry at 1x/2x/3x has the same slope when
  gap[c,m] is controlled; its level is reported.
- **T2 (M1231), time series, decides on G10.** cocarry per pair and day from that pair's gaps signed by the held
  direction of R630's R275 book (`trades.csv.gz`, positions open on day d), averaged over the G10 pairs with a value;
  z2 = expanding standardization of the daily G10 cocarry; x[m] = z2 on the last day of month m with a value. Outcome
  y[m+1] = the mean over days of month m+1 of the G10 mean R275 2x net (R630's `R275_net_2x`, mean over pairs
  present). OLS of y on x, HC1 se, p two-sided from t with n - 2 df. Predicted sign negative. The KHL version (the
  static book's held coins and its 2x net) is reported with the same statistic.
- **T3 (M1238), book difference, decides on G10.** Per book (each G10 pair's R275 book from R630's daily file, and
  the KHL static book): r[d] = gross[d] / (2K); RV[m] per month; real-time constant c[m] = sd(r[d], d <= end of m) /
  sd(r[d] / RV[month(d) - 1], d <= end of m with RV of the previous month defined), defined once 40 such days exist;
  w[m+1] = min(c[m] / RV[m], 2) (2x leverage cap), w = 1 while undefined. Managed net_k[d] = w[d] net_k[d] -
  c_k |w[d] - w[d-1]| x 2 x held[d-1] / (2K) (resizing the open legs on the first day of a month). D_k[d] = managed
  minus static; G10: mean over the pairs present on day d. Read over the days on which any pair has w defined: mean
  and t clustered by calendar month (`lab.events.clustered_t`), p two-sided from t with G - 1 df. Decision at 2x;
  1x and 3x reported. No ex-post combination of managed and static returns. The KHL version is reported.
- **Allocator forms (descriptive, step 5 of the brief).** For each gauge on the KHL static book, daily: M1230 the
  below-floor share of the held coins' HL hours in (d - 30 days, d]; M1231 the KHL cocarry; M1238 log of the book's
  30-day realized variance of r; each z-scored by expanding window. F[d] = mean of the book's net_k over days
  d+1..d+30. OLS slope of F on z (bp/day per one sd of the gauge) with Newey-West se (Bartlett, 30 lags), at 1x/2x/3x.
  These are the prior shifts `lab/allocator.py` could take; they decide nothing.

## Splits and cost
All seen data: KHL 2025-12-31..2026-09-30 (9 months), G10 R630's days. Costs 1x/2x/3x as above; decisions at 2x.
Hurdles reported: the bill over the same days and the stake's bar 1.52 bp/day.

## Gates
- Holm over the three primary two-sided p-values (T1, T2, T3) at family alpha 0.05.
- **PASS0 for a gauge:** Holm rejects its null **and** its estimate has the predicted sign **and** |t| >= 2.0, and for
  T2 and T3 the KHL estimate has the same sign; for T3 the managed book's own 2x net also beats the bill on G10 and on
  KHL. Else NULL0; REVERSED is noted when Holm rejects with the wrong sign.
- A PASS0 opens no reserved read: the review proposes a forward lane (power at its read date) and this unit freezes it
  in `experiments/x_timing_fwd/` only if its power is at least 0.8 by its read date.

## Null
Zero slope (T1, T2) and zero managed-minus-static difference (T3), read with the clustered t; no resampled null.

## Multiplicity
Trials for R810: 9 (T1, T2, T3; reported T1 without the gap control, T2 on KHL, T3 on KHL; three allocator slopes).
Program trials so far 9,786,598 (`registry.program_trials`, 2026-12-23). Gate 0 is a screen on spent data.

## Power (before the freeze; `lab.power.mde`, two-sided, standardized units; no gauge or outcome statistic computed)
- **T1:** at most 856 coin-months (107 coins x 8 months), G = 8 clusters (t, 7 df). MDE of the standardized slope
  0.11 sd (design effect 1), 0.155 (deff 2), 0.22 (deff 4) at alpha 0.05; 0.14 / 0.19 / 0.27 at Holm's first step
  (0.0167). Decidable for a moderate effect.
- **T2:** G10 64 monthly pairs (x, y): MDE 0.36 sd (alpha 0.05), 0.41 (0.0167). On KHL alone 8 months: 1.16 sd /
  1.46 sd, undecidable, which is why T2 decides on G10.
- **T3:** R630's published KHL R275 2x net had a monthly sd of 2.08 bp/day over 7 months; with D's monthly sd between
  0.5 and 1.0 times that, the KHL MDE is 1.3 to 2.6 bp/day (7 managed months, alpha 0.05): undecidable for a realistic
  effect. R630's G10 R275 mean book had a monthly sd of 2.39 bp/day over 66 months; with D's sd at 0.5 times that, the
  G10 MDE is about 0.43 bp/day against R275's own 1.38 bp/day.
- **M1234 and M1237:** a monthly predictor shared by all coins has 8 KHL months (MDE 1.16 sd); 17 months by
  2027-06-30 (MDE 0.72 sd, power 0.30 at 0.39 sd), 23 by 2027-12 (0.61 sd); 0.8 power at 0.39 sd needs 52 months.
  ATLAS-E found no stress day in the KHL window. Both stay monitor specifications; no statistic of them is computed.

## Forecast (outside view, written before the freeze; `registry/forecasts.csv` F430-F432)
- **T1 M1230, P(PASS0) = 0.15.** The mechanism is direct (below-floor hours are hours when the HL leg pays less), but
  the gap of a coin whose HL leg sits below the floor is already low, so mean reversion pushes dgap up and against the
  prediction; the gap control removes part of that, and 8 months give few independent cross-sections.
- **T2 M1231, P(PASS0) = 0.05.** Comomentum predicts in equities over decades; here funding comovement is mostly the
  common market funding level, and G10's carry history mixes venues and regimes.
- **T3 M1238, P(PASS0) = 0.05.** Cederburg et al. find real-time volatility management does not beat the original in
  most of 103 strategies; the carry book's variance is mostly basis noise unrelated to its mean, and resizing pays costs.

## Evidence lineage and admission (future lanes only)
Canonical method ids M1230, M1231, M1238 (tested), M1234, M1237 (monitor). Parent rounds R275, R565, R630. Samples
already seen: all days used here. Current `docs/GATES.md` SHA-256 is recorded by the runner. Gate 0 meets none of the
gate-1 requirements (no fresh sample).

## Stop rules
- The runner (`scripts/run_x_timing.py`, written after this freeze, tested on synthetic data only) calls
  `lab.prereg.verify()` first, refuses a second run (`results/.read_started`) and records its own sha256 in
  `results/decision.json`. One run; a crash before any statistic is printed may be fixed and rerun, listed in FINDINGS.
- After the run: no new gauges, windows, caps, costs or samples. A NULL0 closes these gauges at these definitions on
  seen data; tuned variants need a fresh sample.
