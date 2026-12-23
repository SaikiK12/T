# PREREG: x_convex_v1, convex sizing on R800's trend signals (Turtle pyramiding) and the price of trend

Freeze with `lab.prereg.freeze()` before running anything. After that this file is never edited.

- **Registry id:** R881
- **Owner (single writer):** Kiro unit CONVEX, branch `kiro/w7-convex`
- **Date registered (UTC):** 2026-12-23

Method rows: M931 (Turtle pyramiding), M935 (Fung-Hsieh price of trend), M939 (new: Turtle one-unit 2N stop overlay,
the second comparator), M1101 (new: lookback-straddle cheapness as an ex ante timer of trend books). One round, R881,
covers both tests (one lane folder carries one registry id). Gate-0 screen on seen data: a pass becomes a written
forward proposal, not a verdict.

## Question
1. **M931.** On R800's own long signals for BTC and ETH, does adding one unit per +N/2 favourable move (N = 20-day
   ATR, at most 4 units, all units stopped 2N below the last fill) earn more than the same trades held at a fixed size
   with the same average exposure, net of 2x costs, with a Newey-West t of at least 2.0 on 2013-2019 + 2021-05..2026-09,
   while raising the skew of monthly returns?
2. **M935.** Is the at-inception one-month lookback straddle (Goldman-Sosin-Gatto at Deribit DVOL) dearer or cheaper
   than the realised range S_max - S_min of BTC and ETH, 2021-04..2026-09, and does cheapness known at the month's start
   predict the next month's return of the R800 coin book and of the pyramided coin book?

## What this builds on (read before writing this)
- R800 `experiments/e_tsmom_long` (CONFIRMED on 2013-2019 only): BLEND long/flat, alpha on its vol-targeted hold
  7.38 bp/day at 2x (t 3.58) in W1, 0.64 (t 0.51) in 2021-05..2026-09. Its gains come from bear years at a beta of
  about 0.6. Rule and code reused unchanged: `lab/e_tsmom.py` (`coin_inputs`, `eligible`, `book`).
- R573 `experiments/big_trend_v1` (another session; read only its FINDINGS): month skew +2.3, 52% up days, most of
  the gain in a few months, 2.2 bp/day since 2025. None of its files, its forward lane `big_trend_fwd_v1` or its
  reserved data are read.
- ATLAS-T `docs/reviews/method_atlas_traders_20261223.md`: positive skew comes from trend (Fung-Hsieh: a lookback
  straddle paid for with many small losses), bought options (dear) or convex sizing. The lab never tested convex sizing.
  `scripts/atlas_traders_checks.py` holds the GSG KAT (Hull 8.04 / 7.79, Monte Carlo agreement).
- R411 `experiments/dvolvrp_v1`: DVOL exceeded the next 30 days' realised vol by +8.2 (BTC) and +5.5 (ETH) vol points
  on average, shrinking to +3.8 / +1.1 in 2024-2026.
- Every year here has been seen by R800 and R573. This is a gate-0 screen. Nothing in it is fresh evidence.

## Data (all rows < 2026-10-01, filtered at read time)
- **Prices:** `data/e_longhist` (R800's source; `docs/provenance/e_longhist.json`, combined sha256 `f459589f…`; all
  136 file hashes re-checked 2026-12-23 before this freeze, 0 mismatches). BTC = Bitstamp BTC/USD, ETH = Coinbase
  ETH-USD, the 18 others = Binance spot USDT pairs, daily OHLC (UTC days). Read with a pyarrow filter that keeps
  `day < 2020-01-01` or `2021-01-01 <= day < 2026-10-01`: 2020 (reserved, `docs/GATES.md`) and every row from
  2026-10-01 are never loaded.
- **Funding (perp implementation only):** `data/allvenue_funding/panel_funding_hourly.parquet`, venue `binance`,
  guard `ref`, the 20 coins' USDT perps, hours in [2021-01-01, 2026-10-01) as a read filter. Daily sum of
  `rate_per_hour` (+ = longs pay), R800's convention.
