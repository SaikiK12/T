# FINDINGS: x_convex_v1 (R881). Adding to winners paid in 2013-2019 and not since; the trend's option is dear on BTC

**Verdict (lane-native, gate 0 on seen data): PASS0 for M931.** All four frozen checks hold on BTC+ETH at 2x costs.
The whole gain sits in 2013-2019, the years where R800 itself paid. From May 2021 to September 2026 pyramiding adds
+0.12 bp/day (t 0.24), and less than nothing before costs or with perp funding. **M935:** the one-month lookback
straddle priced at Deribit DVOL cost more than BTC's realised range in two months out of three. **M1101 (ex ante
cheapness timer): NULL.** Nothing here is fresh evidence and nothing changes the owner's money (100% cash).

- **Registry:** R881, 12 trials. Program trials before it: 9,786,684 (`registry.program_trials()`, in
  `results/decision.json`). Methods M931, M935 (updated), M939 (T1 comparator), M1101 (ex ante timer).
  Forecasts F322-F325 resolved by F326-F329 (PASS0 1, skew 1, cheap 0, loading 1).
- **Reproduce:** PREREG sha `e7457c56…`, frozen in commit `8272e5b4f` before any outcome statistic;
  `python scripts/convex_fetch_dvol.py` (132 requests, under a minute), `python scripts/run_x_convex.py` (one run,
  refuses a second: `results/.read_started`), `python scripts/diag_x_convex.py` (post-run, cannot change the word).
  The runner was smoke-tested on synthetic prices before the single real run; it did not crash.
- **Files:** `results/decision.json` (gates, scales, runner and `lab/convex.py` sha256), `cells.csv` (every book,
  universe, window, cost, implementation), `deltas.csv` (P minus each comparator), `profiles.csv`, `m935_months.csv`,
  `m935_measure.csv`, `m935_tests.csv`, `diagnostics.csv`, `daily_D_2x.csv`, `range_source_check.csv`.
- **Tests:** `tests/test_convex.py`, 12 known-answer tests: Turtle N by hand, the state machine (adds, stop from the
  last fill, no re-entry without a fresh signal, the 4-unit cap, reset), equal-exposure scaling, GSG against Hull's
  8.04 / 7.79 and against ATLAS-T's KAT, the profile on a hand case, the bootstrap loss on a constant series, the
  cluster-robust OLS against a hand sandwich.
- **Check of R800's code path:** this run's R800 BTC book reproduces R800's published `cells.csv` exactly (W1 20.0876
  bp/day, W2 3.58233, same turnover and exposure).
- **Repo checks on `f147fd1bc`:** guards clean (frozen inputs, append-only, precommit, catalog and carte `--check`);
  `lab integrity` 1 error, the known `experiments/parting_v1` sidecar; fast suite 5,029 tests, 3 failures and 7 errors,
  all known classes outside this diff (no pytest in .venv: test_big_trend, test_big_trend_fwd, test_noise_area,
  test_squeeze_up, test_rulebook; no openssl: test_m090_capture, test_record_m090_content; moved docs:
  test_websearch, test_repo_audit_and_five_families, test_100_enhancements).

## M931: pyramided (P) against the same trades at a fixed size (F), BTC+ETH, spot

P adds a quarter of R800's weight per +N/2 move up to the full weight; F holds the same trades at a constant size
with the same mean exposure (scale 0.76 BTC, 0.70 ETH). Delta = P minus F, bp/day, NW t (10 lags), one row per day.

| Window | Days | Delta 0x / 1x / **2x** / 3x | NW t at 2x | Alpha of P on F at 2x (t), beta | Month skew P / F |
|---|---|---|---|---|---|
| WHOLE (2013-2019 + 2021-05..2026-09) | 4,533 | 1.97 / 2.11 / **2.25** / 2.38 | **4.47** | 1.11 (2.56), 1.16 | **3.21 / 2.59** |
| W1 2013-2019 | 2,556 | 3.69 / 3.81 / 3.93 / 4.05 | 5.05 | 1.56 (2.22), 1.20 | 2.48 / 2.14 |
| W2 2021-05..2026-09 | 1,977 | -0.16 / -0.02 / 0.12 / 0.27 | 0.24 | 0.04 (0.08), 1.08 | 1.93 / 1.54 |
| W2 perp with Binance funding | 1,977 | -0.22 / -0.15 / -0.08 / -0.01 | -0.16 | | 1.89 / 1.52 |

