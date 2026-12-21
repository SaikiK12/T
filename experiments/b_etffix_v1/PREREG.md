# PREREG: b_etffix_v1. The US spot-ETF fixing hour (15:00-16:00 New York) on Binance BTC and ETH perps

Freeze with `lab.prereg.freeze()` before any statistic. After that this file is never edited; a changed idea is a new
lane with a new id.

- **Registry id:** R651
- **Method:** M951 (new; the 1-minute, sign-rule form of the queued M304)
- **Owner (single writer):** the Track B (forced flows) worker of campaign edge-flows-1, branch `kiro/edge-flows-1`
- **Date registered (UTC):** 2026-12-21

## Question
On NYSE full trading days since the US spot-ETF launch, does a position in the Binance USDT-M BTC perp held over the
15:00-16:00 New York fixing hour, on the side of the move since the previous day's 16:00 (flow-chasing creations bought
in the window), earn a positive mean net of 2x VIP0 taker cost with a Newey-West t of at least 2.0, and is its gross
mean larger than on weekends, NYSE holidays and pre-launch trading days?

## The one-page approach
0. **What the lab knows.** R289 clockflow_v1 (1-minute bars, US cash open and the Deribit 07:30-08:00 UTC window) is
   NULL. **R532 closeclock_v2** (M565, NULL) already asked the closest question on Binance *hourly* bars,
   2024-01-11..2026-09-30: the slope of the 15:00->16:00 New York return on the move since the previous 16:00 was
   -0.003 (t -0.30) for BTC and +0.003 (t 0.27) for ETH, and its threshold money rule (|move| >= 2%, follow) had a gross
   near 0 bp a trade. R528 (ES close momentum) is NULL. M514 (ETF flows as a next-day signal) is BLOCKED for lack of a
   flow history. So the primary cell here is a sign-rule cousin of a slope already measured near zero on the same
   days. What is new: 1-minute prices with the signal closed one minute before the entry, the unconditional fixing-hour
   drift, the post-fix reversal hour 16:00-17:00 (R532 reported only 16:00 -> 09:00), maker costs, and an explicit
   placebo difference test against weekends, holidays and 2023.
1. **Economic question.** US spot BTC ETFs (from 2024-01-11) and ETH ETFs (from 2024-07-23) strike NAV on the CME CF
   reference rate New York variant, computed from constituent-venue spot trades in 12 five-minute partitions between
   15:00 and 16:00 New York time (CF Benchmarks BRRNY page, quoted in `docs/reviews/room_20261201/reader_etf_e1.md`).
   Authorized participants and issuers that create or redeem must buy or sell BTC near that window whatever the price.
   If net creations chase the day's price (Oefele 2025: price drives flows), the hour should lean with the move since
   the last NAV, and partly reverse after 16:00 when the forced demand stops.
2. **Barrier.** Most issuers settle creations in cash with trading desks that can pre-hedge across the day or trade the
   BRR TWAP passively; the forced part is the TWAP tracking itself, which a desk spreads evenly across the hour and so
   need not move the price. A taker on Binance pays about 11 bp a round trip at 1x.
3. **Fermi.** Net flow on a big day is assumed USD 0.2-1bn, against a Binance BTCUSDT hourly quote volume near USD
   400M at that hour (reader report) and an all-venue volume 2-3x that. Even a 30-50% impact share of a few-hundred-
   million TWAP would move BTC by a few bp, not the 26 bp a day gross that the taker gate needs (Power below).
4. **What we see that others do not.** Nothing private. The fixing window is public; the 1-minute archives are free.
5. **Cheapest decisive observation.** This replay on the 1-minute klines already held, with the 55 newest NYSE days
   sealed.

## Data
- `data/binance_1m/` (provenance `docs/provenance/binance_1m.json`, combined sha256 0fef5206..., fetched
  2026-12-21T18:31-18:32Z by `scripts/fetch_binance_klines_1m.py` from data.binance.vision, every zip checked against
  its .CHECKSUM): BTCUSDT and ETHUSDT 1-minute klines, USDT-M perpetual (`um`, scored) and spot (`spot`, diagnostic
  only), monthly files 2023-01..2026-11 and daily files 2026-12-01..20. Spot open times are microseconds from 2025-01
  (normalized to ms); spot 2023-03 is 80 minutes short (the 2023-03-24 halt). The runner checks every zip it opens
  against its sha256 in the provenance record. No 2020 row exists in the folder (reserved sample, docs/GATES.md).
