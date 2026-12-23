# PREREG: x_thinhist_v1. Thin-coin Kraken funding rebuilt from public candles; the whole CARRY_KHL book out of time

Freeze with `lab.prereg.freeze()` before any carry P&L statistic and before any validation-month statistic. Never
edited afterwards; a changed idea is a new lane.

- **Registry id:** R925
- **Owner (single writer):** the THINHIST unit (Kiro, wave 12), branch `kiro/w12-thinhist`.
- **Date registered (UTC):** 2026-12-23
- **Methods:** M1311 (thin-coin rebuild of Kraken's hourly funding from charts v1 1h trade, mark and index candles,
  with the frozen quality gate), M1312 (the whole CARRY_KHL book out of time, liquid coin-days from R920's rebuild and
  thin coin-days from M1311).
- **Forecasts:** F928-F929 written to `registry/forecasts.csv` in the freeze commit; F930-F931 are kept for their
  resolve rows. Lane family `carry`.
- **Paper only:** public data; nothing here places an order or touches keys.

## Why
R920 (`experiments/x_krakenhist_v1/FINDINGS.md`) rebuilt Kraken's PF_ hourly funding for 2024-01..2025-12-16 from the
1h mark and index candles. The rebuild passes only on liquid coin-days (trailing 30-day median Kraken USD volume
>= $250k; validation daily corr 0.973) and fails on all coins (corr 0.36). On that liquid half CARRY_KHL paid +0.62
bp/day of capital at 14 bp per leg, below cash (1.13). R508's 6.17 bp/day at 2x comes from thin coins (97% of its
return from coins under $100k a day). The paying half has no out-of-time evidence; its only evidence outside 2026's
seen window is R510's forward paper book (look 1: 3.97 bp/day net at 1x, `experiments/xfund_eea_fast/FINDINGS.md`).
Kraken's rate is the hourly average premium of the **impact mid** over the real-time index divided by n (n = 24, cap
0.25%/h before 2026-06-02; R920 step 1). On a thin book the mark is not the impact mid.

**Question.** Can thin-coin funding be rebuilt from public, bounded history (charts v1 `trade` candles plus the mark
and index candles) well enough to pass a fixed gate, and if so, did the whole CARRY_KHL book beat cash out of time?

## Definitions (fixed)
- **Universe:** the 111 contracts of `experiments/xfund_eea_v1/symbols.csv` (CARRY_KHL, Kraken PF_ and Hyperliquid);
  106 have published Kraken rates, mark/index candles (INDEXGAP, `data/index_gap_20261223`) and trade candles in the
  calibration window.
- **Thin coin-day:** trailing 30-day median Kraken USD volume (daily trade bars, close x volume, days d-30..d-1;
  `scripts/run_x_krakenhist.py:usd_volume_trailing`, read-only) below V* = $250,000, R920's admission. Liquid
  coin-days (>= V*) are R920's. Coin-days without a defined trailing volume are in neither set.
- **Liquidity terciles within thin coin-days:** cut points from the fit window's 6,432 thin coin-days: tercile 1
  (thinnest) below $19,250/day, tercile 2 from $19,250 to $101,327, tercile 3 from $101,327 to $250,000.
- **Rates:** hour h's rate is set by the candles starting at h - 1 h (lag 0, R920); daily = mean of the hourly rates
  x 24 x 1e4 (bp/day), days with >= 20 hours (`lab.krakenhist.daily_mean_bp`). D = Kraken daily minus Hyperliquid
  daily published rate (bp/day).

## Step 1: calibration (done before the freeze; seen data; fit window only)
`scripts/run_x_thinhist.py calib` -> `calibration.json`. Trade candles fetched by `scripts/thinhist_fetch.py calib`
(111 contracts, 333 requests, candle starts 2025-12-16 22:00..2026-06-01 22:00 UTC, every request ending before
2026-06-02, sha256 per response in `data/thin_hist_20261223/fetch_log.jsonl`). The trade candles carry OHLC and
volume (contracts) but **no trade count**; hours with no trade come back as flat candles with volume 0. On thin
coin-days of the fit window 70.1% of the 153,737 hours traded.

Candidates (`lab/thinhist.py`), each raw (rate = p / 24) and affine (pooled OLS of published x 24 on p, rates off the
cap): `mark` ln(OHLC4 mark / OHLC4 index), R920's proxy; `tclose` ln(trade close / index close); `ttyp`
ln(HLC3 trade / HLC3 index); `thl2` ln(HL2 trade / HL2 index); `gated` ttyp in hours with trade volume > 0, else mark;
`two` OLS on [mark, ttyp x 1(v>0), 1(v>0)]. Fit window 2025-12-17..2026-03-31, thin coin-days pooled (6,379 coin-days,
106 coins):

