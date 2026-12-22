# PREREG: d_weekday_vol_v1. The Deribit one-day straddle by weekday, repriced at the measured cost (M1053)

- **Registry id:** R755
- **Owner (single writer):** unit XASSET2 of campaign wave 2 (branch `kiro/edge-xasset-1`)
- **Date registered (UTC):** 2026-12-22
- **Code:** `scripts/run_d_weekday_vol.py`, tests `tests/test_run_d_weekday_vol.py`; measurement imported unchanged
  from R751's frozen `scripts/run_d_event_vol.py` (R751 PREREG sha d1215d4e…)
- **Queue:** M1053, rank 1 of `docs/reviews/edge_xasset_1_summary_20261221.md` section 7. Family: options.
- **Gate:** 0 (in-sample read of a window that O3b and O7 already aggregated by weekday and year; see Sample limits).

Freeze with `lab.prereg.freeze()` before any statistic on implied vols, prices, moves or spreads. After that, this file
is never edited.

## Question
At the cost R751 measured for a taker one-day ATM straddle on Deribit (about 8 bp of spot for BTC, 10 bp for ETH),
does the one-day BTC/ETH ATM straddle earn a net return when it is **sold on Saturday** (T1, entered Saturday 10:00
UTC, expiring Sunday 08:00) or **bought on Sunday** (T2, entered Sunday 10:00, expiring Monday 08:00), at **2x and
3x** of that cost, over 2024-11-21..2026-11-29?

## What the lab already knows (read before this file)
- **O3b** (`docs/reviews/o3b_daily_vrp.md`, BTC) and **O7** (`docs/reviews/o7_eth_daily_vrp.md`, ETH), 2022-01..2026-10,
  entry 09:00, the lab's older trade folder, a reference cost of 16 bp: Saturday is rich (move − premium −47.8 bp BTC,
  t −7.34; −40.6 ETH, t −3.88), Sunday is cheap (+21.0 BTC, t 1.83; +52.1 ETH, t 2.99). The Saturday edge decays by
  year (BTC −118.5, −56.6, −21.5, −40.1, +14.6 for 2022..2026; ETH −109.2, −44.4, −3.3, −41.8, +7.8). Sunday flips in
  2026 (BTC +20.4, +66.2, −35.3 for 2024..2026; ETH +38.2, +127.9, −2.4).
- **R751** (`experiments/d_event_vol_v1/FINDINGS.md`): same window, same instruments, event days only. NULL. Its
  by-product is the measured cost: half-spread from signed taker IVs (BTC 0.35-0.53 vol points, ETH 0.90-1.26) plus
  6 bp of taker fees, **a lower bound** for a fixed-clock taker (note of 2026-12-21). Hence the decision at 2x and 3x.
- Options family: 0 passes in 15 decided (`scripts/base_rates.py --family options`): R209, R307, R385, R409, R410,
  R411, R416, R539, R540, R751 and others, all NULL or not tradable.

## The one-page approach
1. **Economic question.** Do option sellers overcharge for the quiet Saturday session (no CME, no US cash market) and
   undercharge for Sunday evening, when CME futures reopen at 18:00 New York and Asia opens?
2. **Payers.** T1: weekend hedgers who keep paying a weekday-like premium for a session that moves less. T2: sellers
   who price Sunday off the quiet weekend and miss the reopen.
3. **Barrier.** The cost: about 9 bp a straddle at 1x (R751), so 18 bp at 2x and 27 bp at 3x, against a Saturday
   premium of about 125 bp (BTC, O3b).
4. **Fermi.** O3b's full-sample Saturday edge (44 bp gross, BTC/ETH mean) would leave 26 bp at 2x. Over 106
   Saturdays in 739 days that is 3.7 bp per calendar day of stake, well above the bar (1.52). The year rows weighted
   to this window give only about 16 bp gross, under the 2x cost.
5. **Edge over others.** None private. Public trades with signed taker sides; the measured cost.
6. **Cheapest decisive observation.** One run on data on disk.

## Data
- **Options:** `data/deribit_windows/<BTC|ETH>/<YYYY-MM>.parquet` (`docs/provenance/deribit_windows.json`, every
  BTC and ETH option trade in D 07:00-11:00 UTC, 2024-11-21..2026-12-20, history.deribit.com).
