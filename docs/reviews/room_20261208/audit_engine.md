# Rust engine audit, 2026-12-08

Prefix: EN. Auditor: one Haiku room member. Repo state: engine/ clean in git at audit time.

## Scope and what I checked / did not check

Checked:
- `engine/Cargo.toml`, `engine/src/*.rs` (2,757 lines): main.rs (78), data.rs (303), events.rs (729), factors.rs (448), reserved.rs (153), spread.rs (947), stats.rs (99).
- What the engine is: a Rust CLI (`qx`, main.rs:1-5) with three subcommands: `events` (event families, reality check), `spread` (cross-venue funding carry family, daily books), `factors` (factor IC / rank IC / quantile report). Each reads a TOML spec, loads parquet from `QX_DATA` or `data/` (data.rs:235-237), and writes report.json and CSVs.
- Python callers (grep for `engine/target|cargo run|subprocess.*engine`): `scripts/qx_run.py`, `scripts/qx_run_verified.py`, `scripts/run_carry_reselect.py`, `scripts/build_engine.py`, `lab/runtime.py`. I did not open these callers beyond the grep hit; I did not run them.
- Commit `8d539fca8` (`git show -- engine/`): every hunk classified below.
- `reserved.rs` read in full (153 lines), plus its call sites in events.rs:200-205, factors.rs:272-274, spread.rs:624-629.
- stats.rs read in full. spread.rs read in the sections for daily prices, funding, correlation, Newey-West, bootstrap, simulate, day stats, sorts. data.rs read in the Axis, funding and loader sections, and read_cols.
- Tests: `cargo test --offline` with CARGO_TARGET_DIR in the session scratchpad. Result: 19 passed, 0 failed, 0 ignored, exit 0, 0 compiler warnings in the log.
- Clippy: `cargo clippy --offline` could not run. Error: `'cargo-clippy' is not installed for the toolchain '1.90.0-x86_64-unknown-linux-gnu'`. Installing it needs the network, so I stopped and report it as not run. Clippy warning count: not available.
- Tracked PREREG files (40 names, `git ls-files | grep -i prereg`, excluding journal and paper_ledger): none of them contains a `RESERVED-*-READ` token (grep of the token only). So no tracked PREREG declares a token today. This does not prove that no untracked PREREG exists.

Not checked:
- I did not open any `data/*/reserved/` file, any `experiments/*/journal/` file, or `paper_ledger/`, per the room rules and the coordinator's rule. The claims about reserved data are from code and from docs/GATES.md only.
- I did not check whether any real parquet file holds pre-2021 rows (EN05) or duplicate funding rows (EN02). Both need a data-level count, which is a separate step.
- I did not run any qx spec or any runner script.
- I did not read the Python callers in depth.

## Findings

