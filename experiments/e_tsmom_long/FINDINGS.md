# FINDINGS: e_tsmom_long (R800). Crypto time-series momentum paid in 2013-2019, and not since

**Verdict (lane-native, frozen rule): CONFIRMED on the 2013-2019 held-back history; gate 0 evidence since 2021 says
the timing premium has faded to zero.** All four frozen checks pass on W1. The same rule earns no alpha in the lab's
read era (2021-05..2026-09, t 0.51) and a negative one in the most recent unread window (2026-10-01..12-21, t -2.50,
a monitor with little power). Read against the program's 9.79 million trials, the timing part of W1 does not clear
the deflated Sharpe bar (DSR 0.16). This is a replication on the era the literature used, not a live edge.

- **Registry row:** R800 (trials 8). Program trials before it: 9,786,543. Method M1100. Forecast F320 (P(PASS) 0.12).
- **Reproduce:** prereg sha `ab172b15…` frozen in commit `c5bf5fa45` before the run;
  `python scripts/fetch_e_longhist.py` (about 2 minutes, 17 MB), `python scripts/check_e_longhist.py`,
  `python scripts/run_e_tsmom_long.py` (seconds), then `python scripts/diag_e_tsmom_long.py` (post-run diagnostics).
- **Files:** `results/cells.csv` (every cell x window x universe x implementation x cost level), `results/years.csv`,
  `results/daily.csv`, `results/verdict.json`, `results/diagnostics.csv`, `results/source_check.json`.
- **Tests:** `tests/test_e_tsmom.py`: a hand-computed two-coin case for drift-aware turnover, cost and net; the
  funding sign (a long pays positive funding, a short receives it); the one-day delay; OLS against `np.polyfit`.

## The rule (frozen)
Per coin: the sign of the trailing 20, 60 and 120-day return; long/flat BLEND = the share of positive signs; weight
x min(1, 40% / 60-day realized vol); equal weight across eligible coins; the weight is set from closes up to d-2 and
held over day d; daily rebalance; cash earns zero. Controls: VTBH (always long, same vol scaling and delay) and EWH
(equal-weight hold). Universe: BTC (Bitstamp), ETH (Coinbase), 18 large Binance spot coins (a current-survivor list).
2020 is dropped before any computation (the reserved sample in `docs/GATES.md`).

## Primary cell P (BLEND long/flat), all coins, spot

Net bp/day; alpha is the intercept on VTBH at the same cost level, Newey-West t (10 lags) in brackets.

| Window | Days | Gross | Net 1x / 2x / 3x | Cost at 1x | Alpha 1x / 2x / 3x | Sharpe 2x | Max DD 2x | Turnover/yr |
|---|---|---|---|---|---|---|---|---|
| W1 2013-01..2019-12 (decides) | 2,556 | 20.22 | 19.80 / 19.37 / 18.94 | 0.43 | 7.70 (3.74) / **7.38 (3.58)** / 7.06 (3.41) | 2.20 | 41.5% | 13.0 |
| W2 2021-05..2026-09 (gate 0) | 1,977 | 3.72 | 3.22 / 2.72 / 2.22 | 0.50 | 1.06 (0.84) / 0.64 (0.51) / 0.22 (0.18) | 0.51 | 30.7% | 15.2 |
| W3 2026-10-01..12-21 (monitor) | 82 | -14.22 | -14.52 / -14.83 / -15.13 | 0.30 | -5.02 (-2.37) / -5.28 (-2.50) / -5.55 (-2.62) | -4.56 | 12.6% | 9.3 |

Against cash and buy-and-hold, at 2x:

| Window | P net | VTBH net | EWH net | Cash / bar | P vs EWH: Sharpe | P vs EWH: max DD |
|---|---|---|---|---|---|---|
| W1 | 19.37 | 18.80 | 36.77 | 1.13 / 1.52 | 2.20 vs 1.47 | 41.5% vs 86.9% |
| W2 | 2.72 | 4.48 | 4.91 | 1.13 / 1.52 | 0.51 vs 0.25 | 30.7% vs 81.8% |
| W3 | -14.83 | -39.85 | -67.40 | 1.13 / 1.52 | -4.56 vs -4.44 | 12.6% vs 47.3% |

**Frozen checks (W1):** (1) alpha at 2x 7.38 bp/day, t 3.58 >= 2.0: pass. (2) alpha at 3x 7.06 > 0: pass.
(3) mean net at 2x 19.37 > 1.52 bp/day: pass. (4) breadth, ETH plus the 18 coins without BTC, alpha at 2x 8.35 bp/day
(t 3.02) > 0: pass.

