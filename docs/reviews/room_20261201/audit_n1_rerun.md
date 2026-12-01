# Audit N1: can M1 be re-run on 2025-07..2026-09? (code reading only, no returns computed)

**Blocking finding.** The `clock` tensor that M1 uses is not in `data/research` now. `ls` shows only bins.npy, close, cmat, elig, meta.json, rank, ret, t. M1.log:2 shows `tensors ['main', 'clock']`, so it existed when R186 ran. `scripts/run_atlas.py:37` (`tensor {name} missing, skipped`) skips a missing tensor with a log line only, so an M1 run today would silently be main-only. The clock must be rebuilt from `scripts/build_extra_views.py:28-30` (writes `bins_clock.npy`) and its hash checked against R186 before any N1 run. The `flow` tensor (M2) is also absent (`build_extra_views.py:54-56` writes `bins_flow.npy`).

## 1. Where the span and dates are set
- Span: `scripts/run_merge.py:21` `START, END = "2022-01-01", "2025-07-01"`.
- Refits: `run_merge.py:30-32` `month_starts` (`pd.date_range(a, b, freq="MS")`), used at line 72.
- Holdout and embargo: `run_merge.py:61` `hold = u.holdout_row`, from `lab/research.py:14` `HOLDOUT = "2025-07-01"` via `research.py:39`. Line 64 uses it as the end of the time-only window; line 69 for the placebo shift; line 73 `assert refits[-1] <= hold`.
- Training: 365 days, embargo 72 h, in `lab/merge.py:208` (`min_days=int(0.6*train_days)`) and `merge.py:216-217` (`b = r - embargo_h`, `a = max(0, b - 24*train_days)`).
- By-year: none hard-coded. `run_merge.py:80-81` derives years from the data. The PREREG's "2022, 2023, 2024, 2025H1" (`PREREG.md:49`) is prose only, so N1 needs its own periods written in its prereg.
- `run_atlas.py:23` `VAL_START, VAL_END` and `research.py:15` `DISC_END` are not used by run_merge.

## 2. Override by a new script
Yes, if the new script imports `run_merge` and sets module globals before calling `main()`. No function reads START, END or LANE at import time: `run_merge.py:15-20` only builds ROOT and LANE, and `main()` reads globals at call time. Names to override:
- `START`, `END`: the new span, `"2025-07-01"` to `"2026-10-01"`. That gives 15 refit intervals (16 timestamps).
- `LANE`: must move, or `main()` writes into the frozen `experiments/merge_v1/results` (`run_merge.py:56`). `prereg.verify(LANE/"PREREG.md")` (`run_merge.py:55`, `lab/prereg.py:28-34`) also needs a new frozen PREREG and sidecar in the new LANE.
- `research.HOLDOUT`: `main()` asserts `refits[-1] <= hold` (`run_merge.py:73`). Moving the holdout to 2026-10-01 fixes the assert but also moves the time-only window (line 64) and the placebo bounds (line 69) to include the test months. Those flags only exclude views, but the N1 test should keep the frozen `[0, 2025-07-01)` window. The cleaner route is to copy `main()` into the new script and keep the time-only window at 2025-07-01.
- `argparse` reads `sys.argv` (`run_merge.py:49-54`), so `--tensors main,clock --train-days 365 --tag N1` must be set in the script.
- Not needed: HORIZONS, GRID, K_IN, CMULT, PRIMARY (read in `main()` at call time).