- **Prices:** `data/klines_1h/<BTC|ETH>USDT.parquet` (`docs/provenance/klines_1h_xasset.json`, Binance USD-M 1h,
  to 2026-11-30 23:00).
- **Settlement (second source):** `data/deribit_delivery/<btc_usd|eth_usd>.csv` (`docs/provenance/deribit_delivery.json`,
  Deribit `public/get_delivery_prices`, fetched 2026-12-22 by `scripts/fetch_deribit_delivery.py`, 762 dates each,
  2024-11-20..2026-12-21). This is the price that settled the options.
- Every data folder is checked file by file against its provenance record before and after the run.

## Rule (frozen)
- **Window, IV, premium, move, cost: R751's, imported unchanged** (`scripts/run_d_event_vol.py`): dates D
  2024-11-21..2026-11-29; implied IV = amount-weighted IV of trades in [D 08:00, D 10:00) expiring D+1 08:00 with
  strike within ±2% of the trade's index price, a coin-day skipped under 5 BTC / 100 ETH traded; premium =
  0.7979 × IV × √(22/8760) in bp of spot; move = |ln P(D+1 08:00) / P(D 10:00)|, P(t) = Binance close of the bar
  opening t − 1 h; cost at 1x = coin-year half-spread (mean over days of half the amount-weighted IV of taker buys
  minus taker sells, screen trades, priced with the premium formula, floored at 0) + 3 bp taker fee a leg capped at
  12.5% of the leg (premium / 2) + 1.5 bp delivery on Friday expiries only (none here: Saturday and Sunday options
  expire Sunday and Monday). The release calendar is not used: no scheduled US release falls in (Sat 10:00, Mon 08:00].
- **T1, D a Saturday:** short straddle, net = premium − move − m × cost.
- **T2, D a Sunday:** long straddle, net = move − premium − m × cost.
- A day's value is the mean over the coins that qualify that day: one observation per calendar day (inference is
  clustered by day).
- **Robustness legs (frozen, part of PASS):**
  - (a) **weekday cost:** the half-spread measured on the trial's own weekday (coin-year mean over that weekday's
    two-sided days) in place of the all-day coin-year one;
  - (b) **native move:** |ln delivery(D+1) / index(D 10:00)|, delivery = Deribit's published price, index = the
    index price of the coin's last option trade in [D 09:30, D 10:00); a coin-day without either is left out of
    this leg only.

## Verdict rule (each trial)
- **PASS** if all hold:
  - mean net at **2x** > 0 and mean net at **3x** > 0;
  - plain day-level t of the 2x net ≥ **2.0** (sd ddof 1);
  - mean over the sd of 10,000 Politis-Romano stationary-bootstrap means of the 2x net, days in time order
    (`lab/inference.boot_means`, mean block 3, seed 755) ≥ **2.0**;
  - mean 1x net without the single largest day > 0;
  - mean 2x net > 0 in each half: H1 = D < 2025-11-25 (2024-11-21..2025-11-24), H2 = D ≥ 2025-11-25;
  - mean 2x net > 0 under leg (a) and under leg (b).
