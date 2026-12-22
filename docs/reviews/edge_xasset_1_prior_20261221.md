# Track D campaign 1 (cross-asset, macro and spot): what the lab knows, and data access on 2026-12-21

This page opens track D of the 2026-12-21 campaign. It maps the prior rounds for the three planned lanes, records
which data sources answered on 2026-12-21, and reserves the id block. No lane statistic was computed for it.
Every round id below was checked against `registry/rounds.csv` (340 rows at dce427328).

## 1. What the lab already knows

**Searches run.** `python -m lab find` for CPI, payroll, FOMC, release, straddle, event vol, Aave, lending and
stablecoin yield, plus a text search of `registry/rounds.csv` titles and notes. Results:

- No round reads crypto price windows in the minutes after a US CPI, payrolls or FOMC release. M290 (scheduled-release
  reactions in crypto perps, CPI/NFP/FOMC, first 5-60 min continue or reverse) is UNTESTED in `registry/methods.csv`.
  The only release rounds are on EIA energy reports in TradFi perps: R368 eventdrift_v1 (DONE),
  R369 eventlag_fwd (forward, PENDING) and R370 cmelead_v1 (PENDING), all in `experiments/`.
- No round splits an option premium by event day. O3b ([review](o3b_daily_vrp.md)) measured the one-day BTC ATM
  straddle by weekday 2022-01..2026-10 (Saturday rich, Sunday cheap) on the aggregate only.
- One round touched DeFi lending yields, as a benchmark only: R483 carryhurdle_v1 (CONFIRMED, 12 trials) used
  Aave v3 Core USDC and USDT DefiLlama /chart bodies and sUSDe (8.81%/yr over 2024-02-17..2026-09-30, 4.72%/yr from
  2025-04; sUSDe is not offered to EU residents). R557 borrow_carry_v1 (REGISTERED, PENDING) uses Aave as the
  borrow leg of a carry trade, not as the yield itself. M478 (USDC/USDT lending rates as the carry benchmark) is TESTED.

**Options (family 'options' decided 0 of 14 in the [family ledger](family_ledger.md)).**
R209 vrp_v1 (DVOL minus realized vol as a timing signal, holdout fails), R307 rrskew_v1 (risk reversal timing, fails),
R385 dvolbeta_v1 (fails t and without-best), R409 vrpsell_v2 (delta-hedged weekly short straddle, NULL: net 1x
-12.2 bp/week BTC, gross +44.0 bp/week, break-even at 0.78x of costs), R410 vrpexec_v1 (maker legs, NULL),
R411 dvolvrp_v1 (DATA_PASS, 0 trials: DVOL exceeds next-30d realized vol by 8.15 points for BTC, shrinking to +0.7
in 2026), R292 dealerflow_v1 (wrong-sign gamma), R416 gexfilter_v1 (NULL), R539 gex_close_v1 (T1 NULL) and
R540 gex_autocorr_v1 (NULL). The variance premium exists in DVOL but has not paid after costs in any short-vol rule.

**Macro clocks.** R185 atlas_v1 (M114 clocks, gross only, nothing confirmed), R242 tsbattery_v1 (pre-FOMC drift
+0.5 bp/day, t 0.38, 24 events, under M191). M310 (vanna after FOMC) is QUEUED. M450 (second-stage FX drift after
releases) is BLOCKED for lack of CME FX data.

**Stock perps and TradFi carry.** R547 stockperp_gap_v1 (FINDINGS: FAIL, 0.41 bp/day, the Kraken-xyz gap changed
sign in July 2026), R462 xyzwknd_v1 (PARTIAL), R530 xyzbal_fwd (forward, RUNNING), R371 usopen_fwd and
R474 tltcarry_fwd (forward).

**Yield.** R483 above; R446 dexvault_v1 and R447 llpstake_v1 (forward, RUNNING; HLP/LLP about 3 bp/day in sample,
see [approach_yield_20261203.md](approach_yield_20261203.md)); R551 pendle_pt_fix_v1 (PENDING); R553 lst_discount_v1
and R555 lst_fwd_v1 (LST discount). The money bar is 1.52 bp/day of stake against cash at 1.13 bp/day
([yields_20261203.md](yields_20261203.md)).

