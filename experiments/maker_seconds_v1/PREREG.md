# PREREG: maker_seconds_v1 (R544). Of R543's first-candle drop, how much could a bot resting within seconds keep, how much was the market already through the limit, and how much is lost to latency?

- **Registry id:** R544
- **Family:** carry (execution of the carry books). A measurement lane: **0 trials** (no decided test).
- **Origin:**
  - R543 (`experiments/maker_latency_v1/FINDINGS.md`, FRAGILE): R513's resting-order saving on Kraken's thin perps
    falls from +4.91 to +0.30 bp per leg-side without the first five-minute candle. The paired drop, +4.62 bp
    (SE 0.48), comes from **259 orders** (2.1%): filled in the first candle and never again within 6 h, about +28 bp
    each when filled and −192 bp when missed. 98% of orders save +4.3 bp at any latency.
  - Open question MK2 (`docs/reviews/open_questions.md`). Five-minute candles hide the order of prints: for 196 of
    the 259, the first print of the t0 candle was already past the limit, which may be the decision price (the
    hourly mark) or a move right after 00:00.
  - The data: Kraken's public executions keep each print's time (ms), price and live mark
    (`https://futures.kraken.com/api/history/v3/market/{symbol}/executions`). The lab's retention probe found the
    public history dense back at least 365 days (`data/kraken_probe/orders_retention_20261028T214031Z.json`).
    A probe of one window on 2026-12-03 (PF_SANDUSD, 2026-09-15 00:00 UTC) returned three executions and checked
    their fields; that window is not one of the 254 below.
- **Code:** `scripts/run_maker_seconds.py` (`fetch`, then `run`, once). Both check the inputs below, R543's receipt
  manifest and R513's data receipts (the hourly marks behind each limit) before anything else. Tests:
  `tests/test_maker_seconds.py` (8 OK before the freeze). Two room reports before the freeze: the latency reading
  (`docs/reviews/room_20261203/reader_latency_cost.md`) and the critic (`critic_r544_prereg.md`, 16 rows, applied
  as listed at the end).
- **Data fetched after the freeze:** the executions in [t0 − 5 min, t0 + 5 min), t0 = 00:00 UTC, for the **254**
  (coin, day) windows of the 259 targets (60 coins, 82 days, the last on 2026-11-15). Saved under `data/kraken_mk2/`
  with a sha256 receipt per window. Executions only: no funding, no order events. A small download.
  - The pager continues while a continuation token comes back, stops on an empty page or a page with no new uid,
    and caps at 30 pages (counted as bad). An answer without an `elements` list is recorded as no data, not as an
    empty window.
- **Seen data:** the targets and their savings come from R543's rows (seen). The executions are new to the lab.

## What it measures
For each target (side, limit L = the mark at t0 × (1 ∓ hs), as R513 and R543), and a bot arriving at t0 + l:
- **stale:** the last execution in the five minutes before t0 is strictly through L. Only 24% of the 254 windows
  have any trade in those five minutes (counted from the held five-minute candles' volume, before the freeze), so
  **the stale part is a lower bound** on the decision-price effect.
- **kept:** not stale, and an execution strictly through L (buy: price < L; sell: price > L) at t0 + l or later,
  inside the first candle [t0, t0 + 300 s).
- **immediate:** not stale, no through print from t0 + l, but the last print before t0 + l was through L: on arrival
  the order is marketable or at the top of the book.
- **lost:** not stale, and neither.
- **no through print:** no execution through L in the first candle, though R543's candle low was through it (the
  two sources disagree); counted as bad.
