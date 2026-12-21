# PREREG: b_liqlag_v1. Follow a forced-liquidation burst on one venue with a taker order on the other two

Freeze with `lab.prereg.freeze()` before any statistic. After that this file is never edited; a changed idea is a new
lane with a new id.

- **Registry id:** R652
- **Method:** M952 (new; the cross-venue half of M435, which asked whether other books lag a Bybit burst)
- **Owner (single writer):** the Track B (forced flows) worker of campaign edge-flows-1, branch `kiro/edge-flows-1`
- **Date registered (UTC):** 2026-12-21

## Question
When R650's liquidation burst hits venue A (Binance USDT-M, Bybit linear or OKX swaps) for a coin, does the same
coin's perp on each other venue B keep moving in the forced direction over the next 10-60 s, enough that a taker order
on B sent d = 1 s after the burst reaches us (sell B after forced sells on A), closed as a taker 60 s later, earns a
positive mean net of VIP0 fees and both half spreads at **2x** cost, with a calendar-day-clustered one-sided t of at
least 2.0 on the 54 dev days?

## The one-page approach
0. **What the lab knows.** R650 b_liqflow_v1 (M950, NULL, same files, same events) found that a passive fade on the
   burst venue has no gross: -0.14 bp a trade at d = 5 s, h = 300 s; all 12 cells negative net at 1x; by side, fading
   forced sells grossed +6.1 bp and fading forced buys -7.7 bp (not scored). R206 (Gate hourly, NULL): long cascades
   continue for hours, short squeezes revert. No lab file has measured another venue's price after a burst.
1. **Economic question.** A liquidation engine's market order moves A's book first. Arbitrageurs carry the move to
   B. If they are slower than the public liquidation stream plus 1 s, B still has part of the move to make, and a
   taker on B collects it.
2. **Mechanism.** Cross-venue lead-lag between perps on the same coin, triggered by a print that is public, forced and
   one-sided. The move on A is a price-pressure event; B catches up by arbitrage.
3. **Barrier.** Cross-venue arbitrage on BTC and ETH perps is run by co-located desks in milliseconds. The public
   stream arrives 11 ms (Binance), about 3 s (Bybit) and about 2.6 s (OKX) after the exchange time at K = 1 events
   (R650 audit), so on Bybit and OKX bursts B has had seconds to catch up before we see the event. A taker pays
   10-11 bp of fees a round trip.
4. **Fermi.** Cost at 1x is 2 x 5.0-5.5 bp fees plus two half spreads of 0.3-1.6 bp, about 11-12 bp; at 2x about
   23 bp. With about 1,190 primary trades, a per-trade sd near 30 bp at 60 s (assumed) and a design effect of about 4
   (two B legs per event and all venues of a day in one cluster), the se is about 30 x sqrt(4 / 1190) = 1.7 bp, so a
   pass needs a net near +3.5 bp at 2x, a gross near 27 bp a trade over 60 s on B after the move is public. That is
   far above the R650 gross on A itself.
5. **What we see that others do not.** Nothing. The data are free and public.
6. **Cheapest decisive observation.** This replay on files already held, with the 18 newest days sealed.

**Why this is a distinct measurement from R650.** R650 scored A's own price with a passive fade from A + d; this lane
scores B's price with a taker follow from A + d. The two outcomes share events, not prices: B's tape is a different
venue's order flow, and the sign under test is opposite (follow, not fade). R650's dev results were seen before this
lane was designed, and its side split (forced-sell bursts tended to bounce on A at 300 s) is a reason to expect a
NULL here, not a reason to choose this design. The trial count therefore adds to the program.

## Data
- `data/tardis_free/` (provenance `docs/provenance/tardis_free.json`, fetched 2026-12-21 by
  `scripts/fetch_tardis_free.py`), as in R650's PREREG: liquidation files `liquidations/<exchange>/<day>.csv.gz`
  (exchange, symbol, timestamp, local_timestamp in microseconds; Tardis side `sell` = long liquidated = forced sell)
  and 100 ms trade bars `bars100ms/<exchange>/<SYMBOL>/<day>.parquet` bucketed on the **exchange timestamp** of each
  trade; `okx_instruments.json` ctVal.