- **No ETF flow series.** FEAT-002 found no point-in-time no-key daily ETF flow history
  (`docs/reviews/edge_flows_1_sources_20261221.md`: bitbo.io shows about the last 10 trading days, SEC EDGAR has IBIT
  shares outstanding quarterly only, farside 403, iShares downloads return HTML, coinglass needs a key). So cell (d)
  of the plan (sign of the previous trading day's net flow) is dropped and the lane has **6 cells**.
- **Price at an instant tau:** P(tau) = close of the bar opening at tau - 1 minute, valid when count > 0 and
  close > 0; otherwise undefined and nothing is carried forward. Times are New York local times converted with
  `zoneinfo` America/New_York, so the window follows daylight saving (15:00 New York = 20:00 UTC in winter, 19:00 UTC
  in summer; tested on 2024-03-08/11 and 2024-11-01/04).

## NYSE calendar
Written into the runner as explicit lists (`HOLIDAYS`, `EARLY_CLOSE`). Source: nyse.com/markets/hours-calendars
(read 2026-12-21; it lists 2026-2028: New Year 01-01, MLK 01-19, Washington 02-16, Good Friday 04-03, Memorial 05-25,
Juneteenth 06-19, Independence observed 07-03, Labor 09-07, Thanksgiving 11-26, Christmas 12-25; 13:00 closes on
11-27 and 12-24), and NYSE's published calendars of 2023-2025 as announced at the time. The list equals
`lab.sessions.NYSEHolidays` on weekdays except 2025-01-09 (NYSE closed for the National Day of Mourning for President
Carter), which `lab.sessions` lacks (tested).
- Full closures 2023: 01-02, 01-16, 02-20, 04-07, 05-29, 06-19, 07-04, 09-04, 11-23, 12-25. 2024: 01-01, 01-15,
  02-19, 03-29, 05-27, 06-19, 07-04, 09-02, 11-28, 12-25. 2025: 01-01, 01-09, 01-20, 02-17, 04-18, 05-26, 06-19, 07-04,
  09-01, 11-27, 12-25. 2026: as above.
- 13:00 early closes: 2023-07-03, 2023-11-24, 2024-07-03, 2024-11-29, 2024-12-24, 2025-07-03, 2025-11-28,
  2025-12-24, 2026-11-27, 2026-12-24.
- **Early-close days** are excluded from every scored and placebo set. The ETFs still strike NAV on the 15:00-16:00
  BRRNY on those days, but the equity market is shut and AP activity differs, so they are a separate set,
  reported only (6 BTC and 5 ETH dev days).

## Day sets (per coin)
- **trade (scored):** NYSE full trading days from the coin's launch (BTC 2024-01-11, ETH 2024-07-23).
- **P1 placebo:** weekends and NYSE full-day holidays over the same span (no NAV strike, no creations).
- **P2 placebo:** NYSE full trading days from 2023-01-03 to the day before the coin's launch (BTC 2024-01-10, ETH
  2024-07-22; for ETH this includes the BTC-ETF months, which is stated, not corrected).
- **early:** reported only.
- **Dev:** days up to **2026-09-30**. **Sealed holdout:** **2026-10-01..2026-12-18** (the last NYSE day whose 17:00
  New York bar is in the files, which end 2026-12-20).
- **Deviation from the plan, decided before any statistic and on read history only:** the plan put the holdout at
  2026-07-01. R532 (hourly 15:00-16:00 returns, same question) and R289 (1-minute clock windows) read Binance BTC and
  ETH through 2026-09-30, as do many other lanes (`scripts/seen_rounds.py --venues binance --start 2026-07-01`). Days
  from 2026-07 to 2026-09 are therefore not unseen for this window, so they join dev and only 2026-10-01 onward is
  sealed. The holdout is short (55 BTC and 55 ETH trading days), which is stated in Power.
