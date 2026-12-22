# PREREG: b_liqflow_v1. A delayed passive fade of forced-liquidation bursts on Binance, Bybit and OKX perps

Freeze with `lab.prereg.freeze()` before any statistic. After that this file is never edited; a changed idea is a new
lane with a new id.

- **Registry id:** R650
- **Method:** M950 (new; the historical form of M435, which asked the same question on the live Bybit tape)
- **Owner (single writer):** the Track B (forced flows) worker of campaign edge-flows-1, branch `kiro/edge-flows-1`
- **Date registered (UTC):** 2026-12-21

## Question
After a burst of forced-liquidation prints on a USDT perp (BTC, ETH, SOL, XRP, DOGE on Binance USDT-M, Bybit linear,
OKX swaps), does a passive limit order that fades the burst, posted d = 5 s after the burst reaches us and closed as a
taker 300 s after its fill, earn a positive mean net of VIP0 fees and half the spread at **2x** cost, with a
calendar-day-clustered one-sided t of at least 2.0 on the 54 dev days?

## The one-page approach
0. **What the lab knows.** Every earlier cascade lane used hourly or daily proxies traded as a taker hours later, and
   all are NULL: R206 (Gate liquidation spikes: long cascades continue at 4-24 h, short squeezes revert +10 to +26 bp a
   day gross but below cost), R252, R255, R303, R388. M435 queued the second-clock version on the live Bybit tape (no
   history). The scout `docs/reviews/room_20261126b/scout_liquidation.md` found no lab test of the flow itself. No lab
   file has a price statistic around a Tardis liquidation print.
1. **Economic question.** A liquidation engine sells (or buys) at market whatever the price. It pays for immediacy.
   Does a liquidity provider who arrives a few seconds late, and waits passively for the flow to come to it, earn
   that premium, or is it run over (adverse selection: cascades continue)?
2. **Mechanism.** Liquidation orders are IOC market orders by the venue's engine (Binance, Bybit and OKX
   liquidation pages). They are not informed about value, but they cluster: one liquidation moves the price into the
   next stop band. The fade earns if the burst overshoots and the book refills within minutes.
3. **Barrier.** Market makers are already in the book, at 0 to 1 bp a side; a retail account pays 2 bp maker and
   5-5.5 bp taker. The public liquidation stream arrives about 1-3 s late on Bybit and OKX (audit below), so the
   first seconds of the bounce, if any, belong to faster desks.
4. **Fermi.** Cost per round trip at 1x is about 7-7.5 bp of fees plus about 0.5-3 bp half spread; at 2x about
   15-20 bp. A pass at 2x with about 300 fills and a per-trade sd near 40 bp (assumed; minutes-scale moves on alt perps
   during cascades) needs a net mean of roughly 2 x 40 / sqrt(300) x 1.5 (clustering) = 7 bp at 2x, so a gross near
   25 bp a trade at 300 s. That is large for a fill that is adversely selected by construction.
5. **What we see that others do not.** Nothing private. The Tardis first-of-month files are free and public.
6. **Cheapest decisive observation.** This replay on the files already held, with the newest 18 days sealed.

