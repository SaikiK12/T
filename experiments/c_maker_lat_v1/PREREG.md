# PREREG: c_maker_lat_v1. Does a passive order at Binance USD-M's touch, posted and cancelled with latency L, earn more than its adverse selection and the maker fee on alt perps?

Freeze with `lab.prereg.freeze()` before running anything. After that this file is never edited.

- **Registry id:** R700
- **Method:** M1000 (dossier `docs/methods/c_micro_maker.md`).
- **Family:** micro. Track C (microstructure) campaign 1, feature FEAT-002.
- **Owner (single writer):** the Track C session on branch `kiro/edge-micro-1` (checkout `/projects/sandbox/T-micro`).
  `scripts/c_run_maker_lat.py` is the only writer of `experiments/c_maker_lat_v1/results/`.
- **Date registered (UTC):** 2026-12-21

## The page before the test (CLAUDE.md "How I approach a subject")
0. **What the lab already knows** (each line checked on its page; `docs/methods/c_micro_maker.md` section 2):
   - R534 (`experiments/hft_ofi_v1/FINDINGS.md:10-11`, `:48`): OFI predicts the next second by +0.18 / +0.21 bp on
     Binance BTC/ETH, far below a 5 bp taker fee; "A maker design stays open; it needs fills, queue position and
     adverse selection measured".
   - R431 (`experiments/rawlead_v1/FINDINGS.md:60`): USDC takers are informed, +0.55 bp at 1 s against the resting
     side, at a 0.01-0.04 bp spread.
   - R497 (`experiments/gatemaker_v1/FINDINGS.md:30-33`): Gate touch-fill 5 s markouts +0.17 bp to +8.23 bp by volume
     band, with the optimistic any-print fill rule (`:6`).
   - R545 (`experiments/maker_exec_v1/FINDINGS.md:51`, `:67`): candle fills were 94-98% false; strict trade-through on
     executions is the rule.
   - R193 maker_v1 and the family ledger (`docs/reviews/family_ledger.md:26`): maker entries adverse-selected; the
     micro open question is a maker design, a zero-fee venue, a cross-venue lead.
   - `python scripts/seen_rounds.py --pages maker` lists 15 pages (top: `docs/reviews/room_20261125b/options_archive.md`,
     `docs/reviews/room_20261203/reader_maker.md`); `--pages imbalance` lists 15, none a Binance alt-perp maker test.
     Recorded data no question has used: Binance USD-M bookTicker for alt perps (FEAT-001, D1), unread by any round.
   - The field: Glosten-Milgrom (spread = adverse selection), realized-spread decomposition, Cont-Kukanov-Stoikov
     OFI, Gould-Bonart queue imbalance, Cartea-Jaimungal-Penalva ch. 10 (dossier section 1).
1. **Economic question:** can a slow passive participant (decisions every 10 s, 0.25-5 s to post or cancel) earn the
   spread on Binance's alt perps after the move that follows its fills and after the VIP0 maker fee?
2. **Mechanism:** price-time priority limit order book; a resting order is filled only after the queue ahead at its
   price is consumed. Fees (`docs/provenance/c_fee_records.json`, record binance_usdm): maker 2.0 bp, taker 5.0 bp,
   **assumed** (the fee page was not readable from this host). A post-only order (Binance "GTX") that would cross is
   rejected: **assumed** from the order-type name, not read today; modelled as a rejection with no fill and no cost.
3. **Barrier:** none for us. Market makers with VIP or market-maker-program fees (assumed 0 or a rebate) and
   colocated latency are ahead of us in the queue and pay less. The gap we would earn is the one they leave.
4. **Fermi size:** SOLUSDT on 2023-07-13 quoted 21.927 / 21.928 (the first bookTicker row, a format read, not a
   statistic): one tick is 0.46 bp, so the half-spread is about 0.2 bp against a 2 bp maker fee per fill. Large-tick
   names (DOGE, 1000PEPE, ARB, OP) have ticks of about 1-2 bp. So a round trip at maker fees (4 bp) needs a gate that
   is right by several ticks; on liquid names the fee is 4-40 times the half-spread. Capacity: 1,000 USDT per fill,
   bounded by the touch size; fill counts are unknown until the run. Assumed range of the result if real:
   +0.5 to +2 bp a fill.
5. **What we see that others do not:** nothing private. The tick-level bookTicker and the free Bybit L2 let us
   measure queue effects that the lab's candle and snapshot lanes could not.