- **DVOL:** `data/convex_dvol_20261223/dvol_month_start.csv` (`scripts/convex_fetch_dvol.py`, Deribit public
  `get_volatility_index_data`, hourly; provenance `docs/provenance/convex_dvol_20261223.json`). The value at month start
  d is the close of the hourly bar opening at d - 1 h (dvolvrp_v1's definition). 132 values (BTC and ETH,
  2021-04-01..2026-09-01), none missing; every request ended by 2026-08-31 23:00 UTC. **Second-source check (done
  before this freeze, levels only):** equal to `experiments/dvolvrp_v1/results/days.csv` on all 127 shared dates
  (max |diff| 0.00); days.csv lacks 2022-05-01, 2024-10-01 (both coins) and 2023-11-01 (BTC).
- **CARRY_KHL comparison series:** `experiments/xfund_eea_v1/results/daily.csv` column `net_1x` (the allocator's
  noise series for CARRY_KHL, `research/allocator/population.csv:2`), rows dated < 2026-10-01 only (filtered while
  reading the CSV), 2025-12-08..2026-09-30. In-sample; used for the profile table only.
- **Hurdles:** cash 1.13 bp/day (3-month T-bill); the stake's bar 1.52 bp/day; Livret A 1.70%/yr tax-free = 0.466
  bp/day, i.e. 0.679 bp/day pre-tax for a return taxed at the 31.4% flat tax (`docs/reviews/eur_base_20261223.md:67`).

## Feature lineage and point-in-time availability

| Feature | Parent fields | Source | Window / rule | Available at decision? | Missing values |
|---|---|---|---|---|---|
| s_L = sign(C_t / C_{t-L} - 1), L 20/60/120 | close | as above | closes t, t-L | close t; position held over day t+2 (R800) | no signal |
| v_t = min(1, 0.40 / sigma60_t) | close | as above | 60 log returns to close t | close t | no position |
| TR_t = max(H_t - L_t, abs(H_t - C_{t-1}), abs(L_t - C_{t-1})) | high, low, close | as above | day t | close t | N restarts |
| N_t: mean of the first 20 TR, then (19 N_{t-1} + TR_t) / 20 | TR | derived | Turtle 20-day N | close t | restarts after any gap |
| DVOL_m | DVOL close | Deribit | hourly bar opening at 23:00 UTC before month start m | month start | none missing |
| RV30_m = sqrt(365) * std(30 daily log returns to the last close before m), ddof 1, in vol points | close | as above | 30 days | month start | month dropped |
| range_m = (max(S0, max H in m) - min(S0, min L in m)) / S0, S0 = last close before m | high, low, close | as above | the UTC days of month m | end of month m (outcome) | month dropped |

## Rule (closed list)
**Pyramid state machine** (each coin i and horizon L in {20, 60, 120}, run at every close t; R800's one-day delay:
a decision at close t fills at close t+1, which is how `lab.e_tsmom.book` holds a weight decided at t over day t+2).
State: units k (0..4), last fill e, entry N n0, a pending-fill flag.
1. A unit decided at close t-1 fills at C_t: e = C_t.
2. Flat (k = 0): enter one unit if s_L,t > 0 and (s_L,t-1 <= 0 or t-1 was not eligible); n0 = N_t. After a stop the
   horizon waits for a fresh signal (s_L back to <= 0, then > 0).
