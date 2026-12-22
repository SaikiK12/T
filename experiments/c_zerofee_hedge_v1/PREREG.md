# PREREG: c_zerofee_hedge_v1. On a zero or near-zero maker-fee venue, does a passive touch quote filled only by trades through it, held to a markout or hedged on Binance, earn net > 0 at this machine's latency?

Freeze with `lab.prereg.freeze()` before running anything. After that this file is never edited.

- **Registry id:** R702
- **Method:** M1002 (dossier `docs/methods/c_micro_maker.md`).
- **Family:** micro. Track C (microstructure) campaign 1, feature FEAT-002.
- **Owner (single writer):** the Track C session on branch `kiro/edge-micro-1` (checkout `/projects/sandbox/T-micro`).
  `scripts/c_record_live.py` is the only writer of `data/c_live/`; `scripts/c_run_zerofee.py` the only writer of
  `experiments/c_zerofee_hedge_v1/results/`.
- **Date registered (UTC):** 2026-12-21

## The page before the test (CLAUDE.md "How I approach a subject")
0. **What the lab already knows** (checked on the pages):
   - R348 (`experiments/tapelag_lighter_v2/FINDINGS.md:9`, `:74`): Lighter's makers close a Binance gap within a
     second; "Making instead of taking. A Standard account's cancels also wait 300 ms" was not tested.
   - R431 (`experiments/rawlead_v1/FINDINGS.md:60`): takers are informed, +0.55 bp at 1 s against the resting side.
   - R497 (`experiments/gatemaker_v1/FINDINGS.md:30-33`): Gate touch fills, 5 s markout +0.17 to +8.23 bp by band,
     under the optimistic any-print rule; the follow-up must use "fills only by trade-through, or by volume beyond the
     queue ahead" and "the markout to the Binance hedge".
   - R545 (`experiments/maker_exec_v1/FINDINGS.md:67`): strict trade-through is the lab's fill rule.
   - R534 (`experiments/hft_ofi_v1/FINDINGS.md:48`): a maker design stays open.
   - Family ledger `docs/reviews/family_ledger.md:26`: "Does a zero-fee venue change it (Lighter)".
   - `python scripts/seen_rounds.py --pages maker` lists 15 pages; none scores a Lighter or MEXC resting order on
     trades through it. Data: none yet; this lane records its own, after the freeze.
1. **Economic question:** when the maker fee is zero, is the spread a slow maker captures larger than the move that
   follows its fills, on liquid and thinner alt perps, with or without a Binance hedge?
2. **Mechanism** (`docs/provenance/c_fee_records.json`, read 2026-12-21):
   - Lighter Standard: "0 maker / 0 taker ... Taker latency: 300ms * Maker latency: 0ms * Cancel/Modify latency:
     300ms" (read). So our cancels lag by 300 ms, and so do the takers who would pick off a stale quote.
   - MEXC USDT-M: the contract field reads maker 0 (read, for every symbol here, `docs/provenance/c_r702_universe.json`),
     but the API schedule is 6 bp maker / 8 bp taker since 2026-06-01 (`docs/VENUE_STRUCTURE.md:44`). An automated
     maker is an API maker: **decided at 6 bp**, with 0 as a diagnostic column only.
   - Hedge on Binance USD-M: taker 5.0 bp, **assumed**.
3. **Barrier:** Lighter's 300 ms taker delay protects makers against fast takers, so the incumbents there are makers
   as slow as us on cancels (Standard) or faster at a fee (Advanced 0.4 / 2.8 bp, 140 ms). On MEXC the barrier is the
   API fee.
4. **Fermi size:** FEAT-001's 125 s smoke saw 4,928 Lighter messages and 192 MEXC messages for SOL alone; trades
   through the touch on thinner names may be a few per hour. A 1,000 USDT quote that earns +0.5 bp a fill on 500
   fills a day is 25 USDT a day (assumed range 0-100). Capacity is the touch size; reported.
5. **What we see that others do not:** nothing private; a retail Standard account's zero fee is open to everyone.
6. **Cheapest decisive observation:** Lighter's unhedged 30 s markout of strict trade-through fills over the first
   recorded hours.

## Question
On Lighter (Standard) and MEXC USDT-M futures, does a passive touch quote on alt perps, filled only by public trades
strictly through its limit, and either (a) held to a markout or (b) hedged by a Binance USD-M taker order L seconds
after the fill, earn net > 0 per fill at the latency this machine measures?

