# FINDINGS: c_leadlag_v1 (R701)

**Verdict: BELOW_COST (registry NULL).** Bybit linear trails Binance USD-M on SOL/DOGE/LINK, but by 1 s only
0.2-0.5 bp of the leader's move is left. A taker pays 11 bp and the gated maker loses to adverse selection, so no
cell comes near its fee.

- **Registry row:** R701 (trials: 270; program trials: 9,786,486 including R700-R702, `lab.registry.program_trials`,
  2026-12-21).
- **Reproduce:** prereg sha `c5a51c4bdc2789a5582fb3fd8b6e947d8af004e155206c07eb7c3d56a2fd87aa`; implementation
  `scripts/c_impl_leadlag.py` sha `063e4d18…`, `tests/test_c_impl_leadlag.py` sha `598404a6…` (`IMPL.sha256`, locked
  in 6d1e76aa1); Bybit parser `lab/c_bybit_ob.py` sha `de722fc5…` pinned in the implementation and checked at run
  start. Discovery ran at 6d1e76aa1. `results/selection.json` was committed in 2ae0f3485 before validation was read.
  Validation ran at 2ae0f3485. Data manifests: `docs/provenance/c_binance_um_tick.json` (36bb3eea…),
  `c_bybit_okx.json` (17e37a1b…), `c_tardis_fom.json` (79814d80…). Every input was sha256-checked at each run.
- **Command:** `python scripts/c_run_leadlag.py run` (twice). Outputs are in `results/`: `discovery_cells.csv`,
  `validation_cells.csv` (all 270 cells), `decay_curve.csv` (discovery + validation, per symbol and pooled),
  `discovery_eligibility_L1.csv`, `selection.json`, `validation_gates.json`, `verdict.json`, `*_meta.json`
  (per-symbol-day input counts). Logs: `data/c_logs/r701_run_phase{1,2}.log`.

## Numbers

### Selection (discovery, 18 decided L = 1 s cells)
No cell was eligible. Eligibility needed n >= 120, mean net at 1x > 0 and CR1 t >= 3.5. Every one of the 18 cells
has a negative mean gross (before fees), so `selected` is empty. Validation then only described the cells, and the
holdout was not read (PREREG stop rule: holdout for validation passes only).

Decided cells at L = 1 s (Binance trade-mid leader, Bybit lagger), bp per trade:

| Form | theta | H (s) | Disc n | Disc gross | Disc net 1x | Val n | Val gross | Val net 1x | Val net 2x | Val net 3x |
|---|---|---|---|---|---|---|---|---|---|---|
| taker | 2 | 5 | 45,732 | -0.67 | -11.67 | 58,707 | -0.39 | -11.39 | -22.39 | -33.39 |
| taker | 5 | 5 | 10,733 | -0.58 | -11.58 | 11,910 | -0.33 | -11.33 | -22.33 | -33.33 |
| taker | 10 | 1 | 2,872 | -0.69 | -11.69 | 1,904 | -0.29 | -11.29 | -22.29 | -33.29 |
| taker | 10 | 5 | 2,311 | -0.91 | -11.91 | 1,721 | +0.26 | -10.74 | -21.74 | -32.74 |
| taker | 10 | 30 | 1,518 | -2.69 | -13.69 | 1,374 | +0.16 | -10.84 | -21.84 | -32.84 |
| maker gate | 2 | 5 | 5,767 fills | -2.89 | -10.39 | 6,395 | -1.90 | -9.40 | -16.90 | -24.40 |
| maker gate | 5 | 5 | 581 | -2.98 | -10.48 | 485 | -2.36 | -9.86 | -17.36 | -24.86 |
| maker gate | 10 | 5 | 60 | -2.14 | -9.64 | 45 | +1.84 | -5.66 | -13.16 | -20.66 |
| maker gate | 10 | 30 | 56 | -3.76 | -11.26 | 42 | +14.01 | +6.51 | -0.99 | -8.49 |

- The one positive validation net (maker gate theta 10, H 30 s, +6.51 bp at 1x) has 42 fills, t_cr1 1.17, and its
  discovery twin lost 11.26 bp. It is not a selected cell and is noise at this size.
- Day-clustered t-stats run from -30 to -380 for most taker cells. Most of that is the fee: the gross barely moves
  from day to day, and there are only 6 clusters. Read the means, not the t.
