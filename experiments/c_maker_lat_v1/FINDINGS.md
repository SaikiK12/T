# FINDINGS: c_maker_lat_v1 (R700)

**Verdict: NULL.** No decided cell was eligible, so nothing was selected and there is no PASS or WEAK. The
BELOW_MAKER_COST condition fails: the decided discovery cell with the highest fee-0 mean, `L2.0_none_taker120`, has a
fee-0 mean of −1.94 bp per fill (day-clustered t −22.3, 79,632 fills), not > 0 with t >= 2.0 (PREREG "Verdict").
A passive order at Binance USD-M's touch on these 8 alt perps loses before any fee. All 240 cells have a negative
gross mean in discovery, and all 240 are negative again in validation, which was described but not decided. A
strict trade-through fill only happens after a trade has printed through the order's price. The move that follows it
(about −1.4 bp after 1 s) is two to seven times the half-spread the fill earns (half a tick, 0.2-0.8 bp).

- **Registry row:** R700 (trials: 240). The row was appended at registration and reads REGISTERED / PENDING; rows are
  not edited, so the verdict is recorded in `docs/reviews/room_20261125/label_caveats.md` (one appended line) and
  here. Program trials: 9,786,486 including R700-R702 (`lab.registry.program_trials('registry/rounds.csv')`,
  2026-12-22). This is bookkeeping, not an effective independent-test count.
- **Reproduce:** prereg sha `55249c4a976529caf1d65d4e5236ace907cd97f56a1c00907aa0e252587b1907`; implementation
  `scripts/c_impl_maker_lat.py` sha `e18dd310…` and `tests/test_c_impl_maker_lat.py` sha `a4525d14…`
  (`IMPL.sha256`, locked in 9e802b27c). Discovery ran at 9e802b27c (2026-12-22 01:15-01:17Z,
  `data/c_logs/r700_run.log`). `results/selection.json` was committed in 89bb66df1 before validation was read.
  Phase 2 (validation, then the verdict) ran at 89bb66df1 (04:02-04:03Z, `data/c_logs/r700_run_phase2.log`). Every
  input was sha256-checked against `docs/provenance/c_binance_um_tick.json` at each run.
- **Command:** `python scripts/c_run_maker_lat.py run`, twice. The outputs are in `results/`:
  - `discovery_cells.csv` and `validation_cells.csv`: all 240 cells;
  - `discovery_detail.json` and `validation_detail.json`: symbol-day inputs and the latency decay, plus a breakdown
    of the decided cells by symbol and side in discovery;
  - `selection.json`, `verdict.json` and `null.json`. The null has no cells, because no gated cell was selected.
- **Holdout not read.** The frozen code reads the Tardis 2025 holdout only for cells that pass validation
  (`scripts/c_impl_maker_lat.py:1295-1300`), and none was selected. The Bybit queue-calibration diagnostic (phase 3,
  a third `run`) has not been run. It is reported, not gated, and cannot change the verdict.

## Numbers

### Selection (discovery, 30 decided cells: L = 2 s, strict trade-through)
0 of 30 cells eligible (the rule needs >= 120 fills, mean net at 1x > 0 and day-clustered t >= 3.5). Every decided
cell has a negative mean before fees, so `selected` is empty.

### Gross, costs and net at 1x/2x/3x, bp per fill
These are the best decided cells: the top four by fee-0 mean, then the best by t at 1x. The cost is the fee at
k = 1, 2, 3: maker 2.0 bp on entry plus taker 5.0 bp on exit (both assumed, `docs/provenance/c_fee_records.json`), or
maker 2.0 on a passive exit. Net = gross − cost. Discovery is the 10 days of 2023; validation is the 8 days of 2024,
described only.

| Decided cell (L 2 s, strict) | Disc fills | Gross (fee 0) | t (fee 0) | Cost 1x/2x/3x | Net 1x | Net 2x | Net 3x | Val fills | Val gross | Val net 1x/2x/3x |
|---|---|---|---|---|---|---|---|---|---|---|
| none, taker 120 s | 79,632 | −1.94 | −22.3 | 7.0 / 14.0 / 21.0 | −8.94 | −15.94 | −22.94 | 64,459 | −1.76 | −8.76 / −15.76 / −22.76 |
| qi 0.6, taker 30 s | 88,669 | −1.98 | −32.6 | 7.0 / 14.0 / 21.0 | −8.98 | −15.98 | −22.98 | 71,098 | −1.79 | −8.79 / −15.79 / −22.79 |
| none, taker 5 s | 249,557 | −1.98 | −44.9 | 7.0 / 14.0 / 21.0 | −8.98 | −15.98 | −22.98 | 200,542 | −1.79 | −8.79 / −15.79 / −22.79 |
| qi 0.75, taker 30 s | 59,333 | −1.99 | −38.3 | 7.0 / 14.0 / 21.0 | −8.99 | −15.99 | −22.99 | 46,294 | −1.73 | −8.73 / −15.73 / −22.73 |
| qi_flow 0.75, passive 120 s (best t at 1x, −93.0) | 33,902 | −2.68 | −30.8 | 5.14 / 10.29 / 15.43 | −7.83 | −12.97 | −18.11 | 25,272 | −2.48 | −7.79 / −13.10 / −18.41 |

- **Every cell:** across all 240 cells (4 L x 5 gates x 6 exits x 2 fill rules), the best gross is −1.85 bp in
  discovery (`L2.0_none_taker120_queue_depletion`, 80,556 fills) and −1.61 bp in validation
  (`L5.0_qi0.75_taker30_queue_depletion`, 42,245 fills). 0 of 240 cells has a gross mean > 0 in either split.