| id | sev | path:line | quote (exact, under 20 words) | problem | fix | hours |
|---|---|---|---|---|---|---|
| EN01 | high | engine/src/data.rs:182 | `let c = read_cols(&root.join(klines).join(format!("{sym}.parquet")), &["t", "close", vol])?;` | The guard checks only the spec's `start` (reserved.rs:19). `read_cols` (data.rs:147-169) reads every row of the file. Rows before 2021 are dropped later at data.rs:185 (`if r >= 0`), but they are read first. If the klines or funding files hold 2020 rows (GATES.md:36 says the 2020 Binance perp sample exists; I did not check which folder holds it), a spec with `start = 2021` still reads reserved data without the token. | Filter rows by time inside `read_cols` or before it, or refuse any file whose minimum `t` is before START unless the token is present. Add a test with a fixture file that has a pre-2021 row. | 3 |
| EN02 | high | engine/src/data.rs:198 | `fe[r as usize] = f32r(fe[r as usize] + g[1][i]);` | Behaviour change from commit 8d539fca8 (was `= f32r(g[1][i])`, last row wins). Now duplicate funding rows that land on the same hour row are summed. If a venue feed has duplicated settlements (a re-export, or a snapshot plus a settlement row), funding is double counted, and carry returns are overstated. Past runs that had such duplicates change silently. Not checked whether any feed has duplicates. | Count duplicate `(sym, t)` rows per funding parquet. Dedupe by settlement time before summing (or keep last, as before, if duplicates are expected). Record the count in the run report. Re-run any carry result that touched a feed with duplicates. | 2 |
| EN03 | medium | engine/src/data.rs:184 | `let r = ax.row(c[0][i] as i64);` | A null `t` is read as NaN (read_cols:163, 167 maps nulls to NaN). Rust's `NaN as i64` is 0, so the row becomes 0 (axis start). The close and volume are then written to row 0 (data.rs:186-187), with no finiteness check on `t`. The same pattern is at data.rs:196 for funding, and after EN02 it sums into row 0. | Check `c[0][i].is_finite()` before `ax.row`. Same for the funding loop at data.rs:195-197. Add a test with a null `t`. | 1 |
| EN04 | high | engine/src/data.rs:182, 192; engine/src/spread.rs:216-217 | `let p = root.join(f).join(format!("{sym}.parquet"));` | The guard inspects only the spec's path strings (events.rs:200-204, spread.rs:624-628, factors.rs:272-273). The symbol is joined into the path unchecked at the loaders. A symbol such as `../reserved/XYZ` (from an events file, a factor table or a universe file) reads `data/reserved/XYZ.parquet` with no token. Realistic only if a table holds such a symbol; no check stops it. | Reject any symbol containing `/`, `\`, or `..`, or canonicalise the resolved path and run `needed` on it. Add a test. | 1.5 |
| EN05 | medium | engine/src/reserved.rs:45 | `if hex(&sha256(&text)) != frozen.trim() {` | The "frozen" check compares the PREREG with a sidecar file that sits beside it (line 43-44). Anyone with write access can write both `PREREG.md` and `PREREG.sha256` and pass the check. The hash is integrity, not authenticity. The guard therefore depends on the process that writes the sidecar (lab.prereg.freeze) and not on the engine. | Keep the frozen hash in a git-tracked ledger (for example registry/prereg_frozen.csv) that the engine reads and that the commit history records. Compare against that, not against a sidecar. | 3 |
| EN06 | medium | engine/src/reserved.rs:23 | `if p.split(['/', '\\']).any(\|seg\| seg == "reserved") {` | Matching is exact and case-sensitive. On a case-insensitive file system (macOS default, Windows), `RESERVED/` or `Reserved/` is the same folder but is not detected. On Windows a trailing dot or space (`reserved.`, `reserved `) is also stripped by the OS and not detected. Detection is by path string, so a symlink named like a clean folder (`klines_1h` pointing to reserved) also bypasses it. | Compare lowercased segments with trailing dots and spaces trimmed. Canonicalise each joined path (`std::fs::canonicalize`) and check the result for a `reserved` component. Add tests for case. | 1.5 |
| EN07 | medium | engine/src/events.rs:478-482 | `sorted.sort_by(\|a, b\| a.total_cmp(b));` | Commit 8d539fca8 replaced `partial_cmp().unwrap()` (a panic on NaN) with `total_cmp`. A NaN in `null` now sorts to the top, so `percentile` can return NaN (`null_p95_pct`, events.rs:482). The p-value at line 482 counts `v >= o`, and NaN fails that comparison, so NaN nulls are silently not counted. The panic was loud; the new behaviour is silent. Whether `cand` can produce NaN was not checked. | Filter non-finite values from `null` and fail loudly if any were removed (`anyhow!`). Count them in the report. | 1 |
| EN08 | medium | engine/src/factors.rs:357 and 360 | `(Some(x), None) => net.push(x.ls - 2.0 * spec.cost * 2.0),` and `prev = x.as_ref();` | Behaviour change from commit 8d539fca8 (was `prev = x.as_ref().or(prev);`). Before, churn was measured against the last available cross-section across a gap. Now, after a missing date, the next date uses the full-turnover cost (`2 * cost * 2`) and no churn. Churn is at most 1 per side, so the new cost is an upper bound: conservative in direction, but it changes every past factor `net` across gaps. The new behaviour matches the comment at factors.rs:342 ("between consecutive dates that both have a cross-section"), so the old code was the mismatch. Past `ls_net_ann_pct` values are not reproducible without the old line. | State the change in the commit and in any factor report that used it. Re-run the factor results that have gaps and record both numbers. | 2 |
| EN09 | high | engine/src/spread.rs:393 | `_ => a.last_fresh < d as i64 \|\| h.last_fresh < d as i64,` | The legacy default (used when `max_stale_days` is unset, which is every historical spec) forces an exit on the first day after the archive's last fresh day. That day is only known with future data (the coin is never fresh again). It is look-ahead in the exit rule. The commit keeps it on purpose for parity (spread.rs:105-106 comment: "legacy archive-end `last_fresh` parity"). The new causal rule (line 392) is the honest one. Past headline numbers from specs without `max_stale_days` carry the look-ahead. | Run each past carry headline with `max_stale_days` set (for example 2 and 5) and report the delta by year. Make the causal rule the default for new specs and label the legacy results "look-ahead". | 3 |
| EN10 | low | engine/src/reserved.rs:24 | `let t = if p.split(['/', '\\']).any(\|seg\| seg == "gate_hist") { TOKEN_GATE } else { TOKEN_VENUE };` | Before the commit (old line 24): `let t = if p.trim_start_matches("./").starts_with("gate_hist") { TOKEN_GATE } else { TOKEN_VENUE };`. Effects. (a) `data/gate_hist/reserved/...` used to need the VENUE token; it now needs GATE. Stronger, and correct. (b) `/abs/gate_hist/reserved` also now needs GATE (was VENUE). Stronger. (c) `gate_history/reserved/...` or `gate_hist_old/reserved` used to need GATE (prefix match); now needs VENUE. A token swap, which is weaker for that name only. Every reserved path still needs one token, so the guard is not removed. A PREREG that declared only VENUE could now read a `gate_history` folder. Not checked whether such a folder exists. | Keep the segment match and add `gate_history` to the Gate test. Make the fallback refuse unknown `reserved` folders rather than assigning VENUE. | 1 |
| EN11 | low | engine/src/stats.rs:65 | `return Stats { n, legs: o.iter().map(\|v\| v.legs).sum(), ..Default::default() };` | With fewer than two observations, `t`, `mean_pct`, `hit` are returned as 0.0 (Default), not NaN. A reader or a gate that compares `t > x` sees a real-looking zero. The same struct for n >= 2 uses NaN (stats.rs:55-57). | Return NaN for `t`, `mean_pct`, `median_pct`, `hit`, and `half*` when n < 2. | 0.5 |
| EN12 | low | engine/src/stats.rs:62, 74 | `let x: Vec<f64> = o.iter().map(\|v\| v.obs).collect();` | No NaN filter. A NaN observation makes `mean_pct` and `t` NaN (correct), but it still counts in `n` and in `hit` (line 74 divides by `n`). The `n` reported is then larger than the number of usable clusters. | Filter non-finite `obs` before counting, and report the count dropped. | 0.5 |
| EN13 | low | engine/src/spread.rs:468-470 | `for j in 1..=lags.min(n - 2) {` ... `lrv += 2.0 * (1.0 - j as f64 / (lags + 1) as f64) * c;` | The loop is capped at `min(lags, n-2)` but the Bartlett weight uses the uncapped `lags`. Harmless when n is large; for very short series the weights do not match the lag count. Found by reading; not tested. | Use the capped value in the weight too. | 0.5 |
| EN14 | low | engine/src/spread.rs:518 | `ann_pct: m * 365.0 * 100.0,` | Simple annualisation (daily mean times 365). Consistent with `vol_pct` and `sharpe` (sqrt(365)), so the numbers are internally consistent. But "annual net" is not compounded, and the lab's yield rule (per day, bp, EUR) is not met by this field. Not a bug. | Add the per-day bp field to the report next to `ann_pct`. | 0.5 |

