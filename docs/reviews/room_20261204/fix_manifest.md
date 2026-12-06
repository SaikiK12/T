# Fix report: research-test manifest (audit 2.2, 2.3, 2.6)

Files changed: `lab/test_manifest.py`, `scripts/research_tests.py`, `.github/workflows/research-tests.yml`, `tests/test_test_manifest.py`, `tests/test_research_tests.py`. `research/test_manifest.json` is unchanged (no fix needed it). No PREREG, journal, registry or `experiments/` file was touched. Nothing is committed.

## Result

- `.venv/bin/python -m unittest tests.test_test_manifest tests.test_research_tests tests.test_lab -v`: **140 tests, OK** (three consecutive runs, about 6.4 s). The same three modules had 72 tests before, not 76; the audit's 76 probably counted another file.
- `scripts/research_tests.py validate --profile synthetic`: 13 entries, 0 errors, 0 warnings. `plan --profile synthetic`: 13 shards.
- `validate --profile real --allow-real-data`: R271 and R275 are now SKIPPED (`lane is DONE: frozen results are never re-run`), 0 errors. Their registry `prereg_sha` values still match the frozen PREREGs.
- The workflow parses as YAML (checked with Ruby). It was not run on GitHub Actions.

## Findings fixed

| ID | Change |
|---|---|
| M-01 | `verify_entry` returns SKIPPED for a registry row with `status == DONE`. It runs after the PREREG/registry integrity checks and before every real-data check, so a DONE lane with a changed PREREG is still BLOCKED. |
| M-02 | `run_entry` records the result file's mtime and `time_ns()` before the run. After SUCCESS the receipt is FAILED `result not refreshed` if the file is older than the start **and** has the pre-run mtime. The second condition covers filesystem clock lag of a few ms. |
| M-03 | `extract_result` validates shapes (top level object, strategies are objects, `stats` is a list of objects) and raises `ManifestError`. `run_entry` catches `Exception` and writes a FAILED receipt. |
| M-04 | `check_run_id` runs first in `run_entry` and `run_entries`, before any directory, log or process. |
| M-05 | SKIPPED, BLOCKED, FAILED and TIMED_OUT are all unsatisfied for dependents. A dependent is BLOCKED, or SKIPPED when every unsatisfied dependency was only SKIPPED. `require_dependency_order` (used by `run_entries` and `_selected_entries`) raises `ManifestError` for a missing dependency, a dependency listed after its dependent, or a duplicate id. With no `--entry`, the profile runs in stable topological order (`order_entries`). |
| M-06 | Holdout guard is `end >= 2025-07-01`. |
| M-07 | After a SUCCESS exit, `verify_entry(..., post_run=True)` repeats the PREREG, registry, pinned-file, input-manifest, committed, provenance, data and symlink checks. Any status other than READY makes the receipt FAILED `frozen input changed during run: ...` and stores `post_verification`. `post_run` skips only the DONE check and the one-shot spent marker, which a legitimate run may create. `verify_entry` also re-runs `_safe_rel` on every `needs[].path`. |
| M-08 | `verify_data_manifest(..., folder=need.path)` requires the provenance manifest's `folder` to equal the need path. `_safe_rel` rejects `.`, `./` and any path with no parts. |
| M-09 | Rule: the token must be alone on a PREREG line, bare or after `- **Reserved token:** ` (an optional `-`/`*` bullet is allowed). Prose such as "NOT read RESERVED-2020-READ data" and the multi-token `- **Tokens:** ...` line do not count. Documented in the module docstring. |
| M-10 | `_run_command`: after a normal exit, SIGTERM then SIGKILL for leftovers (5 s grace). On timeout, SIGTERM then SIGKILL after 5 s. On any `BaseException`, SIGTERM, wait 10 s, SIGKILL, then re-raise. "Group alive" ignores zombies (reads `/proc` on Linux). `run_command` in `scripts/research_tests.py` installs a SIGTERM handler that raises `SystemExit(143)` and restores the old handler afterwards. |
| M-11 | Child env is built from `PATH, HOME, LANG, LC_ALL, VIRTUAL_ENV, TMPDIR, SYSTEMROOT`, the thread defaults, `RESEARCH_TEST_*` and the manifest env (re-filtered against `ENV_ALLOW`). `PYTHON*` (except a manifest `PYTHONHASHSEED`), `LD_*`, `GIT_*` and tokens are not inherited. |
| M-12 | `write_receipt` writes a temp file and `os.link`s it to the final name, so it fails with `FileExistsError` if the receipt exists. It falls back to `open("x")` where hard links are unsupported, and refuses an existing symlink. `default_run_id()` is the UTC timestamp plus `_p<pid>`, used by both the library and the CLI. |
| M-13 | Trial counts go through `_to_int`; failure gives issue `TRIALS_UNPARSEABLE`. Every markdown cell goes through `_cell` (escapes `\`, `|`, backtick; newlines become spaces). Receipt errors are rendered in an escaped table. |
| M-14 (part) | Receipts with `started_at` or `finished_at` more than 300 s in the future are ignored and listed in `receipt_errors` with issue `FUTURE_RECEIPT`. Unparseable timestamps are ignored as `BAD_TIMESTAMP`. "Latest" now compares parsed instants, not strings. |
| M-15 | `report --strict` exits 1 when a selected entry is NOT_RUN or has any issue, or when any receipt error exists. The report files are still written, the reasons go to stderr and to `strict.reasons` in the JSON output. The workflow `reduce` job uses `--strict`, and `continue-on-error` is removed from the download step (a missing download now fails the job, and strict would fail it anyway with NOT_RUN). |
| M-16 | Entries in the `synthetic` or `fast` profile must use the `unittest` runner (validation error otherwise), in addition to the existing no-real-data rule. |
| M-17 | `t` / `t_nw` use key presence, so `t=0.0` is kept. |
| M-18 | A real/mixed entry whose registry row has an empty `prereg_sha` is BLOCKED. Unknown native verdicts give `UNMAPPED_VERDICT`. `PASS*` mapped to PARTIAL gives `MAPPED_FROM_PASS` when the mapping is used in a comparison (registry verdict not PENDING). The mapping itself is unchanged. |
| M-19 | `matrix_for` raises `ManifestError` when `ceil(seconds/60)+2 > 350` instead of clamping. 20880 s is accepted, 20881 s is rejected. |
| W-01 | `runner` is a `choice` with only `ubuntu-24.04` (comment explains how to add a label). `plan` and `shard` have a job-level `if`: `github.ref == 'refs/heads/main'` or neither `profile == real` nor `allow_real_data`. All three checkouts have `persist-credentials: false`. |
| W-02 | `git clean -ffdx -e /data/` step right after checkout in the shard job. |
| W-03 | `matrix.shard` and `join(matrix.entries, ',')` go through `env:` (`SHARD`, `SHARD_ENTRIES`); no `${{ }}` is left inside any `run:` script. |
| W-05 | `cancel-in-progress: ${{ github.event_name == 'pull_request' }}`. |
| W-06 | Path filter adds `.python-version`, `engine/**`, `experiments/**/PREREG.md`. |
| T-01, T-02 | See the test section. T-03: `test_real_entry_is_skipped_without_allow_flag` was rewritten (see below). |

Action SHAs are unchanged.

## Choices that differ from a literal reading

- A dependent of a SKIPPED entry is SKIPPED, not BLOCKED. Otherwise a DONE lane's dependents would turn CLI exit code and CI red, which M-01 wanted to avoid. A dependent of a FAILED/BLOCKED/TIMED_OUT entry is BLOCKED as before.
- `--strict` ignores only the `RUN_SKIPPED` issue. Without that, every hosted `full` run (real entries SKIPPED without `--allow-real-data`) and every run that meets a DONE lane would fail. SKIPPED receipts also no longer get `COSTS_NOT_STRUCTURED`, `UNMAPPED_VERDICT` or trial/verdict comparisons, because they carry no result.
- The clean step uses `-e /data/` (anchored to the top level) rather than `-e data/`, so a nested `*/data/` directory is still cleaned.
- The real-data gate on main also covers `allow_real_data: true` with a non-real profile such as `full`.
- `write_receipt` now also validates `entry_id` against the entry-id pattern.

## Tests

Existing tests changed, with reasons:
- `register()` helper copies the frozen PREREG digest into the registry row (M-18 blocks real entries without it).
- `test_real_entry_is_skipped_without_allow_flag`: now builds a frozen real entry with a digest-bearing registry row; the old hand-built entry has no PREREG and would be BLOCKED for a different reason.
- `test_failed_dependency_blocks_dependents`: message is now `dependency not satisfied: a (FAILED)`.
- `test_matrix_timeout_minutes_has_a_floor_and_ceiling`: ceiling case is now the exact boundary (350 accepted); the clamp case moved to a new test that expects `ManifestError`.
- `test_temp_manifest_executes_python_entry_end_to_end` (CLI): uses profile `full`, because a python runner is no longer allowed in `synthetic` (M-16).
- `python_entry` moved into the shared `Fixture`; `ReportFixture` split from `ReportTests` so the new report tests do not rerun the old ones.

New tests (net +68 over the 72 before): grandchild killed after timeout, after normal exit and after KeyboardInterrupt; SIGTERM before SIGKILL; SIGTERM-ignoring child killed; SIGTERM to the CLI runner exits 143 and kills the child; env allowlist; run_id traversal (API and CLI, nothing created); pid-suffixed run ids; same-run-id rerun fails before executing; 8 concurrent receipt writers give exactly one file; symlinked receipt refused; stale, rewritten and fresh results; six malformed result shapes; unexpected extraction exception; `t=0.0`; SKIPPED/BLOCKED dependency and chains; selection closure, order and duplicates (API and CLI); DONE lane skipped and not executed; holdout 2025-06-30 / 07-01 / 07-02; registry `prereg_sha` mismatch and empty; fast/synthetic with `["fast","full"]` and non-unittest runners; input-manifest digest pin and file hashes; `provenance_sha256` pin; provenance for another folder; `.` paths; symlink swap after validation; reserved-token line rules (8 cases); `require_committed` against a real temporary git repo; input rewritten during the run; one-shot marker written by a run; markdown escaping; unparseable trials; future, unparseable and mixed-timezone receipts; unmapped and PASS-mapped verdicts; strict report (library and CLI); workflow text checks (credentials, pinned SHAs, runner choice, main gate, env passing, strict, no `continue-on-error`).

## Mutation re-run

I applied each mutation to a scratch copy of the tree (removed afterwards) and ran `tests.test_test_manifest` and `tests.test_research_tests`. Original T-02 rows, all caught now (all were green before):

| Mutation | Now |
|---|---|
| holdout `>=` to `>` | caught |
| SKIPPED not counted as unsatisfied | caught |
| `run_id` not validated first (`run_entry` and `run_entries`) | caught |
| `killpg` removed (SIGTERM, and separately SIGKILL) | caught |
| `require_committed` ignored | caught |
| `_git_committed` always True | caught |
| input-manifest digest pin ignored | caught |
| `provenance_sha256` pin ignored | caught |
| registry `prereg_sha` check removed | caught |
| fast/synthetic real-data policy removed (`["fast","full"]`) | caught |
| symlink check in `_safe_rel` removed | caught |
| reserved-token check removed | caught |
| one-shot marker ignored | caught |

Also caught: unittest-only policy removed, reserved token back to a substring test, DONE lane not skipped, empty `prereg_sha` allowed, stale result accepted, extraction catching only `OSError/ValueError`, result shape check removed, full env inherited, non-exclusive receipt write, markdown escaping removed (two variants), `strict_failures` always empty, future receipts accepted, post-run re-verification removed, provenance folder binding removed, trials coercion unguarded, `.` path accepted, `needs` path re-check removed, dependency closure removed, matrix clamp restored, `t=0.0` dropped, normal-exit cleanup removed, `BaseException` cleanup removed, PASS mapping unflagged, UNMAPPED unflagged, default run id without pid. Total 41 of 41 caught. The first draft left two survivors (SIGTERM-before-SIGKILL and the `run_entries` run-id check); I added tests for both.

The audit's runtime repros (V10 leftover grandchild, V11 SIGTERM orphan, stale result, malformed result shapes, env leak, forged markdown row, receipt race) are now unit tests and pass.

## Not fixed, and why

- **M-10 setsid escape.** A descendant that calls `setsid` leaves the process group and survives. Closing this needs a cgroup, a PID namespace or a subreaper, which this module cannot assume. Documented in `_run_command`.
- **Interrupted runs write no receipt.** On KeyboardInterrupt or SIGTERM the group is stopped and the exception propagates, but the entry gets no receipt. Adding one needs a new status the report and workflow do not know yet. The shard step fails (exit 143), and strict then reports the entry as NOT_RUN.
- **M-14 binding.** Receipts are still unauthenticated and not tied to the manifest sha or command hash. Only the future-date part was requested and done.
- **M-16 isolation.** Synthetic/fast is now restricted to `unittest` by validation, but the child still has network and filesystem access. Running it with the network off and `data/` hidden needs OS sandboxing (namespaces, seccomp) that I did not add.
- **M-18 `expected_trials` vs registry.** Not compared; only receipts are. It was not in the requested fix list.
- **M-20, M-21** (python runner script pinning, log size cap): not in the requested list.
- **W-01 beyond the main gate.** I cannot create a GitHub `environment` with required reviewers from the repo. The workflow still runs the manifest from the dispatched ref for non-real profiles. For `real` and `allow_real_data` only `main` is allowed. Because the `runner` choice has one value, the data-bearing self-hosted runner cannot be selected until a reviewed change on main adds its label.
- **W-04** (toolchain hash pinning): not in the requested list.
- **M-02 limit.** The freshness check compares mtimes. A lane that rewrites the file and then restores the old mtime with `os.utime` would pass; M-07's post-run input check does not cover result files.
- **Workflow not run.** I checked YAML syntax and the expressions by reading and by text tests only. The `if:` expressions and the `download-artifact` behaviour with zero matching artifacts need a real Actions run.
- **Unrelated working-tree edits.** `lab/forecast.py` shows as modified in `git status`; I did not touch it.