## Universe (fixed before the freeze from a ticker snapshot; `docs/provenance/c_r702_universe.json`)
- **Core (8, FEAT-001):** SOLUSDT, DOGEUSDT, XRPUSDT, LINKUSDT, AVAXUSDT, ARBUSDT, OPUSDT, 1000PEPEUSDT.
- **Thinner MEXC perps (6):** VVVUSDT, TQQQUSDT, POWERUSDT, LITUSDT, JELLYJELLYUSDT, KASUSDT. Rule: MEXC `*_USDT`
  perps among the top 250 by 24 h amount (ticker 2026-12-21T19:48:50Z) whose base maps to a Binance USD-M symbol with
  an aggTrades file for 2026-12-19 (Binance's REST answered "restricted location" from this host); the 8 core removed;
  ranked by MEXC 24 h amount; ranks 40, 44, 48, 52, 56, 60. **Disclosure:** the ranked list (names, amount, fee fields,
  listings) was printed before I wrote the every-fourth-rank spacing; no return statistic was read.
- **Per-venue names** (`scripts/c_record_live.py` `venue_names`): MEXC drops the `1000` prefix (PEPE_USDT);
  Hyperliquid uses `kPEPE`. Listed at the snapshot: Lighter all 8 core + VVV, TQQQ, LIT (11); Hyperliquid 8 core +
  VVV, LIT, KAS (11); MEXC all 14; Binance all 14. A coin a venue does not list is simply absent there.
- TQQQ is a leveraged-ETF perp (TradFi underlying); it is kept because the rule picked it.

## Data
- **Bounded live recording, started only after this PREREG is frozen and committed:** `scripts/c_record_live.py`
  (raw messages, local receive ns `r` and venue event ms `e`) for Binance USD-M bookTicker + aggTrade, MEXC
  depth.full (20 levels) + deal, Lighter order_book + ticker + trade, Hyperliquid l2Book + bbo + trades, into
  `data/c_live/`.
- **Chunks:** background processes do not survive on this host, so the recording is consecutive foreground chunks of
  <= 19 min (`timeout 1140`), each a new process writing its own `<HH>-<pid>.jsonl.gz` files; `chunks.csv` logs each
  chunk's start and end, `sessions.csv` each connection. **Target >= 4 recorded hours, hard stop at 6 hours** of
  chunk time. The plan is in `experiments/c_zerofee_hedge_v1/recording.json` (written after the freeze).
- **Provenance:** when the recording ends, `docs/provenance/c_live.json` lists every file with bytes and sha256
  (FEAT-006); the runner verifies the files against it.

## Feature lineage and point-in-time availability
Clock: **local receive time `r`** for every decision and every outcome (a decision at τ reads only messages with
r <= τ). The venue's own time `e` is kept for diagnostics (receive age) and never used to decide. The host clock's
offset is not measured; receive age p50 on this machine: Binance 74 ms, Lighter 73 ms, MEXC 81 ms, Hyperliquid
328 ms (FEAT-001 smoke).

| Feature / formula | Parent fields | Provider, venue, instrument, units | Measurement window and close rule | Published / first-received / computed time | Available by decision time? | Membership and coverage vintage | Revision / missing-value rule |
|---|---|---|---|---|---|---|---|
| venue best bid/ask and sizes | MEXC depth.full bids/asks; Lighter order_book state | MEXC / Lighter perp, USDT | book after the last message with r <= τ | r | yes | forward-captured | book older than 10 s or crossed: undefined, no decision |
| fill evidence | MEXC deal p, v, T; Lighter trade price, size, is_maker_ask | same | trades with r in [live start, cancel effective) | r | outcome only | forward-captured | none |
| venue mid at t_f + H | best bid/ask | same | last message r <= t_f + H | r | outcome | same | stale > 10 s: fill excluded (counted) |
| Binance hedge price | bookTicker best bid/ask | Binance USD-M perp | last message r <= t_f + L | r | outcome | same | stale > 10 s: fill excluded |
| basis_ref = median(venue mid - Binance mid) | both mids on a 1 s grid | both | [t_f - 60 s, t_f) | r | yes (before the fill) | same | fewer than 30 grid points: fill excluded |
| connection coverage | sessions.csv, chunks.csv | recorder | per stream | r | yes | same | a fill whose window [τ - 60 s, t_f + max(H, L) + 1 s] is not inside one connected session of each needed stream is excluded |

## Rule (closed list)
- **Decision clock:** every 10 s of local time. For each (venue, symbol, side) with no live order or open position in
  the cell, a passive order at the venue's touch on that side (buy at the best bid, sell at the best ask; both sides,
  ungated), 1,000 USDT.