- **no data:** the API returned no elements; counted as bad.
- **The split of R543's drop** by part, at l = 0, 5 and 30 s: bp per order over all 12,376 orders, and share of the
  drop, with 95% intervals from 2,000 bootstraps over days (seed 544). Every other order has the same saving at any
  latency between 0 and 5 minutes (R543's cells), so the split adds up to R543's drop.
- **The stale part, valued twice:** its share of the drop (each stale target's lat-0 minus lat-5 saving), and its
  share of R513's lat-0 level (each stale target's lat-0 saving alone). A stale order's lat-5 value, a miss, is not
  what a real order would get (it would execute at once); the second valuation avoids it.
- **The recovery curve:** the paired daily recovery against R543's lat-5 cell at l = 0, 1, 2, 5, 10, 30, 60, 120 and
  299 s, counting kept targets, and counting kept or immediate ones.
- **Also:** the share of windows with no print before t0, the share whose first through print came in the first
  second (an "instant" print: either a stale market or an event at 00:00), the quantiles of first and last through
  times, and the live mark at the first print against R513's hourly mark.

## Reading rule (frozen)
**A measurement, not a test.** A first draft decided BOT_KEEPS / BOT_LOSES against half the drop; its own forecast
gave the undecided reading 0.86, so it would almost surely decide nothing (CLAUDE.md step 4).

| Verdict | Condition |
|---|---|
| **MEASURED** | 30 days or more, and at most 10% of targets bad (capped, no data, or no through print) |
| **INCOMPLETE** | more than 10% of targets bad |
| **UNREADABLE** | fewer than 30 days |

**The main part** at l = 5 s (assumed for a retail bot) is the part whose share's 95% interval lies above one half;
if none does, there is no main part. What each allows (no real order is measured; N2 stays the owner's act):
- **kept:** the maker saving on Kraken's thin legs is mostly available to an order resting within seconds, except
  for a decision-price effect hidden where no print preceded 00:00. It stays an upside, not adopted, until R514's
  read and real fills.
- **stale** (unlikely, given its lower-bound nature): R513's saving is mostly a benchmark effect of the hourly mark.
- **lost:** latency itself costs the saving; a bot must be in the book at the decision instant.
- **none:** the split is reported as it is.
- Nothing here changes a cost model: the Kraken legs are at taker cost since R543. R514 (live quote, sealed) remains
  the forward measure.

## Forecast (written before the fetch)
- **Facts learned after R543's run and before this freeze:** the 196-of-259 split above; the 24% share of windows
  with a trade in the five minutes before t0; and Moallemi-Sağlam (Operations Research 2013, Corollary 1, journal
  p. 1078, checked on the page image): a pure latency cost LC(Δt) = (σ√Δt/δ)√log(δ²/(2πσ²Δt)). Fitted to R543's
  5-minute point, it predicts a loss of about 1.2-1.6 bp at 5 s. The model assumes the decision price equals the
  bid, and R543's 15-minute point exceeds its ceiling, so it bounds the latency part loosely; it is a prior, not a
  result (`docs/reviews/room_20261203/reader_latency_cost.md`).
- **Priors (assumed, uniform):** given a pre-t0 print, the market was through the limit for 40-90% of the 196 and
  0-30% of the other 63 (stale share = 0.24 × that); no through print in 0-10% of targets; among the rest, 50-95%
  kept at 5 s.
- **Derived** (200,000 draws, seed 544): stale share median 0.13 (at most about 0.18); kept part at 5 s median
  2.75 bp (10-90%: 2.07-3.45).
  - **P(kept part at 5 s > 2.31 bp) = 0.76.**
  - **P(the main part at 5 s is kept) = 0.54.**
  - **P(stale share > 0.20) = 0.00** under these priors; a stale share above 0.24 would mean the volume count
    missed prints.
  - Written to `registry/forecasts.csv` at the freeze.

## Pre-mortem ("it misled because…")
1. **"Kept" can hide the decision price.** Where no print precedes 00:00 (76% of windows), a market already through
   the limit at 00:00 looks like prints through it after 00:00. The instant share and the live mark are reported to
   bound this; the book at 00:00 (R514's snapshots, or Kraken's order events) would settle it.
2. **Candles and executions disagree.** Above 10% of targets bad, the lane is INCOMPLETE.
3. **"Immediate" is an inference from prints:** a through print before arrival does not show the book on arrival.
   It is reported apart from kept, and the curve is given both ways.
4. **Five seconds is assumed.** The curve covers 0-299 s and the split 0, 5 and 30 s.
5. **Seen targets.** The 259 were selected on R543's result; this lane decomposes it and adds no new evidence of a
   saving.

## Critic rows applied (`docs/reviews/room_20261203/critic_r544_prereg.md`)
1 (two valuations of stale), 2-3 (own pager; no-data recorded), 4 (`started.json` after the reads pass), 5 (the
no-pre-print share measured from held volume and reported; the stale prior grounded on it), 6 (immediate as its own
part), 7-8 (no through print as its own, bad part; the split replaces a single level), 9 (the main-part threshold
frozen; "only valid" dropped), 10 (all imported files hashed), 11 (the latency model presented as a loose prior),
12 (the 196/63 split used only inside the grounded prior), 13 (forecast rows at the freeze), 14 (254 windows),
15 (pager, no-data and part tests), 16 (the probe window is not a target window).

## Trials
A measurement with no decided test: **0 trials.** Program trials stay 9,785,836.

## Inputs (sha256)
```inputs
8c3de807e489cd262777b3fb8dfd78f5188ea20ae36e96cbbabfce0b404741a7 scripts/run_maker_seconds.py
e2d20d3db7c36c7f7bb53fbcc034e987ccc35ca64f1298f7f96fd6af60c9617b tests/test_maker_seconds.py
c172b1716b8a5adc0d682a543f9b5c220cc98ad0d27a08fd7b7ea4dee10d29be scripts/pilot_kraken_orders.py
b86298ff0b2fc4623113f341d6dd6c10ea3236b853a2a4bc69a8c341a595f0b3 scripts/run_passive_kraken.py
e39bb7725393a927757119dac488d0c9d420f245205a0aac4f407fc140733920 scripts/run_maker_latency.py
fcdddc6c850dcf4d40060a5195c0fefee0f03c9ad3e89e89d535aa06fbb10a91 experiments/maker_latency_v1/receipts.sha256
9c4e32a27e4bac8bd5619611cbf27d89fb8444af3c2abef47314f49c30224c00 experiments/maker_latency_v1/results/rows_h6.parquet
765d753fff386c07b9dd453a8d0f1b97403fe90ebb6ad289c202f0c7fffd18c9 experiments/maker_latency_v1/PREREG.md
c0d111aff76f6591f1e20af728a64347bb8e0e0adf75e3abce15ac198c6f10c7 experiments/xfund_kaster_v1/symbols.csv
720e0c1597a6369848a80a771719cf534caecd5a77bb4d15d4a9a701990e9ec1 experiments/xfund_eea_v1/diagnostics/books_20261118.json
705b73f6dd5c7eae19ac7cd8a17303a37b488a2abbe922dd9c3307141f456292 experiments/xfund_kaster_v1/diagnostics/books_20261119.json
e01953b14bb204a73fed2eaaa08a58a33a2d0b711d7200c64b5876fd898da8ae experiments/xfund_eea_v1/diagnostics/kraken_volume.csv
c904750bb1b09a7c38309f6481a8eb294a42f0c4ccb0717c399974a5a57f60a1 experiments/xfund_kaster_v1/diagnostics/volume.csv
3eb47ec2ae78a6531a71f4f564ceac71987d1616097c50cdd8d2913009bd5dba scripts/run_clockflow.py
3574d23d3218e86f32305e670c492091bc2d6aa65d2e8a72675be3971b66c508 lab/prereg.py
bc323ae56d57077dcace41ea9e0af02dfc03c0d954cf7eb736979350a537ca34 lab/stats.py
```