| Candidate | coefficients (a, b...) | daily corr | ME bp/day | MAE bp/day | sign of D |
|---|---|---|---|---|---|
| raw_mark | 0, 1 | -0.077 | -11.06 | 20.65 | 0.876 |
| affine_mark | 4.816e-05, 0.382 | -0.077 | -5.97 | 23.74 | 0.772 |
| raw_tclose | 0, 1 | -0.155 | -10.50 | 52.32 | 0.609 |
| affine_tclose | -0.0002171, -0.003358 | 0.062 | -5.77 | 26.02 | 0.639 |
| raw_ttyp | 0, 1 | -0.153 | -10.88 | 51.77 | 0.635 |
| affine_ttyp | -0.0002172, -0.00303 | 0.060 | -5.77 | 26.02 | 0.639 |
| raw_thl2 | 0, 1 | -0.151 | -11.06 | 51.75 | 0.637 |
| affine_thl2 | -0.0002173, -0.002827 | 0.059 | -5.77 | 26.02 | 0.640 |
| raw_gated | 0, 1 | -0.146 | -12.57 | 24.92 | 0.731 |
| affine_gated | -0.0001379, 0.09442 | -0.139 | -5.83 | 25.58 | 0.652 |
| affine_two | 0.00023, 0.3796, 0.02289, -0.0002429 | -0.073 | -5.96 | 23.69 | 0.775 |

- **Chosen proxy (rule fixed before any number: lowest pooled fit-window daily MAE): `raw_mark`**, i.e. R920's
  formula, rate(h) = clamp(ln(OHLC4 mark / OHLC4 index) / 24, +-0.25%), on the thin coin-days too. No trade-candle
  candidate beats it; the affine trade fits put a slope near 0 on the trade premium (it carries no signal).
- Fit window by tercile for `raw_mark` (descriptive): tercile 1 corr -0.12, ME -26.5, sign of D 0.79 (2,126 days);
  tercile 2 corr -0.005, ME -6.8, sign 0.89 (2,124); tercile 3 corr 0.50, ME +0.08, sign 0.95 (2,129). The gate
  below fails on the fit window (G1 and G3).
- Same pipeline on the fit window's liquid coin-days (seam with R920): raw_mark daily corr 0.926, ME +0.26, MAE 0.73
  (4,640 coin-days); R920's validation on liquid coin-days was 0.973.
- Fit-window thin coin-days, published vs raw_mark (descriptive): published daily rate quantiles 1%/50%/99% -160 /
  -2.3 / +349 bp/day (mean +3.6), rebuilt -90 / -3.3 / +37; 10% of thin coin-days have at least one hour at the
  0.25%/h cap; tercile means published +12.4 / +2.3 / -3.9 against rebuilt -14.1 / -4.5 / -3.8.

## Step 2: power (done before the freeze; `power.json`)
- T0: validation thin coin-days 1,442 / 1,597 / 1,092 by tercile (32 / 48 / 40 coins). A correlation near 0.9 is
  measured to about +-0.015 (SE with an effective n of coin-days / 7): the gate decides.
- T1: R508's daily 2x net (cited, `experiments/xfund_eea_v1/results/daily.csv`; all coins, thin included) has an
  effective SD of 16.9 bp/day; over 696 out-of-time book days the MDE80 of the excess over cash at t >= 2 is 1.82
  bp/day, so a pass needs a mean of at least about 2.41 bp/day at 2x (halves: MDE80 2.58).

## The quality gate (fixed in `scripts/run_x_thinhist.py` before any calibration number)
On pooled thin coin-days of the validation months 2026-04-01..2026-06-01 (n = 24 regime), coins with >= 20 thin
validation days:
- G1 corr of daily-mean rebuilt and published rates >= 0.90;
- G2 sign agreement of the daily D (rebuilt Kraken minus HL against published Kraken minus HL) >= 0.85;
- G3 |mean error| of the daily rate <= 1.37 bp/day.

## Tests
- **T0 (method).** The gate on the validation months with the frozen `raw_mark` proxy, pooled and in each liquidity
  tercile (cut points above). **T0 PASS iff the gate passes pooled and in all three terciles.** If T0 fails, the lane
  stops at T0: no out-of-time trade candle is fetched, T1 is not run, and FINDINGS says plainly that the carry's
  paying half cannot be tested out of time with free data.