3. In a trade: exit all units if s_L,t <= 0 (R800's own exit) or C_t <= e - 2 n0 (the stop); else add one unit if
   k < 4 and C_t >= e + n0 / 2. At most one add per day. Triggers use closes (no intraday fills).
4. A day on which the coin is not eligible (R800's `eligible`, or N missing) resets the state to flat.

**Books** (weight per coin decided at close t; equal weight across eligible coins, drift-aware turnover, costs and
funding all by `lab.e_tsmom.book`, unchanged):
- **P, pyramided:** `w = v_t * mean_L(k_L,t / 4)`. The maximum is R800's full weight v (no leverage).
- **F, fixed size, same trades (primary comparator):** `w = c * v_t * mean_L(1[k_L,t >= 1])`.
- **T1, Turtle one unit (M939):** the same state machine with at most 1 unit (no adds, stop 2N below its single
  fill): `w = c1 * v_t * mean_L(1[in trade])`.
- **R, R800 at equal exposure:** `w = cR * v_t * mean_L(1[s_L,t > 0])` (R800's BLEND long/flat times cR).
- **R800 as published** (cR = 1) and **VTBH** (`w = v`) are reported for context, not compared.
- **Equal average exposure:** c, c1 and cR are set per coin and per window so that the coin's mean weight over its
  eligible days in that window equals P's. They use positions only, no return.

**Universes:** D = {BTC, ETH} (decides). S = R800's 18 other coins (secondary). The brief says "the ten other R800
coins"; R800 has 18 and all 18 are used (no subset is chosen). BTC alone and ETH alone are reported.

**Windows:** WHOLE = 2013-01-01..2019-12-31 plus 2021-05-01..2026-09-30 (2020 is reserved and never loaded; books
restart in 2021 after warm-up). W1 = 2013-01-01..2019-12-31. W2 = 2021-05-01..2026-09-30 (where R800 faded). Exposure
scales are fitted on WHOLE for the WHOLE and W1 rows, and on W2 for the W2 rows.

**Costs:** spot 12 / 24 / 36 bp one way per unit of turnover (1x / 2x / 3x, R800's spot levels); perp 6 / 12 / 18 bp
plus recorded Binance funding, W2 only (perps did not exist for most of W1). Gross, cost, funding and net are reported.

## Gates (R881 lane-native, gate 0; decided on D, spot, 2x)
Let `Delta = net(P) - net(F)`, one row per calendar day (inference clustered by day), Newey-West t with 10 lags.
- **G1:** mean Delta on WHOLE > 0 with NW t >= 2.0.
- **G2:** mean Delta on W2 > 0.
- **G3:** mean Delta on WHOLE at 3x > 0.
- **G4:** skew of P's calendar-month net returns > skew of F's (WHOLE, 2x).
**PASS0** (a forward paper proposal is written; no lane is opened by this unit) if G1-G4 all hold. **NULL0**
otherwise; the report says which hold. Secondary rows (S, T1, R, perp W2, single coins) cannot change the word.

**M935 measurement** (no gate): per coin and month m in 2021-04..2026-09, price `pi_m` = GSG floating-strike lookback
call + put at inception (S_min = S_max = S0 = 1), `sigma = DVOL_m / 100`, `T = days in m / 365`, r = 4%/yr, q = 0;
`X_m = range_m - pi_m` (fraction of S0). Reported: mean X, mean range / price, t (iid and NW lag 3), share > 0, by
year. Approximations: Black-Scholes at one implied vol (DVOL is a 30-day variance-style index; the smile is ignored);
daily highs and lows stand in for continuous monitoring (the range is understated by about 0.58 sigma sqrt(dt) at each
end, Broadie-Glasserman-Kou).

**M935 loading** (2 trials, ATLAS-T's falsifier): pooled coin-month OLS of the coin book's month net return (spot, 2x)
on X_m, month-clustered SE; R800 coin book and P coin book. Falsified if t < 2.

**M1101 ex ante test** (4 trials; decides M1101): predictors known at month start m:
- `Z1 = ln(RV30_m / DVOL_m)` (high = options cheap against trailing realised vol);
- `Z2 = mean over m-3..m-1 of ln(range / pi)` (trailing ratio of realised range to price; from 2021-07).
Outcome: month m's net return of the R800 coin book and of the P coin book (BTC and ETH, spot, 2x). Pooled OLS on the
standardized predictor, month-clustered SE. **CHEAP_PREDICTS** if any of the 4 slopes is > 0 with t >= 2.50 (Bonferroni
for 4 at 5% two-sided); else NULL. Diagnostics: Spearman rank correlation and top-minus-bottom tercile means.

## Owner profile (every book, D, spot, 2x, WHOLE and W2; and CARRY_KHL, cash, Livret A)
Mean bp/day; skew of calendar-month returns; share of the total gain from the best 10% of months (sum of the top
ceil(0.1 M) month returns / sum of all M month returns, shown when the sum is > 0); worst month; max drawdown of the
daily compounded NAV; 99% one-year loss = minus the 1st percentile of the 365-day compounded return from a circular
block bootstrap of daily nets (block 30 days, 20,000 paths, seed 20261223). Cash and Livret A have no loss by
construction. CARRY_KHL's series is 297 in-sample days, so its tail figures are illustrative.

## Null and multiplicity
Under a martingale with drift, convex sizing at equal mean exposure has the same expected P&L as fixed sizing (the
weight is set before the return): Delta > 0 needs returns after favourable moves to beat the trade's average. Trials:
M931 6 (P against F, T1 and R, on D and S), M935 loading 2, M1101 ex ante 4: **12 trials** for R881. Cost levels,
windows and single coins are views of these rules, not trials (R800's convention). Program trials before this lane are
read from `registry.program_trials()` by the runner and reported.

## Power (assumed inputs, no outcome read)
- **M931:** the daily Delta series. P holds 1 to 4 quarter-units against F's constant c (about 0.6 of v): the weight gap
  is about 0.25 v on in-trade days, about 60% of days; a full-v position moves about 2.1%/day (40%/yr target), so
  sd(Delta) is about 0.25 x 2.1% x sqrt(0.6) = 41 bp/day per coin and about 40 bp/day for the 2-coin book (correlation
  0.7). With an NW inflation of 1.2, the MDE at 80% power for t >= 2.0: WHOLE (about 4,530 days)
  2.84 x 40 x 1.2 / sqrt(4530) = **2.0 bp/day**; W2 (1,979 days) 3.1 bp/day. ATLAS-T's conservative sd (104 bp/day)
  gives 4.4 and 5.8 (its figure). A plausible convexity gain (0.5-1.5 bp/day) is below both: a NULL0 is not a zero.
- **M1101:** coin-book month sd assumed 8% (40% target x 0.6 exposure / sqrt(12), rounded up); 66 months x 2 coins at
  correlation 0.7 is about 78 independent months; MDE for t >= 2.50 at 80% power (2.50 + 0.84) x 8% / sqrt(78) =
  **3.0% per month per sd of the predictor** (an R-squared near 14%). Monitor-grade: only a very strong timer can show.
- **M935 measurement:** sd of X assumed 10% of spot (ATLAS-T); 66 months per coin give a 95% half-width of 2.4%.

## Forecast (outside view, written before the freeze; `registry/forecasts.csv` F322-F325)
- **F322, R881 PASS0 (G1-G4): 0.08.** Convex sizing raises skew by construction, but a mean gain at equal exposure
  needs serial dependence after N/2 moves; R800's W2 alpha is zero and R573 finds the edge sits in the first days of a
  move, where P is still small. Base rate of the charts family 0.05 (R800's PREREG); power about 0.3 at 1.5 bp/day.
- **F323, G4 (monthly skew of P above F): 0.70.**
- **F324, M1101 CHEAP_PREDICTS: 0.07.** MDE 3% a month; option-implied timing of trend has no prior hit in the lab.
- **F325, M935 loading of the R800 coin book on X_m positive with t >= 2.0: 0.45.** A long/flat book collects the up
  leg of the range only; big down months enlarge X while the book is flat or losing.

## Evidence lineage and admission (future lanes only)
Parents: M1100/R800, M590/R573 (read-only), M477/R411. Samples already seen by parents: all of them. A PASS0 opens
nothing by itself; a forward proposal would name a new lane with its own ids, a read date and its power.

## Stop rules
- The runner (`scripts/run_x_convex.py`, written after this freeze, tested on synthetic data only) calls
  `lab.prereg.verify()` first, refuses a second run (`results/.read_started`), and records its own sha256 and the
  sha256 of `lab/convex.py` in `results/decision.json`. One run. A crash before any statistic is printed may be fixed
  and rerun; the fix is listed in FINDINGS.
- `lab/convex.py` (state machine, ATR, GSG, profile) gets known-answer tests before the run (`tests/test_convex.py`).

## Inputs frozen with this file
```inputs
1052d3fecf7aea93f90a24f7e42b370aae90bb13ff73c9b255bc4e63e6635b0e  lab/e_tsmom.py
a11523a917f7e5a17180c56b34e2c547e4135a3fdeb0783422ad8ebdaa5651c7  docs/provenance/e_longhist.json
387530bd987cfaf60262b8245b241379f35e563820a35e0700819dcf792b5bf6  docs/provenance/convex_dvol_20261223.json
c412aaad45836456a3d6722b87df8d13fed56cb46aa7aae5fd584e6117c14c14  scripts/convex_fetch_dvol.py
e7dd02fa43747598959838677cb413578ce8f7cfee59704bd20e4fdfca15a926  docs/GATES.md
a5401dafd0468f97fe37fde5b07f1668d5b62b6cd8d7da91f11d880a166ac559  experiments/dvolvrp_v1/results/days.csv
```
