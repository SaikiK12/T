# Adversarial audit of the uncommitted research-test, forecast and R547/R548/R542 code

- Repo `/projects/sandbox/T`, branch `claude/futures-reading-20261203`, audited 2026-12-06 (UTC). Read-only: no repo file was edited; every repro ran in `/tmp` or read repo files without writing.
- Scope: `lab/test_manifest.py`, `scripts/research_tests.py`, `research/test_manifest.json`, `.github/workflows/research-tests.yml`, `lab/forecast.py`, `scripts/run_oracle_echo.py`, `scripts/run_rth_night.py`, `scripts/fetch_oracle_echo.py`, `scripts/fetch_rth_night.py`, `tests/test_forecast.py`, `tests/test_test_manifest.py`, `tests/test_research_tests.py`, and the R547, R548 and R542 FINDINGS/PREREG.
- Tree note: `README.md` gained 59 lines while I was auditing. I did not touch it. Another writer is active in this tree (AGENTS rule 4).

## Verdict

- **No BLOCKER.** Both headline result sets reproduce exactly from the frozen CSVs with independent code (section 1). Nothing places orders, moves money or reads credentials.
- **5 HIGH, 21 MED, 22 LOW** (48 findings).
- The HIGH items are about integrity of claims and of the real-data path, not about the R547/R548 numbers:
  - L-01, L-02: the R547/R548 runners verify frozen inputs at repo paths but read whatever `--data` points at, and never re-verify after the read. The R547 FINDINGS says "before and after the read".
  - M-01, M-02: the manifest can re-run DONE lanes (R271, R275) over their committed results, and then reports the old committed `report.json` as a fresh result.
  - W-01: `workflow_dispatch` lets any branch run on a free-text self-hosted runner label with real data allowed.
- "Verified" below means I ran a snippet or recomputed it. "Reasoning" means read from code only.

## 1. Independent recomputation of R547 and R548

Own code, no import of `lab/` or `scripts/` (listing in Appendix A). Inputs: `data/oracle_echo/`, `data/rth_night/`, `experiments/xyzwknd_v1/universe.csv`, `experiments/earnperp_v1/events.csv`. Own calendar: NYSE closes 2026-06-19, 07-03, 09-07, 11-26; early close 11-27. Own `price_at`: close of the newest candle opening at t-1h, t-2h or t-3h, volume-positive only for xyz.

**R547 (`experiments/oracle_echo_v1/results/summary.json`): all match, difference 0.**

| Quantity | Mine | summary.json |
|---|---:|---:|
| eligible weekends / name-weekends | 21 / 84 | 21 / 84 |
| median abs Gap_E (bp) | 4.758508926470936 | 4.758508926470936 |
| median convergence X2 (bp) | 0.15649946690736072 | 0.15649946690736072 |
| fraction narrow X2 | 0.5 | 0.5 |
| median convergence X1 / fraction narrow X1 | 0.5009 / 0.5833 | 0.5009 / 0.5833 |
| median W_xyz (bp) | 34.0009 | 34.0009 |
| per name (n, median abs Gap_E, median conv X2, frac narrow) | AAPL 21, 3.84, -1.78, 43%; NVDA 21, 6.70, +0.44, 62%; TSLA 21, 6.96, +3.29, 62%; AMZN 21, 3.43, -2.17, 33% | identical |

The FINDINGS table equals these numbers. Data checks: 0 duplicate timestamps; all 1,008 target lookups (3 series x 4 targets x 4 names x 21 weekends) used the candle opening exactly 1 h before target (lag 1, no staleness); 0 flat (o=h=l=c) candles at any target.

**R548 (`experiments/rth_night_v1/results/summary.json`): all match to 1e-14.**

| Quantity | Mine | summary.json |
|---|---:|---:|
| nights | 18 | 18 |
| earnings-excluded treated / control | 3 / 57 | 3 / 57 |
| missing price treated / control | 3 / 6 | 3 / 6 |
| selected treated / control name-nights | 165 / 1057 | 165 / 1057 |
| mean reversion treated / control (bp) | -14.682459441901 / -29.759300767047 | same |
| mean raw R treated / control (bp) | -92.5656434 / -114.6699563 | same |
| hit rate treated / control | 0.503030303 / 0.489120151 | same |
| differential mean, SD (bp) | 16.23353215376, 118.85573139 | same |
| NW t, lag 5, night-index series | 0.5943027810543929 | 0.5943027810543933 |
| half differentials | -9.2554, +41.7225 | same |

My extra numbers on the same rows (not in any frozen output):

- Calendar-day-aligned NW t (lag 5, gaps as zero deviation, the layout `lab.stats.newey_west_t` documents): **0.412**. iid t: 0.579.
- Market-adjusted reversion, using each night's control-median morning R: treated -33.11 bp, control -32.97 bp, differential **+0.81 bp**, iid t 0.03 (see L-04).

## 2. Findings

Format: **ID, severity, `file:line`**. Then evidence, then fix.

### 2.1 Research lanes (R547, R548, R542)

