# PREREG: x_sizing_v2, R871's account paths, netted tail and exact Kelly step on 297 priced days (no backfill)

Freeze with `lab.prereg.freeze()` before running anything. After that this file is never edited.

- **Registry id:** R928
- **Owner (single writer):** Kiro unit SIZING2, branch `kiro/w12-sizing2`
- **Date registered (UTC):** 2026-12-23

Lane family `carry`. One registry row (R928); T1-T3 are labels inside it. Forecasts F1000-F1002 are written in
`registry/forecasts.csv` in the freeze commit; F1003-F1005 are their resolve rows. Methods M1321 (priced account
paths without backfill), M1322 (Hyperliquid hourly path from 4h anchors). Gate 0 on seen data only: every venue row
used is before 2026-10-01 (research/discovery/radar/denylist.csv). No reserved sample, no order, no key.

## Why
R871 (`experiments/x_sizing_v1`) reindexed its hourly candles with `ffill().bfill()` (`scripts/run_x_sizing.py`
lines 128 and 131), and those candles (`data/tail_evt_20261222`) start on 2026-06-01. Its accounts did not move on
the 175 days 2025-12-08..2026-05-31, so its p99 excursions, liquidation rates, band transfers and the Kelly step's
jumps were fitted on 297 days of which 175 were artificial zeros (ALLOCATOR4, `docs/reviews/allocator_v4_20261223.md`).
This lane reruns the same questions on the same book with a price on every hour. R871's files are not edited.