- **Maker gate is adversely selected.** Of the orders that rest (not rejected), 2-14% fill. Filled orders lose
  0.9-3.7 bp gross at theta 2 and 5. Unfilled orders would have made +3 bp (theta 2) to +12 bp (theta 10) had they filled. The quote
  fills when the lagger moves against the leader's signal and misses when the signal is right.
- **Taker at 1 s:** the gross is about minus the Bybit spread (-0.3 to -0.9 bp). The catch-up left after 1 s is
  smaller than the half-spread paid on each side.
- **Size:** the Bybit touch covered the $1,000 order on 81-85% of 2023 entries and 55-61% of 2024 entries, so these
  touch prices flatter the trade.

### The decay curve (Bybit mid-to-mid catch-up after L, H = 5 s, trade-mid leader, bp)

| theta | Year | L 0.1 s | 0.25 s | 0.5 s | 1 s | 2 s | 5 s | n at 1 s | t_cr1 at 1 s |
|---|---|---|---|---|---|---|---|---|---|
| 2 | 2023 | 1.19 | 0.63 | 0.50 | 0.35 | 0.21 | 0.07 | 45,732 | 14.4 |
| 2 | 2024 | 0.72 | 0.22 | 0.16 | 0.11 | 0.08 | 0.04 | 58,707 | 6.7 |
| 5 | 2023 | 2.01 | 0.69 | 0.55 | **0.48** | 0.21 | -0.03 | 10,733 | 8.3 |
| 5 | 2024 | 1.40 | 0.25 | 0.20 | 0.24 | 0.08 | -0.06 | 11,910 | 3.7 |
| 10 | 2023 | 3.82 | 0.30 | 0.09 | 0.23 | -0.57 | -0.59 | 2,311 | 1.2 |
| 10 | 2024 | 4.31 | 0.85 | 0.82 | 1.03 | 0.27 | 0.04 | 1,721 | 3.3 |

- **BELOW_COST rule:** the largest discovery L = 1 s pooled catch-up is theta 5, H 5 s: +0.48 bp, CR1 t 8.34
  (n 10,733) > 0 with t >= 2. So the lead outlives 1 s, and costs take it.
- **Most of the catch-up happens inside 250 ms.** For theta 5, Bybit's mid has already moved 2.3 bp (2023) / 2.7 bp
  (2024) of the leader's 6.0 bp by t + 0.1 s, and 3.8 / 3.9 bp by t + 0.25 s (`mean_pre_bp`). Between 0.1 s and
  0.25 s the remaining catch-up falls from 1.4-2.0 bp to 0.25-0.7 bp.
- **The 2024 theta 10 bump is the leader moving on, not a lag.** At L = 1 s the leader's own continuation is +1.08 bp
  over the same window (2023: +0.13). Bybit's "catch-up" there matches a move both venues make together.
- **OKX** (trade mid, 00:00-16:00 UTC): catch-up after 1 s is 0.37-1.2 bp (theta 5, H 5: 0.97 bp in 2023,
  1.05 bp in 2024). The OKX taker gross is negative in 107 of its 108 cell-splits (down to -3.3 bp; the exception
  is +0.07 bp at theta 2, L 0.1 s, H 30 s in validation) because entering and exiting at the aggressor prints pays
  the spread. Diagnostic only.
- **bookTicker leader** (diagnostic, 108 cells): same shape as the trade mid. At theta 2 and 5 it is within 0.1 bp
  at L = 1 s (theta 5, H 5: 0.45 vs 0.48 bp in 2023, 0.26 vs 0.24 bp in 2024); at theta 10 the two differ by up to
  0.9 bp on 1,500-2,400 events. The trade mid loses little against the quote mid (pre-mortem 1).

### Year trend
- 2023 to 2024 at L = 1 s: theta 2 goes from 0.35 to 0.11 bp, theta 5 from 0.48 to 0.24 bp. The share of the
  leader's move Bybit has already made by 100 ms rises (theta 10: 41% to 55%). The lag is shrinking.
- **2025H2-2026: not read.** The PREREG names that year bucket for the decay curve, but its stop rule reads the
  holdout only for validation passes, and there were none. The stop rule governs. The holdout days stay unread for
  this question.