Diff verdicts (commit 8d539fca8), one line per hunk:
- data.rs:198: behaviour change (sum instead of last-wins). See EN02, EN03.
- events.rs:386, 475, 494, 613: `partial_cmp().unwrap()` to `total_cmp`: correct fix (removes a panic). Only NaN ordering changes. See EN07.
- events.rs:641-643 (results sort): NaN `t` now sorted last. Changes order of `strategies.csv` and `survivors` only; pass/fail unchanged.
- factors.rs:234-268 `max_abs_t_null`: correct fix. The null is now Newey-West t, matching the observed `rank_ic_t` (factors.rs:363). Past `p_rc` values in factors reports change. Expect more conservative p-values. Record the change.
- factors.rs:357-360: behaviour change. See EN08.
- reserved.rs:24: stronger for the gate folder; see EN10.
- spread.rs:102-107 (new `max_entry_div`, default 0 = off), spread.rs:364-395 (stale rule, default legacy), spread.rs:419-425 (entry guard, default off), `simulate` now wraps `simulate_with(..., SimOpts::default())`: no change to default outputs. New options only. The causal test (spread.rs test `causal_staleness_and_entry_div_guard`) passes.
- spread.rs:428 (`total_cmp` for entry sort): no change, because NaN spreads are already filtered at line 418 (`x.spread < th` is false for NaN, so NaN is not kept... see note below).
- spread.rs:613 and 708 (sort, NaN t to last): ordering change only.
- stats.rs:48: `total_cmp` median: no change for finite input.