## Perp implementation (W2 and W3), with Binance funding
Spot returns, minus the weight times the day's funding (`data/allvenue_funding`, 2,159 full funding days per coin
from 2021-01 to 2026-11, HBAR 2,084, XTZ 2,158). Perp cost 6/12/18 bp one way.

| Window | Cell | Gross | Funding | Net 1x / 2x / 3x | Alpha 2x (t) |
|---|---|---|---|---|---|
| W2 | P (BLEND long/flat) | 3.72 | 0.51 | 2.97 / 2.72 / 2.47 | 0.89 (0.72) |
| W2 | BLEND long/short | 2.63 | 0.29 | 1.83 / 1.33 / 0.83 | 1.61 (0.65) |
| W2 | VTBH | 4.83 | 0.72 | 4.02 / 3.93 / 3.84 | - |
| W2 | EWH | 5.34 | 1.34 | 3.89 / 3.79 / 3.68 | - |
| W3 | P | -14.22 | 0.13 | -14.50 / -14.65 / -14.80 | -5.12 (-2.42) |
| W3 | BLEND long/short | 11.09 | 0.10 | 10.66 / 10.31 / 9.97 | -10.47 (-2.46) |

Funding costs a long perp book 0.5-1.3 bp/day in 2021-2026; for P that is twice its perp trading cost at 1x
(0.25). Funding in December 2026 is missing (the panel ends 2026-11-30) and counts as zero.

## The 7 other cells (W1 and W2, spot, net at 2x, alpha on VTBH)

| Cell | W1 net | W1 alpha (t) | W2 net | W2 alpha (t) | Turnover/yr W1 |
|---|---|---|---|---|---|
| L20 long/flat | 18.91 | 8.25 (3.30) | 2.61 | 0.50 (0.32) | 18.1 |
| L60 long/flat | 20.85 | 8.54 (3.77) | 3.32 | 1.14 (0.77) | 9.4 |
| L120 long/flat | 18.26 | 5.28 (2.21) | 2.12 | 0.15 (0.10) | 12.7 |
| BLEND long/short | 19.68 | 14.50 (3.52) | 0.63 | 0.94 (0.37) | 24.8 |
| L20 long/short | 18.60 | 16.08 (3.22) | 0.27 | 0.54 (0.17) | 37.8 |
| L60 long/short | 22.49 | 16.66 (3.68) | 1.68 | 1.81 (0.61) | 19.9 |
| L120 long/short | 17.35 | 10.18 (2.13) | -0.72 | -0.19 (-0.06) | 25.6 |

W1 long/short shorts spot with no borrow or funding charge: a diagnostic. Every cell tells the same story.

## Per year (P and controls, spot, net bp/day at 2x)

| Year | Coins | P | VTBH | EWH | P max DD | EWH max DD |
|---|---|---|---|---|---|---|
| 2013 | 1 | 74.27 | 77.99 | 140.33 | 30.2% | 71.0% |
| 2014 | 1 | -7.39 | -13.93 | -14.78 | 26.5% | 66.2% |
| 2015 | 1 | 9.33 | 9.81 | 14.90 | 22.9% | 46.6% |
| 2016 | 1.3 | 13.85 | 14.08 | 12.39 | 19.1% | 37.5% |
| 2017 | 2 | 43.25 | 49.08 | 116.49 | 15.4% | 46.4% |
| 2018 | 5.8 | -2.73 | -12.45 | -25.78 | 20.9% | 86.9% |
| 2019 | 13.2 | 5.00 | 7.03 | 13.90 | 17.3% | 57.1% |
| 2021 (May on) | 20 | 0.76 | 3.64 | 5.44 | 11.4% | 64.2% |
| 2022 | 20 | -6.13 | -11.01 | -23.30 | 22.4% | 70.3% |
| 2023 | 20 | 8.08 | 14.99 | 19.09 | 11.3% | 32.8% |
| 2024 | 20 | 10.34 | 15.57 | 24.70 | 23.2% | 44.1% |
| 2025 | 20 | 0.69 | -0.02 | -1.34 | 13.2% | 50.1% |
| 2026 (to 12-21) | 20 | -2.14 | -6.88 | -11.70 | 12.8% | 53.2% |