- **NULL** if not PASS and the gross (m = 0) |t| < **1.0** (a t that cannot be computed counts as NULL).
- **FAIL** if not PASS and the gross t ≤ −1.0 (the trial's side loses before costs).
- **PARTIAL** otherwise (gross t ≥ 1.0 without a PASS).
- **What a verdict buys.** PASS: a forward lane (new id, a 10:00 quote recorder plus forward trades) is worth a slot;
  no money. PARTIAL with mean net > 0 at both 2x and 3x: the same, labelled exploratory. Anything else closes the
  hold-to-expiry weekend one-day straddle at taker cost for BTC and ETH.
- **Yield line:** net bp per day of stake = sum of day nets at m / 739 calendar days (an overlay on a stake that
  holds cash on the other days), at 1x, 2x, 3x, against cash 1.13 and the bar 1.52 bp a day
  (`docs/reviews/yields_20261203.md`).

## Reported, not decided on
- The repriced weekday table: every weekday × both sides, n, gross mean and t, net at 1x/2x/3x (R751's cost). Any
  cell other than T1 and T2 is post hoc and needs a new lane on new data.
- By coin, by year, the fresh tail D ≥ 2026-11-01 (after O3b/O7's window), largest and worst day, skew, share of
  positive days, cost by weekday, the Binance-versus-Deribit settlement check (median, p95, max of
  ln P1 / delivery in bp).

## Power (before the freeze; `python scripts/run_d_weekday_vol.py power`, no IV, price or move read)
- Qualifying days (traded amounts only): Saturdays 106 (BTC 106, ETH 103; halves 53/53), Sundays 106 (BTC 106,
  ETH 105).
- sd of a coin-day (move − premium) from O3b/O7's published rows (sd = |mean| √n / |t|): Saturday BTC 102.6, ETH
  164.0; Sunday BTC 180.7, ETH 273.3 bp. Two-coin day sd at an assumed BTC-ETH correlation of 0.8: Saturday 126.8,
  Sunday 215.9; standard error of the mean over 106 days 12.3 and 21.0 bp.
- **Minimum detectable effect** (t ≥ 2 at 80% power, cost 9 bp at 1x): T1 needs a 2x net of 35.0 bp, a gross of
  **53 bp** (62 bp for t ≥ 2 at 3x); T2 needs a 2x net of 59.6 bp, a gross of **78 bp** (87 at 3x).
- Simulated P(PASS) on the t, 3x, and halves legs (iid normal days; the bootstrap, largest-day and robustness legs are
  not simulated, so these are upper bounds):

| Gross bp | T1 sd x1 | T1 sd x1.5 | T2 sd x1 | T2 sd x1.5 |
|---|---|---|---|---|
| 20 | 0.035 | 0.031 | 0.030 | 0.028 |
| 40 | 0.410 | 0.212 | 0.176 | 0.101 |
| 60 | 0.911 | 0.598 | 0.497 | 0.254 |
| O3b/O7 2022-2026 effect (T1 44.2, T2 36.6) | 0.543 | 0.280 | 0.139 | 0.083 |
| O3b/O7 year rows weighted to this window (T1 15.9, T2 41.1) | 0.015 | 0.018 | 0.190 | 0.107 |

- **Reading.** T1 can decide the full-sample O3b edge (54% power at 44 bp) but not the window-weighted one. T2 is
  underpowered at every plausible effect: **for T2 this lane is a futility screen, not a decider.** A NULL on T2 does
  not show that Sunday is fairly priced; it shows that two years cannot show it at taker cost.

## Sample limits (stated honestly)
- O3b and O7 read 2022-01..2026-10 weekday and year aggregates of the same straddle (entry 09:00, the older trade
  folder). This window overlaps them from 2024-11-21 to 2026-10-31. Only D 2026-11-01..2026-11-29 (four Saturdays,
  five Sundays) is after their window. **Gate 0.**
- R751's `results/days.csv` holds every coin-day of this window (premium, move, cost). I did not open it before the
  freeze. Before the freeze I read: O3b/O7 tables, R751's FINDINGS and PREREG, the power output above (counts from
  traded amounts), the delivery-price API's first three rows (dates 2026-12-19..21, outside the window) and the first
  two CSV rows (2024-11-20, 2024-11-21; the latter is the expiry of D 2024-11-20, outside the window).
- Two years is short for an options lane; the Deribit public history starts 2024-11-21 (Track D campaign 1).

## Feature lineage and point-in-time availability

| Feature / formula | Parent fields | Provider, venue, instrument, units | Window and close rule | Computed time | Available by decision time? | Coverage | Missing rule |
|---|---|---|---|---|---|---|---|
| implied IV | iv, amount, instrument_name, index_price, timestamp | Deribit trades, BTC/ETH inverse options, % | [D 08:00, D 10:00), expiry D+1 08:00, ±2% | D 10:00 | yes | 2024-11-21..2026-11-29 | under 5 BTC / 100 ETH: coin-day skipped |
| premium | IV | formula, bp | 22 h | D 10:00 | yes | as above | as above |
| P0, P1, move | close | Binance USD-M 1h | bars opening D 09:00 and D+1 07:00 | D+1 08:00 | P0 is the entry; P1 is the outcome | to 2026-11-30 | missing: coin-day skipped |
| native move | index_price, delivery_price | Deribit trades; Deribit delivery prices | last trade in [D 09:30, D 10:00); D+1 settlement | D+1 08:00 | outcome | 2024-11-20..2026-12-21 | missing: coin-day left out of leg (b) |
| half-spread (all days) | iv, amount, direction, block/combo/liquidation ids | Deribit trades, vol points | coin-year mean of daily buy − sell IV | year end | **no**: a cost estimate from the whole year, never a signal | per coin-year | no two-sided day: coin-day skipped |
| half-spread (weekday) | as above | as above | coin-year mean over the trial's weekday | year end | **no**: cost estimate | per coin-year-weekday | no two-sided day: coin-day left out of leg (a) |
| fees | premium | Deribit fee page (research/intake/deribit_fees_20261221) | per straddle | entry | yes | all | none |
| weekday | D | calendar | UTC date | before D | yes | all | none |

## Multiplicity
Two trials (T1, T2), one decision family (weekday one-day straddle). They were chosen from O3b/O7's 14 weekday-coin
cells because they were the extremes: a selection the gate-0 label carries. The weekday table, by-coin, by-year and
tail numbers are reported, never decided on. Program trials before this round
(`lab.registry.program_trials('registry/rounds.csv')`): **9,785,971**; after: 9,785,973. The raw sum is
bookkeeping, not an independent-test count.

## Forecast (outside view, written before the freeze)
- **Family: options**, 0 passes in 15 decided (Laplace 0.06, implied prior 0.19 at power 0.3).
- **T1.** π = 0.15 that the Saturday short still earns ≥ 53 bp gross in this window (the edge decays every year and
  O3b's 2026 row is the wrong sign); power about 0.5 at that size; α about 0.001. P(PASS) ≈ 0.15 × 0.5 + 0.001 ≈
  **0.03** after the robustness legs (F340). P(mean 2x net > 0) = **0.40** (F342).
- **T2.** π = 0.15 for ≥ 78 bp; power 0.5 there; P(PASS) ≈ **0.08** allowing for effects between 40 and 78 bp
  (F341). P(mean 2x net > 0) = **0.65** (F343): the year rows weighted to the window imply 41 bp gross.
- **Under 10% P(PASS):** worth its cost because it is one run on data on disk (half a session), it answers the
  summary's rank-1 question at the measured cost, and a NULL closes the weekend straddle rung for taker execution.

## Stop rules
- One run. `results/.read_started` blocks a second.
- No new hours, weekdays, coins, costs or legs after the run. A changed idea is a new lane id.

## Inputs

| File | sha256 |
|---|---|
| `scripts/run_d_weekday_vol.py` | b353c7c919f7e9c1e0fb663e949793d0a800c05db1a4fea713bd8b6e3e9c4970 |
| `tests/test_run_d_weekday_vol.py` | e3dc9dfd63436d65e697f31a6a499d30860bb99d142710fdeecf2fdb053daa46 |
| `scripts/run_d_event_vol.py` | 6a003deb1c621e555c4be5db87def6820dce5f9e302bdde3b76579d272f6f3ad |
| `scripts/fetch_deribit_delivery.py` | c77247a25ab740396f2e0db641ee5472abea69c391e35e10075b4835e9d8e4fa |
| `lab/prereg.py` | 3574d23d3218e86f32305e670c492091bc2d6aa65d2e8a72675be3971b66c508 |
| `lab/inference.py` | 96053b6a8ba4e22469acfa4da4fb59f1d56e610e5b18460a50e40e82da8d4a6f |
| `docs/provenance/deribit_windows.json` | 8e6691a10eaf74c3d88aea21cf163a0d08dfd513069c140f6f378f68296fe36f |
| `docs/provenance/klines_1h_xasset.json` | aa0ea9ff8abdb099608cbe955ea76e079dbed8cd89bce922602db4cf6a47abbd |
| `docs/provenance/deribit_delivery.json` | 0ac6c740817074e6c0d79383dd4f64079f2c5db24976d5e398b55c5d6051b62c |
| `docs/GATES.md` | e7dd02fa43747598959838677cb413578ce8f7cfee59704bd20e4fdfca15a926 |
| `docs/reviews/o3b_daily_vrp.md` | aa8f5fdced2eb4a60667aea63e95381ea75ba9c77022a8efbf7f06b6431455f4 |
| `docs/reviews/o7_eth_daily_vrp.md` | 5063abfe6120d80571f15bb7385f544ac98781ef1fa4a8c100385a2a12a0a94a |
| `experiments/d_event_vol_v1/PREREG.md` | d1215d4e784a6b673347dc6f21b9c2f10fa605c6aa9ad745fc169b3c4a9a1a88 |