## 3. Look-ahead on the new span
- Labels: `lab/atlas.py:56-58` (`n = T - h + 1; f[:n] = c[h:] - c[:n]`) truncates horizons at `t1 = b`. Cells for month m are learned from `[r-72h-365d, r-72h)` only (`merge.py:217-218`), and the forecast uses `[r, r_next)` (`merge.py:227`). No look-ahead in the cell rule.
- Calibration: `beta` is fitted in-sample on the same window (`merge.py:226`). This is part of the frozen procedure.
- Universe: trading eligibility is point-in-time. `lab/panel.py:99-103`: "by trailing mean quote volume, using bars through row i only." The column set uses the full panel (`lab/research.py:45-46`: `cols = np.flatnonzero((rank_full <= col_top).any(axis=0))`). Columns are not traded unless eligible, so this is a mild survivorship choice, not a forecast leak. Build parameters: `scripts/build_views.py:21`, `elig_top=50, col_top=50`.
- Bins: `lab/features.py:55` `Z_EDGES` and the `("fix", ...)` edges at `features.py:341-383` are hard-coded. `features.py:47-52` (`bins_xs`): "Uses row i only, so it is causal." `features.py:58-61` (`bins_z`) uses trailing rolling windows. I found no full-sample quantiles (grep for "quantile" in features, panel, data, research: no hits). I did not read `flowfeat.py` or `scripts/build_extra_views.py` clock logic in full, so the clock and flow tensors are unverified. `features.py` has `check_causal`; whether it was run on the current artifacts is not recorded.
- Last bar: `lab/engine.py:36` leaves `ret[-1]` NaN. Row T-1 is 2026-09-30 23:00, and `row_of("2026-10-01")` equals T (50376), so the final hour earns nothing.
- No `eval_rules` guard: `lab/research.py:61-62` (PermissionError past holdout) is not called by run_merge. Nothing blocks reading past 2025-07-01 except the assert.

## 4. Decision statistic, cost, outputs
- Daily series: `run_merge.py:91-92` sums hourly net/cost/gross into days. `summarize` (`run_merge.py:35-45`): `ann = mean*365`, `t_nw = stats.newey_west_t(d, 5)[2]`, i.e. daily, lag 5, Bartlett (`lab/stats.py:5-17`). It is not iid. Per-year columns (`run_merge.py:43-44`) are **net**, not gross.
- Gross t: the cmult=0 row (`run_merge.py:85-87`, `CMULT` includes 0.0), `PREREG.md:48`.
- Cost: `lab/engine.py:42-47` tiers, one-way 6/8/12/20 bp by rank (top 20 / 50 / 100 / beyond). Round trip is `c = 2*cmat` (`lab/merge.py:134`), charge `tc += d*cmat*cmult` (`merge.py:168`). Hyperliquid fees are not in code.
- Gross per year for N1 must be added: the daily gross array `day[...,2]` (`run_merge.py:92`) is not summarized by year. Hyperliquid fees must be a new cost row.
- Outputs (`run_merge.py:101-125`): `results/{tag}_grid.csv`, `{tag}_daily.npz`, `{tag}_selections.csv`, `{tag}_summary.json` (summary has `primary`, `best_at_1x`, DSR via `lab/inference.py:41`).

## 5. Runtime and memory
- R186 M1: `M1.log:2` 21:35:09 start, `M1.log` end 21:39:21 done, about 4 min for 42 refits (about 8 s per refit). A 15-refit run should take about 2 min plus load. M1s and M2 were similar.
- Tensors: `data/research/bins.npy` 7.14 GB int8, shape (284, 50376, 499), memory-mapped. close, cmat, ret, rank are about 100 MB float32 each; elig about 25 MB. Forecast arrays for N1: about 6 keys x 6 N x 10944 rows x 499 x float32, roughly 0.8 GB.
- Clock and flow sizes are unknown because the files are missing.

## 6. Other things to know before freezing
- The M1 result needs the clock tensor to match R186's. Check the hash against R186's build before running (see the blocking note above).
- M2 needs `bins_flow.npy` to 2026-09-30. Book depth covers 2023 onward for 30 symbols (`PREREG.md:43-44`), so coverage is thin and must be checked.
- The N1 periods (2025H2, 2026) and the placebo window must be written into the new PREREG.
- Frozen-file hygiene: the M2 placebo files are named `M2_placebo_placebo_*` (`FINDINGS.md:8-9`). New outputs go to a new LANE.
- Not checked: the clock builder, `flowfeat.py`, `check_causal` run status, the Hyperliquid fee source.
