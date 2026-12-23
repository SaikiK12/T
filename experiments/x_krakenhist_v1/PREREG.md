# PREREG: x_krakenhist_v1. Kraken PF_ funding rebuilt 2024-2025 from charts v1 candles; CARRY_KHL out of time

Freeze with `lab.prereg.freeze()` before any carry P&L statistic. Never edited afterwards; a changed idea is a new lane.

- **Registry id:** R920
- **Owner (single writer):** the KRAKENHIST unit (Kiro, wave 12), branch `kiro/w12-krakenhist`.
- **Date registered (UTC):** 2026-12-23
- **Methods:** M1300 (reconstruction of Kraken's hourly funding from 1h mark and index candles, with a liquidity
  admission), M1301 (CARRY_KHL out of time on the reconstructed series), M1302 (EEA-launch event study of |D|).
- **Forecasts:** F900-F903, written to `registry/forecasts.csv` in the freeze commit. Lane family `carry`.
- **Paper only:** public data; nothing here places an order or touches keys.

## Why
CARRY_KHL (R275's book L14d th5% K20 on Kraken PF_ perps and Hyperliquid perps; R508 `experiments/xfund_eea_v1`)
is the lab's only measured edge. All its evidence sits in 2025-12-17..2026-09-30, because Kraken's
`historicalfundingrates` serves about the last year only (HEDGEMAP's BLOCK, BOARD 14:22Z). Kraken's charts v1 API
serves 1h `mark` and `spot` (index) candles for 2024-2025 with bounded `from`/`to`. If funding can be rebuilt from
them, the carry gets about two years out of time, including Kraken's MiFID II EEA launch on 2025-05-20.

## Step 1: the formula (static facts, read live 2026-12-23; `data/kraken_hist_20261223/docs`, sha256 per file in
its `fetch_log.jsonl`)
- Source: Kraken's linear multi-collateral perpetual specification, support.kraken.com article 4844359082772
  (live `gb` page, sha256 69e31756...; EEA twin `perpetual-contract-specifications-for-clients-in-the-eea`, sha256
  80d97a8d...), and Wayback `id_` captures 2023-12-10, 2024-04-17, 2024-12-07, 2025-03-21, 2025-05-23.
- Premium: "In a given 1-hour Funding Period, Premium values calculated from minutely perpetual contract prices
  (60 observations) using an Impact Mid are recorded versus the Real Time Platform Ticker." The impact mid is "the
  median of the average entry price market-selling x value of contracts and market-buying x value of contracts".
  "The Average Premium is calculated as the average of the mid 30 values."
- Rate: "Funding Rate is computed as the time-weighted average premium, and standardised to a per-hour basis",
  set at the end of the prior Funding Period, accrued continuously, settled every hour. Unit: relative rate per
  hour (fraction of notional; positive paid by longs). No interest term on any capture.
- **Change of formula.** Every capture from 2023-12-10 to 2025-05-23 reads: "if the Average Premium is 0.36% for the
  1-hour period, then Funding Rate is equal to 0.015%, meaning that over the course of 24 hours, this 0.36% total
  will be realised", range "[-0.25%, +0.25%]" per hour (n = 24). The live page reads 0.045% over 8 hours and
  "[-0.5%, +0.5%]" (n = 8). The published rates date the change: the pooled slope of 24 x published rate on the mark
  premium (30 largest coins) is 0.71-0.86 on every day 2026-05-26..06-01 and 1.70-2.22 on every day 2026-06-02..06-09
  (`calibration.json`, `regime_slopes_by_day`); the cap change was already dated 2026-06-02
  (`docs/archive/kraken_funding_check_20261208.md:27`). So: **n = 24 and cap 0.25%/h before 2026-06-02, n = 8 and
  0.5%/h from it.** The whole out-of-time window is n = 24; the 2025-05-20 EEA launch carries no formula change (the
  2025-05-23 capture still reads n = 24).

## Step 2: calibration on the overlap (seen data, no new fetch; `scripts/run_x_krakenhist.py calib`)
- Inputs: INDEXGAP's 1h `mark` and `spot` candles (`data/index_gap_20261223`, 2025-12-17..2026-09-30) and the
  panel's published rates (`data/allvenue_funding/panel_funding_hourly.parquet`, venue `kraken`, `hour` <
  1790812800000 in the pyarrow filter). HL daily rates from the same panel for D. Fit 2025-12-17..2026-04-30,
  validation 2026-05-01..2026-09-30.
- Candidates (12): premium proxy = ln(mark close / index close) or ln(mean OHLC mark / mean OHLC index), the
  candle of hour h setting the rate of hour h+1 (lag 0) or h+2 (lag 1); raw, pooled affine, or per-coin intercept.
  Rule: lowest fit-window daily MAE. **Chosen: raw, OHLC4, lag 0**: rate(h+1) = clamp(ln(OHLC4 mark / OHLC4 index)
  over hour h / n, +-cap), with (n, cap) of the regime (`lab.krakenhist.rate`).