**L-01 HIGH `scripts/run_oracle_echo.py:365-393,544-545`, `scripts/run_rth_night.py:429-458,676-677`. The frozen-input check does not cover the data the run reads.** Verified.
- `frozen_inputs()` hashes `ROOT/<rel>` for every line of the PREREG inputs block. `verify_manifest_files(data_dir)` and `measure(data_dir, ...)` use the `--data` argument. `--data` and `--out` are hidden flags (`help=SUPPRESS`) but work.
- Repro: copy `data/oracle_echo` to `/tmp/x`, scale every `xyz_1h/AAPL.csv` close by 1.01, run `scripts/run_oracle_echo.py --data /tmp/x --out /tmp/out1`. Output: `PREREG verified 6b682b31caa8; 26 frozen inputs match; 20 manifest files match`, exit 0, `summary.json` shows median |Gap_E| 7.58 bp (frozen result 4.76) and an AAPL sha that differs from the frozen one. The OKX `manifest.json` lists only OKX files, so xyz CSVs are covered only through the repo-path check.
- Same structure in `run_rth_night.py`: with `candles/AAPL.csv` scaled and the `/tmp` manifest entry rewritten, it prints `182 frozen inputs match; 174 manifest files match`. (A uniform scale cancels in log returns, so that result did not change; the verification passing is the point.)
- Fix: when `do_verify` is true, require `Path(data_dir).resolve() == DATA` and `Path(out_dir).resolve() == RESULTS`, or drop the flags. Make `frozen_inputs(prereg, root)` take the base that maps `data/...` to the directory actually read, and hash those exact files.

**L-02 HIGH `experiments/oracle_echo_v1/FINDINGS.md` (Frozen bullet), `experiments/oracle_echo_v1/PREREG.md` (Data paragraph), `scripts/run_oracle_echo.py:391-393`. Claimed "before and after" verification does not exist.** Verified (grep).
- FINDINGS: "verified all 26 frozen inputs and all 20 files in the OKX manifest before and after the read". PREREG: "the run verifies those entries before and after reading". Each runner has exactly one verification site, before `measure()`.
- AGENTS rule 7 (do not claim what was not run).
- Fix: add a second `frozen_inputs` + `verify_manifest_files` call after `measure()` and before `write_outputs()` (fail closed, write nothing). PREREG is frozen, so correct the sentence in FINDINGS and note the erratum there. R548's FINDINGS says only "before the read", which is accurate.

**L-03 MED `scripts/run_rth_night.py:150-166`, `experiments/earnperp_v1/events.csv`. Earnings exclusion covers only half the window.** Verified.
- Last `filing_date` in `events.csv` is 2026-11-10. Nights with D after 11-10: 9 of 18 (P = 11-10, 11-11, 11-12, 11-16, 11-17, 11-18, 11-19, 11-23, 11-24). On those nights `earnings_on()` can never match.
- Proxy: 7 universe tickers filed an item 2.02 8-K between 2025-11-11 and 2025-11-30 (AMAT, BMNR, CRCL, DELL, NVDA, TWST, ZM; ZM is treated). Dropping those 7 tickers on nights with D > 11-10 gives treated -12.01, control -32.92, differential +16.12, NW t 0.76. Verdict unchanged (NULL).
- It is disclosed under "Limits" (FINDINGS) and in the PREREG, but the FINDINGS header bullet says "Earnings 8-K name-nights on P or D were excluded" with no caveat.
- Also: matching is exact `filing_date == P or D`. An 8-K filed 1-4 days after the release is missed.
- Fix: refuse the run when `max(filing_date) < WINDOW_END` unless the PREREG states it. Move the caveat into the FINDINGS header. A repeat lane needs an events file through 2026-11-27.

**L-04 MED `scripts/run_rth_night.py:228-246`, `experiments/rth_night_v1/FINDINGS.md` ("What this means"). Reversion is not market-adjusted, and the +16.23 bp differential is a common-factor artifact.** Verified (own code).
- `relW` is demeaned by the control median W, but `R = ln(X/S)` is raw. Nightly control-median morning R ranges from -737 bp to +268 bp (18 nights). Selected sides are imbalanced in the treated group (91 short / 74 long, mean side -0.103) and balanced in controls (535 / 522, mean side -0.012). `reversion = side*R` therefore carries side-imbalance x common move.
- Market-adjusted differential is +0.81 bp (iid t 0.03). The FINDINGS reads the +16.23 bp as "the treated names are merely less negative". Verdict NULL still stands.
- Fix: say so in FINDINGS. A new lane subtracts the nightly control-median R, mirroring W.

**L-05 LOW `scripts/run_rth_night.py:324`. NW t uses night-order index lags.** Verified.
- `lab/stats.py:6-9` documents a calendar-day series. The night series skips weekends and the Thanksgiving gap, so lag 5 spans about 1.4 calendar weeks. PREREG pins "night order", so code matches PREREG. Calendar-aligned t is 0.412 vs 0.594. No verdict effect.
- Lag 5 on 18 points leaves little data per autocovariance. Fix: record both in the FINDINGS, or use a lag near `n**(1/3)`.

**L-06 LOW `scripts/run_oracle_echo.py:11,66,468`, `experiments/oracle_echo_v1/PREREG.md` (Window). 2026-12-24 is called a "Friday" early close.** Verified (date check: Thursday).
- Harmless: no weekend in the window has a Friday on that date. Calendar content is otherwise correct (section 3).

**L-07 MED `registry/rounds.csv` (R547, R548 rows; R542 row at line 322). Registry order and R542 left open.** Verified (mtimes).
- Timeline (UTC, Dec 4): R547 results 09:31:54, FINDINGS 09:32:05, registry rows (both) 09:39:11. R548 PREREG sidecar 09:38:56, results 09:38:57 (1 s after freeze), registry rows 09:39:11.
- The registry has no REGISTERED/PENDING row for R547 or R548 before measurement, unlike R542-R546. AGENTS rule 1 and "every round gets a registry row".
- R542's row still reads `REGISTERED,PENDING,0` although FINDINGS and forecasts F115-F117 resolve on it.
- Appends only: `git diff` shows rounds +2, methods +2, forecasts +3 lines, no edits, so rule 3 holds.
- Fix: register before the run. Close R542 with whatever helper other lanes use.