- **Latency:** live from τ + 0.25 s (post latency, about 3 receive ages; assumed). Rejected if it would cross then.
  Cancelled when a message at s shows the touch has moved away or at s = τ + 0.25 + 30 s; the cancel is effective
  at s + 0.25 s + the venue's cancel delay (Lighter Standard 0.3 s, MEXC 0).
- **Fill:** the first venue trade with r in [live start, cancel effective) strictly through the limit (below a buy,
  above a sell) fills the whole order at its limit at that trade's r = t_f.
- **(a) unhedged, H in {5, 30, 120} s:** net = D x 1e4 x (M_venue(t_f + H) - P) / P - k x maker fee
  - (k - 1) x 0.5 bp.
- **(b) hedged on Binance, L in {1, 2, 5} s:** at t_f + L, a Binance taker order on the opposite side at the Binance
  touch of the bookTicker state at t_f + L (P_hedge). Edge = D x 1e4 x ((P_hedge + basis_ref) - P) / P; net = edge
  - k x (venue maker fee + 5.0) - (k - 1) x 0.5 bp.
- **Accounting:** per fill, each fill's inventory treated as offset at its own markout or hedge (realized-spread
  accounting); a running book's inventory, funding and the hedge's unwind are not modelled (dossier section 5).
- **Fees (1x):** Lighter maker 0; MEXC maker 6.0 (API, decided), MEXC 0 reported as a diagnostic; Binance taker 5.0
  (assumed). **Why the 0.5 bp term:** 2x or 3x of a 0 fee is 0, so each extra multiple adds 0.5 bp of unmodelled
  friction per fill.
- **Grid count:** 2 venues x (3 unhedged H + 3 hedged L) = **12 trials**. Diagnostics, not decided: fee-0 MEXC, the
  taker exit at H (opposite venue touch at t_f + H, venue taker fee), results by symbol and core/thin group, fill and
  rejection counts, capacity (1,000 USDT against the touch size).
- **Secondary (reported, not gated, no trial):** the Binance -> MEXC / Lighter / Hyperliquid lead-lag decay curve on
  the same recording at receive time: events where the Binance bookTicker mid moves >= theta bp (theta in {2, 5})
  within 1 s while the follower's mid moved < theta / 2; the follower's remaining move from τ + L to τ + L + H,
  L in {0.1, 0.25, 0.5, 1, 2, 5} s, H in {1, 5, 30} s, by venue.

## Splits and cost
- **Split by recorded time:** the usable seconds (every needed stream connected) in time order; the first 50% =
  discovery, the last 50% = holdout, sealed until the discovery selection is committed.
- Cost 1x/2x/3x as above.

## Gates
t = mean / standard error clustered by UTC hour (CR1) on net bp at 1x.
- **Discovery:** among the 12 cells, eligible with >= 40 fills and mean net 1x > 0; the top 3 by t selected and
  committed (`results/selection.json`) before the holdout is read.
- **Holdout:** >= 40 fills, hour-clustered t >= 2.0 at 1x, mean net > 0 at 2x.

## Null
No gate is applied, so there is no gate null. The claim is the unconditional P&L of a touch quote; the hour-clustered
t is the test. A PASS is not a claim: it earns a forward paper lane.

## Verdict (frozen vocabulary)
- **INSUFFICIENT:** fewer than 4 usable recorded hours, or no cell with >= 40 discovery fills.
- **PASS:** a selected cell passes the holdout gate.
- **BELOW_MAKER_COST:** no PASS, and a selected MEXC cell's holdout fee-0 mean is > 0 with t >= 2.0 (the spread
  pays, the API fee does not).
- **NULL:** otherwise.
- The FINDINGS states that the sample is 4-6 recorded hours of one week (power limited) and that any PASS goes to
  forward paper before any claim.

## Multiplicity
This lane 12 trials. Program trials so far 9,785,964 before R700-R702 (`lab.registry.program_trials`, 2026-12-21);
9,786,486 with R700 (240), R701 (270) and R702 (12). Bookkeeping, not an effective independent-test count.