- **The gate** (written in the script before the first calibration run; pooled coin-days, validation months):
  G1 corr of daily-mean rates >= 0.70; G2 corr of trailing 14-day sums >= 0.80; G3 |mean error| <= 1.37 bp/day
  (R275's 5%/yr entry threshold); G4 sign agreement of the daily KHL gap D >= 0.75 and of its 14-day sum >= 0.80.
- **First run, all 106 coins: the gate FAILS** (validation daily corr 0.36, 14-day corr 0.56, mean error -1.45
  bp/day, MAE 8.49; sign of D 0.90/0.89). By R508's 2026 volume bucket (fit window), median daily corr is 0.24 under
  $10k a day, 0.65 at $10k-100k, 0.98 at $100k-1M, 0.99 above $1M: the mark is not the impact-mid premium on thin
  books (INDEXGAP's second-source warning, `experiments/x_indexgap_v1/PREREG.md:42`).
- **Admission (designed after that failure, before any carry P&L and any out-of-time read).** A coin-day is
  admitted when its trailing 30-day median Kraken USD volume (daily trade bars, close x volume, days d-30..d-1) is
  at least V*. V* = the smallest of {25k, 50k, 100k, 250k, 500k, 1M} whose admitted coin-days pass the gate on the
  **fit window**: **V* = $250k** (fit: 64 coins, 5,765 coin-days, daily corr 0.926, ME +0.21, MAE 0.67, 14-day corr
  0.976). The validation months were then scored once with V*: **PASS** (48 coins, 6,711 coin-days: hourly corr
  0.731; daily corr 0.973, ME +0.13, MAE 0.90 bp/day; 14-day corr 0.987, ME +1.87, MAE 4.96 bp per 14 days; sign of
  D 0.927 daily, 0.959 over 14 days). The pooled validation numbers were seen before the admission was designed;
  V* was chosen on the fit window only. This is the price of the method: the out-of-time book holds liquid coins
  only, and R508 found 97% of its return on coins under $100k a day. T1 therefore tests the liquid part of CARRY_KHL.

## Universe and window
- Coins: CARRY_KHL's 111 pairs (`experiments/xfund_eea_v1/symbols.csv`) whose Kraken contract has daily trade bars
  before 2025-12-17 in `data/allvenue_funding/kraken/bars` (105) and whose trailing volume reaches V* on some day of
  the window (92 contracts; fetched in R508's 2026 Kraken volume order, `scripts/krakenhist_fetch.py`). Start per
  coin: 2024-01-01 or one day before its first Kraken daily bar. Coins whose candles are missing after the fetch
  are reported and left out.
- Out-of-time window: 2024-01-01..2025-12-16 (book days whose interval ends by 2025-12-17 00:00 UTC).
- Survivorship: today's live contracts only (as R508); a perp Kraken delisted before 2026 is missing.

## The book (T1-T3)
- R275's rule unchanged through `lab.xfund` (R508's engine): kraken + hyperliquid, daily bars (bar 24 h), lookback
  14 days, entry 5%/yr, exit under 2.5%/yr, 20 slots, identity guard 30 days >= 0.9 on >= 20 days, widest first.
- Kraken funding: the reconstruction (settlement time = the hour the rate applies to + 1 h, as in the pool's
  funding files) before 2025-12-17; the published `kraken/funding` files from 2025-12-17 (T3 only). Hyperliquid:
  pool `hyperliquid/funding` and `bars`. Kraken bars: pool `kraken/bars`. Every read is filtered `t < cut` at read
  time (2025-12-17 for T1-T2, 2026-10-01 for T3).
- Admission in the book: entries only on admitted coin-days; a held pair also exits on the first day its coin is
  not admitted (a normal, costed exit). One continuous book from 2024-01-01 to 2026-09-30; T1 and T2 read its days
  before 2025-12-17.
- Costs 7 / 14 / 21 bp per leg side; net per capital-day = (gross - cost x legs) / (2 x 20) (`xfund.net`).

## Tests
- **T0 (method, decisive for using the data): PASS at the freeze** (step 2, validation months with V*).
- **T1 (decisive): CARRY_KHL out of time.** PASS when the mean daily net per capital-day at **14 bp per leg** over
  the T1 book days is > 0 and its Newey-West t (lag 10) >= 2. Reported: 7 and 21 bp; the 2024 and 2025 halves;
  days held; trades; funding share; comparison with cash (1.13 bp/day) and the stake bar (1.52 bp/day).
- **T2 (label): the EEA launch.** E = 2025-05-20. |D| = per day, the mean over admitted coins of |Kraken daily
  funding - HL daily funding| (bp/day). Contrast = mean over [E, E+120 d) minus mean over [E-120 d, E). Placebo:
  the same contrast at every date E' with both windows inside the T1 window and |E' - E| >= 60 days; one-sided
  placebo p = share of placebo contrasts >= the event's. Same for signed D and for the book's 2x daily net. Reading:
  "the gap appeared or widened with EU clients" when the |D| contrast > 0 with placebo p <= 0.10.
- **T3 (label): decay.** Monthly mean 2x net of the continuous book, 2024-01..2026-09 (reconstructed Kraken
  funding before 2025-12-17, published after). OLS of ln(monthly net) on the month index over months with net > 0;
  half-life ln 2 / -slope with the 95% CI from the slope's SE; compared with SEGMENT's 6.1 months (R883,
  `experiments/x_segment_v1/FINDINGS.md:65`). The number of non-positive months is reported.

## Power (`scripts/run_x_krakenhist.py power` -> `power.json`; no out-of-time rate read)
- T1: R508's 2x daily net (cited frozen result) has a NW-effective SD of 16.9 bp/day; over the planned 696 book days
  the MDE80 at t >= 2 is **1.82 bp/day** (2.58 per half). R508's variance comes from thin coins; the admitted book's
  variance and mean are both expected lower. A null below about 2 bp/day is a weak null.
- T2: on the overlap's admitted coin-days (published), the daily mean |D| is 4.01 bp/day (SD 1.17, AR(1) 0.62);
  with 120 days a side the MDE80 of the contrast is about 0.88 bp/day before the placebo.
- T3: 33 months; the CI is wide if many months are non-positive.

## Trials
- 31: calibration 12 candidates + 6 admission grid values; T1 3 costs x 3 windows; T2 3 series; T3 1.
- Program trials before: 9,787,203 (`registry.program_trials('registry/rounds.csv')`); after: 9,787,234.

## Order
1. This file frozen with `calibration.json`, `calib_coin.csv`, `calib_coin_admitted.csv`, `power.json` and the
   inputs below; R920 RUNNING and F900-F903 in the same commit.
2. `python scripts/krakenhist_fetch.py fetch` (resumable, every request ends before 2025-12-17, <= 2 requests a
   second, each response hashed) into `data/kraken_hist_20261223/` with a manifest.
3. `python scripts/x_krakenhist_read.py run`, once (`results/.read_started` first): written after this freeze and
   before the read, it implements the sections above and calls `lab.prereg.verify` first; its sha256 is recorded in
   `results/summary.json`. Then FINDINGS, read against program trials.

## Not checked before the freeze
- The impact mid itself (no public history): the mark is the proxy, admitted only where it tracked funding.
- Whether V* = $250k in 2026 means the same book depth in 2024 (volumes rose over the window).
- Kraken's 2024-2025 caps per contract (some contracts had wider caps in 2026, `kraken_funding_check_20261208.md`).
- Access and execution costs in 2024-2025 (R508's 7 bp per leg; Kraken EEA derivatives opened 2025-05-20, so a
  French resident could not trade the Kraken leg before that date).

## Inputs
| File | sha256 |
|---|---|
| `lab/krakenhist.py` | 79757c04b20d6cd27fa18e5d9d046f671b665996bd2e4b66bfe4c3a89b9955d3 |
| `lab/xfund.py` | d34e99a05241899543feacc4f443a0115dfd779c61f134b9880e241101dafe1d |
| `scripts/run_x_krakenhist.py` | 7dc5f4e8174cb63c2cfdb270b8d23a18edd26b1d329838559cc2d0193c2a8e6a |
| `scripts/krakenhist_fetch.py` | 5e78ba4ab3bf8d9fc4bf4829bd000198aa56f28e3ad6de36d9cf85abd952ee53 |
| `tests/test_x_krakenhist.py` | 9a4f04ee47941d3a60024af2f5d367a37af5d1028caa38d675965bcbde27b252 |
| `experiments/xfund_eea_v1/symbols.csv` | cf942d8f7e9235e5af3956b627d3edf06633f29f57c184a02670510b751975c0 |
| `experiments/x_krakenhist_v1/calibration.json` | a024c55327bafd6e5c03ce251910130998742571988d9df37c672c5f6e7eb982 |
| `experiments/x_krakenhist_v1/calib_coin.csv` | 3ae167b53a7f551819680cec7709eeabc4c7e0971bf3386884046f908df63306 |
| `experiments/x_krakenhist_v1/calib_coin_admitted.csv` | f1fb9997c15a5a6830ab5ddde5d4840fa26281ee2d1d7afa796ff3031471d997 |
| `experiments/x_krakenhist_v1/power.json` | 6edef76b97f925f13e59d01735a5fab625f3b3ced25f90a4d9a1343d4b1cbf74 |