**L-08 MED `scripts/run_oracle_echo.py:457+` (selftest), `scripts/run_rth_night.py:553+` (selftest). Selftests do not pin the decision constants.** Verified (mutation).

| Mutation | R548 selftest | R547 selftest |
|---|---|---|
| side sign flipped | caught | n/a |
| earnings match on D removed | caught | n/a |
| min priced controls 10 to 9 | caught | n/a |
| early-close set emptied | caught | caught (early-close skip removed) |
| control-only median replaced by all names | caught | n/a |
| xyz volume filter removed | n/a | caught |
| gap uses index instead of mark | n/a | caught |
| `abs(relW) >= 50` to `> 50` | **survived** | n/a |
| NW lag 5 to 2 | **survived** | n/a |
| zero R counted as hit | **survived** | n/a |
| halves split `n - n//2` to `n//2` | **survived** | n/a |
| narrow `> 0` to `>= 0` | n/a | **survived** |
| narrow fraction 0.60 to 0.40 | n/a | **survived** |
| median gap floor 20 to 2 bp | n/a | **survived** |
| X1 hour 22:00 to 21:00 | n/a | **survived** |
| E hour 19:00 to 20:00 | n/a | **survived** |

- Fix: add boundary fixtures (|relW| exactly 50, zero convergence, medians at 19.99 and 20.0 bp, fractions 0.59 and 0.60) and assert the target timestamps.

**L-09 LOW R542/R547/R548 FINDINGS. Cost sensitivity and table format.** Verified (text).
- AGENTS: "Report cost sensitivity (1x, 2x, 3x) in every FINDINGS". R547 and R548 have none and do not say "not applicable (no costs computed)". R542 reports $250/$1k/$5k and Gate 5 vs 7.5 bp but no 1x/2x/3x multiple.
- `experiments/pick_costs_v1/FINDINGS.md`, "Costs" table: header has 6 columns, delimiter row has 5, so it will not render as a table.

**L-10 MED `experiments/pick_costs_v1/FINDINGS.md` ("Pass 3 limitation"), `PREREG.md:66-68,74,122`, `results/summary.json` (`passes[2]`). Decision rests on 2 passes; an all-missing pass was saved.** Verified (summary.json) / reasoning (runner not audited).
- PREREG: a pass is refused (nothing saved) if a venue's contract list fails; noise reduced by "the median of three passes". `passes[2]` records `gate 0, hyperliquid 0, missing 355` and `pass3.json.gz` (1,464 bytes) was kept. The one-shot `run` then used passes 1-2 (12:26 and 14:01 UTC, 95 min apart). With two passes the median is the mean of two, so no outlier protection.
- Margin of the primary verdict: 16.67 bp against cash 23.0 bp. The bootstrap interval (15.46-18.02) resamples coins, not snapshots.
- Verdict arithmetic checks out: NW_GH 16.67 < 23.0 CLEARS_CASH; R275_BEST shrunk 17.17 between 1.3 and 23.0 CLEARS_ZERO. FINDINGS numbers match `summary.json` (14.73, 16.67, 15.46-18.02, 20.13, 43.59; 16.08, 17.17, 16.34-18.09, 21.07, 47.54; 12.42, 12.93; gate 17.72, HL 10.52; half-spreads 7.73, 5.67; by-year 14.83, 19.00; 14.90, 17.77, 18.60; 5 bp fee 15.43, 15.92).
- `scripts/run_pick_costs.py` was not in scope; I did not read it.
- Fix in runner: abort a pass with 0 measured legs; refuse `run` below 3 valid passes (UNMEASURABLE). The third-pass lane needs a new id, as the FINDINGS says.

### 2.2 `lab/test_manifest.py` and `scripts/research_tests.py`

**M-01 HIGH `lab/test_manifest.py:616-735`, `research/test_manifest.json` (R271, R275), `scripts/qx_run.py:261-271`. Re-running a DONE lane overwrites committed evidence.** Reasoning plus tracked-file check.
- `verify_entry` checks that the registry row exists, path and lane match and `prereg_sha`. It never looks at `row["status"]`. `git ls-files` shows `experiments/announce_v1/results/report.json` and `experiments/xfund_v1/results/report.json` are tracked. `qx_run.py` rewrites `results/`.
- `--allow-real-data` on a data-bearing checkout re-executes R271/R275 and rewrites their frozen results (AGENTS rule 2). I could not execute qx here (no `data/`).
- Fix: BLOCK when `status == "DONE"` unless the entry sets an explicit `rerun` flag and the lane writes to a scratch output directory. Or hash `result.path` and its siblings before the run and mark the receipt INVALID if they changed.

**M-02 HIGH `lab/test_manifest.py:783-870,949-953`. A stale result file is reported as fresh.** Verified.
- A python entry that exits 0 without writing anything, with `result` pointing at a pre-existing `old.json` of `{"verdict":"CONFIRMED"}`, gives `SUCCESS CONFIRMED` and the old sha. R271/R275 `report.json` are committed, so any "success without rewrite" shows the old verdict.
- Fix: before the run record `st_mtime_ns` and sha of the result path. After the run require it to be newer than the start (or changed). Otherwise FAILED with `result not refreshed`.

**M-03 MED `lab/test_manifest.py:949-953,783-870`. Result extraction can raise past `run_entry`.** Verified.
- Only `(OSError, ValueError)` is caught. Result files `[]`, `{"strategies":["a"]}` and `{"strategies":[{"stats":[1,2,3]}]}` raise AttributeError or TypeError. The command already ran, the log exists, and no receipt is written. The whole shard aborts.
- Fix: validate `isinstance(data, dict)` and catch `Exception` around `extract_result`, recording FAILED with the reason.

