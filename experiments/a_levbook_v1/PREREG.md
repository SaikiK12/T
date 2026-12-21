# PREREG: a_levbook_v1 (R602). At what stake do R600's and R601's frozen carry books stop paying on real order-book costs, and does any leverage or shrunk-Kelly sizing of them beat the 1x book and the T-bill on the sealed window with no liquidation?

- **Registry id:** R602
- **Family:** carry (`registry/lane_families.csv`).
- **Method:** M902 (`registry/methods.csv`).
- **Owner (single writer):** Track A agent of edge campaign 1 (branch kiro/edge-campaign-1).
- **Date registered (UTC):** 2026-12-21
- **Frozen together with:** `experiments/a_wfcarry_v1/PREREG.md` (R600) and `experiments/a_cashbasis_v1/PREREG.md`
  (R601), in one commit, before any return of any of them was computed. The input books are chosen below by a rule
  fixed now, so this lane's measures cannot be fitted after seeing R600's and R601's results.
- **Origin:** owner 2026-12-21 ("find a leverage, a pnl…"); R280 levcarry_v1 (legs liquidate at 1x isolated on R275's
  book), R281 (confidence sizing NULL), M476 (shrunk-Kelly and no-trade band, UNTESTED), R526 risk limits.
- **Code:** `scripts/run_a_levbook.py`, `tests/test_run_a_levbook.py`, written after this freeze to this text
  (FEAT-003). Required tests before the run: liquidation when the adverse daily move exhausts a leg's margin; no margin
  shared across venues; the walk-the-book cost interpolation by stake; the sizing no-trade band.
- **Critic:** no Haiku critic was available before the freeze.

## Inputs chosen by rule (frozen now)
- **B1:** R600's lead cell: the `all`-universe cell with the highest walk-forward-history 2x mean net (R600 PREREG).
- **B2:** R601 book A's lead cell; **B3:** R601 book B's lead cell (same rule, R601 PREREG).
- Each is used whatever its verdict. The book is rebuilt by the frozen rule of its lane (importing that lane's run
  script) so that every variant below changes only stake, leverage or sizing. A book that cannot be rebuilt or has no
  sealed-window row is INCONCLUSIVE for its trials.

## Measures
**(a) Capacity (descriptive, no trial).** Stake per leg S in {$10k, $50k, $250k, $1M}. Cost per leg-side = taker fee +
the median over the four snapshots of (buy_S_bp + sell_S_bp) / 2 from `data/allvenue_books/2026-12-21/`; $1M = 2 x the
$250k cost (square-root impact from $250k to $1M; the books were walked to $250k only). A leg whose shown book is
thinner than S in every snapshot is untradeable at S. Binance perps and unlisted legs follow R600's proxy and default
rules at each S. The frozen rule is re-run at each S with the S cost in both the score and the accounting (an operator
at S chooses with S costs). Reported per book: history and sealed 2x net and excess over the T-bill, trades, share of
pairs untradeable, and capacity S* = the largest S whose sealed 2x excess is > 0.