## 2. Data access probed on 2026-12-21

- **Deribit history server** (`history.deribit.com`, `get_last_trades_by_currency_and_time`, kind=option). Bisection
  over 2024-11-15..2024-12-15 by whole UTC days: 2024-11-18, 11-19 and 11-20 return no trade; **the first day with
  BTC option trades is 2024-11-21** (first trade 00:00:02 UTC, BTC-22NOV24-95000-P). ETH options also start on
  2024-11-21 (00:01:57 UTC). 2024-06-01 and 2023-01-10 return nothing for options, and BTC futures return nothing on
  2024-06-01. Option lanes on Deribit trades therefore have 2024-11-21..now only; the lab's older deribit_trades
  folder is not on disk.
- **Binance option EOHSummary** (`data.binance.vision`) covers 2023-05-18..2023-10 only (BTC, ETH, BNB, XRP, DOGE).
  Binance UM monthly 1m klines answer 200 (BTCUSDT 2025-01 checked); `fapi.binance.com` REST returns 451.
- **DefiLlama** `yields.llama.fi/chart/<pool>` is back: the Aave v3 Core USDC pool
  (aa70268e-4b52-42bf-a116-608b370f9501) returned a series ending 2026-12-21T18:01Z (APY 3.49%). R483 had noted the
  endpoint stopped on 2026-11-13. `/pools` also answers.
- **FRED** `fredgraph.csv` gives curl's default agent an HTTP 200 whose body is an "Access Denied" page, and a
  browser User-Agent timed out after 60 s. It is not usable from this sandbox. `api.stlouisfed.org` needs a key.
- **ALFRED** `alfred.stlouisfed.org/graph/alfredgraph.csv?id=CPIAUCSL&vintage_date=YYYY-MM-DD` returns the CSV
  (vintage 2025-01-20 ends 2024-12-01, 317.685). It can date CPI and payrolls (PAYEMS) release vintages.
- **BLS** `bls.gov` returns 403 to curl, with the default agent and with User-Agent 'lab/1' (which worked in
  `research/intake/bls_schedule_20261103/receipt.json`).
- **Federal Reserve** `fomccalendars.htm` returns 200. `lab/sessions.py` already holds FOMC statement days 2021-2026.

Added during the data feature (FEAT-002, 2026-12-21 18:36-19:01 UTC):

- **BLS failed a second time**: `https://www.bls.gov/schedule/news_release/bls.ics` with User-Agent 'lab/1' returned
  HTTP 403 at 18:47 and 18:49 UTC. The release calendar uses the archived copy
  `research/intake/bls_schedule_20261103/schedule.ics` for clock checks; 2027 CPI and payroll dates are left for the
  forward lane to add.
- **ALFRED with a browser User-Agent** (`Mozilla/5.0 ...`) or 'lab/1' timed out after 40 s at 18:45 UTC; curl's
  agent (`curl/8.5.0`) gets the CSV in about 10 s. One request accepts up to 12 vintages
  (`id=S,S,..&vintage_date=d1,d2,..`); more are cut to the first 12.
- **coins.llama.fi/chart** refuses `span` above 500 points (HTTP 400, "exceeds the maximum of 500"); the fetcher
  pages in 500-day steps.

## 3. Lanes planned for this campaign

- **R750 d_macro_release_v1:** after US CPI, payrolls and FOMC releases, does the first 5-60 minute BTC/ETH perp move
  continue or reverse over the next hours, net of 1x/2x/3x costs, against the same clock on non-release days (M290).
- **R751 d_event_vol_v1:** is the one-day BTC ATM straddle priced at Deribit trade IVs richer on release days than on
  matched ordinary days, from 2024-11-21 on (the O3b measurement split by event day).
- **R752 d_defi_yield_v1:** does stablecoin lending (Aave and other large DefiLlama pools) beat cash and the
  1.52 bp/day bar after gas, depeg and protocol-risk haircuts.

## 4. Id block

Rounds R750-R799, methods M1050-M1099, lane folders `experiments/d_*`. None of these ids existed in the registries
at dce427328.