- **Dev days:** the 54 first-of-month days 2021-01-01..2025-06-01. **Sealed holdout:** the 18 days
  2025-07-01..2026-12-01. The lists are R650's (imported). Every loader raises before opening a file whose day is not
  in its stage's list (tested). No 2020 file is read (reserved, docs/GATES.md).
- Missing bars (pre-listing): Bybit SOLUSDT and DOGEUSDT 2021-01..06, Bybit XRPUSDT 2021-01..05, OKX SOL-USDT-SWAP
  2021-01. An event on A is not traded on a B without bars that day, and an A without bars has no events.
- Every opened file is checked against its sha256 in the provenance record.

## What the author has seen before this freeze
- **R650's dev results**, all of them (FINDINGS of b_liqflow_v1, summarized above). They concern A's price only.
- **Counts-only audit for this lane** (`/projects/sandbox/.uv/flows_lag_audit.py`, outside the repo; log
  `.uv/logs/flows_lag_audit.log`): event counts per A and K, for each B whether bars exist and whether B has a bar
  ending in the 60 s before A + d, and the local - exchange timestamp lag of all universe liquidation prints per
  venue and year. No price, return or spread was computed.

| K | A | events | late (> 60 s) | actionable | -> B: tradeable at d = 1 and d = 5 (no bars, stale) | days |
|---|---|---|---|---|---|---|
| 1 | Binance | 8 | 0 | 8 | Bybit 2 (6 no bars); OKX 8 | 2; 3 |
| 1 | Bybit | 425 | 66 | 359 | Binance 359; OKX 358 (1 stale) | 50; 50 |
| 1 | OKX | 337 | 86 | 251 | Binance 251; Bybit 213 (38 no bars) | 49; 49 |
| 0.1 | Binance | 238 | 0 | 238 | Bybit 124 (114 no bars); OKX 234 (4 no bars) | 40; 41 |
| 0.1 | Bybit | 2,473 | 217 | 2,256 | Binance 2,256; OKX 2,247 (9 stale) | 54; 54 |
| 0.1 | OKX | 2,704 | 324 | 2,380 | Binance 2,379 (1 stale); Bybit 2,125 (254 no bars, 1 stale) | 53; 53 |

  Pooled tradeable legs: K = 1: 1,191 (primary); K = 0.1: 9,365. Gate 0's 200-trade minimum is met by the counts,
  so nothing was adjusted. The two Binance-as-A pairs hold 2 and 8 primary legs, below the 20-trade pair minimum.

- **Clock alignment (local - exchange, ms, all universe liquidation prints on dev days):**

| venue | 2021 min / p1 / p50 | 2022 | 2023 | 2024 | 2025 | share < 0 |
|---|---|---|---|---|---|---|
| Binance | 5 / 8 / 12 | 2 / 5 / 16 | 2 / 4 / 8 | 2 / 3 / 6 | 3 / 4 / 7 | 0 |
| Bybit | 58 / 190 / 23,083 | 50 / 64 / 517 | 50 / 83 / 700 | 39 / 41 / 342 | 37 / 42 / 201 | 0 |
| OKX | 222 / 1,081 / 2.8e6 | 122 / 887 / 13,724 | 43 / 76 / 250 | 153 / 280 / 746 | 138 / 272 / 806 | 0 |

  No print on any venue has a local time before its exchange time. The Bybit and OKX lags are mostly the
  liquidation channels' batching and delay (Bybit's current allLiquidation channel pushes every 500 ms, M435 note;
  OKX's in 2021 was minutes late), not clock skew: Binance's minimum of 2-5 ms bounds Tardis's clock against Binance's to a few ms.

