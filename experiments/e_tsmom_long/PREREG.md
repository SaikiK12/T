# PREREG: e_tsmom_long (vol-targeted time-series momentum on long crypto history)

Freeze with `lab.prereg.freeze()` before running anything. After that this file is never edited.

- **Registry id:** R800
- **Owner (single writer):** unit CLASSICS, campaign wave 2 (branch `kiro/w2-classics`)
- **Date registered (UTC):** 2026-12-22

Method id M1100. Forecast id F320. Lane prefix `e_`.

## Question
Does a vol-targeted time-series momentum blend (the sign of the trailing 20, 60 and 120-day return), held long/flat
and rebalanced daily, earn a positive alpha against a vol-targeted buy-and-hold of the same coins, net of 2x retail
costs, on 2013-2019 crypto history that no lab lane has read, and does the sign of that alpha hold on the coins other
than BTC (the coin the literature used)?

## What this builds on (read before writing this)
- R229 `slow_trend_v1` (Donchian ensemble, six Binance spot coins, 2022-2026Q3): NULL, Sharpe 1.261 vs 1.227
  risk-matched passive in validation. R231 (partial execution) NULL. R257 `mixed_signals_v1` NULL.
- R242 `tsbattery_v1` VOLTREND (vol-managed trend, top-50 perps, 2021-2025H1): discovery t 2.07, validation t 0.52.
- R284 `trendpull_v1`: a 200-day trend state forecasts a below-average next 1-3 months on Binance perps 2021-2026.
- R237 `tsmom_v1` (cross-asset TSMOM, ETFs/FX/metals/bonds, 2001-2012): NULL, Sharpe 0.28.
- R263 `brute5k_v1` (5,472 chart rules, top-20 perps, 2021-2025).
- Every crypto trend lane so far reads 2021 onward. The lab's splits (`lab/config.py`: discovery < 2024-01-01,
  validation to 2025-06-30, holdout after) leave two to three years per split, too short for a slow premium.
  `registry/rounds.csv` has no crypto lane reading 2013-2019 prices (grep of rounds.csv for 2013-2019 and
  Bitstamp/Coinbase/Yahoo BTC, 2026-12-22).
- `origin/codex/slow-trend-screen` is already merged into the base (no diff to `origin/kiro/campaign-1`).

New here: 2013-2019 history (held-back, never read by the lab), a vol-targeted always-long control that isolates
timing from vol scaling, a perp implementation with Binance funding for 2021-2026, and an unread recent window.

## Universe
- **BTC:** Bitstamp BTC/USD daily (`data/e_longhist/bitstamp_BTCUSD.parquet`, from 2011-08-18).
- **ETH:** Coinbase ETH-USD daily (`data/e_longhist/coinbase_ETHUSD.parquet`, from 2016-05-18).
- **18 more coins:** Binance spot USDT pairs, daily (`data/e_longhist/binance_<C>USDT.parquet`): BNB, XRP, ADA,
  DOGE, TRX, LINK, BCH, XLM, LTC, HBAR, ETC, ATOM, ALGO, VET, XTZ, NEO, ZEC, DASH. The list was fixed before any
  price statistic: large non-stablecoin coins with a Binance USDT pair listed before 2020 and still listed in
  December 2026. **This is a current-survivor list**: delisted coins (BCC, VEN, BCHSV, ...) are missing. That bias
  inflates buy-and-hold returns; its effect on the alpha against an always-long control is not measured.
- From 2021 the perp implementation uses the Binance USD-M perp funding of the same 20 coins
  (`data/allvenue_funding/panel_funding_hourly.parquet`, venue `binance`, asset `<C>USDT`, guard `ref`).
- A coin enters a window on the first day its signal, vol and return all exist; it leaves when its data ends.

## Data
- `data/e_longhist/` (new; `docs/provenance/e_longhist.json`, combined sha256 recorded there), fetched 2026-12-22 by
  `scripts/fetch_e_longhist.py`: Bitstamp v2 OHLC, Coinbase Exchange candles, Yahoo chart API, data-api.binance.vision
  klines. All bars are UTC days. Raw responses are kept in `data/e_longhist/raw/`.