Note on spread.rs:428 (entry sort): a NaN spread fails `x.spread >= th` (filter at line 418-419 keeps only `x.spread >= th`), so it is never sorted. The new comparison is safe. I checked this by reading only; it is not a bug.

## Reserved guard: before and after (the question asked)

Before (commit parent, reserved.rs:24):
`let t = if p.trim_start_matches("./").starts_with("gate_hist") { TOKEN_GATE } else { TOKEN_VENUE };`

After (reserved.rs:24):
`let t = if p.split(['/', '\\']).any(|seg| seg == "gate_hist") { TOKEN_GATE } else { TOKEN_VENUE };`

Detection line (unchanged, reserved.rs:23): `if p.split(['/', '\\']).any(|seg| seg == "reserved") {`

Verdict: the guard is the same strength for the question "does a reserved path need a token". It is stronger for Gate paths nested under other folders or absolute (EN10 a, b). It is weaker for a name that starts with `gate_hist` but is not that segment (EN10 c). No path that needed a token before loses the requirement. The new test (reserved.rs:130) covers only case (a).

Stronger or weaker, net: mixed, and the net effect is small. The larger weaknesses of the guard are in EN01, EN04, EN05, EN06 and EN05 (sidecar), which exist before and after the commit.

## Top 5 (ordered by value: what breaks money, truth of results, or the lab's rules first)

1. EN01 (high): the reserved guard checks the spec's `start`, not the rows read. Loaders read whole parquet files, so pre-2021 rows are read without the token. This is a breach of the lab's reserved-sample rule (GATES.md:34-50) if the files hold 2020 rows. Check which folders hold pre-2021 rows (a count only, not the reserved folders) and fix in read_cols.
2. EN02 (high): commit 8d539fca8 turns funding overwrite into sum (data.rs:198). Duplicate settlements would overstate carry returns. Count duplicates per feed before any carry number that used the new build is quoted.
3. EN09 (high): look-ahead exit in the legacy default (spread.rs:393). Every historical carry spec without `max_stale_days` used it. Re-run the headline numbers with the causal rule and report the delta.
4. EN04 (high): symbols are joined into paths unchecked (data.rs:182, 192; spread.rs:216-217). The guard does not see them. Reject `/`, `\`, `..` in symbols.
5. EN05 (medium, but it governs the lab's trust in the freeze): the PREREG sidecar check is integrity, not authenticity (reserved.rs:45). Move the frozen hash to a tracked ledger.

## Enhancements (not broken, worth building)

- E1. Put the guard at file level: canonicalise each path actually opened, and log every reserved file read with its token into the report JSON. Evidence: reserved.rs:17-31 checks strings; loaders join more strings (data.rs:182, 192; spread.rs:216-217).
- E2. Put a "rows read by year" count in each run's report.json. That makes EN01 visible in every run. Evidence: read_cols (data.rs:147-169) has no row count.
- E3. Make factor and spread reports write the number of dropped non-finite values (EN07, EN12). Evidence: stats.rs:62-66, events.rs:478-482.
- E4. Add a Python-side test that runs `qx` on a fixture with a `gate_history` folder, a symlink, and a `Reserved` folder on Linux (case-sensitive), to pin EN06 and EN10 behaviour. Evidence: reserved.rs:129-131 test covers only three shapes.
- E5. Install clippy in the toolchain (rustup component add clippy, needs network) so the next room can report a warning count. Evidence: the clippy error above.
- E6. A numerical test for `newey_west_t` against a known series (for example an AR(1) with known variance) would have caught EN13 and checks the weights. Evidence: spread.rs:460-473 has no unit test in the listed tests.
