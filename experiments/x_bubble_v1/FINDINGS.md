# FINDINGS: x_bubble_v1 (R890), the LPPLS confidence indicator against 30-day crashes and rebounds

**Verdict: NULL0 on all 7 frozen tests (gate 0, seen data, rows before 2026-10-01 only).** Under the frozen filter the
LPPLS confidence indicator almost never fires (CI+ > 0 on 0.44% of daily asset-dates), so it carries no ranking
information (crash AUC 0.502) while 30-day realized volatility ranks crash dates at AUC 0.668. The de-risking book is
always-long in practice (exposure 99.3%) and the carry cap never switched on. No reserved sample was read; no forward
lane is proposed.

PREREG `PREREG.md`, sha256 3d61db96 (frozen in commit 2a1682538 before any indicator-outcome statistic). Runner
`scripts/bubble_run.py`; fit `lab/lppls.py` (hash-frozen); KATs `tests/test_lppls.py`. Outputs in `results/`:
`summary.json`, `ind_<freq>_<asset>.csv` (indicator per date), `panel_<freq>.csv.gz`, `warnings.csv`,
`books_<freq>.csv`, `carry_cap.csv`, `power.json`, `source_check.json`; post hoc in `results/posthoc/`.

## Sample
- Daily: BTC (Bitstamp), ETH (Coinbase), BNB, XRP, ADA, DOGE, LINK, LTC (Binance spot); indicator every 3rd day
  2019-01-01..2026-09-29 (scored to 2026-08-31): 7,092 asset-dates, 2,681 crash dates (base rate 0.378), 2,869 rebound
  dates (0.405).
- 4h: Binance USD-M BTCUSDT, ETHUSDT from 2020-04: 1,564 dates (1,544 with every baseline), crash base rate 0.238.

## H1: does CI+ rank crash dates (20% drawdown within 30 days)? Pooled AUC, 90-day block bootstrap, B = 2,000
| Frequency | CI+ | VOL (30 d) | RUNUP (90 d) | 1 - TREND (R800) | CI+ minus best | 95% interval | one-sided p |
|---|---|---|---|---|---|---|---|
| daily | 0.502 | **0.668** | 0.569 | 0.461 | -0.166 | [-0.233, -0.097] | 1.000 |
| 4h | 0.507 | **0.620** | 0.515 | 0.554 | -0.113 | [-0.217, -0.031] | 0.999 |

The rebound test (H1n, CI- vs VOL and -RUNUP): daily 0.498 vs VOL 0.641 (difference -0.143 [-0.209, -0.069]); 4h 0.500
vs 0.624 (-0.124 [-0.234, -0.003]). All four fail by a wide margin; the minimum detectable difference was 0.076 daily and
0.196 at 4h (`results/power.json`), so the daily result is decisive and the 4h result is only weakly so.

## Warnings (precision and recall, `results/warnings.csv`)
| Freq, event | threshold | warning dates | share | precision | 95% interval | base rate | recall |
|---|---|---|---|---|---|---|---|
| daily, crash | 0.05 | 31 | 0.4% | 0.61 | [0.37, 0.84] | 0.378 | 0.7% |
| daily, crash | 0.10 (frozen) | 7 | 0.1% | 0.71 | [0.00, 1.00] | 0.378 | 0.2% |
| 4h, crash | 0.05 | 15 | 1.0% | 0.47 | [0.03, 0.85] | 0.235 | 1.9% |
| daily, rebound | 0.05 | 30 | 0.4% | 0.20 | [0.06, 0.43] | 0.405 | 0.2% |

The rare warnings lean the right way for crashes (lift 1.6-1.9) but cover under 2% of crash dates, and their intervals
include the base rate at the frozen threshold.

## H2: de-risking long book (equal-weight spot, R800 arithmetic, flat 30 days after a CI+ >= 0.10 warning)
| Book (daily signal) | mean bp/day 1x / 2x / 3x | Sharpe at 2x | max drawdown | worst 30 d | exposure |
|---|---|---|---|---|---|
| always long | 22.05 / 21.84 / 21.64 | 1.031 | -78.7% | -57.0% | 100% |
| LPPLS de-risk | 21.78 / 21.58 / 21.37 | 1.028 | -78.7% | -57.0% | 99.3% |
| R800 trend blend | 17.05 / 16.20 / 15.36 | 1.188 | -57.4% | -35.6% | 51.1% |

Sharpe difference at 2x costs: -0.003 [-0.030, 0.026] vs always-long (p 0.55) and -0.160 [-0.428, 0.123] vs trend
(p 0.85). The 4h-signal book on BTC+ETH: 16.18 bp/day, Sharpe 0.947 vs always-long 1.002 and trend 1.181. The trend
rule, not LPPLS, is the de-risking tool that shows positive skew here (30-day skew 3.28 vs 2.60 always-long).
All books clear cash (1.13 bp/day) and the stake's bar (1.52) on this 2019-2026 bull-dominated path; that is beta.

## H3: carry cap (CASCADE's book, 101 Kraken-long/HL-short pairs, 2024-01..2026-09)
No BTC daily CI+ or CI- warning was in force on any day of the carry sample, so the capped book equals static 2x:
185 liquidations, -0.29 bp/day at 2x costs, against static 1x +1.38 (CASCADE's parity numbers reproduced exactly).

## Post hoc (not a verdict; `scripts/bubble_posthoc.py`, `results/posthoc/summary.json`)
Why it never fires: across 121,788 daily window fits (7,164 asset-dates x 17 windows, including the dates whose
outcome is not yet known), the share of best fits passing each frozen condition is m in [0.1, 0.9] 35.2%, omega in
[6, 13] 29.3%, tc within 0.1 n 50.2%, 2.5 oscillations 35.5%, damping >= 0.8 8.4%; all five together 0.072%
(positive bubbles 0.036%). Damping binds: 4.1% of fits fail damping alone. The best fit sits on the search edge in a
large share of windows (m >= 0.9 in 49.4%, m <= 0.1 in 17.3%, omega <= 3 in 26.1%, tc at the 0.2 n search limit in
27.5%): most windows look like a drift with a distant critical time, not a log-periodic singularity.
The frozen CI+ is reproduced exactly from the dumped fits (max difference 6e-17).

A looser filter (m 0.01-0.99, omega 2-15, damping >= 0.5, the other conditions unchanged) fires on 10.3% of dates
but still ranks crashes far below volatility: AUC 0.530 vs 0.668, difference -0.138 [-0.192, -0.072]. Its warnings lean
the right way with low recall: CI+ >= 0.05 precision 0.51 (recall 14.0%), >= 0.10 0.56 (9.0%), >= 0.20 0.66 (5.0%),
against a base rate of 0.378. This is one post hoc variant, not a test; a version with these constants would be a new
lane with a new id, and on these numbers it would not pass H1.

## Costs, trials, what was not checked
- Costs: spot 12/24/36 bp one-way (R800); carry switching 25.6 bp per unit notional on both legs (x1/x2/x3).
- Trials: 7 (H1 x2, H1n x2, H2 x2, H3). Program trials at the run: `registry.program_trials()` = 9,786,648.
- Not checked: the exact filter constants of Sornette et al. (2015) and Shu and Zhu (2020) (open copies not reached);
  intraday 1h/30 min scales; fits seeded by a local optimizer instead of the grid plus zoom (the KATs bound the grid
  error); survivorship of the six alts; the second source for Binance alts.
- Runner change after the freeze: none (`scripts/bubble_run.py` is byte-identical to commit 2a1682538).