**M-04 LOW `lab/test_manifest.py:906-935,894-897`. `run_id` is validated only in `write_receipt`.** Verified.
- With `run_id="../../esc"`: the command runs, `receipts/../../esc/p.log` is created outside the receipts directory, then `ManifestError` is raised. The CLI validates (`scripts/research_tests.py:116`), the API does not.
- Fix: validate `run_id` first in `run_entry` and `run_entries`.

**M-05 MED `lab/test_manifest.py:987-993`, `scripts/research_tests.py:93-109`. Dependency semantics.** Verified.
- `SKIPPED` is not added to `failed`, so a dependent of a skipped real entry still runs (`[('A','SKIPPED'),('B','SUCCESS')]`, B executed).
- `run --entry B` with B depending on a failing A and A not selected: exit 0, B executed. `_selected_entries` checks neither dependency closure nor order.
- Fix: treat SKIPPED as unsatisfied for dependents. Require dependency closure and topological order in `_selected_entries`.

**M-06 MED `lab/test_manifest.py:703`. Holdout guard is off by one day.** Verified.
- `lab/config.py:10`, `lab/research.py:14`: holdout is day >= 2025-07-01. The manifest uses inclusive window ends (R271 ends 2026-09-30). `end > date(2025,7,1)` lets `end == 2025-07-01` pass: results 2025-06-30 READY, **2025-07-01 READY**, 2025-07-02 BLOCKED. Mutation `>` to `>=` leaves all tests green (T-02).
- Fix: `end >= date(2025,7,1)`, plus a boundary test.