**(b) Leverage.** L in {1, 2, 3, 5} per perp or dated leg. Each leg sits alone on its venue (isolated margin; no
margin shared across venues even on one venue), with equity notional / L reset to notional / L at every 00:00 UTC
(collateral moved once a day, lab.levcarry's `iso_daily`). Spot legs are fully paid and never liquidated. A leg is
liquidated on day d when its start-of-day equity, minus the funding it pays that day, minus its adverse move over the
day (long: to the day's low, short: to the day's high, from the previous close; from `panel_bars_daily` high and low,
or the dated klines) is at or below the maintenance margin mm = 1% of notional (lab.levcarry's default). A liquidated
leg loses all its equity that day and earns no funding; the other leg closes at that day's close and pays its exit
cost; the slot is free for the next Monday. Return on equity per day = book P&L / (K x equity per pair), with equity
per pair 2 / L for perp-perp and 1 + 1 / L for spot-perp. Where a day has no high/low for a leg the close-to-close
move is used and the day is counted. Reported: ROE (annualised mean) at 1x/2x/3x cost, liquidations, worst drawdown of
cumulative ROE, on history and sealed; `iso_hold` (never topped up) reported next to it.

**(c) Sizing (M476).** Each Monday the book-level leverage L_t = lab.sizing.size(r, adverse_move, shrink = 0.5,
fraction = 0.5, alpha = 0.8, beta = 0.05, maintenance = 0.01)["leverage"], where r is the book's own 1x-leverage
daily 2x-cost net on stake over the 365 rows before D (at least 180 rows, else L_t = 1) and adverse_move is the 99th
percentile of its held legs' daily adverse moves over the same rows; L_t is clipped to [1, 5]; no-trade band: L
changes only when |L_new - L_cur| / L_cur > 0.25. Margin and liquidation as (b) at L_t.

## Gates (decided, sealed window 2026-09-01..2026-11-30, 2x cost)
A variant (book x L in {2, 3, 5}, or book x sizing) COUNTS when all of:
1. its sealed annualised ROE > the same book's 1x equal-weight sealed ROE;
2. its sealed mean daily ROE minus the T-bill daily rate > 0 with one-sided stationary block bootstrap p <= 0.05 / 12
   (block 10, 10,000 replicas, seed 602);
3. zero liquidations in the sealed window.
**Verdict:** LEVER_ADDS if any variant counts (name the variants); else LEVER_NONE. Capacity is reported, not decided.
History-window results are reported next to the sealed ones and decide nothing.

## Null
None beyond the bootstrap: the question is a level against the 1x book and cash, not a signal.

## Multiplicity
Trials: 3 books x (3 leverages + 1 sizing) = 12. Program trials before R600: 9,785,964; after R600-R602: 9,785,988.

## Forecast (before the freeze)
- Leverage scales a positive mean, so condition 1 follows from a positive 1x sealed mean unless a liquidation or a
  drawdown cuts it; condition 3 is the binding one at L >= 3 (R280: legs liquidate at 1x isolated on R275's book in
  2021-2025 without daily top-ups). Condition 2 needs R600's or R601's book to beat cash significantly at 1x first,
  P about 0.15.
- **P(LEVER_ADDS) about 0.10.** P(capacity S* >= $250k for B1) about 0.3 (top pairs are often thin alts).
- Not appended to `registry/forecasts.csv` (parallel tracks).

## Pre-mortem
1. The input books do not beat cash at 1x: no variant can pass condition 2, and the lane reports capacity only.
2. The daily-reset margin is optimistic: an intraday wick on one venue while the other venue's profit is not yet moved
   is the real risk; `iso_hold` is reported to bound it.
3. Books walked on one evening in December 2026 do not describe 2021 depth or stress days; capacity on history is an
   upper bound.
4. Shrunk-Kelly on a short, autocorrelated return series overstates leverage; the 0.5 x 0.5 haircut and the cap at 5
   limit it.

## Evidence lineage and admission
M902 (new); parents M265 (lab.levcarry), M476, R280, R281, R526; inputs R600 and R601. `docs/GATES.md` sha256
e7dd02fa43747598959838677cb413578ce8f7cfee59704bd20e4fdfca15a926. This is gate 0 sizing work; a count earns a sizing
rule for a forward paper lane, never a real-money stake (`lab.gate.go_real`, owner).

## Stop rules
One run; no new stake, leverage, margin rule or sizing parameter after it. Unrunnable as written: deviation recorded
in FINDINGS and the affected trials scored INCONCLUSIVE.

## Inputs (sha256)
```inputs
78866b344b5d790d57a83f503c19c2755d5d8acc8a80284352f0cf3624fb5718 data/allvenue_books/2026-12-21/1959.parquet
6ec61b34ba90b29f4785b2f94b05a067aee457217c5e5ddc51a1fb69618ce3ae data/allvenue_books/2026-12-21/2030.parquet
95d1c5fe8ec0475cc0d3106fd3acffa5ffead921418d9dfd7ea303c8f88147b6 data/allvenue_books/2026-12-21/2058.parquet
54401810368cdb093e6018a96aba9c3c02a2896cac55b09b9dc9b413b7c94137 data/allvenue_books/2026-12-21/2129.parquet
4c0c76f61c78d6b91bc8f0927af4441f7016ce723e728b87eec85083526c9540 data/allvenue_funding/panel_bars_daily.parquet
152ee67f379ad4c18096645399fb4c936a4ae93770faec0d522bf8bfa2bed772 experiments/a_wfcarry_v1/inputs/tbill_dtb3_20261221.csv
3db40453e41510cfb3d50d06edb08d1a1bc568d1bfbe09760be42f0701e299da lab/margin.py
bb6024808482bd63378d5d77278e6f1f38ca7ee52ffb1b2240eb94baf0458c90 lab/sizing.py
e99679892c4f0704945af5492b3046c8fd5b73247ecfb200f6b1984891dd6d9c lab/levcarry.py
96053b6a8ba4e22469acfa4da4fb59f1d56e610e5b18460a50e40e82da8d4a6f lab/inference.py
e7dd02fa43747598959838677cb413578ce8f7cfee59704bd20e4fdfca15a926 docs/GATES.md
7998c321d38915ab2de6902befebf0205730289832cd701dcd889c310b78b2e0 scripts/run_a_wfcarry.py
```