- The runner hard-codes the ranges; `guard()` raises on a decision day outside the stage, and each stage opens only
  its own files: dev the monthly files 2023-01..2026-09, holdout 2026-09 (for the previous 16:00 of 2026-10-01),
  2026-10, 2026-11 and the daily files of 2026-12 (tested).

## What the author has seen (counts only, before this freeze)
No price, return, volume or volatility statistic of these files around any New York clock has been computed by this
author. The counts audit (`/projects/sandbox/.uv/flows_etf_audit.py`, outside the repo; log
`.uv/logs/flows_etf_audit.log`) only checked which needed prices exist:

| coin | market | trade days (with all prices: a / b / c) | P1 days | P2 days | early days |
|---|---|---|---|---|---|
| BTC | um | 676 (676 / 676 / 675) | 312 (all) | 255 (all) | 6 |
| BTC | spot | 676 (all) | 312 | 255 | 6 |
| ETH | um | 545 (545 / 545 / 544) | 250 (all) | 386 (all) | 5 |
| ETH | spot | 545 (all) | 250 | 386 | 5 |

The author has read R532's FINDINGS (numbers in item 0 above), R289's FINDINGS and the reader report
`docs/reviews/room_20261201/reader_etf_e1.md`. These are prior reads of the same days at hourly resolution by other
lanes; they are why the forecast below is low.

## Feature lineage and point-in-time availability

| Feature / formula | Parent fields | Provider, venue, instrument, units | Window and close rule | Computed time | Available by decision time? | Coverage | Missing rule |
|---|---|---|---|---|---|---|---|
| P(tau) | close, count | Binance data.binance.vision, USDT-M perp (spot diagnostic), USDT | close of the 1-minute bar opening at tau - 1 min | tau | yes at tau | 2023-01..2026-12-20 | undefined: the cell has no trade that day |
| pre move (cell b) | P | as above | ln P(14:59 NY) / P(16:00 NY of the previous calendar day) | 14:59 NY | yes, one minute before the 15:00 entry | | as above |
| fix move (cell c) | P | as above | ln P(15:59 NY) / P(15:00 NY) | 15:59 NY | yes, one minute before the 16:00 entry | | as above |
| day class | NYSE lists | nyse.com | per New York calendar day | known years ahead | yes | 2023-2026 | n/a |

All inputs are point-in-time. Two listed perps since before 2023; no cross-section, so no survivorship score applies.

## Rule and search space (6 scored cells)
Per coin and day, s is the side, entry E and exit X the prices named:
- **(a) fix_long:** s = +1, E = P(15:00), X = P(16:00).
- **(b) fix_chase:** s = sign(ln P(14:59) / P(16:00 previous calendar day)), E = P(15:00), X = P(16:00). The previous
  calendar day (not the previous trading day) keeps the window 23 hours on every day of every set; on Mondays it starts
  Sunday 16:00. s = 0 means no trade.
- **(c) post_rev:** s = -sign(ln P(15:59) / P(15:00)), E = P(16:00), X = P(17:00).
- **Gross** = s x ln(X / E) x 1e4 bp, one observation per coin, cell and day.
- Coins BTC and ETH: **3 x 2 = 6 cells.** **Primary (fixed now): BTC (b) fix_chase at 2x taker.**
- Not scored (diagnostics): the same cells on Binance spot (gross); early-close days; per-year splits of the primary;
  maker-cost figures (reported for every cell, never decided on).

## Cost
Binance USDT-M futures, VIP0, no BNB discount: maker 2.0 bp, taker 5.0 bp (binance.com/en/fee/futureFee, regular
user; the page is script-rendered and could not be fetched here on 2026-12-21; value as published and as frozen in
`experiments/b_liqflow_v1/PREREG.md`). Half spread: 0.5 bp a side, assumed (the BTCUSDT and ETHUSDT perp ticks are
0.1 and 0.01 USDT, under 0.05 bp, so 0.5 bp is a margin for touching a thin top level at the clock).
- **Taker round trip at 1x = 2 x (5.0 + 0.5) = 11 bp** (primary). **Maker round trip at 1x = 2 x 2.0 = 4 bp**
  (reported; assumes both legs fill at the clock price, which a resting order at a fixed time does not guarantee).
