# Structure audit, 2026-12-06 (read-only)

Scope: `/projects/sandbox/T`, branch `claude/futures-reading-20261203`, HEAD `df5a56c53`. Nothing in the repo was edited. This file is the only output.
The working tree is not clean and other sessions were writing while this audit ran (`git status --short` showed 22 to 23 entries). Uncommitted at audit time: edits to `registry/rounds.csv` (R547, R548), `methods.csv` (M571, M572), `forecasts.csv` (F115 to F117), `lab/__main__.py`, `.gitignore`, `README.md`; untracked `lab/test_manifest.py`, `scripts/research_tests.py`, `research/test_manifest.json`, `experiments/oracle_echo_v1/`, `experiments/rth_night_v1/`, `scripts/fetch_oracle_echo.py`, `scripts/fetch_rth_night.py`, `scripts/run_oracle_echo.py`, `scripts/run_rth_night.py`, and the FINDINGS and results of `pick_costs_v1`.

Commands run (all read-only): `python scripts/lane_census.py`, `python -m lab integrity`, `python scripts/handover.py status`, `python scripts/handover.py commands --missing`, `python scripts/catalog.py --check`, `python scripts/score_forecasts.py`, `scripts/check.py --suite full --list`, and unittest discovery through a Python loader that lists tests without running them. `gh api` calls on the Actions history. Everything else was Python or grep over the checkout. Counts below come from those runs, not from the docs.

Registry totals used throughout: `registry/rounds.csv` has 327 rows (R143 to R548; 328 lines with header). Status: DONE 204, RUNNING 71, REGISTERED 45, ABANDONED 5, ARMED 1, PLANNED 1. Verdict: NULL 130, PENDING 125, PARTIAL 48, CONFIRMED 13, DATA_PASS 11. Trials sum to 9,785,838, which matches the figure in the R546 note. `methods.csv` has 471 rows (M001 to M572). Status: TESTED 184, BLOCKED 119, PARTIAL 74, UNTESTED 53, QUEUED 27, N/A 14.

---

## 1. Docs that claim to be current but are stale

The authority for round, method and forecast counts is `registry/rounds.csv`, `methods.csv` and `forecasts.csv`. The authority for open lanes is `python scripts/lane_census.py` (run 2026-12-06: 118 open rows, namely codex 16, no-folder 1, no-writer 29, no-writer-recent 15, workflow 37, workflow-dated 5, workflow-quiet 3, writer-lost-noted 12). The authority for what runs is `.github/workflows/` (33 files).

### `docs/STATUS.md` (606 lines, last commit `6028c5acc`, 2026-12-03)

| Line | Stale claim | What is true now | Authority |
|---|---|---|---|
| 3 | "Last rewrite: 2026-11-18 ... summary's head updated 2026-11-23" | Git shows edits through 2026-12-03, and the "En bref" text carries entries dated 30-11 to 03-12. The header misdescribes the page. | `git log -- docs/STATUS.md` |
| 4 to 5 | "If this date is more than two weeks old, trust `registry/rounds.csv` and `lane_census.py`" | 2026-11-18 is 18 days before 2026-12-06. By its own rule the page is not to be trusted for state. | the page itself |
| 11 to 433 | Page is "rewritten in place, never appended" | The "En bref" block is 423 of 606 lines and reads as a dated diary (entries 30-11, 01-12, 02-12, 03-12). In practice it is appended to. | structure |
| 439 | "about 275 registered rounds" | 327 rows, R143 to R548. | `rounds.csv` |
| 472 | "There are 24 `claude-*` workflows" | 26 `claude-*` files, 33 workflow files in total. | `.github/workflows/` |
| 477 to 483 | "Open registry rows (lane_census, 2026-11-16, 70 in all)", with the class table workflow 39, codex 16, writer-lost-noted 12, no-folder 1, no-writer-recent 2 | 118 open rows. no-writer is 29 and no-writer-recent is 15, against 0 and 2 in the table. | `lane_census.py` |
| 487 | "R420 runtime ends its dispatch on 2026-11-19 ... then only reports health" | The four `quant-*` workflows still fire hourly. Last runs were on 2026-12-06 and all succeeded (`quant-runtime` 435 runs, `quant-paper-priority` 397, `quant-participant-runtime` 381, `quant-quote-runtime` 374). | `gh api .../actions/workflows/<name>.yml/runs` |
| 509 | "2026-11-18 R404 closed: PARTIAL" | Registry row R404 (`rounds.csv:190`) is still RUNNING / PENDING. The census calls it `workflow-quiet`. | `rounds.csv` |
| 510 | "2026-11-19 ... At the next session, confirm the four `quant-*` workflows only report health, then retire them" | Not done. All four are `active`. | workflows |
| 511 | "2026-12-01..07 R498 read" | This is the current week. The row is still RUNNING and it has a FINDINGS file (see section 2). Not stale, but due now. | `rounds.csv:278` |
| whole file | R545 to R548 and M571, M572 are not mentioned (grep for R547 and R548 returns 0 hits in STATUS.md, PANEL.md and METHODS_QUEUE.md). | The registry has them. | registry |

### `docs/PANEL.md` (157 lines, last commit 2026-11-14)

Line 3 says "Rebuilt 2026-11-14 05:02 UTC by `scripts/panel.py` at the end of each tick. Do not edit by hand."

Mechanism: `lab/operations.py:115` puts PANEL in the forward-tick task graph, which is the capture-host orchestrator. The GitHub workflows (the only durable runner according to STATUS.md:471) never call `scripts/panel.py` (grep over `.github/` finds nothing), so nothing has rebuilt it since 2026-11-14.