## Data
- `data/tardis_free/` (provenance `docs/provenance/tardis_free.json`, fetched 2026-12-21 by
  `scripts/fetch_tardis_free.py`; sources review `docs/reviews/edge_flows_1_sources_20261221.md`):
  - `liquidations/<exchange>/<YYYY-MM-01>.csv.gz`: Tardis grouped PERPETUALS liquidation files, raw. Columns
    exchange, symbol, timestamp, local_timestamp (microseconds), id, side, price, amount. Tardis side `sell` = a long
    liquidated (forced sell); `buy` = a short liquidated (forced buy) (docs.tardis.dev data types page).
  - `bars100ms/<exchange>/<SYMBOL>/<YYYY-MM-01>.parquet`: 100 ms bars built from Tardis trades on the exchange
    timestamp (t_ms bucket start, first, last, low, high, buy_qty, sell_qty, buy_notional, sell_notional, n; side is
    the taker's; OKX quantities in contracts, notionals in USDT).
  - `okx_instruments.json`: OKX ctVal (BTC 0.01, ETH 0.1, SOL 1, XRP 100, DOGE 1000), current values, assumed
    unchanged since 2021.
- **Dev days:** the 54 first-of-month days 2021-01-01..2025-06-01. **Sealed holdout:** the 18 days
  2025-07-01..2026-12-01. The runner hard-codes both lists; every loader raises before opening a file whose day is not
  in its stage's list (tested). No 2020 file exists in the folder and none is read (reserved sample, docs/GATES.md).
- **Missing bars (pre-listing, HTTP 400 at Tardis):** Bybit SOLUSDT and DOGEUSDT 2021-01..06, Bybit XRPUSDT
  2021-01..05, OKX SOL-USDT-SWAP 2021-01. Those symbol-days are skipped (17 of the dev symbol-days on Bybit, 1 on OKX).
- Every file the runner opens is checked against its sha256 in the provenance record first.
- **Bybit** files include inverse contracts; only the five USDT linear symbols are used. **Binance**: after
  2021-04-27 the forceOrder stream shows at most the latest liquidation per symbol per 1000 ms, so Binance
  liquidation notional is under-recorded; Binance therefore has very few events (audit).

## What the author has seen (counts only, dev days, before this freeze)
No price, return, fill or spread statistic after any liquidation has been computed. The audit
(`/projects/sandbox/.uv/flows_b_audit*.py`, outside the repo; logs `.uv/logs/flows_b_audit*.log`) read the
liquidation files and the bars' minute notionals only:
- Universe liquidation rows on dev days: Binance 345,438; Bybit 113,109; OKX 163,485.
- Print lag (local_timestamp - timestamp), all universe prints, p5/p25/p50/p75/p95: Binance 5/8/11/15/145 ms;
  Bybit 43 ms/0.23 s/0.83 s/15.9 s/10.9 h; OKX 0.39 s/1.0 s/16 s/1.3 h/12.5 h. The hour-scale tail is 2021 (Bybit
  2021 median 23 s; OKX 2021 median 47 min: Tardis then captured some liquidations late). From 2022 the medians are
  0.2-0.7 s (Bybit) and 0.25-14 s (OKX); 2024-2025 Bybit 0.2-0.3 s, OKX 0.75-0.8 s.
- **Event counts were the reason K changed from the planned {3, 10}.** With the planned K the dev days hold almost
  no events (K = 3: 208 events, Binance 1, 147 actionable; K = 10: 42 events, Binance 0), so the lane would have been
  INSUFFICIENT by construction. K is chosen here on counts only, over the grid 0.01, 0.03, 0.1, 0.3, 1, 3 (events with
  the 120 s merge, all dev days; actionable = received within 60 s):

| K | Binance | Bybit | OKX | pooled actionable | calendar days with an event |
|---|---|---|---|---|---|
| 0.01 | 4,161 | 7,528 | 8,662 | 19,356 | 54 |
| 0.03 | 1,121 | 4,734 | 5,450 | 10,542 | 54 |
| **0.1** | **238** | **2,473** | **2,704** | **4,874** | **54** |
| 0.3 | 57 | 1,125 | 1,168 | 2,005 | 54 |
| **1** | **8** | **425** | **337** | **618** | **54** |
| 3 | 1 | 127 | 80 | 147 | 34 |

- At K = 1 (primary): actionable events Binance 8, Bybit 359 (66 late), OKX 251 (86 late); sides sell/buy: Bybit
  203/156, OKX 141/110; by year 2021..2025 Bybit 213/68/37/22/19 and OKX 117/44/48/32/10; median burst 178,928 USD;
  actionable lag p50/p90: Bybit 3.0/27.9 s, OKX 2.6/17.4 s, Binance 12/49 ms. 2021 holds about half the events.
- At K = 0.1: actionable 4,874 (Binance 238, Bybit 2,256, OKX 2,380), median burst 57,858 USD.
- The largest single calendar day holds 9% of the K = 1 actionable events.

## Feature lineage and point-in-time availability

| Feature / formula | Parent fields | Provider, venue, instrument, units | Window and close rule | Computed time | Available by decision time? | Coverage | Missing rule |
|---|---|---|---|---|---|---|---|
| liq_usd | price, amount (OKX x ctVal) | Tardis liquidations, venue perp, USD | per print | exchange timestamp; known at local_timestamp | yes, at A (below) | five USDT perps, three venues | symbol-day without bars skipped |
| burst S(t) | liq_usd same side | as above | sum over prints with timestamp in (t - 10 s, t] | t | yes at A = max local_timestamp of those prints | as above | none |
| med60(m) | buy_notional + sell_notional | Tardis trades as 100 ms bars, USDT | median of the 60 complete UTC minutes m-60..m-1 of the same day | start of minute m | yes (closed minutes before the print's minute) | minute 60 onward each day | a minute without trades counts 0 |
| event | S, med60 | | first print with S >= K x med60(minute); then none for 120 s on (venue, symbol, side) | t | at A | | first 60 minutes of a day: no event |
| limit | bar last, taker vwap | bars | last trade of the last bar ending at or before T0 = A + d; buy limit = min(last, latest taker-sell vwap of bars ending in (T0 - 10 s, T0]); sell limit mirror | T0 | yes | | no bar in the 60 s before T0: `stale`, no order |
| fill | bar low / high | bars | first bar starting at or after T0 and before T0 + 30 s with low < limit (buy) or high > limit (sell), strictly; filled at the limit at that bar's end F | F | the order was live from T0 | | none: `unfilled`, no trade, no cost |
| exit mid | bar taker vwaps | bars | at X = F + h: mean of buy and sell vwap of the last two-sided bar ending in (X - 10 s, X]; else the last trade | X | at X | | X past the day's last bar: `no_exit`, dropped and counted |
| half spread | bar taker vwaps | bars | 0.5 x median over two-sided bars ending in (X - 300 s, X] of max(0, buy vwap - sell vwap) / mid, at least 10 bars; else the same over the 60 min before t | X | yes | | none either way: `no_exit` |

All inputs are point-in-time on each venue's own tape. This is a venue-own-universe lane of five coins that were
listed through the whole sample except the pre-listing gaps above; there is no cross-sectional ranking, so no
survivorship score applies.

## Rule and search space (12 scored cells)
- **Event threshold K** in {0.1, 1} times the median 1-minute traded notional (chosen above on counts only).
- **Delay d** in {1, 5, 10} s after the actionable time A (A = the latest local_timestamp of the window's prints).
- **Events received more than 60 s after their exchange time** (A - t > 60 s) are `late` and not traded in any cell.
- **Trade.** After forced sells, buy; after forced buys, sell. Passive limit as in the table; fill window 30 s; one
  order per event; no partial fills, no queue model (a fill needs a strict trade-through).
- **Hold h** in {30, 300} s after the fill; exit as a taker at the exit mid crossed by the half spread.
- **Gross** = direction x ln(exit mid / limit) x 1e4 bp. **Cost at 1x** = maker fee + taker fee + half spread (bp).
  **Net at kx** = gross - k x cost, k = 1, 2, 3.
- **Primary cell (fixed now): K = 1, d = 5 s, h = 300 s, both sides, all three venues pooled.**
- Trials: K(2) x d(3) x h(2) = **12**. Not scored (diagnostics): side splits of every cell, per-venue, per-coin and
  per-year splits of the primary, and the **exchange-clock** version (orders at t + d on the exchange timestamp, not
  actionable) that shows what the reception lag costs.
- Positions on different events may overlap; each trade is scored on its own (no capital or position limit).

## Cost
VIP0, no rebates, no BNB or token discounts (bp, maker / taker):
- Binance USDT-M futures: 2.0 / 5.0 (binance.com/en/fee/futureFee, regular user; the page is script-rendered and
  could not be fetched here on 2026-12-21; value as published on the fee page and used in the lab before,
  `docs/reviews/room_20261125b/options_archive.md:188`).
- Bybit USDT perpetuals: 2.0 / 5.5 (bybit.com help-center article "Trading Fee Structure", VIP 0 row, fetched
  2026-12-21: Perpetual & Expiry Contracts taker 0.0550%, maker 0.0200%).
- OKX USDT swaps: 2.0 / 5.0 (okx.com/fees, regular user Lv1; script-rendered, not fetched here; value as published).
- Plus the half spread estimated as above. Scored at 1x, 2x and 3x of the whole cost. Unfilled orders cost nothing.
  Funding is ignored (holds of 30 s to 5 min).

## Inference
- **Unit:** the calendar day. All venues on one first-of-month day share the same market, so the venues of one day
  form one cluster (54 dev clusters). The exchange-day clustered t (162 clusters) is reported beside it.
- **Primary statistics at 2x:** mean net per filled trade; one-sided day-clustered t (CR1); 5% trimmed mean (5% cut
  from each tail of trades); leave-two-days-out minimum (the smallest mean after dropping any 2 of the 54 days);
  day bootstrap p (10,000 resamples of days with replacement, seed 650, one-sided, centred).
  `lab/dependent_null.py` is not used: its kernels take a complete 273 x 3 daily panel. First-of-month days are a
  month apart, so the day bootstrap treats them as independent; within-day dependence is in the cluster.
- **Across the 12 cells:** Romano-Wolf step-down p at 2x (`lab/formulas.py` `romano_wolf`) on the same day draws,
  with t* = (bootstrap mean - mean) / clustered se. Reported, not part of the gate (the primary is fixed).
- **Program trials** from `lab.registry.program_trials('registry/rounds.csv')`: 9,785,964 before this round, 9,785,976
  after it.

## Gates (written as numbers)
- **Gate 0 (dev, 54 days), primary cell at 2x, all must hold:**
  1. at least **200** filled trades;
  2. net mean > **0**;
  3. day-clustered one-sided t >= **2.0**;
  4. 5% trimmed mean > **0**;
  5. leave-two-days-out minimum > **0**;
  6. net mean > 0 on at least **2 of the 3 venues**, where a venue with fewer than 20 primary fills does not count as
     positive (so with Binance's few events, Bybit and OKX must both be positive).
- **Holdout read rule (frozen):** the holdout stage runs **only if gate 0 passes**, and only after
  `results/dev_verdict.json` and the FINDINGS dev section are written. If gate 0 fails, the holdout stays sealed for a
  later lane, and FINDINGS says so. The runner refuses the holdout without a dev verdict with gate 0 passed, and runs
  it at most once (`results/.holdout_read_started`).
- **Gate 1 (holdout, 18 days), primary cell at 2x:** net mean > 0 and day-clustered t >= **1.65**.
- **Verdict:** **INSUFFICIENT** if condition 1 fails; else **NULL** if gate 0 fails; else **DEV_ONLY** if gate 1 fails;
  else **PASS**. A PASS buys a forward paper lane, not money.

## Power (assumed, before any return)
- Orders on the primary: about 618 actionable events less stale ones. Fill rate is unknown; a fade fills when the
  cascade continues, so it is assumed 40-80%: about 250-500 fills, so condition 1 likely holds.
- With sd 40 bp a trade (assumed), 54 clusters and a design effect of about 2 (variance), the se of the mean is
  about 40 x sqrt(2 / 350) = 3 bp; a true net of 6 bp at 2x passes the t about half the time. A true net of 0
  passes about 2.5% of the time (one-sided 2.0) before the other conditions.

## Forecast (outside view, written before the freeze)
- **Family:** flow (`registry/lane_families.csv`; liq_v1 is flow). `scripts/base_rates.py --family flow --power 0.3
  --alpha 0.025`: pass rate 0.12 (Laplace, 14 decided).
- **pi = 0.07** that a 2x-net-positive fade exists here. Below the family rate: every cascade lane in the lab is NULL,
  R206 found long cascades continue, the fill is adversely selected by construction, and faster desks see the stream
  first.
- **Power at the look:** about 0.4 for a true 6 bp; alpha about 0.02 after the extra conditions.
- **P(PASS gate 0) = 0.07 x 0.4 + 0.93 x 0.02 = 0.05**; PPV = 0.028 / 0.047 = 0.6.
- **Why it is still worth its cost:** it is the first lab test of the liquidation flow itself at its own clock,
  on free data already held, and a clean null closes M435's historical form and tells the live Bybit recorder what
  to stop collecting for.

## Evidence lineage and admission
- Canonical method ids: M950 (new), linked to M435. Parents: R206 (Gate hourly, NULL), M070/M140/M176/M286 rows.
- No parent read these Tardis files; the only reads are the counts above. Fresh sample: all 72 days; the 18 newest
  are sealed.
- `docs/GATES.md` sha256 at freeze: e7dd02fa43747598959838677cb413578ce8f7cfee59704bd20e4fdfca15a926. This lane meets
  its own gate 0/1 only; it does not claim the GATES.md capital admission (no forward record yet, no 10-day
  trimming or leave-two-coins-out as defined there; leave-two-days-out stands in).
- Across-family selection control: none beyond the 12-cell Romano-Wolf report; the result is exploratory against
  9,785,976 program trials.

## Blind zones
- **Cannot see:** queue position (a fill needs a strict trade-through, so it is conservative on fill count and
  adverse on selection); partial fills; the real book (spread from taker vwaps inside 100 ms bars, which also carry
  intrabar moves); latency of our own order (zero after T0); Binance's suppressed liquidations after 2021-04-27;
  liquidations Tardis missed; funding; capacity (size is one unit).
- **False alarms it can raise:** a pass carried by 2021 (half the events); a pass carried by one coin or one day
  (leave-two-days-out limits the second; the per-year and per-coin splits show the first).
- **Results it can never return:** anything about the first second after a burst on Bybit or OKX (the stream arrives
  later); anything on 2020.

## Look-ahead audit (self-check)
Independent Haiku critics are not available in this campaign; this self-check replaces them.
1. **Threshold:** med60 uses only minutes strictly before the print's minute (tested: `test_median_uses_the_60_previous_minutes_only`).
2. **Event time:** detection runs on the exchange timestamp, but the order goes in at A + d, A being the latest
   local_timestamp of the prints in the window, so no print is used before it was received (tested).
3. **Limit:** from bars ending at or before T0 only.
4. **Fill:** only bars starting at or after T0 (a bar straddling T0 holds earlier trades; tested
   `test_bar_before_the_order_does_not_fill`); strict through; filled at the limit, never better.
5. **Exit:** the mid and spread at X use bars ending at or before X.
6. **K choice:** made on event counts only; no fill, price or spread after an event was computed before the freeze.
7. **Holdout:** loaders raise on a day outside the stage's list before opening it; the holdout stage needs the dev
   verdict and runs once (tested).
8. **Bars are on the exchange timestamp** while A is a local time: the venue clocks and Tardis's clock may differ by
   milliseconds; immaterial at d >= 1 s.

## Pre-mortem: "it failed because..."
1. Adverse selection: the passive bid fills when the cascade keeps going (R206's continuation), so gross is negative.
2. The reception lag: by the time the stream arrives (2-3 s median, 20-30 s p90), the bounce is over.
3. Costs: 15-20 bp at 2x is more than a 5-minute bounce on BTC and ETH.
4. Too few fills on the primary (condition 1), or Binance's suppressed stream leaving two venues to carry it.
5. 2021 carries a positive mean and later years are flat (the per-year split will show it; the gate does not test
   it, so a DEV pass carried by 2021 is read with that caveat).
None changes the design; 1-3 are the economics being tested.

## Stop rules
- The dev stage runs until it writes `results/dev_verdict.json`, then never again. A crash before that point may be
  rerun with the same frozen code; any code change is a new lane.
- No new K, d, h, venues, coins, fill rules or costs after the run.
- If gate 0 fails, the holdout stays sealed and the lane ends NULL or INSUFFICIENT.

## Inputs
The runner refuses to run if any of these changed (`check_hashes`). Every data file it opens is checked against
`docs/provenance/tardis_free.json`.

| File | sha256 |
|---|---|
| `scripts/run_b_liqflow.py` | aaa265a3ffbbb96b253cb24ee18a7528d617bbe5bfd873fa88420103affd9348 |
| `tests/test_run_b_liqflow.py` | 9dc187cbd555d3fa75d8038d6f2ed1860e1a64e799c66c97baf228645621b98e |
| `lab/prereg.py` | 3574d23d3218e86f32305e670c492091bc2d6aa65d2e8a72675be3971b66c508 |
| `lab/formulas.py` | 105548c44bf8fd40f314981c4ff8fa2f7a60b63822b7678b0f45e8a6f12f7116 |
| `lab/registry.py` | 8f24ac21c3dbf3073b9fc9b9c3421e6105464166f2bbf23477cc9b1ff26f62ce |
| `docs/provenance/tardis_free.json` | bd8215c805b231cbe6db63dedb677129380abbe8ecddea52763db1113915ab87 |