- **Against cash:** every cell loses before fees, so no fee level or leverage beats the 3-month T-bill (about 1.13
  bp/day) or the stake's bar (1.52 bp/day, `docs/reviews/yields_20261203.md`). The fee-0 column, which stands for a
  MEXC- or Lighter-like zero maker fee at Binance's queue, still loses 1.8-2.0 bp per fill.
- **Fill counts (decided cells, discovery):** 33,902 to 249,557 fills per cell. In `none, taker 120 s`, 25% of
  orders fill, 81,951 are rejected as crossing, 156,957 go unfilled, and there are about 1,000 fills per symbol-day.
  The 1,000 USDT order was larger than the displayed touch on 22% of ungated fills and 8-9% of QI-gated fills. Those
  exits are priced at the touch, which is optimistic.

### Latency decay (discovery, every cell's entries pooled per L, bp versus the fill price)
| L | Placed | Fill rate | Markout 1 s | 5 s | 30 s | 120 s | Validation 1 s / 30 s |
|---|---|---|---|---|---|---|---|
| 0.25 s | 1,275,898 | 40.3% | −1.39 | −1.52 | −1.55 | −1.62 | −1.40 / −1.53 |
| 1 s | 1,154,786 | 37.1% | −1.39 | −1.52 | −1.53 | −1.59 | −1.39 / −1.47 |
| 2 s | 1,064,659 | 34.6% | −1.37 | −1.51 | −1.53 | −1.59 | −1.36 / −1.44 |
| 5 s | 941,180 | 32.0% | −1.35 | −1.48 | −1.51 | −1.59 | −1.28 / −1.38 |

The queue-depletion fill rule is about 0.11 bp less adverse at every L (L 2 s: −1.26 / −1.40 / −1.42 / −1.48), and
it fills 1-1.5 points more orders.

### Why the passive order loses: adverse selection against the spread
- **Latency does not change the answer.** Going from 0.25 s to 5 s lowers the fill rate from 40% to 32%, but the
  1 s markout moves by only 0.04 bp in discovery and 0.12 bp in validation. Most of the adverse move is already
  there at 1 s, and it deepens by about 0.15 bp by 30 s. The loss comes from the fill condition, not from speed: a
  faster order fills in more of the sweeps and is very slightly worse off.
- **The fill is the adverse event.** Under the strict rule, a resting buy at the bid fills only when a trade prints
  below it, which means the level was swept and the book moved through the order. The fill earns half the spread
  against the pre-fill mid: about half a tick, from 0.20 bp (SOL, tick 0.40 bp) to 0.81 bp (XRP, tick 1.63 bp;
  median tick by symbol from `discovery_detail.json` symbol_days). The 1 s markout is −1.37 bp at L = 2 s, so the
  adverse move per fill is about 1.6-2.2 bp, two to seven times the half-spread. This is Glosten-Milgrom from the
  slow maker's side. Makers with queue priority are filled on uninformed flow that does not clear the level. A
  retail maker at the back of the queue is filled mostly when informed flow sweeps it.
- **Large ticks make it worse.** By symbol (`none, taker 120 s`, gross, discovery): SOL −1.31, AVAX −1.70,
  OP −1.76, ARB −2.05, 1000PEPE −2.09, XRP −2.18, LINK −2.18, DOGE −2.29 bp. The large-tick names, where the queue is
  long and a fill needs the whole level to be swept, lose most. That is the opposite of the PREREG's Fermi hope that
  only large-tick names with a queue-imbalance gate had a route.
- **The gates add nothing.** At `taker 30 s` the gross is −1.99 bp ungated, −1.98 and −1.99 with QI 0.6 and 0.75,
  and −2.07 for both QI-plus-flow gates. Requiring the recent flow to agree with the side selects fills that are
  slightly more adverse.
- **Passive exits save fees but lose gross.** The passive exit fills on 6%, 45% and 61% of positions at H = 5, 30 and
  120 s. The gross falls (−2.04, −2.45, −2.62 bp) because the closing order is adversely selected too. Net at 1x moves
  from −8.98 to −7.78 bp, which is still far below zero.
- **By side** (`none, taker 120 s`): buys −1.57 bp, sells −2.31 bp gross. The 2023 discovery days drifted up over
  the 120 s hold.

## Limits and what was not checked
- The fees are assumed (maker 2.0 / taker 5.0 bp, VIP0), because the fee page was not readable from this host. The
  verdict is fee-free in practice, since the gross is negative.
- Per-fill accounting ignores inventory, funding and the queue position behind the displayed size. The order is
  assumed to join the back of the displayed queue, and the queue-depletion rule assumes cancels come from behind it.
- The 2025 Tardis holdout, the side-flipped and lagged-signal nulls, and the Bybit L2 FIFO calibration were not run.
  The PREREG does not reach them with no selected cell.
- I did not recompute the cell statistics independently. The numbers above are the frozen runner's outputs. The
  input files were checked by sha256 against their download-time provenance, not against a second source.

## What it means for the lab
A slow passive quote at Binance USD-M's touch is adversely selected by more than the spread on liquid and
large-tick alt perps alike. A zero maker fee would not rescue it at Binance's queue. Any maker route has to come
from a venue whose takers are slowed, like Lighter's 300 ms taker delay (R702), or from a better queue position,
which retail does not get. It does not come from a gate on L1 imbalance or recent flow.