| Line | Claim | Now |
|---|---|---|
| 24 | Ideas in queue, untested: 51 | 53 UNTESTED (plus 27 QUEUED) |
| 25 | Ideas partly tested: 72 | 74 PARTIAL |
| 26 | Ideas blocked: 120 | 119 BLOCKED |
| 27 | Rounds in registry: 275 (NULL 128, PENDING 76, PARTIAL 48, CONFIRMED 13, DATA_PASS 10) | 327 (NULL 130, PENDING 125, PARTIAL 48, CONFIRMED 13, DATA_PASS 11) |
| 28 | Program trials 9,785,313 | 9,785,838 |
| 29 | Paper lanes RUNNING/ARMED: 17 | 72 RUNNING or ARMED rows in `rounds.csv` (a registry-status count, as the panel's own label says) |
| 92 to 94 | R404, R406, R413 shown as UNKNOWN / UNVERIFIED | Census lists R406 and R413 as `no-writer` (last commit 2026-11-10). R404 is `workflow-quiet`. |

### Other dated pages that read as current

| File | Claim | Now |
|---|---|---|
| `docs/LEADS.md:1,8` (2026-11-02; last commit 2026-11-09) | "172 registered rounds: NULL 94, PARTIAL 34, PENDING 30, CONFIRMED 8, DATA_PASS 6"; program trials 9,479,246 | 177 rows are dated on or before 2026-11-02. Today 327 rows, 9,785,838 trials. The page is honestly dated but its title says "where the project stands". |
| `docs/EDGE_SCOREBOARD.md:3` (last commit 2026-11-04) | "program trials 9,479,106 on this branch"; "updated through R363" | 9,785,838 trials; registry goes to R548. |
| `docs/MAP.md:3` (last commit 2026-10-22) | "Updated 2026-10-20 ... new exploratory rounds R228 to R232" | R548 is current. |
| `docs/METHODS_QUEUE.md:4` (last commit 2026-10-23) | "M001-M169 snapshot" | The header already says the CSV is live. 471 rows now. Harmless, but 233 lines of dead queue. |
| `docs/ROOM.md:3 to 6` | "Now, 2026-11-16 ... R420 ends its dispatch by design on 2026-11-19" | same quant-* finding as above. |
| `docs/OPERATIONS.md:1 to 8` | Banner points to STATUS.md and calls itself the Codex runtime of 2026-11-07..11-19 | Banner is correct. The body is historical, and 283 lines still read like instructions. |
| `docs/HANDOVER.md:1` (title 2026-10-29; last commit 2026-11-25) | "13 GB in the original snapshot", `requests` note, setup commands | Data sizes are labelled historical. Content is mostly fine. Section 3 sizes are not an inventory. |
| `docs/BENCHMARK.md:44`, `docs/CONFIDENCE_REVIEW.md:41` | 9,477,741 and 9,471,705 trials | historical snapshots, dated by their own text |

One frozen file cannot be fixed: `experiments/rth_night_v1/PREREG.md:3 to 4` says "This file is not frozen in the authoring session: no `PREREG.sha256` is created". The file is now frozen (`PREREG.sha256` = `f0d162d8...`, matches). It is a stale sentence inside a frozen document. Do not edit it. Point to it from FINDINGS instead.

---

## 2. Registry hygiene

### 2a. Open status with a FINDINGS file present

61 rows are REGISTERED (35) or RUNNING (26) and have `experiments/<lane>/FINDINGS.md`. Most are forward lanes or running lanes whose FINDINGS is an interim or setup note, so a FINDINGS file alone does not prove the round is finished. The clear stale-status set is the one-shot reads, where FINDINGS states a verdict and the row still says PENDING:

| Rows | Status in `rounds.csv` | Verdict in FINDINGS title | `rounds.csv` lines |
|---|---|---|---|
| R528, R529 | RUNNING / PENDING | NULL, NULL | 308, 309 |
| R531 | REGISTERED / PENDING | "FAIL (NULL)" | 311 |
| R532, R533 | REGISTERED / PENDING | NULL, NULL | 312, 313 |
| R534 | REGISTERED / PENDING | BELOW_TAKER_COST | 314 |
| R535 | REGISTERED / PENDING | WEAK | 315 |
| R536 to R540 | REGISTERED / PENDING | titles state a result (alt locked carry, dividend premium, kappa rejected, GEX close, GEX autocorr NULL) | 316 to 320 |
| R541 | REGISTERED / PENDING | PICK_PAYS / SELECTION_ADDS | 321 |
| R542 | REGISTERED / PENDING | CLEARS_CASH / CLEARS_ZERO (FINDINGS is untracked) | 322 |
| R543 | REGISTERED / PENDING | FRAGILE | 323 |
| R544 | REGISTERED / PENDING | INCOMPLETE | 324 |

That is 16 rows. R545 (`rounds.csv:325`) and R546 (`:326`) have no FINDINGS file, which is correct. `experiments/maker_exec_v1/` holds only `PREREG.md` and `PREREG.sha256`. `scripts/run_maker_exec.py` exists but R545 has not been run (F110 to F112 unresolved). R546 reads only at R514's read (30+ days of journal) and has no workflow owner.

Convention conflict: STATUS.md:497 says a row "lags its FINDINGS" by design because `rounds.csv` is append-only, and STATUS.md:496 says "Rows change status only with their frozen read". R547 and R548 were appended straight as `DONE / NULL` (`rounds.csv:327,328`), while 16 earlier rows stay PENDING after their read. One of the two conventions has to go.

Effect on tooling: `lane_census.py` counts R532 to R546 (15 rows) as `no-writer-recent`. 13 of them are finished one-shot reads, so the census overstates ownerless lanes.

Other open rows with FINDINGS and a stated result, which might also be closeable (check each against its PREREG decision rule): R372 (NULL in title), R507, R508, R511, R513 to R519, R522, R525, R526.

### 2b. Missing `prereg_sha`

Six rows have an empty `prereg_sha` (`rounds.csv` lines 2, 3, 4, 7, 20, 311):

| Row | Why |
|---|---|
| R143, R144 (lines 2, 3) | legacy imports, no experiment dir, no date, no trials |
| R180 (line 4) | ARMED, "old-session row", no folder |
| R183 (line 7) | legacy import, no folder |
| R184 (line 20) | PLANNED draft, never frozen; `experiments/battery_v1/` has no `PREREG.sha256` |
| **R531** (line 311) | **real gap.** `experiments/carry_meta_v1/PREREG.sha256` exists and the FINDINGS is written. The digest was never copied into the row. `python -m lab integrity` warns `REGISTRY_SHA_MISSING` on it. |

Format drift: of the rows that have a digest, 56 store an 8-character prefix and 265 store the full 64. Where a `PREREG.sha256` file exists, none of the stored values disagrees with it (checked for every row).

### 2c. Method rows pointing at wrong or missing round ids

Method ids are unique (no duplicates). Round ids are unique (no duplicates; no duplicate lane names, paths or digests).

1. 20 `rid` references in `methods.csv` point to rounds not in `rounds.csv`: R142, R153, R155 to R162, R166, R168 to R170, R174, R176 to R179, and R227. The registry's first row is R143 and the next is R180, so R145 to R179 do not exist there. These are legacy imports (M005, M008, M042, M054, M057, M058, M062, M067, M068, M070 to M072, M075 to M077, M080; lines 6, 9, 43, 55, 58, 59, 63, 68, 69, 71 to 73, 76 to 78, 81). R227 (line 55, M054) is a gap in the id sequence; the note says "reserved; no PREREG".
2. `M529` (`methods.csv:436`) is UNTESTED but links R474, which is RUNNING (`tltcarry_fwd`). Status lags.
3. `M324` (`methods.csv:296`) is TESTED with an empty `rid`. `lab/stress.py` exists, but no round is linked.
4. `M319` (`methods.csv:291`) is QUEUED with no `rid`, yet `R392` (`rounds.csv:223`, `reserved_batch3`) names M319 in its alpha split ("M319 0.001") as a read candidate.
5. Mentions in round notes with no matching method link. These may be innocent cross-references, so verify before editing: R249 notes M232 (links M011, M230; M232 is UNTESTED), R293 notes M315 (links M314), R430 notes M490 (links M484; M490 links R441), R388 notes M261 and M458 (links M461, which looks right).
6. `M571`, `M572` (`methods.csv:471, 472`) are correctly linked to R547, R548. No fault.
7. Method id space has 101 unused ids below the max: M252 to M259, M326 to M399, M413 to M424, M539 to M545. Four reassignment JSONs exist for some, so this is by design, but `registry/README.md` does not list the gaps.

Rounds with missing fields: R143, R144, R253 have no date (R253 is `rounds.csv:76`; its PREREG exists, and `cascmkt_v1` / `dow_v1` carry documented id reassignments). R143, R144, R181, R183 are DONE with no trials. Round ids have gaps: R145 to R179, R227, R254, R329, R334, R338 to R346, R350, R352, R357 to R361, R365, R366, R375 to R379, R381, R383, R393 to R399, R489 to R496 (not all are reserved or explained; `lab integrity` does not flag them).

Experiment dirs without a registry row (4 of 325): `copylead_data`, `forward_lag`, `propsim_v1`, `recorders`. None has a PREREG, so they are not rounds, but nothing says what they are.

### 2d. `python -m lab integrity`

Result: 327 registry rows, 321 local specs, 320 verified frozen, 1 planned draft; **0 errors, 14 warnings** (exit code 0).

| Warning | Rows |
|---|---|
| `REGISTRY_SHA_MISSING` | R143, R144, R180, R183, R184, R531 (6) |
| `EXPERIMENT_MISSING` (legacy import) | R143, R144, R180, R181, R182, R183 (6) |
| `REGISTRY_ID_MISSING` (PREREG has no "Registry id") | `experiments/allocation_v1/PREREG.md`, `experiments/unlocks_funding_bounds_v1/PREREG.md` (2) |
| INFO `PLANNED_DRAFT` | `experiments/battery_v1/PREREG.md` |
| INFO `REGISTRY_ID_REASSIGNED` | R255, R256 (documented) |

The method-queue section reported 500 aliases, 471 queue rows and 0 warnings. The web-search ledger had 78 rows, 0 errors and 5 `WEBSEARCH_SUSPECT` warnings (WS0046, WS0065, WS0067, WS0068, WS0070: `SEARCH_SUMMARY_ONLY` paired with `secondary` tier).

### 2e. `python scripts/lane_census.py`

118 open rows, listed in section 1. Detail by class: no-writer 29 (R406, R413, R499 to R531 except R509, R512, R514, R520, R524, R530, and so on; last commit 2026-11-10 to 11-25); no-writer-recent 15 (R532 to R546); codex 16 (R331, R372, R374, R400, R417 to R429); writer-lost-noted 12 (R184, R199, R224, R266, R268, R270, R272, R286, R355, R364, R369, R419); no-folder 1 (R180); workflow-dated 5 (R469, R474, R479, R480, R482, last commit 2026-11-11 to 11-12); workflow-quiet 3 (R404, R463, R467); workflow 37.

Of the 29 no-writer rows, R499 to R506 (8 rows, REGISTERED) and R507 to R529 (RUNNING, mostly "xfund_*" one-shot gap or carry reads) are almost all finished reads with FINDINGS (section 2a). R406 and R413 are real orphans: RUNNING since 2026-11-10 with a latest read of 2027-10-01 (STATUS.md:526).

### 2f. Forecasts (`registry/forecasts.csv`, 117 data rows)

No duplicate `row_id` or `forecast_id`, no resolve without a forecast, no probability outside [0, 1]. 65 forecasts, 43 resolves, 8 errata, 1 void; 21 pending according to `score_forecasts.py` (22 by raw count of forecasts without a resolve row). Seven pending forecasts date from 2026-11-25 and 2026-11-26 and cite `docs/reviews/open_questions.md`: F018, F019, F039, F040, F044, F046, F050. F110 to F112 wait on R545. F113, F114 wait on R514. F008 to F016 and F036 wait on forward reads.

---

## 3. Duplicate or overlapping code, dead code, untested scripts, orphan workflows

Inventory: `lab/` has 127 `.py` files (125 modules besides `__init__` and `__main__`). `scripts/` has 593 `.py` and 5 `.sh` files. `tests/` has 452 `test_*.py`. `.github/workflows/` has 33 files.

### 3a. Overlap in `lab/`

| Group | Evidence | Comment |
|---|---|---|
| Public venue clients: `lab/aster.py` (101 lines), `bitfinex.py` (93), `deribit.py` (126), `kraken.py` (153) | The same function surface (`prices`, `funding`, `mids`, `listed`, `book`, `register`) in all four. `_json` has an identical 17-line body in `lab/kraken.py:26` and `lab/carrylane.py:65` (AST-equal). | Real duplication. Worth a shared client for new venues only. Do not touch frozen lanes' code. |
| `lab/xfund.py` (268) and `lab/xfund_v2.py` (216) | Both define `daily_prices`, `load_daily`, `replay`, `window_start`, `net`. v2 docstring: "R275's rule with the three accounting fixes of the 2026-11-04 ..." | Two live forks of one book. 28 scripts import v1 and 17 import v2; `carrylane`, `levcarry`, `sizecarry`, `equation_data` import v1. |
| `lab/runtime.py` (417), `runtime_takeover.py` (140), `runtime_transport.py` (180), `paper_transport.py` (180) | `fence` defined in `fred_quote_scope`, `paper_transport`, `runtime_transport`; `digest` in four modules. `scripts/quant_runtime.py` (220), `_v2` (176), `_v3` (214), `_v4` (247) back four separate hourly workflows. | Codex-era runtime stack, versioned by copy. |
| Cost modelling: `carry_snapshot_cost`, `executable_quotes`, `execution_envelope`, `fee_routes`, `fee_evidence`, `eea_execution`, `cde_carry_screen`, `carry_execution`, `spot_quote_costs`, `kraken_carry` | All "conditional" book-walk or cost arithmetic with similar docstrings; `walk` is defined in `executable_quotes`, `inverse_cash`, `kraken`. | Overlapping scope. Needs a map, not a merge. |
| Statistics: `lab/stats.py` (25), `inference.py` (232), `engine.nw_t` (`lab/engine.py:222`), `tearsheet.newey_west_t` (`lab/tearsheet.py:55`), `atlas.nw_skip` (`:171`) | 21 `def` names containing `nw` or `newey` across `lab`, `scripts` and `experiments` (14 in `scripts/run_*.py` and `forward_seq.py`). `stats.py:1` states the intent: "Check parity against a lane's own implementation before replacing it." | Mostly intentional, because frozen lanes keep their own estimator. Duplication in `lab/` alone (stats, engine, tearsheet) is cheap to fix. |
| Panel/feature stack: `daily`, `data`, `panel`, `flow`, `flowfeat` | `build` is defined in four of them. | minor |
| Margin: `lab/margin.py` (54), `mexc_margin.py` (242), `sizing.py` (63) | `mexc_margin` and `sizing` are imported only by tests. | see dead code |

### 3b. Dead or unreferenced code

- `lab/markets.py:78` `fetch_all` is referenced nowhere in any `.py` file (one hit: its own definition).
- 28 `f_*` functions in `lab/features.py` look unreferenced by name, but `lab/features.py:274` builds `FAMILIES` from `globals()`, so they are live.
- Six `lab/` modules are imported only by tests: `coverage`, `forecast`, `input_contracts`, `markbars`, `mexc_margin`, `sizing`. `forecast` is the library for M570 (queued). `markbars` and `mexc_margin` are for "a future registered M265 follow-up". They are not dead, but nothing uses them yet.
- Scripts: `fetch_oracle_echo.py` and `fetch_rth_night.py` are mentioned nowhere (new, untracked). 170 more scripts have no reference from code, workflow, shell or docs-index, but all appear in a PREREG, FINDINGS or `docs/reviews/*.md`. 80 are `run_*` drivers, 32 `fetch_*`, 20 `check_*`. These are one-shot frozen drivers, so they are retained evidence, not dead code. Archiving them would break "rerun to verify" paths.

### 3c. Scripts with no tests

265 of 593 scripts have no test reference (searched `from scripts import`, `scripts.<name>`, `scripts/<name>.py` in `tests/`). Of the 76 scripts that a workflow or shell script invokes, 26 are untested: `clock_check`, `forward_announce`, `forward_carry`, `forward_mexc`, `forward_mexc_sq`, `forward_seq`, `forward_tick`, `forward_usopen`, `forward_vt`, `forward_xfund_bg`, `forward_xfund_eea3`, `forward_xfund_kc`, `forward_xfund_lt`, `handover`, `record_cuho`, `record_digest`, `record_futroll`, `record_notices`, `run_asiaclose_c`, `run_flow_hl`, `run_flow_hlstock`, `run_futroll`, `run_hip3carry`, `run_jlphedge`, `run_tltcarry`, `run_xvroll`. In `lab/`, `flow.py` and `flowfeat.py` have no test (`flowfeat` is imported by 18 scripts, including `forward_tick.py`).

### 3d. Tests that never run under `lab check` / `scripts/check.py`

`scripts/check.py:119` discovers only `tests/` (`discover(str(ROOT / "tests"), top_level_dir=ROOT)`). `--suite full --list` gives 3,624 tests (matches the 3,624 counted by unittest discovery under `.venv`; the CI run of 2026-12-04 selected 3,548).

1. **11 test files use bare pytest-style functions (30 `def test_*` in total), so unittest collects none of them:** `test_carry_meta` (3), `test_check_wknd_depth` (3), `test_check_wknd_power` (3), `test_measure_daily_vrp` (4), `test_precommit_guard` (2), `test_read_q01_variational` (2), `test_record_variational` (2), `test_run_closeclock` (2), `test_score_forecasts` (3), `test_stake_watch` (3), `test_verify_citations` (3). Pytest is not installed in `.venv` and not in `requirements-test.in`; nothing in `.github/`, `AGENTS.md` or `CLAUDE.md` mentions it. Some use `tmp_path`, a pytest fixture, so unittest cannot run them even by hand. These tests cover forecast scoring, citation checks and the pre-commit guard. I did not run them.
2. **2 test modules fail to import in the locked environment:** `tests/test_carrycost_hist.py` and `test_carrycost_hist_v2.py` import `scripts.run_carrycost_hist` / `_v2`, which `import requests` at top level (`scripts/run_carrycost_hist.py:41`, `run_carrycost_hist_v2.py:42`). `requests` is not in `requirements-test.in` or the lock (0 hits). HANDOVER.md:Section 2 says this openly for `fetch_*` scripts but not for tests. These two files are 9 tests that always error in CI.
3. **The CI gate is red.** `checks.yml` run 47242991910 (2026-12-04, this branch): step "Full Python gate" failed. From the job log: the two `requests` import errors above; `tests.test_doc_indexes.DocIndexTests.test_root_index_lists_every_doc` ("Lists differ", `docs/OWNER_LEDGER.md`, `docs/methods/...` missing from the root index; the working tree has an uncommitted `README.md` edit that adds these entries); and `test_read_on_an_empty_journal` in `tests/test_forward_xfund_bfx.py` (8 != 0) and `tests/test_forward_xfund_dhl.py` (11 != 0). `Ran 3545 tests in 449s`. Of 871 `checks.yml` runs, 350 succeeded; the last success was on 2026-11-14 (branch `m479-anytime-monitor`). The 30 most recent runs (2026-11-16 to 2026-12-04) all failed. I only read the log of the latest run, so I cannot say the 11-16 failures had the same causes.
4. Only 13 of 452 test files are wired into the new `research/test_manifest.json` (235 of 3,624 tests). That manifest is untracked.

### 3e. Workflows with no registry owner

A workflow has an owner here if `lane_census` names it in an open round. Not named by any open row:

| Workflow | Trigger | Last run (via API) | Comment |
|---|---|---|---|
| `quant-runtime.yml`, `quant-paper-priority.yml` | cron `17 * * * *` (both, same minute) | 2026-12-06 | Codex runtime, four hourly workflows (~96 runs a day). STATUS.md:510 says retire; not done. No registry row owns them (R420 to R429 are "codex" class). |
| `quant-participant-runtime.yml`, `quant-quote-runtime.yml` | cron `37 * * * *`, `47 * * * *` | 2026-12-06 | same |
| `claude-cboe-recorder.yml`, `claude-cuho-recorder.yml`, `claude-futroll-recorder.yml`, `claude-okx-recorder.yml`, `claude-hlvaults-recorder.yml` | cron, daily to weekly | 2026-12-05 (hlvaults 2026-11-29) | recorders with no round id. They write the `claude/*-data` branches. Plausibly intended, but no document says who reads them. |
| `claude-xyz-books.yml` | cron `7,27,47 * * * *` | not checked | recorder family for R448 etc.; tied to R371 only through `claude-clock.yml` comments |
| `claude-clock.yml` | cron `3 */3 * * *`, dispatches the other two | 2026-12-06 | infrastructure; its header (lines 2 to 9) names R200, R448, R451, R453, R458, R371 |
| `claude-venue-probe.yml` | `workflow_dispatch` only | 1 run, 2026-11-10 | one-off; candidate for removal |
| `free-ai-agent.yml` | issue and PR review comments | 491 runs, last `skipped` on 2026-12-01 | no owner in the registry. It fires on every issue comment, so each comment on room #7 starts a run that is skipped |
| `claude-book-costs-recorder.yml` | `workflow_dispatch` only since 2026-11-30 | | owner R404 (`workflow-quiet`). |
| `checks.yml`, `research-tests.yml` (untracked) | pull_request | | CI |

`claude-asiaclose-c`, `claude-tltcarry`, `claude-hip3carry`, `claude-futroll`, `claude-xvroll` are `workflow-dated` (last commit 2026-11-11 to 11-12) and fire on yearly crons (February or May, November): by design, but they run unattended with no recent test.

All scripts named inside workflows exist (checked every `scripts/*.py|sh` token).

---

## 4. `lab/test_manifest.py` and unittest discovery

Short answer: yes, the name collides with the default discovery pattern, and `python -m unittest discover` imports the module. It produces zero tests today, so the cost is name confusion plus a latent trap.

Evidence (loader listing only, no test was executed; `unittest` has no `--dry` flag, so I used `TestLoader().discover(...)`, which imports modules but runs nothing):

| Start | Tests collected | `lab.test_manifest` in `sys.modules` afterwards | Tests from `lab.test_manifest` |
|---|---|---|---|
| `discover('.')` (what bare `python -m unittest` or `python -m unittest discover` does from the repo root) | 3,624 | **True** (`/projects/sandbox/T/lab/test_manifest.py`) | 0 |
| `discover('tests', top_level_dir='.')` (what `scripts/check.py:119` and AGENTS.md:41 `python3 -m unittest discover -s tests -t .` do) | 3,624 | False | 0 |

- `lab/` is a package (`lab/__init__.py`) and `lab/test_manifest.py` matches `test*.py`, so root-level discovery imports it.
- The module has 0 `TestCase` subclasses (checked with `issubclass` on `vars(module)`), no `load_tests`, and its import has no side effects (it only imports `lab.prereg`, `lab.registry`, `lab.runtime`). Today that makes the import harmless.
- The latent trap: if anyone adds a class that inherits `unittest.TestCase`, or a `load_tests`, to a `lab/test_*.py` file, root-level discovery runs it but `lab check` will not. Under pytest (not installed), the default `python_files = test_*.py` would also collect `lab/test_manifest.py`.
- Three different artifacts share the stem: `lab/test_manifest.py` (1,156 lines, library), `tests/test_test_manifest.py` (695 lines, its tests), `research/test_manifest.json` (177 lines, the data). The import is `from lab import runtime, test_manifest` at `scripts/research_tests.py:28`.
- With the system `python` (3.11) root discovery shows 312 `_FailedTest` holders because numpy is missing, which is an environment effect. With `.venv/bin/python` (3.12) it shows 2 (the `requests` ones in 3d).

Suggested rename: `lab/research_manifest.py`. It touches `scripts/research_tests.py:28`, `tests/test_test_manifest.py`, and `lab/__main__.py:11` (the `research` tool entry, not the module). All of these are uncommitted in another session, so coordinate before moving anything.

---

## 5. Data hygiene

`.gitignore` ignores `/data/` (line 11 of the diff context: `/data/`), `/.venv/`, `/.cache/`, `experiments/*/cache/`, `experiments/*/data/`, `results/*.npy|parquet|npz`, `dashboard/data/`, several large results CSVs, and the `model_journals` dirs of R323 to R327, `experiments/stock_carry_v1/inputs/cash_*.parquet`. `git ls-files data | wc -l` is 0.

This checkout contains only three entries under `data/`: `data/oracle_echo` (31 files, 6 MB), `data/rth_night` (176 files, 9 MB), `data/.lighter_api.lock`. Everything else is absent. `python scripts/handover.py status` reports 84 `absent` and 2 `UNCLASSIFIED`: `data/oracle_echo 6 MB: add it to registry/data_manifest.csv` and `data/rth_night 9 MB: add it ...`.

### Frozen PREREG inputs that depend on ignored data

Method: scanned every `experiments/*/PREREG.md` and `spec.toml` (321 PREREGs) for `data/...` paths. 155 name at least one `data/` path. 137 of those 155 also contain a 64-hex digest, so a lane re-run verifies its inputs and refuses a file that differs. 106 distinct top-level `data/` folders are cited. Only 45 have a `docs/provenance/*.json` receipt. Only 6 experiment dirs carry their own `inputs/`, `snapshots/` or receipts.

Classification via `registry/data_manifest.csv` (85 rows: REFETCH 49, RECORDED 22, DERIVED 8, SCRATCH 5, LICENSED 1; 44 rows have an empty `provenance` column):

| Class | Folders cited most | PREREGs that cite it |
|---|---|---|
| REFETCH | `fundingRate` (28), `klines_1h` (23), `klines_1m` (15), `deribit_trades` (11), `mexc_hist` (7), `hyperliquid` (6), `lighter_hist` (6) | 77 |
| RECORDED (cannot be refetched) | `recorders` (19), `tape` (3), `hft` (3), `commodity_perps` (3), `lighter_trades` (3), `rawtape` (2), `squeezemetrics` (2), `unlocks` (2), `boros`, `option_expiry` | 37 |
| DERIVED | `daily` (12), `research` (7), `book_symbols.txt`, `spot_pairs.json` | 21 |
| LICENSED | `databento` (11) | 11 (ES futures and CME roots: R501 to R506, R528, R529, M568 to M569 dependents) |
| Not in the manifest | 50 folders (see below) | 50 |

The "not in the manifest" count is an upper bound: a few hits are prose words, not paths (`data/model`, `data/accounting`, `data/calculation`, `data/dependencies`, `data/numerical`, `data/execution`). Real unlisted folders cited by PREREGs include `data/mexc` (4 PREREGs), `deribit_perps`, `equations_v1`, `equations_v2`, `hip3list`, `lighter_wknd`, `rebalfront`, `xyz_ns`, `xyz_wknd`, `kraken_mk2`, `kraken_mk3`, `kraken_mk4`, `kraken_passive`, `okx_kokx_v1`, `okx_branch_20261120`, `bitfinex_hist`, `aster_hist`, `klines_5m`, `gap_ext_20261117`, `carrycost_hist`, `carrycost_hist_v2`, `xyz_premium`, `usdt_mints`, `oracle_echo`, `rth_night`. Roughly 93 of the 155 PREREGs depend on RECORDED, LICENSED or unlisted data. 62 depend on REFETCH or DERIVED only.

Specific cases:

- **R547 `oracle_echo_v1`** pins 22 `data/oracle_echo/...` files by sha256 in `PREREG.md:43` onward. **R548 `rth_night_v1`** pins 175 `data/rth_night/...` files (from `PREREG.md:57`). I re-hashed both sets against the local files: 22 of 22 and 175 of 175 match. Neither folder is in `data_manifest.csv`, neither has a `docs/provenance/*.json`, and the fetchers (`scripts/fetch_oracle_echo.py`, `scripts/fetch_rth_night.py`) are untracked. Until those are committed, a fresh clone has the PREREG hashes and nothing to reproduce them from.
- **R541 `carry_reselect_v1`** uses `data/mexc_hist`. `rounds.csv:321` says "data/mexc_hist refetched, R275's MEXC sets do not reproduce". A refetch no longer returns the frozen files (the MEXC API keeps a sliding window). STATUS.md:101 repeats this.
- **R543 to R546** (`maker_*`): R544 cites `data/kraken_mk2` and `data/kraken_probe/orders_retention_20261028T214031Z.json`, R545 `data/kraken_mk3`, R546 `data/kraken_mk4`. None of these folders is in the manifest. They are recorded Kraken executions, so they are not refetchable.
- **R436 `stock_carry_v1`**: `.gitignore` excludes `experiments/stock_carry_v1/inputs/cash_daily.parquet` and `cash_events.parquet` (Yahoo data). The sha256 are in the PREREG and in `inputs/cash_receipts.json`. A fresh clone has hashes but not the files, and a refetch will not match.
- LICENSED: Databento (CME) needs the owner's key. `data_manifest.csv` row `data/databento` points to `python -I scripts/fetch_cmelead.py fetch`. HANDOVER.md Section 3 estimates 8 MB and about $0.68.

### How a fresh clone could reproduce them

`docs/HANDOVER.md` section 3 and `scripts/handover.py`:

1. `git clone -b claude/yo-9a1k5w ...`, `uv pip sync --require-hashes requirements-test.lock` (note: `requests` missing from the lock; fetchers need it).
2. `python scripts/handover.py status` (disk against manifest) and `python scripts/handover.py commands --missing` (58 output lines, one restore command per absent folder). REFETCH folders come back via `python -m lab.data build ...`, `scripts/fetch_mexc_history.py`, `fetch_spot.py`, `fetch_extra.py`, `fetch_macro.py` and the like.
3. RECORDED folders come from the remote branch `origin/data-archive` (exists; `handover.py restore`). `data/news` is deliberately not on it. HANDOVER.md says the archive is not complete: it hit its budget and files were "NOT ARCHIVED (over budget)"; I did not verify its current coverage.
4. The `claude/*-data` branches (`book-costs-data`, `cboe-chain-data`, `cuho-data`, `futroll-data`, `hl-vaults-data`, `okx-xperp-data`, `xyz-books-data`) hold the GitHub recorders' output, but `data_manifest.csv` does not map them to `data/` paths.
5. After a restore, compare with `docs/provenance/<folder>.json`. A frozen lane refuses files whose sha256 differs. HANDOVER.md states the consequence: if the originals are lost, that lane must be re-run as a new lane with a new id.

Gaps in this procedure:
- The manifest lacks about 25 real folders that PREREGs cite (list above), so `commands --missing` cannot print a recipe for them.
- 44 of 85 manifest rows have no provenance receipt.
- Nothing ties each PREREG to the receipt that verifies its inputs. Reproducing "R5xx" means reading its PREREG and guessing the folder.

---

## 6. Prioritized cleanup list (15 items)

Effort: XS under 15 min, S under 2 h, M half a day, L more than a day. Risk is the chance of breaking a frozen result, a workflow or another session's work.

| # | Item | Where | Effort | Risk |
|---|---|---|---|---|
| 1 | **Make the CI gate green.** Add `requests` to `requirements-test.in` and regenerate the hashed lock, or move the top-level `import requests` into the functions that use it. Fix `test_doc_indexes` (the pending `README.md` edit likely does it). Look at `test_read_on_an_empty_journal` in `test_forward_xfund_bfx` and `_dhl` (8 != 0, 11 != 0). Also check why 11-16 failed. | `scripts/run_carrycost_hist.py:41`, `run_carrycost_hist_v2.py:42`, `requirements-test.in`, `requirements-test.lock`, `tests/test_doc_indexes.py`, `tests/test_forward_xfund_{bfx,dhl}.py` | M | Low. Lock regeneration needs `uv` and network. |
| 2 | **Decide the status convention for finished reads, then apply it.** Either flip R528, R529, R531 to R544 (16 rows) to DONE with the FINDINGS verdict, or state in `registry/README.md` that REGISTERED/PENDING stays and teach `lane_census.py` a `read-done` class. R547 and R548 were appended as DONE, so the current practice is split. | `registry/rounds.csv:308,309,311 to 324`, `scripts/lane_census.py`, `docs/STATUS.md:496 to 497` | S | Medium. Registry is append-only by contract; use the registry code path. |
| 3 | Put the digest in R531's row. The value is in `experiments/carry_meta_v1/PREREG.sha256`. | `registry/rounds.csv:311` | XS | Low. Clears the only non-legacy integrity warning. |
| 4 | **Commit R547 and R548 as a unit.** `experiments/oracle_echo_v1`, `experiments/rth_night_v1`, the four scripts, the registry rows, and add `data/oracle_echo` and `data/rth_night` to `data_manifest.csv`, with `docs/provenance/oracle_echo.json` and `rth_night.json` (`handover.py status` currently prints two UNCLASSIFIED errors). Do the same for R542's untracked FINDINGS and results. | working tree | S | Low. This is another session's work; confirm it is done before committing. |
| 5 | **Rewrite or retire the stale status pages.** STATUS.md:3, 439, 472, 477 to 483, 487, 509, 510 from the current census and registry. Consider moving the "En bref" diary (lines 11 to 433) to `docs/reviews/` and keeping STATUS.md to sections 1 to 5. | `docs/STATUS.md` | M | Low. French-language owner text, so the owner's wording should be kept. |
| 6 | **Decide what `docs/PANEL.md` is.** Either run `scripts/panel.py` in a GitHub workflow (the only durable runner), or stop committing the file and point the docs at `lane_census.py`. Its numbers are 18 days old and wrong (275 vs 327 rounds; 17 vs 72 lanes). | `docs/PANEL.md`, `lab/operations.py:115`, workflows | S | Low |
| 7 | **Retire or assign an owner to the four `quant-*` workflows.** STATUS.md:510 already scheduled this for 2026-11-19. Two of them fire at the same minute (`17 * * * *`). ~96 runs a day. | `.github/workflows/quant-*.yml` | S | Medium. Disabling stops the Codex health reports. Needs the owner's yes. |
| 8 | **Make the 30 pytest-style tests run, or delete them.** Easiest is to rewrite the 11 files as `unittest.TestCase` (replace `tmp_path` with `tempfile.TemporaryDirectory`). Alternative: add `pytest` to the lock and a CI step. | `tests/test_{carry_meta,check_wknd_depth,check_wknd_power,measure_daily_vrp,precommit_guard,read_q01_variational,record_variational,run_closeclock,score_forecasts,stake_watch,verify_citations}.py` | S to M | Low. Some tests may fail on first run (never exercised in CI). |
| 9 | Rename `lab/test_manifest.py` to `lab/research_manifest.py` (and update `scripts/research_tests.py:28`, `tests/test_test_manifest.py`, `research/test_manifest.json` references). | `lab/test_manifest.py` | S | Low. Untracked and in another session's hands, so ask first. Alternative with no rename: add `lab/test_*.py` to a documented note and make `scripts/check.py` fail if one has `TestCase`. |
| 10 | Fix method-row links: `M529` status vs R474 (`methods.csv:436`), `M324` rid (`:296`), `M319` vs R392 (`:291`); verify the notes-only mentions (R249 / M232, R293 / M315, R430 / M490). For the 20 `rid` refs to nonexistent rounds, add one note in `registry/README.md` saying R145 to R179 and R227 are legacy and unregistered. | `registry/methods.csv`, `registry/README.md` | S | Low to medium. The queue is coordinated by row. |
| 11 | Backfill the 56 eight-character `prereg_sha` values to full 64-hex digests from each `PREREG.sha256`. All 56 already agree with their files. | `registry/rounds.csv` | S | Low to medium. Registry edit; add a verifier first. |
| 12 | Complete `registry/data_manifest.csv`: add the ~25 real unlisted folders cited by PREREGs (section 5), fill the 44 empty `provenance` cells, and add a `restore` line for the `claude/*-data` branches. Add a check that every `data/<x>` token in a frozen PREREG resolves to a manifest row. | `registry/data_manifest.csv`, `scripts/handover.py`, `scripts/data_provenance.py` | M | Low |
| 13 | Add tests for the 26 untested scripts that workflows invoke, starting with `forward_tick`, `record_notices`, `record_digest`, `forward_carry`, `forward_mexc`; and `lab/flowfeat.py` (18 importers). | `tests/` | L | Low. Needs fixtures with no network. |
| 14 | Mark historical docs with a one-line `SUPERSEDED` banner pointing at STATUS.md and the registry: `LEADS.md`, `EDGE_SCOREBOARD.md`, `MAP.md`, `METHODS_QUEUE.md`, `ROOM.md`, `OPERATIONS.md` body. Remove `claude-venue-probe.yml` (1 run, 2026-11-10); note an owner for the five data recorders in `docs/OPERATIONS.md`. | `docs/*.md`, `.github/workflows/claude-venue-probe.yml` | S | Low. `tests/test_doc_indexes.py` checks the doc index, so run it after moving anything. |
| 15 | Consolidate shared plumbing in `lab/` for **new** lanes only: one `_json` retry helper (identical bodies at `lab/kraken.py:26` and `lab/carrylane.py:65`), one venue-client base for `aster`, `bitfinex`, `deribit`, `kraken`; decide whether `xfund_v2` supersedes `xfund`; delete `lab/markets.py:78 fetch_all`. | `lab/` | L | **High** if done to files that frozen lanes import (PREREGs pin code versions through `code_version`). Do not touch `lab/xfund.py` or `lab/carrylane.py` behaviour. Leave last. |

---

## Not done, and limits

- I did not run `python -m lab check` (a full run takes about 7.5 min in CI) or any test. Test counts come from listing, and the CI failure reasons come from the log of one run (47242991910).
- I did not run the 30 pytest-style test functions (pytest is not installed in `.venv`).
- STATUS.md line numbers refer to the checkout at HEAD plus the working tree as read on 2026-12-06. Other sessions were editing `README.md`, the registry and `lab/` while I worked, so counts for those may shift.
- Script and lab import graphs are regex-based (`from lab import`, `lab.<name>`, `scripts/<name>.py`, `scripts.<name>`); dynamic imports and `importlib.util.spec_from_file_location` loads (used by `tests/test_score_forecasts.py`) are not seen, so "no test reference" may overstate by a small number.
- I did not verify the contents or coverage of `origin/data-archive` or the `claude/*-data` branches, and I did not check the 2026-11-16 CI failures' causes.
- The "not in manifest" folder count (50) includes a handful of prose false positives; the real number is nearer 40.