- `data/allvenue_funding/` (pool, `docs/provenance/allvenue_funding.json`), hourly funding 2021-01 to 2026-11-30.
- **Second-source check, done before this freeze (price levels only, no rule statistic):**
  `scripts/check_e_longhist.py` -> `results/source_check.json`. Bitstamp vs Coinbase BTC, 3,807 overlapping days
  (2015-07-20..2026-12-21, 2020 excluded): median |log close gap| 2.4 bp, 99th percentile 169 bp, daily-return
  correlation 0.9965. Coinbase vs Bitstamp ETH, 3,049 days: median 2.3 bp, return correlation 0.9983. Binance
  BTCUSDT vs Bitstamp: median 6.0 bp, correlation 0.9959. Largest gaps are in December 2017. Coinbase ETH-USD misses
  2016-05-21 and 2016-05-22 (inside the warm-up). **BTC 2013-01-01..2014-09-16 has a single source** (Bitstamp;
  Yahoo starts 2014-09-17, Coinbase 2015-07-20).

## Reserved samples
`docs/GATES.md` (sha256 `e7dd02fa…`) reserves Binance perps 2020-01-01..2020-12-31 (reads used 2/4,
`docs/GATES_ADDENDA.md`). A BTC time-series rule on 2020 would read the same price information. **The runner drops
every 2020 row of every input before computing anything** (including funding hours in 2020) and restarts the warm-up
on 2021-01-01; no return spans the gap. No other reserved sample is touched: every coin here has a Binance perp, and
no venue `reserved/` folder is read.

## Feature lineage and point-in-time availability

| Feature / formula | Parent fields | Provider, venue, instrument, units | Measurement window and close rule | Published / first-received / computed time | Available by decision time? | Membership and coverage vintage | Revision / missing-value rule |
|---|---|---|---|---|---|---|---|
| r_d = C_d / C_{d-1} - 1 | daily close | Bitstamp / Coinbase / Binance spot, USD or USDT per coin | UTC day close (00:00 UTC next day) | archive, fetched 2026-12-22 | the return of day d is the outcome | latest-vintage archive; survivor list | a missing day breaks the series: no return across a gap, the coin is ineligible until 1 return exists again |
| s_L = sign(C_t / C_{t-L} - 1), L = 20, 60, 120 | daily close | as above | closes t and t-L | computed at close t | used for the position held over day t+2 (one full day of delay) | as above | needs both closes; else no signal |
| sigma_t = sqrt(365) * std(log returns t-59..t), ddof 1 | daily close | as above | 60 returns to close t | close t | same delay as s_L | as above | needs 60 returns |
| funding_d = sum of rate_per_hour over the 24 UTC hours of day d | rate_per_hour | Binance USD-M perp, fraction of notional, + = longs pay | hours of day d | settled archive | cash flow of day d (not a signal) | point-in-time archive | missing hours count as 0 and are reported |

## Rule
For coin i and day t:
- `v_i,t = min(1, 0.40 / sigma_i,t)`: a 40%/yr per-coin vol target, weight capped at 1 (no leverage).
- Long/flat, one horizon: `w = v * max(s_L, 0)`. Long/flat BLEND: `w = v * mean_L(max(s_L, 0))`.
- Long/short, one horizon: `w = v * s_L`. Long/short BLEND: `w = v * mean_L(s_L)`.
- Controls: **VTBH** `w = v` (always long, same scaling and delay); **EWH** `w = 1` (equal-weight hold).
- Portfolio: the weight held over day d is `W_i,d = w_i,d-2 / N_d`, where N_d counts the coins eligible on day d.
  The rest is cash, earning zero (the cash hurdles below are applied to the mean instead).
- Daily rebalance at the close of day d-1. Turnover into day d: `sum_i |W_i,d - W~_i,d-1|`, where `W~` is the weight
  after day d-1's drift, `W_i,d-1 (1 + r_i,d-1) / (1 + R_d-1)`.

**The 8 cells (the whole family):** {BLEND, L20, L60, L120} x {long/flat, long/short}. **Primary cell P = BLEND
long/flat.** The other 7 are reported and counted as trials; none can be promoted by this lane.

## Windows
- **W1, held-back history (decides):** scored days 2013-01-01..2019-12-31. BTC from 2013-01-01 (warm-up from
  2011-08), ETH and the 18 coins from their first eligible day. Spot only; the long/short cells short spot with no
  borrow or funding charge, so W1 long/short is a diagnostic.
- **W2, the lab's read era (gate 0, context):** scored 2021-01-01 (after warm-up) .. 2026-09-30. Spot cells as W1;
  also the **perp implementation** of all 8 cells: spot close-to-close returns, minus `W * funding_d` (a long pays
  positive funding, a short receives it), at perp costs. The perp-spot basis change is ignored (an approximation,
  stated in FINDINGS).
- **W3, most recent unread window (monitor):** 2026-10-01..2026-12-21 (82 days), read once after this freeze.
  Funding ends 2026-11-30; perp cells in December 2026 carry zero funding (stated).