### Best case anywhere in the grid
- The best gross for a taker is at L = 0.1 s, theta 10, H 5 s: +2.54 bp (discovery), +3.27 bp (validation). That is
  7.7-8.5 bp below the 11 bp Bybit VIP0 taker round trip. It would break even only at a fee of about 1.3-1.6 bp a side.
- The best 1x net among cells with n >= 120 is -6.62 bp (bookTicker leader, maker gate, theta 5, L 0.5, H 30,
  validation).

### Input checks (pre-mortem 2)
- Bybit books: 11.1 M (discovery) and 14.5 M (validation) messages, 2 snapshots a day. No crossed or one-sided
  touch after reconstruction (`bybit_book_undefined_rows` 0 on all 36 symbol-days).
- Bybit RPI: the 2023-2024 trade files have no RPI column, so all 21.3 M trades count as fill evidence.
- OKX `source` is 0 on every kept row.

## Cost sensitivity
1x / 2x / 3x = 11 / 22 / 33 bp (taker), 7.5 / 15 / 22.5 bp (maker gate), 10 / 20 / 30 bp (OKX taker, assumed).
Every decided cell is negative at 1x in both splits, apart from the 42-fill cell above, which is negative at 2x.
The 2x decision rule never came into play.

## What this does not show
- **Our real latency is worse than "venue time + L".** Availability is the venue's event time plus L. Measured
  receive ages on this host (`docs/provenance/c_live_smoke.json` and the FEAT-002 live chunk) for Binance aggTrade:
  p50 75.8-76.7 ms, p99 78-80.5 ms. Binance bookTicker: p50 74 ms, p99 81-108 ms. Bybit and OKX receive ages were
  not measured (the recorder does not cover them), and neither was order-entry round trip to Bybit. Even the
  receive leg alone puts us near the L = 0.1 s column. With order entry added, we sit between 0.1 s and 0.25 s,
  where the taker gross falls from -0.2..+3.3 bp (L 0.1 s) to -2.0..0.0 bp (L 0.25 s). Net at our latency is therefore about -8 to -11 bp a
  taker trade.
- Cross-venue clock offsets were not measured. They are small next to L >= 1 s, but not at L = 0.1 s.
- Fills for the maker gate use strict trade-through on Bybit prints with no queue model. A real order at the touch
  fills later or not at all, so form (b) is if anything optimistic.
- Only 3 symbols, 6 + 6 days. 2025-2026 is unread. VIP0 fees only. A VIP or zero-fee lagger would change the fee,
  not the 0.25 s decay.
- Implementation definitions the PREREG left open: "touch moved away" for a resting buy = Bybit best bid above the
  order price (sell: best ask below); refractory = the next event must come strictly after the trade's end;
  an unfilled order's would-be outcome = filled at its price at the cancel time and closed at the opposite touch
  H + L later; the bookTicker-leader diagnostic is evaluated at Binance aggTrade times; null offsets
  `np.random.default_rng(20261713).uniform(30, 300, 60)` s, shared by all cells (not run: no selected cell).
- **Deviation, disclosed:** the first locked implementation (530eb1701) died in `ProcessPoolExecutor` with a
  `PicklingError` before any worker ran. It produced no event, statistic, cache or results file. The fix registers
  the runner-loaded module before the pool. The old `IMPL.sha256` was removed and the implementation re-locked
  (ef208cb3c, 6d1e76aa1); `scripts/c_lane_common.py` refuses to overwrite a lock, so the removal is a separate,
  visible commit. FEAT-004's plan named `lab/c_leadlag.py` / `tests/test_c_leadlag.py`. The frozen runner's
  `IMPL_FILES` are `scripts/c_impl_leadlag.py` / `tests/test_c_impl_leadlag.py`, and those are what was written.

## Next
- The lane stops here. At 1 s nothing is left. At 100 ms a theta 10 bp move leaves 2.5-3.3 bp, which is still below
  any taker round trip on Bybit or OKX.
- R348 (Lighter, zero-fee taker) was NULL for the same reason (makers close the gap within 1 s), so a zero-fee
  lagger is not a new question either.
- The only form that could use a 100-250 ms lead is a resting lagger quote cancelled on the leader's move: protect
  against adverse selection instead of chasing the move. That needs a measured cancel latency to Bybit and a queue
  model. R700 (c_maker_lat_v1) and R702 (c_zerofee_hedge_v1) carry that question. A 2025-2026 decay curve would need
  new, non-holdout days under a new lane id.
