# PREREG (DRAFT, UNFROZEN): bitstamp_print_v1 (R552), can Bitstamp's 8-hourly funding print be forecast from the premium path?

**Status: draft. Not frozen. No `PREREG.sha256` exists and none is created by the authoring session. No registry row was
written.** Freeze with `lab.prereg.freeze()` only after the runner and its tests exist (see "Freeze procedure"). After a freeze
this file is never edited; a changed idea is a new lane. The authoring session recorded one 72-request burst (3 coins, 12 samples) to
check data shapes; no statistic was computed from it and its rows are excluded from every test below.

- **Registry id (proposed):** R552. **Method id (proposed):** M576. Not written to `registry/`.
- **Owner (single writer):** the session that freezes it.
- **Date drafted (UTC):** 2026-12-06.
- **Parent material:** `docs/reviews/room_20261206/print_forecast.md` (axis F; read it first), `docs/reviews/room_20261204/bitstamp_verify.md`,
  R549 `bitstamp_gap_v1`, R550 `bitstamp_px_v1`, R551 `bitstamp_px_fwd`. No parent runner is edited.
- **Code (to be written before the freeze):** `scripts/run_bitstamp_print.py` (runner; `--selftest`, `--print-inputs`, `--look`),
  `tests/test_run_bitstamp_print.py`. **Already written:** `scripts/record_bitstamp_ticks.py`, `tests/test_record_bitstamp_ticks.py`,
  `.github/workflows/claude-bitstamp-recorder.yml`; the existing `scripts/record_bitstamp_perps.py` records the realised prints.
- **Trials:** 1. The only cell that can pass is the estimator cell chosen on days 1 to 14 and scored on days 15 to 28 (gates G1 to G3). The
  trade tickets, Q0 and Q2 are reported, not tested.
- **Mode:** forward mechanism screen on recorded 5-minute ticker samples. Funding only. Not a trading verdict.

## What this lane earns (read first)

It earns **no money and no order.** A PASS_MECHANISM earns three things: the formula of Bitstamp's print (premium definition, weights,
dead zone) in the lab's notes; a forecast of the Bitstamp leg that R551's reads may cite; and the right to design a paid-for
trade rule on a larger sample. The ticket rule below is paper, has no pass gate, and needs 1 to 3 years of prints to be tested (power
note). A NULL says the formula hypothesis fails for these coins at this cadence. The owner places any order.

## Question

Is the print `Bitstamp funding_rate` of coin `k` at time `T` (every 8 hours at 00, 08, 16 UTC) a deterministic function of the premium
path `π(s) = (mark − index)/index` (or a close variant) over `[T − 8 h, T)`, of the form `f(Σ w(s) π(s) / Σ w(s))`, with
`f(x) = x + clamp(I − x, ±c)` as on other venues? And is the answer available early enough, at 1 hour and 15 minutes before `T`, to
beat "the last print" (B1) by the margins in the gates?

Sub-questions, reported:

- **Q0.** Is the `/funding_rate/` endpoint a running estimate that equals the print at the last sample before `T`? (Compare the endpoint's last
  value before `T` with the print: share equal to the printed precision, and mean absolute difference in bp.)
- **Q1.** The gated estimator question (G2).
- **Q2.** The shape of `f`: isotonic and LOWESS regression of the print on the best window average, pooled and by coin; the width of the flat-at-zero
  segment, the offset of any flat segment from zero (an interest term), and any tail flattening (clamp).
- **Q3.** The paper ticket rule (below).

## What was seen, and what is unread

- **Formula:** Bitstamp's specification page is behind a bot challenge and unread. All formula statements are hypotheses from other venues
  (print_forecast.md section 1).
- **Prints:** the author counted stored Bitstamp prints of the 13 coins by absolute size and by zero share (print_forecast.md section 7.2) to size the
  trade rule's power: 3,536 coin-prints in the last 90 days, 32.6% exactly zero, 35.7% at or above 1 bp, 0.14% at or above 15 bp. R549 and
  R550 consumed the Bitstamp print windows up to 2026-11-30; 2026-12-01 to 2026-12-06 were read by those and the verify agent. **No lane day
  of this PREREG overlaps a day already read**: Day 1 starts after the freeze.