## The book (unchanged from R871)
R275's rule on Kraken + Hyperliquid in both directions as committed by R508: `experiments/xfund_eea_v1/results/
daily.csv` and `trades.csv`, streamed and stopped at the first row on or after 2026-10-01: 297 days 2025-12-08..
2026-09-30, 204 trades entered. Daily return at leverage l and cost c per leg: r_t(l, c) = l (gross_t - c legs_t) / 40.
Costs 7 / 14 / 21 bp a leg (1x / 2x / 3x), 14 bp the primary.

## Prices (all hours, no backfill)
- **Kraken account: 1h mark closes** (Kraken liquidates on the mark). Candle starts up to 2025-12-16 23:00: KRAKENHIST's
  `data/kraken_hist_20261223/kraken_mark_1h` (92 contracts) and, for the 12 coins R508 holds on 2025-12-08..16 that it
  lacks (ACE, BIO, CAKE, GRASS, MORPHO, NOT, PEOPLE, PNUT, RSR, SAGA, SUPER, USUAL), this lane's
  `data/sizing2_candles_20261223/kraken_mark_1h` (Kraken charts v1, 12 requests, candle starts 2025-12-07 23:00..
  2025-12-16 23:00). From 2025-12-17 00:00: INDEXGAP's `data/index_gap_20261223/kraken_mark_1h`. THINHIST's trade
  candles (`data/thin_hist_20261223`) start at 2025-12-16 22:00, so they cannot price 2025-12-08..16; those 9 days
  are kept, priced by marks, and dropped in a sensitivity row (288 days from 2025-12-17). The seam between this lane's
  12 files and INDEXGAP is 0.0 bp at all 12 joins (`calibration.json`).
- **Hyperliquid account: trade closes** (Hyperliquid liquidates on its mark, which `candleSnapshot` does not serve;
  this lane uses trade candles and says so). From 2026-06-01 00:00: TAILEVT's 1h candles
  (`data/tail_evt_20261222/hl_1h`). Before that Hyperliquid serves no 1h candle: it keeps only the latest 5,000 candles
  per interval, and the 1h probe for 2025-12-07..09 returned `[]` (earliest 1h candle served on 2026-12-23: 2026-05-29
  09:00). This lane's `data/sizing2_candles_20261223/hl_4h` holds the 4h trade candles of the 46 coins held before
  2026-06-01 (one bounded request each, candle starts 2025-12-07 20:00..2026-05-31 20:00, all ending before
  2026-06-01). The 4h closes are anchors every 4 hours (00, 04, ..., 20 UTC), so each day's base close and 24:00 close,
  hence R, are exact.
- **Fill between anchors (M1322), fixed by the calibration below: "anchored".** Hyperliquid's hourly price = Kraken's
  hourly mark x the Hyperliquid/Kraken basis at the anchors, log-linear in time between anchors. After Hyperliquid's
  last candle of a coin (CHILLGUY's last 4h candle starts 2026-05-25 08:00, MEW's 2026-05-05 04:00, while R508 still
  holds them to 2026-05-26 and 2026-05-06),
  Kraken's mark times the last basis stands in (R871's stand-in rule). No other fill: a held coin with a missing close
  among the 25 closes of a day raises `PriceGap` (an error, never a zero).
- **Calibration (done before this freeze, on already-priced days only):** on the 121 days 2026-06-02..09-30, where
  Hyperliquid's 1h closes exist, the 1h closes were thinned to the 4h boundaries and refilled
  (`scripts/run_x_sizing_v2.py calib` -> `calibration.json`). Hyperliquid account p99 excursion: 1h 4.48%, anchored
  4.45% (log ratio -0.007, daily correlation of X 0.999), step (the 4h closes held flat) 3.90% (-0.140, 0.980). Model
  liquidations a year at 2x: 0.083 / 0.090 / 0.024. Rule fixed before the calibration ran: the fill with the smaller
  |log ratio| of p99; anchored is chosen. Kraken mark against R871's Kraken trade closes on the same days: p99 4.15%
  vs 3.78%, daily correlation of X 0.956, of R 0.987.
- Reads: Kraken JSON files hold no candle at or after 2026-10-01 (their provenance); the loader raises if one appears,
  it never loads and drops. Parquet reads use pyarrow filters `t < 1790812800000`. R508's CSV files are streamed and
  stop at the first row on or after 2026-10-01.

## Account paths (R871's method, copied into `scripts/run_x_sizing_v2.py`)
Each day each account holds +-1/20 of its gross notional in each open coin (Kraken long +1, Kraken short -1; the
Hyperliquid account the opposite). The intraday path is built from the 24 hourly closes after the previous 24:00 UTC
close; R = the 24:00 return, X = max(0, -min over the 24 closes). Counterfactual for contrast: the same coins and days
all Kraken-long / HL-short. Tails: R871's `cond_tail` (AR(1)-GARCH(1,1) QML per account, GPD above the 90th percentile
of the standardized excursions, unconditional `TailModel` if the GARCH fit fails); model liquidations a year = 365 x
mean daily exceedance probability at R871's centre-split distances (2x: Kraken 33.5%, HL 37.0%). Band rule: REBALANCE's
(re-centre below 0.6 of the centre distance, 1 USD a transfer), mm 5% / 16.67%, at 1, 1.5, 2 and 3x.

## T1 (decisive): the exact Kelly step's half-Kelly on 297 priced days
- R871's T3 unchanged: X_t = r_t(1, 14 bp) with its level set to R871's posterior 1.69 bp/day (primary, so that the
  only change against R871 is the priced account paths); left tail below the 10th percentile spliced with GPD draws
  (`TailModel` on -X, frac 0.10); per-side liquidation jumps with probability p_side(d_side(f)) a day from the
  per-account tails of the 297 priced days, loss 0.5 f (mm_side (1 + d_side) + 0.175%); f* = argmax of the mean of
  log(1 + f X - jumps) over f in [0, 3] (grid 0.01, Hyperliquid's 3x cap), 200,000 draws, seed 20261223.
- **Verdict.** **HOLD** if f*/2 >= 1.45, **LOWER** if f*/2 < 1.45. The 0.05 band below R871's 1.50 absorbs the draw
  noise at the cap: in the power scan below, with jump rates scaled down to 2-20% of the fitted ones, f* moves between
  2.99 and 3.00 from the few jump draws alone. R871's own label (CAP if f*/2 < 2, SUPPORT otherwise) is also reported.
- **What the owner's guide must do.** HOLD: `docs/guides/MODE_EMPLOI_CARRY.fr.md` (lines 54 and 115, half-Kelly 1.5x)
  keeps 1.5x. LOWER: the guide's 1.5x must come down to f*/2 rounded down to the guide's 0.25x step, and the
  allocator's 2x row reads as above the half-Kelly.
- Secondary levels (reported, not decisive): the in-sample level (6.90 bp/day) and allocator v4's forward-year mean
  1.33 bp/day (`docs/reviews/allocator_v4_20261223.md` line 58). Sensitivity rows (same rule, not decisive): tails
  fitted on the 122 days 2026-06-01..09-30 of this lane's paths; on the 288 days from 2025-12-17; on R871's committed
  accounts (297 rows, 175 zero-filled: must reproduce R871's f* 3.00) and on its 122 priced rows (allocator v4's
  input); the other Hyperliquid fill (step); allocator v4's pooled tail (M1315) on this lane's accounts.

## T2: the accounts' tail and the band rule, side by side
For each window: the p99 and max daily adverse excursion per account, daily sd of R, model liquidations a year at 1,
1.5, 2 and 3x, near-liquidation days (closest move >= 0.8 of either distance), liquidations and band-rule transfers a
year at 1, 1.5, 2 and 3x. Windows: this lane's 297 days (primary), its 122 days 2026-06-01..09-30, its 175 newly
priced days, its 288 days from 2025-12-17; R871 as committed (297 rows) and R871's 122 priced rows; the one-direction
contrast on 297 days; the step fill on 297 days. Description, no pass rule.

## T3 (label): the netted tail's fit for allocator v4
`scripts/allocate.py`'s `netted_priced` (M1315: per-account AR(1)-GARCH(1,1) filters, one GPD on the pooled
standardized excursions) is imported read-only and run on this lane's `results/accounts_daily.csv` (297 priced days;
same columns as R871's file) and, for contrast, on R871's (its 122 priced rows). Reported: pooled xi, beta, u, k, n,
p99 and P(liq) a year per account at 1, 1.5, 2 and 3x. The allocator is not edited or rerun here; the orchestrator
reruns it with `--tail-fit priced` on this file.

## Power and what can flip T1 (computed before the freeze, on the already-priced days)
`scripts/run_x_sizing_v2.py power` -> `power.json`: T1's rule at the posterior level with tails fitted on the 121
days 2026-06-02..09-30 (Kraken mark, Hyperliquid 1h), jump probabilities scaled by m. At m = 1 those tails give
Hyperliquid 0.25 model liquidations a year at 3x (Kraken 0.00), a jump cost of 2.46 bp/day at 3x, and **f* 2.48,
f*/2 1.24**: the 121 priced days alone already put T1 on LOWER. f*/2 stays in the HOLD band up to m = 0.5 (HL 0.12 a
year at 3x, f*/2 1.455) and leaves it at m = 0.7 (0.17 a year, 1.41). So T1 is decided by whether the 297-day fit puts
the Hyperliquid account's model liquidations at 3x above or below about 0.15 a year. This is a description of a
sizing rule on 297 days, not a test of a money effect; no MDE on returns applies.

## Data checks (reported with the results)
- R871's check: correlation of the pair's price part rebuilt from the hourly closes with R508's committed daily price
  part, on 297, 175 and 122 days.
- Second source for the Hyperliquid 4h anchors: median |log(HL anchor / Kraken mark)| per coin at the same instants;
  a coin above 50 bp is named in FINDINGS.
- Zero-move days (R = 0 on both accounts while a position is open): must be 0.

## Trials
T1: 3 levels + 6 sensitivity rows = 9; T2: 4 leverages on the primary window = 4; T3: 1. Total 14. Read against
`registry.program_trials()`.

## Forecasts (written before the freeze, F1000-F1002)
- F1000 (T1): HOLD, f*/2 >= 1.45 on 297 priced days: p 0.30 (the 121 priced days already give 1.24; HOLD needs the
  175 new days to lighten the Hyperliquid tail by half).
- F1001 (T2): the Hyperliquid account's model liquidations a year at 2x on 297 priced days (per-account fit) are at
  least 0.017 (allocator v4's pooled 122-day value): p 0.75.
- F1002 (T2): the band rule at 2x makes at least one transfer on the 297 priced days (R871: 0): p 0.55.

## Not in scope
No order, key or transfer. No forward lane. No change to `scripts/run_x_sizing.py`, R871's files, any `lab/` module
or the allocator. CPPI (R871 T1) and G3 pre-positioning (R871 T2) are not rerun.