## Forecast (outside view, written before the freeze)
- **Base rate:** micro 1 of 9 decided passed (Laplace 0.18); the pass did not reach a forward edge.
- **Prior pi = 0.08:** zero fee removes the wall R534 named, but strict trade-through fills are the adversely
  selected ones (the price has moved through the quote), and R431's takers are informed.
- **Power** about 0.4 (a few hours). Alpha about 0.05 over 3 selected cells. **P(PASS) = 0.08 x 0.4 + 0.92 x 0.05 =
  0.08;** PPV 0.41.
- P(NULL) 0.75, P(BELOW_MAKER_COST) 0.07, P(INSUFFICIENT) 0.10.
- **Why run it under 10%:** it is the zero-fee venue question the ledger leaves open, it is measured on unseen data,
  and its secondary curve is the lab's first lead-lag decay at this machine's own receive latency.

## Evidence lineage and admission
- Canonical method id M1002. Parent rounds R348, R431, R497, R545, R534. Decision group: R702 alone.
- Samples already seen: none (the data does not exist at the freeze; the 125 s FEAT-001 smoke and a 45 s plumbing
  check of the recorder on 2026-12-21, both outside `data/c_live/`, were read for message counts only).
- `docs/GATES.md` sha256 e7dd02fa43747598959838677cb413578ce8f7cfee59704bd20e4fdfca15a926; this lane does not meet its
  admission requirements; lane-native and exploratory; no across-family selection control.

## Stop rules
- The recording stops at 6 hours of chunk time or when FEAT-006 ends it, whichever is first. No symbol, venue or
  rule is changed after the first chunk; a recorder crash is logged as a gap, never patched in a frozen file.
- The implementation (`scripts/c_impl_zerofee.py`, `tests/test_c_impl_zerofee.py`) is written after this freeze and
  before any statistic, locked by `python scripts/c_run_zerofee.py lock-impl` and committed; `run` refuses otherwise.
- Two-phase run under the frozen runner: the first `run` computes discovery only and writes `results/selection.json`;
  after that file is committed, the second `run` reads the holdout once. The implementation refuses the holdout while
  `results/selection.json` is absent or uncommitted.

## Pre-mortem
1. The recorder's Python consumer can fall behind in busy minutes (R431 saw 1 s queues); receive time then lags the
   venue, which makes our quotes staler (pessimistic for the maker) and is reported via receive ages.
2. Lighter's order_book channel must be rebuilt from its updates; a desync shows as a crossed book and is undefined.
3. A few hours is one regime and one time of day.
4. MEXC's API fee may not be the owner's entitlement either way (docs/VENUE_STRUCTURE.md MEXC update); the fee-0
   column shows what changes.

## Input hashes
| path | sha256 |
|---|---|
| `scripts/c_run_zerofee.py` | e93f9c799718eaa11667f48a219925e2bcbfd7c7a95ae83c430457956938e6fa |
| `scripts/c_lane_common.py` | 991c8c1d026cfd507da8417a904651706f67dc1ea359ec2dce41b8252fb2e007 |
| `tests/test_c_lane_common.py` | b033f34bcf2ad9d8e890f2c135d48600e0f7404123290329deb0c86a99c582bc |
| `scripts/c_record_live.py` | aabc2dd3d8db379e753f4f6b03de916f5ed678fc013dfa6803e665ea68ff4c97 |
| `tests/test_c_record_live.py` | 91ed85a2be16eec9de8843a7f732239fa36f6c6a4eda01fbde92ecbe6500945b |
| `lab/config.py` | bcfb9b3376e8f7be62940288a8d358f72597a2b95bbde84f76d409b00f4b8e59 |
| `lab/prereg.py` | 3574d23d3218e86f32305e670c492091bc2d6aa65d2e8a72675be3971b66c508 |
| `docs/GATES.md` | e7dd02fa43747598959838677cb413578ce8f7cfee59704bd20e4fdfca15a926 |
| `docs/methods/c_micro_maker.md` | 3c8cfcebacd1bc8f9c69b0c94bcba16061906acabe9f83695ad86e5b345dda7b |
| `docs/provenance/c_r702_universe.json` | 931eedbc5ed2e2bc8ee9aa148472232045ed1031e06ea459fae1e94dfd8e6a59 |
| `docs/provenance/c_fee_records.json` | 3712495cf0e6598f2019c7227471b2da59a1c530112a9641527fe6cab3db7139 |
| `docs/provenance/c_live_smoke.json` | 14c3ee6508ca9640ac9d709845bd088ed929ee2767e1d51b958895199b66e9c7 |