**Frozen checks:** G1 +2.25, t 4.47 >= 2.0: pass. G2 W2 +0.12 > 0: pass. G3 3x +2.38 > 0: pass. G4 skew 3.21 > 2.59:
pass. **PASS0.**

Why it passes, and why that is weak:
- **Costs favour P.** P trades 7.1 times a year against F's 11.3 (failed trades stay at one quarter-unit), so P pays
  0.46 bp/day of costs against 0.74. Delta grows with the cost level; W2 is negative gross (-0.16).
- **Half of the gain is beta.** P's beta on F is 1.16: equal mean exposure is not equal risk. P is biggest when a
  trend has already run. Net of that beta the alpha is 1.11 bp/day (t 2.56), and 0.04 in W2.
- **Two years carry it.** Delta by year at 2x: 2013 +10.1 (t 3.2), 2014 +2.3, 2015 +1.9, 2016 +3.3, 2017 +7.4 (t 2.9),
  2018 +1.4, 2019 +1.2, then 2021 (May on) -0.05, 2022 +1.2, 2023 -0.9, 2024 +1.2, 2025 +0.1, 2026 (to Sept.) -1.7.
  Without 2013 and 2017: +1.00 (t 2.34). The best 10 of 149 months give 71% of the summed monthly Delta.
- **Breadth fails.** On R800's 18 other coins Delta is +0.24 (t 0.84), +0.25 in W2 (t 0.70). BTC alone +2.40
  (t 4.37), ETH alone +1.12 (t 1.75); in W2 BTC +0.44, ETH -0.20.
- **Against the other comparators** (same mean exposure, 2x): P minus T1 (one unit, its own 2N stop, M939) +1.63
  (t 2.19) on WHOLE and -0.73 (t -0.94) on W2; P minus R (R800 rescaled) +1.96 (t 2.92) and -0.53 (t -0.66).
- **The program bar.** t 4.47 is below the program-wide Bonferroni bar (z about 5.7 at 9.79 million trials).
- **How P sits:** of the in-trade horizon-days, BTC is at 4 units 62% of the time and at 1 unit 21% (ETH 51% and
  25%); 389 BTC and 276 ETH trades over the three horizons.

## The owner's profile (BTC+ETH, spot, 2x)

| Book | Window | Mean bp/day | Month skew | Up months | Best 10% of months / total gain | Worst month | Max DD | 99% one-year loss |
|---|---|---|---|---|---|---|---|---|
| P pyramided | WHOLE | 9.46 | 3.21 | 44% | 88% | -10.4% | 25.7% | 17.8% |
| F fixed, same trades | WHOLE | 7.22 | 2.59 | 46% | 91% | -9.3% | 27.9% | 18.8% |
| T1 one unit + 2N stop | WHOLE | 7.83 | 3.82 | 46% | 91% | -7.3% | 27.1% | 17.2% |
| R R800 rescaled | WHOLE | 7.50 | 3.42 | 46% | 90% | -8.2% | 27.6% | 17.5% |
| R800 as published | WHOLE | 12.72 | 3.56 | 45% | 91% | -13.1% | 41.5% | 28.7% |
| VTBH (always long, vol-scaled) | WHOLE | 12.76 | 2.17 | 56% | 97% | -29.3% | 65.7% | 53.9% |
| P pyramided | W2 | 1.21 | 1.93 | 34% | 266% | -10.5% | 25.2% | 22.9% |
| F fixed | W2 | 1.09 | 1.54 | 40% | 283% | -8.9% | 26.7% | 22.7% |
| T1 | W2 | 1.94 | 1.66 | 42% | 158% | -5.9% | 20.2% | 18.0% |
| R800 as published | W2 | 3.60 | 1.71 | 38% | 177% | -10.3% | 39.1% | 34.5% |
| P perp with funding | W2 | 0.89 | 1.89 | 35% | 347% | -10.4% | 25.9% | 23.3% |
| CARRY_KHL net 1x (297 in-sample days) | 2025-12..2026-09 | 7.35 | 1.68 | 100% | 21% | +1.2% | 0.6% | none (1st pct +21.9%) |
| Cash, 3-month bill | | 1.13 | | | | | 0 | 0 |
| Livret A after tax | | 0.466 (0.679 pre-tax equivalent) | | | | | 0 | 0 |