- **Premium to print:** no relation between the recorded premium and any print was examined. `bitstamp_verify.md` section 6 compared the
  instantaneous premium with the endpoint value in one cross-section; that is the only such look, and it is reread in the note as consistent
  with a window average, which is a hypothesis.
- **Burst:** 36 rows (BTC, ETH, HYPE, 2026-12-06 17:15 to 17:20 UTC) and a note that the endpoint's value changed within the window for ETH and HYPE. Those
  rows lie before Day 1 and are excluded from all selection and scoring.
- **Hyperliquid:** no Hyperliquid value was read for this lane.

## Data (recorded; read at the look)

- **Ticks:** branch `claude/bitstamp-ticks-data`, `ticks/<COIN>.csv` for the 13 R549 coins (BTC, ETH, SOL, XRP, DOGE, SUI, ADA, AVAX, LINK, ENA, HYPE, TAO,
  ASTER), columns `ts, fetch_unix, mark, index, bid, ask, last, open_interest, funding_rate, funding_ts, next_funding_time`, one row per 5-minute
  slot, recorded by 340-minute chained jobs of `.github/workflows/claude-bitstamp-recorder.yml`.
- **Prints:** the same branch, `perps/funding/<symbol>.csv` (`contract, time_unix, time_utc, funding_rate`), by `scripts/record_bitstamp_perps.py`.
- **Hyperliquid:** fetched at read time with `scripts/fetch_hl_funding_bitstamp.py` (hourly `fundingRate`, `premium`); its timestamp convention
  (start or end of the hour covered) is the one R549 pins, and the freeze must re-verify it against a known hour.
- **Read pin:** the runner records the data-branch commit sha and the sha256 of every file it reads into a receipt before it scores anything.

## Window and looks

- **Day 1:** the first 00:00 UTC print time after the freeze and after a successful smoke run (`workflow_dispatch`, `duration_min` 10) that shows the
  runner is not challenged. A window is `[T − 8 h, T)` for each print `T`; coin-window = (coin, `T`). The first 28 days give 84 windows a coin.
- **Selection days:** Day 1 to 14. **Hold-out days:** Day 15 to 28. Hold-out windows never enter selection.
- **Look 1:** on or after Day 29 (the day after 28 complete days), runs once; verdict as below.
- **Look 2 (trade tickets only):** at 365 days, or earlier at the 30th ticket. Reads tickets and reports; no new pass cell. Recording continues
  unchanged after Day 28.

## Estimator (frozen at freeze)