## Clocks (how A and B are aligned)
- **A's event** is detected on A's exchange timestamps (R650's `detect`) and is actionable at
  `act` = the latest `local_timestamp` (Tardis's receive clock, NTP) of the prints in the 10 s window.
- **The order on B** is sent at the wall-clock time T = act + d. B's price at T is read from B's bars **on B's
  exchange clock**: the mid proxy of bars ending at or before T. Using B's exchange time as the wall clock is exact if
  B's clock agrees with Tardis's; if B's clock runs ahead by a, the price used is from wall time T - a. Since no print
  has a local time before its exchange time, a is below each venue's minimum lag: Binance 2-5 ms, Bybit 37-58 ms,
  OKX 43-222 ms depending on the year, against d >= 1 s; and a real order sent at T reaches B tens of ms later, which this replay does not charge. Both effects
  are below a 100 ms bar at d = 1 and are disclosed, not modelled.
- **Exchange-clock diagnostic** (not scored): the same order at t + d with t = A's exchange time, which no one can
  place; it shows what the stream's reception lag costs.

## Feature lineage and point-in-time availability

| Feature / formula | Parent fields | Provider, venue, units | Window and close rule | Computed time | Available by decision time? | Missing rule |
|---|---|---|---|---|---|---|
| event on A | R650 `detect` (liq_usd, med60, K, 120 s merge, A = max local_timestamp) | Tardis, A | R650 PREREG | act | yes, at act | A without bars: no events |
| late | act - t | | > 60 s: not traded | act | yes | |
| entry mid on B | bar taker vwaps | Tardis trades, B, 100 ms bars on B's exchange clock | mean of buy and sell vwap of the last two-sided bar ending in (T - 10 s, T]; else the last trade at or before T | T = act + d | yes (bars ending at or before T) | no bar ending in [T - 60 s, T]: `stale`, no trade |
| entry half spread | bar taker vwaps | B | 0.5 x median of max(0, buy vwap - sell vwap) / mid over two-sided bars ending in (T - 300 s, T], at least 10 bars; else the same over the hour before t | T | yes | neither: `no_spread`, no trade |
| exit mid, exit half spread | as above | B | at X = T + h | X | at X | X past B's last bar of the day: `no_exit`, dropped and counted |
| B not yet moved (diagnostic) | mids | A and B | abs(ln mid_B(t) / mid_B(t - 10 s)) < 0.5 x abs(ln mid_A(t) / mid_A(t - 10 s)) | t | yes, at act (t <= act) | NaN on either: false |
| B move to entry (diagnostic) | mids | B | dir x ln mid_B(T) / mid_B(t) | T | yes | |

Five coins listed through the sample except the gaps above; no cross-sectional ranking, so no survivorship score.

## Rule and search space (8 scored cells)
- **Events:** exactly R650's, imported from `scripts/run_b_liqflow.py` (`detect`, `median_minute_notional`, `Book`,
  loaders, day lists, the 60 s late rule), with K in **{0.1, 1}** x the median 1-minute traded notional on A (R650's
  frozen grid).
- **Trade:** for each actionable event on A and each other venue B with bars that day: dir = -1 (sell B) after forced
  sells on A, +1 after forced buys. Taker entry at T = act + d, **d in {1, 5} s**; taker exit at T + h,
  **h in {10, 60} s**. One unit per leg. Legs on different events may overlap and each is scored on its own.
- **Gross** = dir x ln(exit mid / entry mid) x 1e4 bp. **Cost at 1x** = 2 x B's taker fee + entry half spread + exit
  half spread. **Net at kx** = gross - k x cost, k = 1, 2, 3.
- **Primary cell (fixed now): K = 1, d = 1 s, h = 60 s, both sides, all six ordered pairs pooled.**
- Trials: K(2) x d(2) x h(2) = **8**.
- Not scored (diagnostics): per-pair, per-coin, per-side, per-year, per-A and per-B splits of the primary; side splits
  of every cell; the "B not yet moved" condition; B's move from t to the entry; the exchange-clock version.

## Cost
VIP0, no rebates or token discounts, taker both legs on B (bp): Binance USDT-M 5.0, Bybit USDT perpetuals 5.5, OKX
USDT swaps 5.0, with the sources cited in `experiments/b_liqflow_v1/PREREG.md` (Bybit fee page fetched 2026-12-21;
Binance and OKX as published, pages script-rendered). Plus the two half spreads. Scored at 1x, 2x and 3x. Funding
ignored (holds of 10-60 s).

## Inference
- **Unit:** the calendar day (54 dev clusters). Both B legs of an event and all venues of one day share one market,
  so the day is the independent unit; the exchange-day (B venue x day) clustered t is reported beside it.
- **Primary statistics at 2x:** mean net per leg; one-sided day-clustered t (CR1); 5% trimmed mean; leave-two-days-out
  minimum; day-block bootstrap p (10,000 resamples of days with replacement, seed 652, one-sided, centred).
- **Across the 8 cells:** single-step max-t p and Romano-Wolf step-down p at 2x (`lab/formulas.py romano_wolf`) on the
  same day draws, t* = (bootstrap mean - mean) / clustered se. Reported; the gate uses the fixed primary.
- **Program trials** from `lab.registry.program_trials('registry/rounds.csv')`: 9,785,982 before this round,
  9,785,990 after it.

## Gates (written as numbers)
- **Gate 0 (dev, 54 days), primary cell at 2x, all must hold:**
  1. at least **200** trades (filled legs with an exit);
  2. net mean > **0**;
  3. day-clustered one-sided t >= **2.0**;
  4. 5% trimmed mean > **0**;
  5. leave-two-days-out minimum > **0**;
  6. net mean > 0 on at least **4 of the 6 ordered pairs** (A > B), where a pair with fewer than **20** primary legs
     does not count as positive. With the counts above the two Binance-as-A pairs cannot count, so all four
     Bybit/OKX-as-A pairs must be positive.
- **Holdout read rule (frozen):** the holdout stage runs only if gate 0 passes, after `results/dev_verdict.json` and
  the FINDINGS dev section are written; at most once (`results/.holdout_read_started`). If gate 0 fails the holdout
  stays sealed for a later lane.
- **Gate 1 (holdout, 18 days), primary at 2x:** net mean > 0 and day-clustered t >= **1.65**.
- **Verdict:** **INSUFFICIENT** if condition 1 fails; else **NULL** if gate 0 fails; else **DEV_ONLY** if gate 1
  fails; else **PASS**. A PASS buys a forward paper lane, not money.

## Power (assumed, before any return)
- About 1,190 primary legs less no-exit ones: condition 1 holds.
- With sd 30 bp per leg (assumed) and a design effect of about 4, se about 1.7 bp; a true +5 bp at 2x passes the t
  about 80% of the time, a true 0 about 2.5% before the other conditions. If the sd is 87 bp as at R650's 300 s, the
  se is about 5 bp and power at +5 bp falls to about 0.2.

## Forecast (outside view, written before the freeze)
- **Family:** flow (`registry/lane_families.csv`). `scripts/base_rates.py --family flow --power 0.3 --alpha 0.025`:
  pass rate 0.12 (Laplace, 15 decided).
- **pi = 0.03** that a 2x-net-positive follow on B exists. Below the family rate: cross-venue arbitrage on these perps
  is a millisecond business, Bybit and OKX bursts reach the stream seconds late, R650 found no gross on A itself, and
  a taker pays twice.
- **P(PASS gate 0) = 0.03 x 0.5 + 0.97 x 0.02 = 0.035.**
- **Why it is still worth its cost:** it closes the cross-venue half of M435 on history, costs one replay on files
  held, and tells the live Bybit recorder whether a Binance-lag study is worth its disk.

## Evidence lineage and admission
- Canonical method ids: M952 (new), linked to M435 and M950. Parents: R650 (same events, NULL on A), R206.
- R650 read A's prices around these events; no file has read B's prices around them. The 18 newest days are sealed and
  unread by R650 or this lane.
- `docs/GATES.md` sha256 at freeze: e7dd02fa43747598959838677cb413578ce8f7cfee59704bd20e4fdfca15a926. This lane meets
  its own gates only; it does not claim the GATES.md capital admission.

## Blind zones
- **Cannot see:** the real book on B (spread from taker vwaps in 100 ms bars); our own order latency (zero after T);
  B's clock offset beyond the bound above; Binance's suppressed liquidations after 2021-04-27 (few Binance-as-A
  events); capacity (one unit); funding.
- **False alarms it can raise:** a pass carried by 2021 (OKX's 2021 stream was minutes late and those events are cut
  by the 60 s rule, but Bybit's 2021 events remain), by one pair, or by Binance as B (the lowest fee and the deepest
  book): the per-year, per-pair and per-B splits show it.
- **Results it can never return:** the first second after a Bybit or OKX burst; anything on 2020.

## Look-ahead audit (self-check)
Independent Haiku critics are not available in this campaign; this self-check replaces them.
1. **Event:** R650's frozen `detect` (its own look-ahead audit and tests apply): med60 from earlier minutes only; the
   order time uses the latest receive time of the window's prints.
2. **Entry on B:** bars ending at or before T only (tested `test_entry_uses_bars_ending_at_or_before_entry`); T is
   act + d on the receive clock, not t + d (tested `test_entry_is_at_received_time_plus_d_not_exchange_time`).
3. **Exit:** mid and spread from bars ending at or before X.
4. **Half-spread fallback:** the hour before t, all before the decision.
5. **Late rule:** act - t > 60 s not traded (tested at the boundary).
6. **Diagnostics** use B and A mids up to t (before act) or up to T; none enters the decision.
7. **Holdout:** the loaders raise on a day outside the stage before opening a file; the holdout needs a dev verdict
   with gate 0 passed and runs once (tested).
8. **Clocks:** B's bars are on B's exchange clock and act is on Tardis's receive clock; the skew bound is in the
   Clocks section.
9. **Choices made after seeing R650's outcome:** the follow direction and the short holds were in the plan before
   R650 ran; the grid {1, 5} x {10, 60} was in the plan; K comes from R650's freeze (counts only). No B price was
   looked at.

## Pre-mortem: "it failed because..."
1. Arbitrage is faster than the stream: B has already moved by act + 1 s (the "B move to entry" diagnostic will show
   it), so the follow has no gross left.
2. Costs: 23 bp at 2x is more than any 60 s move left on B.
3. Bursts overshoot and revert (R650's forced-sell side bounced on A), so following them loses gross too.
4. The pair condition: Binance-as-A pairs are too small, so four pairs carry the gate.
5. 2021 carries a positive mean that later years do not (shown by the per-year split, not gated).
None changes the design; 1-3 are the economics being tested.

## Stop rules
- The dev stage runs until it writes `results/dev_verdict.json`, then never again. A crash before that may be rerun
  with the same frozen code; any code change is a new lane.
- No new K, d, h, venues, coins, costs or pairs after the run.
- If gate 0 fails, the holdout stays sealed and the lane ends NULL or INSUFFICIENT.

## Inputs
The runner refuses to run if any of these changed (`check_hashes`). Every data file it opens is checked against
`docs/provenance/tardis_free.json`.

| File | sha256 |
|---|---|
| `scripts/run_b_liqlag.py` | dcf86860de24c55033bbf6e3b0e91f52760929214117f5adaf3f67171ad83055 |
| `tests/test_run_b_liqlag.py` | ec6639df96648674cbf16a82fe451a704db80e909a005efe987e051659e438b6 |
| `scripts/run_b_liqflow.py` | aaa265a3ffbbb96b253cb24ee18a7528d617bbe5bfd873fa88420103affd9348 |
| `lab/prereg.py` | 3574d23d3218e86f32305e670c492091bc2d6aa65d2e8a72675be3971b66c508 |
| `lab/formulas.py` | 105548c44bf8fd40f314981c4ff8fa2f7a60b63822b7678b0f45e8a6f12f7116 |
| `lab/registry.py` | 8f24ac21c3dbf3073b9fc9b9c3421e6105464166f2bbf23477cc9b1ff26f62ce |
| `docs/provenance/tardis_free.json` | bd8215c805b231cbe6db63dedb677129380abbe8ecddea52763db1113915ab87 |