- Every trend book has the shape the owner asked for: right skew (2-4), fewer than half the months up, and the best
  tenth of months making 90% of the gain (more than all of it since 2021). The price is a 20-40% drawdown.
- Since May 2021, P makes 1.21 bp/day at 2x, the bill's rate, with a 25% drawdown and a 1-in-100 year losing 23%.
  CARRY_KHL's series is short and in-sample (no losing month), so its tail column says nothing yet.

## M935: the price of trend at DVOL (2021-04..2026-09, 66 months per coin)

GSG floating-strike lookback straddle at inception, sigma = DVOL at the month start, r 4%, q 0. Realised range
`(max(S0, highs) - min(S0, lows)) / S0` from daily bars (Bitstamp BTC, Coinbase ETH).

| Coin | Mean range | Mean price | Range minus price (t iid, NW 3) | Months range > price | Median range / price | By year 2021 / 22 / 23 / 24 / 25 / 26 |
|---|---|---|---|---|---|---|
| BTC | 24.9% | 27.1% | **-2.1%** (-1.62, -2.11) | 33% | 0.84 | -6.0 / -6.1 / -0.5 / +1.3 / -2.2 / +0.5 |
| ETH | 33.1% | 33.5% | -0.4% (-0.21, -0.22) | 41% | 0.90 | -5.4 / -1.8 / -2.9 / +1.4 / +5.2 / +0.1 |

- **Second source for the range:** Coinbase BTC-USD against Bitstamp over the same 66 months, median gap 0.07% of spot,
  largest 0.86%, means 24.95% and 25.00% (`results/range_source_check.csv`). DVOL equals dvolvrp_v1's series on all
  127 shared dates (PREREG).
- **Loading (ATLAS-T's falsifier, not falsified):** the R800 coin book's month return on range minus price, b 0.34
  (t 3.33, 132 coin-months, 66 month clusters); the pyramided coin book b 0.15 (t 2.52). Trend books earn in the
  months where the range beats its option price, as Fung and Hsieh describe.
- **Ex ante (M1101): NULL.** Standardized predictors, month-clustered: Z1 = ln(RV30 / DVOL) on R800 -0.02% a month per
  sd (t -0.02), on P +0.12% (t 0.19); Z2 = trailing 3-month ln(range / price) on R800 +0.09% (t 0.09), on P -0.06%
  (t -0.09). Spearman 0.07 / 0.04 / 0.13 / 0.09 (p >= 0.14). MDE was 3% a month per sd; the point estimates are 30
  times smaller.
- Read together: an option buyer paid about 2% of spot a month too much for BTC's lookback in 2021-2023; the trend
  follower gets that payoff without the premium but pays for it in whipsaw, and the months when the range is cheap
  cannot be picked in advance with these two gauges.

## Approximations and what was not checked
- Triggers and stops act on daily closes and fill at the next close (R800's delay); intraday Turtle fills are not
  modelled. At most one unit is added per day.
- Equal mean exposure is fitted per coin on the window's positions (no return). It does not equalize risk (beta 1.16).
- Black-Scholes at one implied vol: DVOL is a 30-day variance-style index and the smile is ignored (a fat-tailed
  smile would raise the lookback's market price, making it dearer still).
- Correction to the PREREG's approximation note: the Broadie-Glasserman-Kou shift applies to close-only sampling.
  Daily highs and lows are the venue's intraday extremes, so the range is continuous up to one venue's prints;
  Coinbase and Bitstamp agree to a median 0.07% of spot. The bias in range minus price from monitoring is negligible.
- 2020 is reserved and never loaded; the books restart in 2021. The 18-coin list is R800's current-survivor list.
- No intraday data, no venue failure, no tax lot effects. Funding enters only the W2 perp rows.

## Forward proposal (PASS0 consequence; written, not opened, no ids)
A paper monitor of the frozen P and F books on BTC+ETH (spot, or Kraken perps with real funding, beside R574's
`big_trend_fwd_v1`, which another session owns). The measured W2 standard error of the daily Delta is 0.52 bp/day,
so the MDE at 80% power is **3.4 bp/day after one year and 2.0 after three**. A forward test can only tell whether
the 2013-2019 size (+3.9) comes back; the W2 size (+0.1) can never be told from zero. Recommendation: do not open a
lane for it alone; log P and F as a shadow column if R574's runner is ever extended by its owner.