The alpha comes from the bear years (2014, 2018, 2022) at a beta of about 0.6 to VTBH. In the bull years P trails
VTBH. After 2021 the bear-year saving no longer pays for the bull-year lag.

## Post-run diagnostics (`scripts/diag_e_tsmom_long.py`; written after the run, they cannot change the verdict)

| Diagnostic (P at 2x) | Days | Alpha bp/day | NW t | 30-day block bootstrap 95% | Share of draws <= 0 |
|---|---|---|---|---|---|
| W1 all (primary) | 2,556 | 7.38 | 3.58 | [3.15, 11.89] | 0.000 |
| W1 2013-2014 (BTC single-source) | 730 | 10.49 | 2.43 | - | - |
| W1 2015-2019 | 1,826 | 5.87 | 2.72 | [1.35, 10.23] | 0.004 |
| W1 2016-2019 | 1,461 | 6.00 | 2.81 | - | - |
| W1 2016-2019, BTC from Coinbase | 1,461 | 6.05 | 2.85 | - | - |
| W1 alts only (BTC and ETH out), 2018-03..2019-12 | 664 | 2.10 | 1.03 | [-1.97, 5.89] | 0.196 |
| W2 all | 1,977 | 0.64 | 0.51 | [-1.67, 3.17] | 0.348 |
| W2 alts only | 1,977 | 0.55 | 0.44 | - | - |

- The W1 result does not hang on the single-source years or on the BTC source: 2015-2019 alone gives t 2.72, and
  Coinbase BTC gives the same alpha as Bitstamp (6.05 vs 6.00 bp/day).
- The breadth check passes, but mostly through ETH. Without BTC and ETH the alts have 664 days, all in 2018-2019, and
  t 1.03.

## Deflated Sharpe (P at 2x, W1, 2,556 days)
`lab.inference.expected_max_sr` with the null variance 1/T, then `psr`:

| Series | Daily Sharpe | Bar at N = 8 | DSR at N = 8 | Bar at N = 9,786,551 | DSR at N = program |
|---|---|---|---|---|---|
| P net | 0.115 (2.20/yr) | 0.029 | 1.000 | 0.105 | 0.70 |
| P minus beta x VTBH (the timing part) | 0.085 (1.62/yr) | 0.029 | 0.998 | 0.105 | **0.16** |

## Reading
- **The classic premium is in the old data.** A plain trend blend earned 7.4 bp/day (27%/yr) over a vol-matched
  always-long book in 2013-2019, net of 2x costs, with t 3.6. It halved buy-and-hold's drawdown (41% vs 87%). All 8
  cells agree, and so do both BTC sources.
- **It has faded since 2021.** The same frozen rule in 2021-2026 earns 0.64 bp/day of alpha (t 0.51); its bootstrap
  interval [-1.7, 3.2] excludes the W1 point estimate of 7.4. In the 82 unread days to 2026-12-21 (BTC 83.6k to
  45.0k) it lost 14.8 bp/day, less than VTBH's 39.9, but with a negative alpha (t -2.50 on very low power).
- **What survives is risk control, not return.** In W2, P at 2x nets 2.72 bp/day: above cash (1.13) and the stake's
  bar (1.52), but with t 1.14 it is not distinguishable from them. Its Sharpe (0.51) beats equal-weight hold (0.25)
  with 31% instead of 82% drawdown. As a perp book, funding costs it another 0.5 bp/day.
- **Agrees with the lab's record.** R229 (spot Donchian ensemble, 2022-2026), R242 (VOLTREND, validation t 0.52)
  and R284 (200-day trend on perps) all found little after 2021. This lane adds the reason: the premium was large
  before 2020 and is gone after it, and the lab's splits only ever saw the second era.
- **A forward lane cannot decide soon.** For the 2021-2026 alpha (about 1 bp/day, residual vol about 20%/yr) the
  80%-power horizon is about 240 years ((2.84 x 20% / 3.65%)^2). The W1 pass earns a forward paper lane under
  `docs/GATES.md`, but it would be a monitor. It is not opened here.

## Not checked
- Delisted coins (the list is current survivors), historical fee schedules by date (2x stands in for the 2014-2018
  0.25% retail taker), exchange outages, the 2018 USDT discount on the Binance coins.
- The perp-spot basis change (perp cells use spot returns plus funding).
- BTC 2013-01..2014-09-16 has one source only (Bitstamp).
- Borrow costs for W1 shorts.
- Whether the premium returns in a future regime: only a forward record can tell.