- **Window mean:** `P̄ = Σ w_i π_i / Σ w_i` over the recorded samples held piecewise constant (a sample's value applies from its slot to the next sample),
  `w_i = (time since window start)^γ`.
- **State at horizon `h`** (last sample at least `h` before `T`): `P̂ = [S + μ·(W_T − W) + (π − μ)·Σ_{s>t} w(s) φ^{(s−t)}] / W_T`, with `S`, `W` the accumulated weighted
  sum and weight mass, `π` the last sample, `φ` the pooled 5-minute AR(1) coefficient of the premium estimated on days 1 to 14, and `μ` the coin's median
  premium over the previous 7 days (0 for a coin's first 3 days).
- **Forecast:** `print_hat = f(P̂)` (plug-in; absolute-error loss). Gate horizons `h` = 60 and 15 minutes; 4 hours and 7 hours reported.
- **Selection grid (days 1 to 14 only; criterion: pooled mean absolute error at `h` = 15 minutes over usable windows; ties go to the cell with fewer free
  parameters, then to the lexically first):**
  premium `A` = (mark − index)/index or `B` = ((bid + ask)/2 − index)/index; `γ` in {0, 1, 2}; `f` in {soft threshold with `I = 0` and `c` in {0, 0.25, 0.5, 1, 2, 3, 5}
  bp; soft threshold with `I = 1` bp and the same `c`; monotone isotonic fit of the print on the window mean `P̄` of the selection days, applied to `P̂`}. 90 cells. The chosen cell is written to
  the receipt before any hold-out print is read.
- **Comparators:** B1 = the same coin's previous print. B2 = the endpoint `funding_rate` at the last sample at least `h` before `T`. B3 = `f` of the normalised
  partial mean `S/W` with the chosen cell's `f` and `γ`.

## Usable coin-window

A coin-window is usable at horizon `h` if the realised print exists, at least 70 of the 93 5-minute slots in `[T − 8 h, T − 15 min]` hold a sample, no gap in the last 2 hours
before `T − h` exceeds 30 minutes, and (for B1) the coin's previous print exists. Unusable windows are counted, never imputed.

## Gates (hold-out days 15 to 28; all on usable windows)

- **G1 coverage.** At least 60% of the 13 × 42 hold-out coin-windows are usable at `h` = 15 minutes, and recording covered at least 60% of the 5-minute slots
  over days 1 to 14 (K1).
- **G2 accuracy.** Pooled mean absolute error of `print_hat` over that of B1: at most 0.60 at `h` = 60 minutes and at most 0.35 at `h` = 15 minutes, **and** the 90% upper
  bound of the 15-minute ratio from a day-block bootstrap (2,000 draws, seed 552, blocks are UTC days) is at most 0.50.
- **G3 three-class accuracy.** At `h` = 15 minutes, the share of coin-windows whose class (negative, exactly zero, positive, with `|print| < 0.05 bp` counted as zero) is
  predicted correctly is at least 0.85 and at least 0.15 above B1's.

**Verdict.** `INCONCLUSIVE_DATA` if G1 fails. `PASS_MECHANISM` if G1, G2 and G3 pass. `NULL` if G1 passes and the 15-minute ratio exceeds 0.80 (K3). Otherwise `PARTIAL`.

## Ticket rule (paper, funding only, Q3; no gate)

For every usable coin-window, at the last sample 3 to 10 minutes before `T`:

1. `gap = print_hat − r̂_HL,h`, with `r̂_HL,h` Hyperliquid's last completed hourly funding rate known at the decision time.
2. Cost `C = 2 × (2 bp + (ask − bid)/(2·mid) in bp at the decision sample + 4.5 bp)`; the 2x sensitivity doubles `C`. Hyperliquid's 4.5 bp is R550's flat figure; no Hyperliquid book is
   recorded here.
3. Enter iff `|gap| − C ≥ 2 bp`. Direction `d = +1` (long Bitstamp, short Hyperliquid) if `gap < 0`, else `d = −1`.
4. Result in bp of one-leg notional: `d · (r_HL,realised − print) − C`, where `r_HL,realised` is the Hyperliquid hourly rate that settles at `T` under the pinned timestamp convention.
   Price legs are not counted. The basis drift between venues over the few minutes held is not recorded; the mark change of Bitstamp across the print is reported as a descriptive
   series.
5. Reported: ticket count, mean and median net, the share of tickets whose sign of `gap` was right, the realised gap `r_HL,8h − print` for every coin-window against its forecast at
   `h` = 60 minutes (this is the number that R551's carry could use), and the same without the ticket threshold.

## Power

- **G2 and G3.** About 546 hold-out coin-windows in 14 day-blocks. If the hypothesis is roughly right, the ratio is far below the gates (the synthetic setup in the note gives about
  0.5 at 60 minutes and 0.1 at 15 minutes against a no-skill baseline); if the true ratio is near 0.8, the sample cannot tell it from no skill and the gates are built to fail it.
  A synthetic check at the ratios 0.3 and 0.8 is a selftest item.
- **Tickets.** About 1.5 to 5.6 expected tickets in 28 days (0.14% to 0.51% of 1,092 coin-prints at or above 15 bp, clustered on few days), so the 28-day ticket result is anecdote.
  Detecting a +5 bp mean with a 15 bp sd at 5% one-sided, 80% power needs about 55 tickets, 10 to 36 times the lane, 1 to 3 years.

## Kill criteria (stop rules)

- **K1.** Under 60% of slots recorded in days 1 to 14: stop and change cadence (a new lane if the design changes).
- **K2.** The smoke run, or any run, meets a 403 challenge (or three consecutive samples with no coin): stop; no bypass; ask the owner for a host.
- **K3.** At look 1 the 15-minute ratio against B1 exceeds 0.80: NULL; stop.
- **K4.** The first 30 tickets have a negative mean net paper result: close the ticket rule.
- **K5.** The Bitstamp API changes the shape of `/ticker/` or `/funding_rate/` or its funding schedule (a failed parse for more than a day): stop and look.

## Forecast (outside view, written before the freeze)

| Event | P |
|---|---:|
| The endpoint is a running estimate of the next print | 0.85 |
| Q0: last endpoint value before `T` equals the print in at least 95% of windows | 0.50 |
| Smoke run not challenged | 0.75 |
| G1 passes | 0.65 |
| G2 passes given G1 | 0.65 |
| G3 passes given G1 and G2 | 0.85 |
| PASS_MECHANISM | 0.35 |
| At least one ticket in 28 days | 0.50 |

## Pre-mortem: "it failed because..."

- The endpoint is the print (Q0 equal) and early-window forecasting is worth nothing the market does not already see: PASS_MECHANISM can still pass, but it is
  an observation about the venue and not an edge. This is the likeliest "success that is not a result".
- The premium that matters is an impact-price premium that the ticker's mark, mid and last do not span, so every candidate fits badly (G2 fails). The end-of-run book
  snapshot cannot repair this; a book-per-sample design would be a new lane.
- Marks on this venue are smoothed (the mark is not a spot premium), so the weighting identifies as `γ` far from the candidates.
- Coverage fails on late or dropped runs, or the runner is challenged (K2).
- The prints in the 28 days are mostly zero and the structure is untestable (a calm month). The isotonic fit is flat everywhere.
- The ticket rule never fires, which is expected, not a failure.

## Reported, not decided

Q0, Q2 and Q3 numbers; the chosen cell and the full 90-cell selection table; coverage by day and coin; error by coin, weekday, horizon (7 h, 4 h, 1 h, 15 min); the zero share by coin;
B2 and B3 against the estimator; the realised 8-hour gap against its forecasts; Bitstamp's mark change around each print; the TradFi contracts are not recorded.

## Multiplicity

One gated cell (trial 1), chosen on days 1 to 14 by a single criterion from 90 cells. The selection is not a test. Looks: look 1 decides; look 2 does not add a pass cell.

## Freeze procedure (owner or the next session)

1. Merge the pull request that adds the recorder, its tests, the workflow and this lane's folder into the default branch (`claude/yo-9a1k5w`); scheduled runs do not exist before that.
2. Dispatch the workflow once with `duration_min = 10`; confirm the data branch `claude/bitstamp-ticks-data` has `ticks/*.csv` rows and no 403.
3. Write `scripts/run_bitstamp_print.py` and `tests/test_run_bitstamp_print.py` (selftest on synthetic fixtures: a known `f`, a recoverable `γ` and `c`, a window with gaps, horizon
   alignment, the bootstrap seed); run them; pin the code hashes in an inputs block.
4. Re-verify the Hyperliquid timestamp convention against a known hour; set `C`'s constants if the owner has resolved the fee route (direct Bitstamp or Robinhood Europe).
5. Add the registry rows (R552, M576, forecasts) in the same commit as the freeze; run `lab.prereg.freeze()`; Day 1 follows.

## Selftest and tests to write

Synthetic windows with a planted soft threshold: the runner recovers the cell; a planted wrong-weights case fails the 15-minute gate; gaps are counted and not imputed; the
ratio and 3-class code are checked against hand values; the bootstrap is reproducible with seed 552; the ticket arithmetic is checked on a hand example; the runner refuses a
second run of look 1 and refuses to read hold-out rows during selection.