- Scored at 1x, 2x, 3x: net = gross - k x cost on every trade. Funding is ignored (no 00/08/16 UTC settlement falls in
  15:00-17:00 New York; the hour holds no funding time in winter or summer).

## Inference
- **Unit:** the day. NW t from `lab.stats.newey_west_t` on a calendar-day array (NaN on days outside the set), lag 5
  calendar days.
- **Primary statistics at 2x taker on dev trade days:** mean; NW t; 5% trimmed mean (scipy trim_mean, 5% each tail);
  means of the first and second half of the dev trade days by count, in day order (BTC about 338 each); leave-two-days-out minimum
  (the mean after removing the two best days), reported.
- **Placebo difference:** gross mean on trade days minus gross mean on P1, and minus gross mean on P2, Welch t
  (gross, because cost is the same per trade in both sets).
- **Across the 6 cells:** Holm-adjusted one-sided p of the NW t at 2x taker (normal), reported, not part of the gate.
- **Program trials** from `lab.registry.program_trials('registry/rounds.csv')`: 9,785,976 before this round,
  9,785,982 after it.

## Gates (written as numbers)
- **Gate 0 (dev), primary BTC (b) at 2x taker, all must hold:**
  1. at least **250** trades;
  2. net mean > **0**;
  3. NW t (lag 5) >= **2.0**;
  4. 5% trimmed mean > **0**;
  5. net mean > 0 in **both** halves of dev;
  6. trade-day minus P1 gross difference Welch t >= **1.65**;
  7. trade-day minus P2 gross difference Welch t >= **1.65**.
  Maker figures are reported beside it and decide nothing: taker is primary.
- **Holdout read rule (frozen):** the holdout runs **only if gate 0 passes**, only after `results/dev_verdict.json` and
  the FINDINGS dev section are written, and at most once (`results/.holdout_read_started`). If gate 0 fails, the
  holdout stays sealed and FINDINGS says so.
- **Gate 1 (holdout, 55 trade days), primary at 2x taker:** net mean > 0 and NW t >= **1.65**.
- **Verdict:** **INSUFFICIENT** if condition 1 fails; else **NULL** if gate 0 fails; else **DEV_ONLY** if gate 1
  fails; else **PASS**. A PASS buys a forward paper lane, not money.

## Power (assumed, before any return)
- Assumed sd of a BTC 15:00-16:00 return: about 50 bp (not measured here). With 676 days and NW se about
  50 / sqrt(676) = 1.9 bp, condition 3 needs a net mean of about 3.9 bp at 2x taker, so a **gross of about 26 bp a
  day**, which is larger than any plausible flow footprint (Fermi above). At maker cost the same t needs a gross of
  about 12 bp. The lane is therefore a screen: it can find a large anomaly or bound the drift, not detect a few bp.
- The holdout's 55 days give se about 6.7 bp: gate 1 needs a 2x-taker net of about 11 bp (gross 33 bp). A true effect
  that passes gate 0 at its threshold passes gate 1 rarely; this is accepted because the newest unseen days are few.

## Forecast (outside view, written before the freeze)
- **Family:** calendar (`registry/lane_families.csv`; clockflow_v1, closeclock_v2 and closing_momentum_v1 are
  calendar). `scripts/base_rates.py --family calendar --power 0.5 --alpha 0.025`: pass rate 0.20 (Laplace, 13
  decided).
- **pi = 0.02** that a 2x-taker-positive fixing-hour rule exists here: far below the family rate because R532 measured
  the conditional drift near zero on these days, and a 26 bp daily gross would be visible to everyone.
- **P(PASS gate 0) = 0.02 x 0.5 + 0.98 x 0.01 = 0.02.** Expected verdict NULL.
- **Why it is still worth its cost:** it closes M304, queued since the ETF launch, at 1-minute resolution with
  placebos and the post-fix hour, on data already held, in a few minutes of compute.

## Evidence lineage and admission
- Canonical method ids: M951 (new), linked to M304; parents M565/R532 (NULL), M523/R528 (NULL), M301/R289 (NULL),
  M514 (BLOCKED, no flow data).