## Costs
One-way cost per unit of turnover:
- spot: 12 bp at 1x, 24 bp at 2x, 36 bp at 3x (R229's spot convention). 2x is close to the 2014-2018 retail taker
  fee at Bitstamp and GDAX (0.25%), so **W1 decides at 2x**;
- perp: 6 bp at 1x, 12 bp at 2x, 18 bp at 3x, plus funding at its recorded value.
Gross, cost, funding and net are reported for every cell, window and level.

## Statistics
Daily portfolio returns (one row per calendar day, so inference is clustered by day). For each cell, window and cost
level: mean bp/day, annualized return and vol (365 days), Sharpe, Newey-West t of the mean (Bartlett, 10 lags), max
drawdown of the compounded NAV, turnover per year, exposure. Alpha: OLS `r_cell = a + b r_VTBH` (VTBH at the same
cost level), Newey-West t of `a` (10 lags); the same against EWH. Per-year means. Hurdles: cash 1.13 bp/day and the
stake's bar 1.52 bp/day (`docs/reviews/yields_20261203.md`).

## Gates (verdict of R800, decided on W1 only)
**PASS (lane-native CONFIRMED, gate 1 on held-back history)** if all hold:
1. P at 2x: alpha against VTBH > 0 with Newey-West t >= 2.0;
2. P at 3x: alpha against VTBH > 0;
3. P at 2x: mean net > 1.52 bp/day;
4. breadth: P at 2x on the ex-BTC portfolio (ETH and the 18 coins, W1): alpha against VTBH > 0.

**PARTIAL** if 1 fails with t >= 1.0 and 2-4 hold. **NULL** otherwise.
W2 and W3 cannot change the verdict. W3 is a monitor: its read is reported once, with its power.

## Null and multiplicity
Newey-West t against a zero alpha, one-sided. No shuffled-replica null: the rule has no fitted parameter and the
control removes the drift and the vol scaling. Trials: 8 frozen rules (none selected; each read on W1, W2 and W3).
Program trials before this lane: 9,786,543 (`registry.program_trials()`, 2026-12-22). The runner reports the deflated
Sharpe of P (Bailey and Lopez de Prado: `lab.inference.expected_max_sr` with the null variance 1/T of a zero-skill
daily Sharpe, and `psr`) at N = 8 and at N = program trials. The DSR is reported, not gated.

## Power (assumed inputs, no data read)
Assumed residual vol of P on VTBH: 20%/yr (long about 60% of days at a 40% vol target gives P vol near 31% and a
correlation near 0.77 with VTBH). W1 has 2,556 BTC days (7.0 years). Minimum detectable alpha at 80% power for
t >= 2.0: (2.0 + 0.84) x 20% / sqrt(7.0) = **21.5%/yr (5.9 bp/day)**. Power at a true 25%/yr: 0.90; at 15%/yr: 0.49;
at 10%/yr: 0.25. W2 (about 5.4 years): MDE 24%/yr. W3 (82 days): MDE 120%/yr, so W3 is a monitor only.

## Forecast (outside view, written before the freeze)
- Family base rate: `scripts/base_rates.py --family charts --power 0.5 --alpha 0.023`: 0 passes in 20 decided,
  Laplace 0.05, P(pass) 0.05.
- Prior pi = 0.30 that the true 2013-2019 alpha is near 15-25%/yr: the BTC trend premium is documented on this era
  (Liu and Tsyvinski 2021 use 2011-2018), but VTBH already captures part of the crash protection, and later
  crypto lanes (R229, R242, R284) found little.
- Power about 0.5 at that effect. P(PASS) = 0.30 x 0.5 + 0.70 x 0.023 = 0.17; weighed with the family rate,
  **F320: P(PASS) = 0.12**. A pass on 2013-2019 is a replication on the era the literature used, not proof that the
  premium is alive: W2 and W3 say that.

## Evidence lineage and admission
Canonical method id: M1100 (new). Parents: M148/R229, M184/R242, M194/R237, M035 (PARTIAL: futures version not run).
One decision group: slow crypto trend. Samples already seen by parents: 2021-01..2026-09 (crypto, every coin here).
Fresh sample: 2013-01..2019-12 (no overlap with any parent). GATES.md `e7dd02fa…`: meets "held-back history" for
gate 1; dependent-null calibration, trimmed mean and leave-two-coins-out are not applied (time-series rule, HAC t);
there is no across-family selection control, so a pass stays exploratory until W3 and a forward lane agree.
Not checked: delisted coins, historical fee schedules by date, exchange outages, USDT discount in 2018.