- **T1 (decisive, only if T0 passes).** R275's book (`lab.xfund`, L14d th5% K20, venues kraken + hyperliquid,
  unchanged) on all universe coins, 2024-01-01 (or each contract's first candle) to 2025-12-16, Kraken funding from
  R920's rebuild on liquid coin-days and from the frozen proxy on thin coin-days; published rates from 2025-12-17.
  **PASS iff the mean daily net per capital-day at 14 bp per leg minus cash (1.13 bp/day) > 0 with Newey-West t (lag
  10) >= 2**, over book days ending at or before 2025-12-17 00:00. Reported: 7/14/21 bp per leg and R510's measured
  18 bp per leg side; the 2024 and 2025 halves; the thin-only book (entries on thin coin-days only, exit on a liquid
  day) and the liquid-only book (R920's admission). Out-of-time candles: `scripts/thinhist_fetch.py oot` (every
  request ending before 2025-12-17), then read once (`results/.read_started`).
- **T2 (label; runs whether or not T0 passes; daily trade bars only, no funding).** Capacity: on thin coin-days of
  2024-01-01..2025-12-16 and of 2025-12-17..2026-09-30, the coin's daily Kraken traded value (close x volume) against
  the book's per-coin, per-leg notional stake x L / 40 at 1.0699 $/EUR (two accounts, 20 slots;
  `docs/reviews/kraken_capacity_20261223.md`) for stakes 2k, 10k and 50k EUR at L = 1, 2, 3: median Q/V, share of
  coin-days with Q/V > 1% and > 5%, and the thin-class cost curve cost = a + Y sigma sqrt(Q/V) (a 9.6 bp, Y 0.076,
  sigma 4.4%/day, the capacity review's thin-class fit) at the median Q/V, against R510's measured 18 bp.

## Forecasts (written at the freeze, before T0)
- F928: T0 PASS (gate pooled and in all three terciles on the validation months). p = 0.03.
- F929: T0 PASS and T1 PASS (2x excess over cash > 0 with NW t >= 2). p = 0.01.

## Order
1. Calibration and power (done, above). 2. Freeze this file, F928-F929 in the same commit. 3. T0 by
`scripts/x_thinhist_read.py t0` (written after the freeze, before the read; calls `lab.prereg.verify` first; its
sha256 goes into `results/t0.json`). 4. Only if T0 passes: fetch out of time, then `scripts/x_thinhist_read.py run`
once. 5. T2 by `scripts/x_thinhist_read.py t2`. Register R925 with every trial.

## Data rule
Rows before 2026-10-01 only, filtered at read time (pyarrow filters on `hour`/`t`, bounded request windows). Every new
request ends before 2026-06-02 (calibration) or before 2025-12-17 (out of time). Never load-then-drop. R920's code and
data are used read-only; R508's, R509's, R510's and R920's frozen files are cited, not changed.

## Trials
Calibration: 11 candidates. T0: 4 gate cells (pooled + 3 terciles). T1 (if run): 4 cost levels x 3 books + 2 halves.
T2: 3 stakes x 3 leverages x 2 windows. Counted in the registry row.

## Frozen inputs
| File | sha256 |
|---|---|
| `lab/thinhist.py` | 1722e309207d547da6dc1789fadf356568e2c84a923408f09aa360e621f7944b |
| `scripts/run_x_thinhist.py` | 174c078fda687f390e2239bb90f5d9637729abc9e8411a9f8c53d5fcc10b70fb |
| `scripts/thinhist_fetch.py` | 5e3990abe7cbbd0695364c22b949fe66637619c1a204cdfb68ce682a46cfadf3 |
| `experiments/x_thinhist_v1/calibration.json` | 6c87e7eba8ac0b5fb96bf45b05c9dbd28e324c4577f8a0f70ff9b95b99317ed7 |
| `experiments/x_thinhist_v1/power.json` | 8774863105ca6f3a905b82087c3b696669ff38ee47324221a979b957fb1b4d9e |
| `lab/krakenhist.py` | 79757c04b20d6cd27fa18e5d9d046f671b665996bd2e4b66bfe4c3a89b9955d3 |
| `scripts/run_x_krakenhist.py` | 7dc5f4e8174cb63c2cfdb270b8d23a18edd26b1d329838559cc2d0193c2a8e6a |
| `scripts/krakenhist_fetch.py` | 5e78ba4ab3bf8d9fc4bf4829bd000198aa56f28e3ad6de36d9cf85abd952ee53 |
| `lab/xfund.py` | d34e99a05241899543feacc4f443a0115dfd779c61f134b9880e241101dafe1d |