- Prior reads of the dev days at hourly resolution: R532, R289 and every Binance lane through 2026-09-30. The holdout
  2026-10-01..2026-12-18 has not been read by any lane at this clock (the newest lanes stop at 2026-09-30 or are
  forward recorders on other symbols and clocks).
- `docs/GATES.md` sha256 at freeze: e7dd02fa43747598959838677cb413578ce8f7cfee59704bd20e4fdfca15a926. This lane meets
  its own gate 0/1 only; it does not claim the GATES.md capital admission.
- Across-family selection control: the 6-cell Holm report; the result is exploratory against 9,785,982 program
  trials.

## Blind zones
- **Cannot see:** the actual ETF flows (no history); the BRR constituent venues (Coinbase, Kraken, Bitstamp and others;
  Binance is not a constituent, so a footprint on constituent spot that Binance arbitrages away within seconds is
  still visible here, but one confined to constituent spot is not); queue and fill of maker orders; funding;
  capacity.
- **False alarms it can raise:** a pass carried by 2024's launch months (per-year split shows it); a trade-day effect
  that is really a US-equity-close effect common to all risk assets (not separable without an equity control; R532's
  ES control found nothing).
- **Results it can never return:** anything about flow size, or about days before 2023.

## Look-ahead audit (self-check)
Independent critics are not available in this campaign; this self-check replaces them.
1. **Signal before entry:** cell (b)'s move ends at P(14:59), the close of the 14:58 bar, one minute before the
   15:00 entry; cell (c)'s ends at P(15:59), one minute before the 16:00 entry (tested
   `test_signal_ends_a_minute_before_the_entry`).
2. **No flow series is used.** Had one been found, it would have had to be published before 15:00 New York of the
   trade day; none was.
3. **Calendar:** holidays and early closes are known years ahead; the list is in the code and tested.
4. **No carry-forward:** a missing bar removes the trade (tested).
5. **Holdout:** day guard and file guard per stage; the holdout stage needs the dev verdict with gate 0 passed and
   runs once (tested).
6. **Day sets were fixed on calendar and read-history grounds only**; the counts audit read only whether prices exist.

## Pre-mortem: "it failed because..."
1. The TWAP is executed evenly by desks that pre-hedge, so the forced flow leaves no hourly drift (R532's slope).
2. Costs: 22 bp at 2x taker is far above any plausible hourly footprint.
3. The holdout is short, so even a real dev effect is unlikely to pass gate 1 (accepted, stated in Power).
4. Weekends differ from weekdays in volatility, so the P1 difference can be noisy; P2 guards against that.
None changes the design; 1 and 2 are the economics being tested.

## Stop rules
- The dev stage runs until it writes `results/dev_verdict.json`, then never again. A crash before that may be rerun
  with the same frozen code; any code change is a new lane.
- No new windows, cells, coins, venues or costs after the run.
- If gate 0 fails, the holdout stays sealed and the lane ends NULL or INSUFFICIENT.

## Inputs
The runner refuses to run if any of these changed (`check_hashes`). Every data file it opens is checked against
`docs/provenance/binance_1m.json`.

| File | sha256 |
|---|---|
| `scripts/run_b_etffix.py` | 9a010861e258c4850a4aa063c57267704b37b94abbb9596325fd09d2f8e8c415 |
| `tests/test_run_b_etffix.py` | d86bee2b90c5120c33af28c71e37f8db8488e85b82fe9ce627b82659ef0b9f0f |
| `lab/prereg.py` | 3574d23d3218e86f32305e670c492091bc2d6aa65d2e8a72675be3971b66c508 |
| `lab/stats.py` | bc323ae56d57077dcace41ea9e0af02dfc03c0d954cf7eb736979350a537ca34 |
| `lab/registry.py` | 8f24ac21c3dbf3073b9fc9b9c3421e6105464166f2bbf23477cc9b1ff26f62ce |
| `docs/provenance/binance_1m.json` | 66f271759783afc3df8aedce82dd181a401390f0c2e7b305763fea8c65a63bbf |