6. **Cheapest decisive observation:** the fee-0 (gross) net of strict trade-through fills at L = 2 s in discovery. If
   it is not positive, fees cannot be the binding constraint and the lane is closed for a retail maker.

## Question
On Binance USD-M alt perps, does a passive order joined at the best bid or ask, posted and cancelled with latency L,
gated by L1 queue imbalance and recent signed aggTrade flow, earn spread minus adverse selection minus the maker fee
(and the exit's fee), net > 0 per fill, on strict trade-through fills?

## Universe
- Symbols (fixed in `data/c_manifest/sample.json` = `docs/provenance/c_micro_sample.json` before any download):
  SOLUSDT, DOGEUSDT, XRPUSDT, LINKUSDT, AVAXUSDT, ARBUSDT, OPUSDT, 1000PEPEUSDT. All eight are listed on every sample
  day (FEAT-001). Survivors as of 2026: a venue-own-universe lane; delisted perps are not in it, which is stated as a
  limit (no cross-sectional score is made).
- Queue-calibration diagnostic: Bybit linear SOLUSDT, DOGEUSDT, LINKUSDT (`docs/provenance/c_micro_sample_d3.json`).

## Data
| Split | Days (UTC) | Source | Manifest |
|---|---|---|---|
| discovery | 2023-07-13, 07-20, 07-26, 08-22, 09-23, 10-14, 11-05, 11-27, 12-20, 12-31 (seed 700) | data.binance.vision USD-M daily bookTicker + aggTrades | `docs/provenance/c_binance_um_tick.json` |
| validation | 2024-01-01, 01-12, 01-21, 01-31, 02-12, 03-11, 03-16, 03-18 (seed 700) | same | same |
| holdout | 2025-07-01, 08-01, 09-01, 10-01, 11-01, 12-01 (first of month) | datasets.tardis.dev binance-futures quotes + trades (free first-of-month files) | `docs/provenance/c_tardis_fom.json` |
| queue calibration (diagnostic) | the 6 discovery and 6 validation D3 days | Bybit quote-saver ob500 + public.bybit.com trades | `docs/provenance/c_bybit_okx.json` |

- **Reduced holdout, stated:** Tardis's free tier returned HTTP 429 (transfer limit) after 95 files (FEAT-001), so the
  holdout is the 6 months 2025-07..2025-12 where both quotes and trades are held: 47 symbol-days (1000PEPEUSDT
  2025-12-01 quotes missing). Binance's own bookTicker archive ends 2024-03, so no other quote source exists for 2025.
  The holdout's quotes come from a different capture (Tardis's bookTicker recording) than discovery/validation
  (Binance's archive); that difference is a limit, not an adjustment.
- **Counts read before the freeze (`c_run_maker_lat.py` file listing; no statistic):** discovery 160 files, validation
  128 files, holdout 47 symbol-day pairs, queue calibration 36 symbol-day pairs. Every file matches the sha256 its
  provenance recorded at download.
- **Splits:** `lab/config.py` PROGRAM_VERSION 1: discovery before 2024-01-01, validation 2024-01-01..2025-06-30,
  holdout from 2025-07-01. Seed `lab.config.SEED` + 700 = 20261712.

## Feature lineage and point-in-time availability
Clock: the venue's event time. Binance archive: bookTicker `event_time` (ms) for book state, aggTrades
`transact_time` (ms). Tardis: `timestamp` (µs, exchange time) for quotes and trades. A decision at time t reads only
rows with time <= t. Its order is live from t + L. Availability by venue time + L **underestimates a real actor's
latency**: it ignores the receive path (FEAT-001 measured about 74 ms p50 for Binance bookTicker on this machine,
`docs/provenance/c_live_smoke.json`) and the order path.

| Feature / formula | Parent fields | Provider, venue, instrument, units | Measurement window and close rule | Published / first-received / computed time | Available by decision time? | Membership and coverage vintage | Revision / missing-value rule |
|---|---|---|---|---|---|---|---|
| best bid/ask price and size at t | best_bid_price, best_bid_qty, best_ask_price, best_ask_qty (Tardis: bid_price, bid_amount, ask_price, ask_amount) | Binance USD-M perp, archive (holdout Tardis), price USDT, size in contracts (coin) | last row with event time <= t | event_time (Tardis timestamp) | yes, row time <= t | point-in-time archive | no revision; a book older than 60 s at t is stale and the decision is skipped |
| QI = bid size / (bid size + ask size) | the best sizes above | same | same row | computed at t | yes | same | undefined if both sizes are 0: skip |
| signed flow F(t) = sum of +notional (buyer aggressor) and -notional (seller aggressor) | aggTrades price, quantity, is_buyer_maker (Tardis side) | Binance USD-M trades, USDT | trades with time in (t - 5.1 s, t - 0.1 s]: the archive has no push time for trades, so a 100 ms margin keeps prints not yet published at t out | transact_time (Tardis timestamp) | yes | point-in-time | no trades: F = 0, which fails the "flow agrees" gate |
| fill evidence | trade price, quantity, time | same | trades with time in [live start, cancel effective) | trade time | used only after t + L, as the order's outcome | same | none |
| exit price, markout mid | best bid/ask at the exit or markout time | same | last row with time <= that time | event time | outcome, not decision input | same | stale > 60 s: the fill's exit is marked missing and the fill excluded (count reported) |

## Rule (closed list)
- **Decision clock:** every 10 s on the UTC grid of each symbol-day; no decision in the last 200 s of a day (so every
  order, exit and markout ends within the file's day). One live order or open position per (symbol, side, cell); a
  decision for a busy side is skipped.
- **Latency L:** {0.25, 1, 2, 5} s. **Decided L = 2 s.** The other three are the reported decay curve.
- **Gates (5):**
  - `none`: a buy at the best bid and a sell at the best ask;
  - `qi q`, q in {0.6, 0.75}: a buy at the bid if QI >= q, a sell at the ask if QI <= 1 - q;
  - `qi_flow q`, q in {0.6, 0.75}: as `qi q`, and F(t) > 0 for a buy, F(t) < 0 for a sell (F over
    (t - 5.1 s, t - 0.1 s]).
- **Entry order:** limit price P = the touch on its side at t, size 1,000 USDT / P. Live from t + L. If at t + L it
  would cross (buy P >= best ask, sell P <= best bid), it is rejected (counted, no cost). It is cancelled when an update
  at time s shows the touch on its side has moved away (best bid > P for a buy, best ask < P for a sell) or at
  s = t + L + 30 s; the cancel is effective at s + L. Fills can occur until the cancel is effective.
- **Fill rules:**
  - **primary, strict trade-through:** the first trade with time in [t + L, cancel effective) at a price strictly worse
    than P (a trade below P for a buy, above P for a sell) fills the whole order at P at that trade's time t_f.
  - **secondary, queue depletion:** queue ahead Q0 = the displayed size at P at t + L when P is still the touch; 0 when
    the touch has moved through P (P would be the new touch); undefined (strict rule only) when a better level now
    sits ahead of P. The order fills at P at the first time the volume traded at exactly P since t + L reaches
    Q0 + own size, or at a strict trade-through, whichever is first. Cancels are assumed to come from behind the order
    (the queue ahead only shrinks by trades): the conservative case.
- **Exits (2 x 3):** H in {5, 30, 120} s.
  - `taker H`: at t_f + H the position is closed at the opposite touch of the state at t_f + H + L; taker fee.
  - `passive_timeout H`: at t_f + L a closing limit at the then opposite touch is posted, live at t_f + 2L, filled by
    the same fill rule as the entry; never repriced; if unfilled at t_f + H, closed as `taker H`. When 2L >= H the
    passive step cannot happen and the cell equals `taker H` (still counted as a trial). A closing order that would
    cross at t_f + 2L is rejected and the exit becomes `taker H`.
- **Score per fill (bp of entry notional):** D x 1e4 x (P_exit - P) / P - k x (entry fee + exit fee), D = +1 buy,
  -1 sell, k the cost multiple. Entry fee = maker 2.0 bp; exit fee = maker 2.0 (passive exit) or taker 5.0 bp.
- **Markouts (reported):** D x 1e4 x (M(t_f + h) - P) / P for h in {1, 5, 30, 120} s, M the mid; by L, this is the
  adverse-selection-versus-latency decay curve.
- **Also reported, not decided:** a fee-0 column for every cell (the MEXC/Lighter-like case); fills per symbol-day;
  rejection and cancel counts; the share of fills whose 1,000 USDT exceeded the touch size at t (capacity); results by
  symbol, side and tick size in bp.
- **Grid count:** 4 L x 5 gates x 2 exits x 3 H x 2 fill rules = **240 trials**. Selection uses only the 30 cells with
  L = 2 s under the primary fill rule; all 240 are reported and counted.

## Queue-calibration diagnostic (reported, not gated)
On the 12 D3 Bybit days for SOL/DOGE/LINK: run the decided cell family (L = 2 s, gate `none`, `taker 30`) with the
Bybit book's top level reconstructed from the ob500 snapshot and deltas (`ts`, ms) and Bybit trades (`timestamp`).
Count fills and the 30 s markout under (a) strict trade-through, (b) queue depletion, (c) a full L2 FIFO simulation:
queue ahead starts at the level's size when the order is live and shrinks by traded volume at P and, as an upper
bound, by size decreases at P not explained by trades, pro-rata (Δ x Q_ahead / level size). Report the ratio of
(a) and (b) to (c). Bybit trades with RPI = 1 (retail price improvement, present in newer files) are not fill
evidence; the count with them is reported.

## Splits and cost
- Splits from `lab/config.py` (program version 1), above. Cost: 1x = the fees above (maker 2.0, taker 5.0 bp,
  assumed); 2x and 3x multiply both fees. Decided at 2x for the mean condition; fee 0 reported only.

## Gates
Observation = one filled entry with its exit. t = mean / standard error clustered by UTC day (CR1, all symbols of a
day in one cluster), on net bp at 1x; a Newey-West t (5 lags, fills in time order) is reported beside it.
- **Discovery:** among the 30 decided cells (L = 2 s, primary fill rule), a cell is eligible with >= 120 fills, mean
  net at 1x > 0 and day-clustered t >= 3.5 (`GATES["disc"]`). The top 3 eligible by t are selected (fewer if fewer
  are eligible). The selection is written to `results/selection.json` and committed before validation is read.
- **Validation:** a selected cell passes with >= 60 fills, day-clustered t >= 2.0 at 1x and mean net > 0 at 2x
  (`GATES["val"]`), and, for a gated cell, SIGNAL under the null below.
- **Holdout (read once, only for cells that passed validation):** >= 40 fills, day-clustered t >= 2.0 at 1x and mean
  net > 0 at 2x (`GATES["hold"]`). With 6 holdout days the clustered t has 5 degrees of freedom; that is accepted as
  conservative.

## Null
For each selected gated cell, 60 replicas: the gate signal used at t is the one computed at t - Δ_r, Δ_r drawn once
per replica from U[30, 300] s (seed 20261712), while orders, fills and exits use the real book at t. SIGNAL if the
cell's validation mean net at 1x exceeds the 57th of the 60 sorted replica means (p <= 0.05); otherwise NOISE. A
side-flipped replica (the gate's side reversed) is reported. For gate `none` no null applies (the claim is
unconditional). The null is also run on the holdout for any holdout pass and reported.

## Verdict (frozen vocabulary)
- **PASS:** a selected cell passes validation and holdout.
- **WEAK:** a selected cell passes validation and fails holdout.
- **BELOW_MAKER_COST:** no PASS or WEAK, and the decided discovery cell with the highest fee-0 mean has a fee-0 mean
  > 0 with day-clustered t >= 2.0: spread capture survives adverse selection, the fees do not.
- **NULL:** otherwise.
A PASS earns a forward paper lane under a new id (rung 5 of the dossier) before any claim; no real order.

## Multiplicity
- This lane: 240 trials, as counted above. Its siblings R701 (270) and R702 (12) share the micro family but not the
  decision.
- Program trials so far: 9,785,964 (`lab.registry.program_trials('registry/rounds.csv')`, 2026-12-21, before R700).
  The raw program sum is bookkeeping, not an effective independent-test count or a cross-family correction.

## Forecast (outside view, written before the freeze)
- **The family's decided pass share:** `python scripts/base_rates.py --family micro` gives micro 1 pass, 8 fail or
  null, 8 other (11% of decided); Laplace 0.18, "implied prior 0.36". The one pass did not lead to a forward edge,
  so the share overstates the prior.
- **Prior pi = 0.05.** On liquid names the maker fee is 4-40 times the half-spread (Fermi above); R431 and R497 show
  fills arrive with adverse selection; only large-tick names with a queue-imbalance gate have a plausible route.
- **Power at the decided look:** about 0.5 (assumed; fill counts unknown).
- **P(PASS) = 0.05 x 0.5 + 0.95 x 0.01 = 0.035** (alpha 0.01 for passing validation and holdout jointly); PPV = 0.025
  / 0.0345 = 0.72.
- Other outcomes: P(BELOW_MAKER_COST) 0.45, P(NULL) 0.45, P(WEAK) 0.065.
- **Why run it under 10%:** it is the maker design the micro ledger leaves open, on data already held, and the fee-0
  column prices the zero-fee venue route that R702 tests live.

## Evidence lineage and admission
- Canonical method id: M1000. Parent rounds: R534, R431, R497, R545, R193. No parent read this data.
- Decision group: R700 alone (R701/R702 decide separately).
- Samples already seen: none of D1/D2/D3 has been read for any statistic (FEAT-001 recorded sha256 and row counts only).
- `docs/GATES.md` sha256 e7dd02fa43747598959838677cb413578ce8f7cfee59704bd20e4fdfca15a926. This lane uses
  `lab/config.py` GATES only; it does not meet the `docs/GATES.md` admission requirements (no dependent-null
  calibration, no 10-day trimming, no leave-two-coins-out, no 80%-power calculation). Its verdict is lane-native and
  exploratory; there is no across-family selection control.
- This section authorizes no reserved read and no real order.

## Stop rules
- One run per split, in order discovery -> commit selection -> validation -> holdout. Under the frozen runner the
  first `run` computes discovery only and writes `results/selection.json`; the second `run`, which the implementation
  refuses while that file is absent or uncommitted, reads validation and then the holdout for validation passes only.
  No new features, gates, fill rules, days or symbols after any result. A crash before a statistic may be fixed only in a new lane id if it needs a
  frozen file changed.
- The implementation (`scripts/c_impl_maker_lat.py`, `tests/test_c_impl_maker_lat.py`) is written after this freeze
  and before any statistic, locked with `python scripts/c_run_maker_lat.py lock-impl` and committed; `run` refuses an
  uncommitted or changed implementation (`scripts/c_lane_common.py`). Plumbing on `--limit` reads fills counts only.

## Pre-mortem
1. Archive and Tardis captures differ in which bookTicker updates they keep: the holdout may see fewer updates.
   Accepted, stated.
2. Strict trade-through undercounts fills at the touch; queue depletion is the check, and the Bybit FIFO diagnostic
   calibrates it.
3. The 1,000 USDT size can exceed the touch on thin moments; the share is reported, and exits are priced at the touch
   (optimistic for those fills).
4. Per-fill accounting ignores inventory and funding; exits are forced within 120 s + L, so carried risk is small.
5. Day clusters: 10 / 8 / 6; few clusters make t conservative.

## Input hashes
| path | sha256 |
|---|---|
| `scripts/c_run_maker_lat.py` | c40665e0f0e8c65e5e7ad9043c70875285dff2ca1e8b1aa8293d9523660457d6 |
| `scripts/c_lane_common.py` | 991c8c1d026cfd507da8417a904651706f67dc1ea359ec2dce41b8252fb2e007 |
| `tests/test_c_lane_common.py` | b033f34bcf2ad9d8e890f2c135d48600e0f7404123290329deb0c86a99c582bc |
| `lab/config.py` | bcfb9b3376e8f7be62940288a8d358f72597a2b95bbde84f76d409b00f4b8e59 |
| `lab/prereg.py` | 3574d23d3218e86f32305e670c492091bc2d6aa65d2e8a72675be3971b66c508 |
| `docs/GATES.md` | e7dd02fa43747598959838677cb413578ce8f7cfee59704bd20e4fdfca15a926 |
| `docs/methods/c_micro_maker.md` | 3c8cfcebacd1bc8f9c69b0c94bcba16061906acabe9f83695ad86e5b345dda7b |
| `docs/provenance/c_binance_um_tick.json` | 36bb3eeaecc6827fbc2959e65d448e7579227d7518275cfd9767125f6de025ca |
| `docs/provenance/c_tardis_fom.json` | 79814d801f1c379eb78495522345721ebda3559b0a757af059e716db124374d9 |
| `docs/provenance/c_bybit_okx.json` | 17e37a1b0aefa25574a58fdba9769b5e0eff4061077dd4a400ced8bef401ec50 |
| `docs/provenance/c_micro_sample.json` | bca585e1fc9636d82432bbe972173c0c54d91c60b246dd33ad31b51a8fd25b58 |
| `docs/provenance/c_micro_sample_d3.json` | cb489f921d0e8a544d639d3b99487c5f4a59d968a302eecfce485bb631da096c |
| `docs/provenance/c_fee_records.json` | 3712495cf0e6598f2019c7227471b2da59a1c530112a9641527fe6cab3db7139 |