**M-07 MED `lab/test_manifest.py:616-735,906-965,527-533`. Verification happens once, before the run.** Verified.
- A pinned `inputs.files` entry that the command rewrites during the run gives `SUCCESS`, `verification: READY`, and the file no longer matches its pin. AGENTS rule 1 says the wrapper verifies before and after.
- `missing_data` uses `exists()`, which follows symlinks. After validation, replacing `data/a` with a symlink to `/etc` still gives READY (needs without `provenance`, such as R271's `data/recorders/notices`, are never hash-checked).
- Fix: repeat the input, PREREG, provenance and symlink checks after the process exits and mark the receipt INVALID on any change. Re-run `_safe_rel` on each `needs[].path` at verify time.

**M-08 MED `lab/test_manifest.py:561-572,693-697`. Provenance can be for a different folder than the need.** Verified.
- A need `data/a` with `provenance: docs/provenance/b.json` (folder `data/b`) gives READY, `data[0].folder == "data/b"`. Also `_safe_rel` accepts `"."` as a need path (READY).
- Fix: require `manifest["folder"] == need["path"]`. Reject `"."`.

**M-09 LOW `lab/test_manifest.py:715-720`. Reserved-read token is a bare substring test.** Verified.
- A frozen PREREG that says "we will NOT read RESERVED-2020-READ data" passes. Fix: require the token on a dedicated metadata line (regex), as the registry id is.

**M-10 MED `lab/test_manifest.py:873-891`. Process-group lifecycle.** Verified.
- Normal exit (rc 0): a grandchild `sleep 60` is still alive after `run_entry` returns (V10).
- SIGTERM to `research_tests.py run`: runner exits -15, the child process is still alive, no receipt (V11). Because the child is in its own session (`start_new_session=True`), a runner kill orphans it. Relevant to the workflow's `cancel-in-progress` (W-05).
- Timeout: `killpg(..., 9)` kills ordinary descendants (verified), but a descendant that calls `setsid` survives (verified). SIGKILL with no SIGTERM grace leaves lane locks and partial files (qx wrapper "one writer per lane").
- Fix: wrap in try/finally that sends SIGTERM to the group, waits about 10 s, then SIGKILL, on every exit path including KeyboardInterrupt and SIGTERM (install a handler). Also reap the group after a normal exit.

**M-11 MED `lab/test_manifest.py:934-941`. The child inherits the whole parent environment.** Verified.
- A fake `GITHUB_TOKEN_FAKE` and `PYTHONPATH` were visible to the child. `ENV_ALLOW` only limits what the manifest can add. In CI this includes `GITHUB_TOKEN`/`ACTIONS_*` vars; on a data-bearing runner, whatever else is exported. AGENTS rule 5 (no credentials).
- Fix: build `env` from an allowlist (`PATH`, `HOME`, `LANG`, `VIRTUAL_ENV`, `TMPDIR`) plus defaults. Drop `PYTHON*`, `LD_*`, `GIT_*`, tokens.

**M-12 LOW `lab/test_manifest.py:894-904,906-964`. Receipt writes race, and a repeated run id aborts a shard.** Verified.
- `path.exists()` then `atomic_json` (`os.replace`): two writers both pass (`[('A','written'),('B','written')]`, B survives) when the write is slow. Real window is milliseconds.
- Running `run_entries` twice with the same `run_id` raises `FileExistsError` in the middle. Default run id has 1-second resolution.
- Fix: create the receipt with `os.link(tmp, path)` or `open(path, "x")`. Make the default run id unique (add pid or uuid).

**M-13 MED `lab/test_manifest.py:1062,1106-1160`. Report crash and markdown injection.** Verified.
- A receipt with `"trials": "n/a"` makes `int(trials)` raise ValueError. The CLI turns it into exit 2, so one bad receipt kills the entire report.
- `native`, `lane` and registry verdict are not escaped in `render_markdown`: `native_verdict = "NULL | forged\n| R9 | x | SUCCESS |"` breaks the table and forges a row (also lands in any step summary).
- Fix: coerce trials with try/except to an issue `TRIALS_UNPARSEABLE`. Escape `|`, newlines and backticks in every cell.

**M-14 MED `lab/test_manifest.py:997-1010,1023-1060`. Receipts are unauthenticated and not bound to the manifest.** Verified.
- Any JSON with `entry_id`, `run_id`, `status` under the receipts directory counts. A hand-written file with `finished_at` 2999 and `SUCCESS` wins "latest". Receipts from another manifest sha are accepted.
- Fix: store `manifest_sha256` and a hash of the command in each receipt. Drop receipts whose manifest sha differs and `finished_at` in the future.

**M-15 MED `scripts/research_tests.py:129-136`, `.github/workflows/research-tests.yml:124-134`. The report cannot fail.** Verified.
- `report` over an empty receipts directory exits 0 with 13 `NOT_RUN`. `reduce` has `continue-on-error: true` on the download and ignores `issues`, so VERDICT_MISMATCH, TRIALS_MISMATCH and receipt errors never turn the job red.
- Fix: add `--strict` and use it in `reduce`: non-zero on any issue other than NOT_RUN for entries outside the profile, or on any selected entry with no receipt.

**M-16 MED `lab/test_manifest.py:9-10,330-346`. "Synthetic/fast cannot read market data" is a declaration, not a control.** Verified.
- Validation accepts `{"runner":{"kind":"qx_legacy"}, "profiles":["fast"], "data":{"mode":"none"}}` and a `python` runner with `argv ["bash","-c","...curl ... | sh"]` in the synthetic profile. `entry_command` then builds `scripts/qx_run.py <lane>`. Nothing checks that the process cannot reach `data/` or the network.
- PR CI runs hosted with no `data/`, so exposure today is limited. The docstring claim is stronger than the code.
- Fix: in synthetic/fast allow only `unittest`, or `python` with script paths pinned in `inputs.files`. Run those with the network off and without `data/` visible.

**M-17 LOW `lab/test_manifest.py:779`. `t = primary.get("t") or primary.get("t_nw")`.** Verified.
- `t=0.0, t_nw=2.5` reports 2.5; `t=0.0` alone reports None. Fix: use `"t" in primary`.

**M-18 LOW `lab/test_manifest.py:650,1013-1020`. Registry binding gaps.** Verified (V18) / reasoning.
- A registry row with empty `prereg_sha` skips the PREREG-to-registry binding (READY). `expected_trials` is never compared with the registry's trials (only receipts are). `_registry_verdict` maps any `PASS*` to PARTIAL and any unknown string to None, so unmapped verdicts raise no issue.
- Fix: require `prereg_sha` for real entries. Compare `expected_trials` with the row. Add `UNMAPPED_VERDICT`.

**M-19 LOW `lab/test_manifest.py:513-524`. Shard timeout clamped to 350 min.** Reasoning.
- `min(350, ...)` silently shortens a shard whose summed timeouts exceed 21,000 s, so the job is killed by the Actions timeout with no receipt. Fix: fail the plan or split the shard instead of clamping.

**M-20 LOW `lab/test_manifest.py:284-288,737-762`. `python` runner scripts are not pinned.** Reasoning.
- `inputs.files` is optional for `python`, and `{path}`/`{root}` substitution is sequential string replace. Fix: require pins for any script in `argv` outside synthetic profiles.

**M-21 LOW `lab/test_manifest.py:875`. Logs are unbounded and uploaded.** Reasoning.
- The child's stdout/stderr go to a file with no cap; the workflow uploads receipts for 14 days. Fix: `RLIMIT_FSIZE` or tail-truncate.

### 2.3 `.github/workflows/research-tests.yml`

**W-01 HIGH lines 13-32, 76, 85-88. Untrusted branch code on a free-text runner with real data allowed.** Reasoning.
- `workflow_dispatch` takes any ref, a free-text `runner` label (`runs-on: ${{ inputs.runner || ... }}`), `profile: real` and `allow_real_data: true`. With `clean: false` on the real profile, a branch with a changed manifest (`python` runner) runs arbitrary commands on the data-bearing runner. Token is `contents: read`, but credentials are persisted by default (no `persist-credentials: false`).
- Fix: make `runner` a `choice`. Gate real runs on `github.ref == 'refs/heads/main'` and an `environment` with required reviewers. Add `persist-credentials: false` to each checkout. Never run the manifest from the dispatched ref for `real`.

**W-02 MED line 87. `clean: ${{ inputs.profile != 'real' }}`.** Reasoning.
- A persistent checkout keeps stale `results/` and untracked files between runs, which feeds M-02. Fix: `git clean -ffdx -e data/` before the run.

**W-03 LOW lines 106-108. Template expansion inside `run:`.** Reasoning.
- `${{ join(matrix.entries, ',') }}` and `${{ matrix.shard }}` are interpolated into shell. Safe today because ids match `[A-Za-z0-9][A-Za-z0-9_-]{0,79}`. Fix: pass them through `env:`.

**W-04 LOW lines 93-94, 99. Toolchain bootstrap not hash-pinned.** Verified for action pins; reasoning for the rest.
- Action SHAs are real and match their comments: checkout `11d5960a...` (commit exists; tag `v4` points to it), setup-python `a26af69b...` = v5.6.0, upload-artifact `ea165f8d...` = v4.6.2, download-artifact `d3f86a10...` = v4.3.0.
- `python -m pip install uv==0.12.23` is version-pinned but unhashed, and `uv venv --python 3.12.14` and `rustup toolchain install 1.90.0` download interpreters/compilers with no checksum. The lock file sync uses `--require-hashes` (good).
- Fix: install uv from a hash-locked requirements file. Pin or cache the toolchains.

**W-05 LOW lines 34-36. `cancel-in-progress: true` for every event.** Reasoning.
- A second dispatch on the same ref cancels a running real-data shard. Combined with M-10, children can outlive the job. Fix: `cancel-in-progress: ${{ github.event_name == 'pull_request' }}`.

**W-06 LOW lines 4-12. Path filter.** Reasoning.
- No `.python-version`, `engine/**`, `experiments/**/PREREG.md` or the manifest's own `docs/` changes outside listed paths. Minor.

### 2.4 `lab/forecast.py`

**F-01 LOW `lab/forecast.py:115-124`. FDM returns 1.0 where the docstring says min(1/sqrt, cap).** Verified.
- `variance <= 1e-12` returns 1.0. With `floor=-1`, weights (0.5, 0.5) and rho = -1 gives **1.0** (docstring and Carver: capped at 2.5). A non-PSD matrix such as all off-diagonals -1 with three equal weights (w'Hw = -1/3) also returns 1.0 silently. Default `floor=0` avoids this; direction of error is conservative.
- Fix: raise for variance < -1e-12 (not PSD, check `eigvalsh`). Return `cap` for 0 <= variance <= 1e-12.

**F-02 LOW `lab/forecast.py:59-70`. Silent all-flat output.** Verified.
- `min_periods > window` returns zeros for every row. `window=True` is accepted (bool is an int). Fix: raise when `window is not None and min_periods > window`; reject bool.

**F-03 LOW `lab/forecast.py:186-190`. `position_buffer` passes NaN.** Verified.
- `position_buffer([nan, 5.0])` returns `[nan, 0.5]`. Only `buffer_position` rejects non-finite later. Fix: check `np.isfinite` on `average_position`.

Checked and clean: causal scaling uses only rows before t (cumsum window, test mutates rows >= 100 and rows <= 100 are bit-identical); no backfill; weights, caps, formulas match `registry/methods.csv` M570 text.

### 2.5 `scripts/fetch_oracle_echo.py`, `scripts/fetch_rth_night.py`

**X-01 MED `scripts/fetch_rth_night.py:154-225`. Exit code 0 on failures; stale files stay.** Verified (AST).
- `main()` has no return and the module has no `sys.exit(main())`, so failures recorded in `man["failures"]` still exit 0. A coin whose request fails keeps the previous run's CSV (the write is inside the `try`) while the manifest omits it. `fetch_oracle_echo.py` does return 1.
- Fix: return 1 when `man["failures"]`; remove or quarantine stale files.

**X-02 MED `scripts/fetch_oracle_echo.py:118-126,220`, `scripts/fetch_rth_night.py:117-121,183`. Re-running overwrites hashed raw data in place.** Reasoning.
- Both rewrite CSVs and manifests with no existence check, and `receipts.jsonl` is opened in append mode so it accumulates requests from different fetches. The PREREGs hash these files. A re-run destroys the originals (the runners then fail closed). AGENTS rule 5 "no deleted data".
- Fix: refuse when `manifest.json` exists unless `--out` is a new directory.

**X-03 LOW `scripts/fetch_oracle_echo.py:101-107`, `scripts/fetch_rth_night.py:84-98,160`. In-progress candle stored.** Verified.
- `data/oracle_echo/raw/index_1h_AAPL-USD.json` page 0 row 0 has confirm flag `'0'` for ts 2026-12-04T09:00Z, and that row is in the tidy CSVs and the frozen hashes. `data/rth_night` last candle opened 09:00Z and was fetched at 09:20Z (n=404, partial).
- Not used by R547/R548 (windows end 11-30 / 11-27). Fix: drop rows with confirm != 1 or `t + 1h > fetch time`.

**X-04 LOW `scripts/fetch_oracle_echo.py:83-98`. Page cap and shape errors.** Reasoning.
- `range(100)` pages silently truncates a longer history. `d.get` on a non-dict JSON raises AttributeError, which is not retried.

**X-05 LOW `scripts/fetch_rth_night.py:185-192`. Coin name used in a path.** Reasoning.
- `OUT/"candles"/f"{coin}.csv"` with `coin` from `universe.csv` unchecked. The universe is a frozen repo file, so exposure is low. No tests cover either fetch script.

### 2.6 Tests

**T-01 MED `tests/test_test_manifest.py:597`. `test_timeout_kills_only_its_process_group` is vacuous.** Verified (mutation).
- It asserts `status == TIMED_OUT` and `returncode is None`. Replacing `os.killpg(proc.pid, 9)` by `pass` leaves the whole suite green (the test just waits out the 30 s sleep). Nothing asserts a descendant dies or that the group is separate.
- Fix: spawn a grandchild, write its pid, assert it is dead after the timeout.

**T-02 MED `tests/test_test_manifest.py`. Security checks with no test.** Verified (mutation; all stay green).

| Mutation in `lab/test_manifest.py` | Result |
|---|---|
| holdout `>` to `>=` | green |
| SKIPPED counted as failed dependency | green |
| `run_id` validated first in `run_entry` | green |
| `killpg` removed | green |
| `require_committed` ignored (`if False`) | green |
| `_git_committed` always True | green |
| input-manifest digest pin ignored | green |
| `provenance_sha256` pin ignored | green |
| registry `prereg_sha` check removed | green |
| fast/synthetic real-data policy removed | green (only `["synthetic"]` profile tested; `["fast","full"]` untested) |
| symlink check in `_safe_rel` removed | caught |
| reserved-token check removed | caught |
| one-shot marker ignored | caught |

**T-03 LOW `tests/test_test_manifest.py:603,686`. Test names and locked-in behaviour.**
- `test_real_entry_is_skipped_without_allow_flag` asserts `BLOCKED` (profile `real`), not SKIPPED. `test_registry_verdict_mapping_and_clean` pins `"PASS-ish" -> "PARTIAL"`, which locks in M-18.

Other tests: `tests/test_research_tests.py` and `tests/test_forecast.py` are sound for what they cover. All 76 tests in the three files pass in a copy of the tree (0.38 s; they need `docs/provenance` and the R271/R275 PREREG files present).

## 3. Checked, no finding

- **Look-ahead / price_at.** `scripts/xyzwknd_rule.py:82-87` takes the newest candle opening in [t-3h, t-1h], so its close is at or before t. Data confirm `t`/`ts` are open times (xyz `T` = `t`+3,599,999 ms; OKX first row at 00:00Z). R547: 100% of lookups at lag 1. R548 lag-1 share (treated, control): R 99.5%, 99.4%; S 97.9%, 98.6%; X 100%, 99.8%. S and X came from the same candle in 1 of 1,557 priced name-nights.
- **DST/NYSE calendar.** Windows contain the 2026-11-01 DST end. Runners convert through `ZoneInfo("America/New_York")` and no R548 night spans it (P Thu 10-29, D Fri 10-30; next P Mon 11-02); the R547 weekend 10-30 to 11-02 spans it and the 19:00/22:00/10:00 ET targets are unambiguous. `lab.sessions.NYSEHolidays` for 2026-06..12 is 06-19, 07-03, 09-07, 11-26, 12-25, equal to my independent list. Early closes 2026-11-27 and 2026-12-24 match NYSE/ICE notices; 2026-07-02 is not an early close. R548 window: 20 Mon-Thu candidates, 1 holiday, 1 roll to Monday, 18 nights (matches code and PREREG).
- **PREREG hashes.** `sha256sum` of both PREREGs equals the sidecars and the `prereg_sha` in `registry/rounds.csv`. `run_oracle_echo.py` (`03a83aa7...`) and `run_rth_night.py` (`ca57b1f3...`) equal the hashes frozen inside their PREREGs.
- **FINDINGS vs summary.json.** Every number in the R547 and R548 FINDINGS tables and bullets matches its `summary.json` (including hit rates 50.30%/48.91% and halves -9.26/+41.72).
- **R548 PREREG vs code.** Selection `|relW| >= 50`, side, reversion, hit definition, halves split `n - n//2`, minimum 10 controls, NW lag 5 on night order all match.
- **Append-only registry.** `git diff --stat`: rounds +2, methods +2, forecasts +3, no deleted rows.
- **Plan/report with bare Python.** In a venv without numpy, `plan` and `report` run (they only import `lab.runtime`, `lab.registry`, `lab.prereg`), so the unlocked `plan`/`reduce` jobs work.
- **Shell safety in the runner.** No `shell=True`, argv lists only, `stdin=DEVNULL`, log opened with `"xb"` (no symlink follow), entry ids and run ids regex-validated in the CLI path, `ENV_ALLOW` limits manifest env keys.
- **Workflow permissions.** Top-level `contents: read`, no secrets used, no `pull_request_target`.

## 4. Not checked

- `python -m lab integrity` and the full `unittest discover` run (they may write to the tree); I ran only the three new test modules in a `/tmp` copy.
- `scripts/run_pick_costs.py`, `scripts/qx_run.py` and `scripts/qx_run_verified.py` behaviour beyond the lines cited. No qx lane was executed (no `data/` for R271/R275).
- The GitHub Actions workflow was not run. Pins were checked with `gh api`.
- Live fetches were not run (they would overwrite `data/`).
- R542 numbers were compared with `results/summary.json` only, not recomputed from `snapshots/*.json.gz`.

## Appendix A. Recompute code (condensed; run from any directory)

R547:

```python
import csv, json, math, statistics as st
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo
NY = ZoneInfo("America/New_York"); H = 3600_000
D = "/projects/sandbox/T/data/oracle_echo/"
HOL = {date(2026,6,19), date(2026,7,3), date(2026,9,7), date(2026,11,26)}; EARLY = {date(2026,11,27)}
coins = ["AAPL","NVDA","TSLA","AMZN"]
def rd(p, tcol, vcol=None):
    return {int(r[tcol]): float(r["c"]) for r in csv.DictReader(open(p)) if not vcol or float(r[vcol]) > 0}
xyz = {c: rd(D+f"xyz_1h/{c}.csv","t","v") for c in coins}
idx = {c: rd(D+f"index_1h/{c}-USD.csv","ts") for c in coins}
mrk = {c: rd(D+f"mark_1h/{c}-USD_UM_XPERP-310613.csv","ts") for c in coins}
def pa(s, t):
    for k in (1,2,3):
        v = s.get(t-k*H)
        if v is not None and v > 0: return v
    return math.nan
def ms(d, tt): return int(datetime.combine(d, tt, tzinfo=NY).timestamp()*1000)
rows = []; d = date(2026,6,12)
while d <= date(2026,11,30):
    mon = d + timedelta(3)
    if not (d in HOL or d in EARLY or mon in HOL):
        T = {"R": ms(d,time(20)), "E": ms(d+timedelta(2),time(19)), "X1": ms(d+timedelta(2),time(22)), "X2": ms(mon,time(10))}
        for c in coins:
            px = {k: pa(xyz[c],T[k]) for k in T}; pm = {k: pa(mrk[c],T[k]) for k in T}
            g = {k: 1e4*math.log(px[k]/pm[k]) for k in ("E","X1","X2")}
            rows.append((c, g["E"], abs(g["E"])-abs(g["X1"]), abs(g["E"])-abs(g["X2"])))
    d += timedelta(7)
print(len(rows), st.median(abs(r[1]) for r in rows), st.median(r[3] for r in rows), sum(r[3] > 0 for r in rows)/len(rows))
```

R548 (own calendar, pricing and selection. The NW t used a separate Bartlett routine on the 18-night differential list `nr`, not reproduced here):

```python
import csv, math, statistics as st
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo
NY = ZoneInfo("America/New_York"); H = 3600_000; R = "/projects/sandbox/T/"
HOL = {date(2026,11,26)}; EARLY = {date(2026,11,27)}; SEEN = {date(2026,11,30)+timedelta(i) for i in range(5)}
TREATED = ["URNM","DKNG","BIRD","BX","ZM","EBAY","BB","BOT","SHAZ","NCLD","ICE"]
uni = list(csv.DictReader(open(R+"experiments/xyzwknd_v1/universe.csv")))
names = [(r["coin"], r["us_ticker"] or r["coin"], "control") for r in uni] + [(c, c, "treated") for c in TREATED]
ev = {(r["ticker"], r["filing_date"]) for r in csv.DictReader(open(R+"experiments/earnperp_v1/events.csv"))
      if r["form"] == "8-K" and "2.02" in {x.strip() for x in r["items"].split(",")}}
ser = {c: {int(r["t"]): float(r["c"]) for r in csv.DictReader(open(R+f"data/rth_night/candles/{c}.csv")) if float(r["v"]) > 0}
       for c, _, _ in names}
def pa(s, t):
    for k in (1,2,3):
        if t-k*H in s: return s[t-k*H]
    return math.nan
def full(d): return d.weekday() < 5 and d not in HOL and d not in EARLY
def ms(d, h): return int(datetime.combine(d, time(h), tzinfo=NY).timestamp()*1000)
nights = []; p = date(2026,10,26)
while p <= date(2026,11,27):
    if p.weekday() <= 3 and full(p):
        d = p + timedelta(1)
        while not full(d): d += timedelta(1)
        if d.weekday() in (1,2,3,4) and d <= date(2026,11,27) and d not in SEEN: nights.append((p, d))
    p += timedelta(1)
trades = []; nr = []
for p, d in nights:
    el = {"treated": {}, "control": {}}
    for c, t, g in names:
        if (t, p.isoformat()) in ev or (t, d.isoformat()) in ev: continue
        a, b, x = pa(ser[c], ms(p,16)), pa(ser[c], ms(d,9)), pa(ser[c], ms(d,11))
        if any(math.isnan(v) for v in (a, b, x)): continue
        el[g][c] = (1e4*math.log(b/a), 1e4*math.log(x/b))
    if len(el["control"]) < 10: continue
    med = st.median(w for w, _ in el["control"].values())
    sel = {"treated": [], "control": []}
    for g in sel:
        for c, (w, r) in el[g].items():
            rel = w - med
            if abs(rel) >= 50:
                side = -1 if rel > 0 else 1
                sel[g].append(side*r); trades.append((g, side, r))
    nr.append(st.mean(sel["treated"]) - st.mean(sel["control"]) if sel["treated"] and sel["control"] else None)
```

## Appendix B. Repro index

| Id | What it showed | Finding |
|---|---|---|
| V1 | `run_entry(..., run_id="../../esc")` executed the command and created `esc/p.log` outside the receipts dir | M-04 |
| V2 | A SKIPPED real entry's dependent ran to SUCCESS | M-05 |
| V3 | `qx_legacy` + `data.mode none` in `fast`, and `bash -c` argv in `synthetic`, pass validation | M-16 |
| V4 | `read_window.end` 2025-06-30 and 2025-07-01 READY, 2025-07-02 BLOCKED | M-06 |
| V5 | Negated mention of the reserved token passes | M-09 |
| V6 | `[]`, `{"strategies":["a"]}`, `{"strategies":[{"stats":[1,2,3]}]}` as result escape `run_entry` | M-03 |
| V7 | `t=0.0` replaced by `t_nw` | M-17 |
| V8 | Pre-existing result file reported as `SUCCESS CONFIRMED` | M-02 |
| V9 | Pinned input rewritten by the command, receipt still READY | M-07 |
| V10-V11 | Grandchild survives rc 0; SIGTERM to the runner orphans the child | M-10 |
| V12 | `report` exit 0, 13 NOT_RUN | M-15 |
| V13-V14 | Non-int trials crash; markdown row forged; forged future receipt wins | M-13, M-14 |
| V15, V24, V16, V23 | FDM 1.0 at rho -1 and for negative variance; silent zero scalars; NaN buffer | F-01, F-02, F-03 |
| V17-V19 | Provenance for another folder; empty `prereg_sha`; `"."` path and symlink swap | M-08, M-18, M-07 |
| V20 | Timeout kills the group; a `setsid` grandchild survives | M-10 |
| V21 | Parent env visible to child | M-11 |
| V22 | `--entry B` runs without its failing dependency | M-05 |
| V26-V27 | Concurrent receipt writers both succeed; same run id twice aborts | M-12 |
| R547 `--data` repro | Tampered xyz input passes verification and changes the result | L-01 |
| R548 `--data` repro | Tampered candles + rewritten manifest pass verification | L-01 |
| Mutations | `lab/test_manifest.py` (14), R548 selftest (9), R547 selftest (8) | T-01, T-02, L-08 |
