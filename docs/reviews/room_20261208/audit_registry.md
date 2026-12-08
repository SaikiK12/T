# Registry truth and experiment-folder audit, 2026-12-08

## Scope and what I checked / did not check
- Checked (read-only): `registry/rounds.csv` (326 rows), `registry/forecasts.csv` (132 rows), `registry/methods.csv`
  (466 rows), `registry/refresh_queue.csv` (14 items), `registry/lane_families.csv` (326 rows), `lab/registry.py`,
  `docs/GATES.md` reads table, `docs/reviews/room_20261125/label_caveats.md` (the lab's caveat file; there is no
  `docs/reviews/label_caveats.md`), `experiments/*` folder existence of PREREG.md and FINDINGS.md only, git history of
  `registry/rounds.csv` and `registry/forecasts.csv`.
- Read a few FINDINGS/PREREG/STATUS lines to quote claims (`experiments/reserved_batch2/FINDINGS.md`,
  `experiments/xyzbal_fwd/PREREG.md`, `docs/STATUS.md`).
- Did NOT open anything under `experiments/*/journal/`, `data/*/reserved/`, or `experiments/dexvault_v1/results/forward_status`.
  Did NOT run `scripts/lab_board.py` or any runner. Did NOT verify the numbers inside results. Did NOT check
  `registry/forecasts.csv` `p` values against base rates. Did NOT check the 29 scripts that read `rounds.csv` beyond
  their call sites.
- Commands used (all read-only):
  - `python3 -I -c` with `csv.DictReader` on `registry/rounds.csv` for status/verdict counts, duplicate ids, folder
    existence (`os.path.isdir`), `FINDINGS.md` presence for open-status rows, trial sums, id gaps, DONE+PENDING rows.
  - `python3 -I -c` over `experiments/` (listdir; `os.path.exists` for `PREREG.md` and `FINDINGS.md` only).
  - `python3 -I -c` over `registry/forecasts.csv` (forecast ids vs resolve/erratum/void rows).
  - `grep -n "def " lab/registry.py`; `grep -rln "rounds.csv" scripts lab --include=*.py` (29 files).
  - `git log -p --format= -- registry/rounds.csv | grep -c '^-R[0-9]'` returned 0 (no row ever removed or edited
    in place in 50 commits); the same for `registry/forecasts.csv` returned 0.

### Counts
- `rounds.csv` status: DONE 202, RUNNING 71, REGISTERED 46, ABANDONED 5, ARMED 1, PLANNED 1 (326).
- `rounds.csv` verdict: NULL 128, PENDING 126, PARTIAL 48, CONFIRMED 13, DATA_PASS 11.
- Duplicate ids: none. Id gaps in 143..547: 79 (145-179 are all absent; also 227, 254, 329, 334, 338).
- Rows with a blank `trials`: 6 (4 DONE, 1 ARMED, 1 PLANNED). Blank `date`: 3 (R143, R144, R253).
- Rows with status REGISTERED, RUNNING or PLANNED whose folder has a `FINDINGS.md`: **63**.
- Rows whose folder does not exist: **6** (R143, R144, R180 ARMED, R181, R182, R183).
- DONE rows with verdict PENDING: 5 (R310, R311, R367, R370, R466).
- `experiments/`: 324 folders. Folders with no registry row: 4 (`copylead_data`, `forward_lag`, `propsim_v1`,
  `recorders`). Folders with PREREG.md but no FINDINGS.md: 58 (38 named forward/holdout/paper; 20 others). Folders
  with FINDINGS.md but no PREREG.md: 0.
- `forecasts.csv`: 72 forecast rows, 51 resolve, 8 erratum, 1 void. No duplicate forecast ids. Forecasts with no
  resolve and no void: **20**. No due-date column exists.
- `program_trials()` total: **9,785,839**; R192 alone is 8,320,806 (85%); the rest 1,465,033.

## Findings

| id | sev | path:line | quote | problem | fix | hours |
|---|---|---|---|---|---|---|
| RG01 | high | registry/rounds.csv:186 | `DONE,CONFIRMED,1,74cfb3e0` | R391 (reserved batch 2) is registered CONFIRMED, but its FINDINGS says "**Verdict: PASS, but small.**" (experiments/reserved_batch2/FINDINGS.md:3) and an audit note says the engine never counted dYdX/Lighter days as fresh (FINDINGS.md:82). The verdict is not in `label_caveats` (no R391 in docs/reviews/room_20261125/label_caveats.md). `docs/STATUS.md:613` then cites "+0.7 to +2.5%/yr (R391, R392)" as evidence. | Caveat R391 in label_caveats; reconcile the verdict vocabulary (PASS is not in `VERDICT`, lab/registry.py:12); add a status event that records the audit. | 1.5 |
| RG02 | high | registry/rounds.csv:5 | `DONE,CONFIRMED,,d07ca6d6` | R181 "unlock short" is CONFIRMED but folder `experiments/unlocks_deep` does not exist. No PREREG or FINDINGS can be audited. The `unlocks_*` folders present are `unlocks_daily_v1`, `unlocks_funding_bounds_v1`, `unlocks_fwd`, `unlocks_v1`. | Find the real folder (or the restored PREREG/FINDINGS) and repoint `path`; if lost, downgrade the verdict to PENDING and caveat it. | 1 |
| RG03 | high | registry/rounds.csv:4 | `364 tickets appended 2026-10-12T19:23Z` | R180 is still ARMED with a "Go-real gate after 20 scored", but its folder `experiments/unlocks_sf` is absent and `docs/STATUS.md:532` says "its forward was replaced here by R266". A live go-real gate can be read from a row whose lane was retired. | Set R180 to ABANDONED (or the replacement) through a status event; make the go-real gate list ARMED rows only when their folder exists. | 0.5 |
| RG04 | high | lab/registry.py:99 | `Total trials across all rounds: the denominator` | `program_trials()` returns 9,785,839. R192's 8,320,806 is 85% of it, and R192's notes (rounds.csv:23) do not say how that count is made. Scripts read this as the denominator for significance: `scripts/edge_map.py:44` ("its t-statistic is read against `registry.program_trials()`"). One row sets every program-wide threshold. | Decide whether R192's count is real independent trials; if not, correct the row; report the denominator per family (`scripts/registry_haircut.py` already does this) and keep the program total as a log only. | 3 |
| RG05 | high | lab/registry.py:60 | `def append(path, /, id=None, **fields) -> str:` | There is no status-update function: the only functions are `_lock`, `rows`, `_check`, `append`, `validate`, `program_trials` (`grep -n "def " lab/registry.py`), and `append` only adds rows. The git history shows 0 removed rows, so no row has ever been edited. 63 REGISTERED/RUNNING/PLANNED rows have a FINDINGS.md (e.g. R286 `RUNNING,PENDING,10,` at line 105 with a FINDINGS file), and 5 DONE rows keep verdict PENDING (R310, R311, R367, R370, R466). Statuses are stale by construction. | Append-only status ledger (see Enhancements E01). | 12 |
| RG06 | high | docs/GATES.md:90 | `Batches 2 (R391) and 3 (R392) are in` | Confirmed: the reads table has batch 1 and Kraken 1 only, and says "this table was not updated for them". Read counts are therefore wrong. R392 notes say "read 2 of 4 of the 2020 and Gate samples" (rounds.csv:223) while the table says `2020 1/4, Gate 1/4` (GATES.md:87). R391 read KuCoin, dYdX and Lighter (rounds.csv:186); the table says "KuCoin and dYdX 0/4". The read budget (4 per sample) is the guard against reuse, so the table must be exact. | Rebuild the reads table from `rounds.csv` notes plus a per-sample counter; add a check in `validate()` that a batch's reads match the table. | 2 |
| RG07 | high | registry/rounds.csv:223 | `read 2 of 4 of the 2020 and Gate samples` | See RG06. Batch 3 is PARTIAL in the registry (`DONE,PARTIAL,3,aea63caf`) and absent from the lab's reads table. Any future batch counts reads from a table that is wrong. | Same as RG06. | (in RG06) |
| RG08 | medium | registry/forecasts.csv:17 | `PREREG forecast; a later dated note revised it` | F016 (R530 xyzbal_fwd passes) and F036 (its revision to 0.23) have no resolve row. R530 is RUNNING. Its PREREG says the first scored weekend is "Friday 2026-12-04" (experiments/xyzbal_fwd/PREREG.md:8), which has passed. A pass verdict needs the rule's full number of weekends, so "overdue" is not established; the due date is simply not recorded. | Add a `due_utc` column to `forecasts.csv` and fill it from each PREREG; score due forecasts first. | 1 |
| RG09 | medium | registry/forecasts.csv:19 | `F018,forecast,O2-ratio,2026-11-25` (voided by F035, line 36) | 20 forecasts have no resolve or void (F018 is voided): F008-F016, F019, F036, F039, F040, F044, F046, F050, F113, F114, F121, F122. Eight of them (F008-F015, written 2026-11-24) forecast R509-R527; those rounds are RUNNING with registration dates 2026-11-18..23 (rounds.csv:289, 310). No column gives a due date, so none can be flagged as overdue by the file itself. | Add `due_utc`; add a list of overdue forecasts to `lab_board.py`. | 1.5 |
| RG10 | medium | registry/refresh_queue.csv:10 | `the 6 dangling paths were never committed` | Q9 is marked done, yet its own text says the caveat is unfinished. Q9 also says method statuses "M081 ... updated in methods.csv", but M081 is still BLOCKED (registry/methods.csv:82, "Partly: data/hft/trades, 7 days"). That is the L082 failure: a BLOCKED claim for data the lab holds. | Set M081 to PARTIAL/TESTED with R534 as rid; reopen Q9 for the six paths. | 1 |
| RG11 | medium | registry/refresh_queue.csv:7 | `v2 shadow lanes for the v1 forward carry lanes` | 7 of 15 lines do not parse to 6 fields (lines 3, 6, 7, 12, 13, 14, 15). Unquoted commas in `item`/`why`/`status` shift columns: Q5 and Q6 have no parseable `opened` date. Any reader using `csv.DictReader` gets wrong statuses. Open items as parsed: Q6, Q7 (partly done), Q12 (opened 2026-12-03, 5 days), Q13 and Q14 (opened 2026-12-07, 1 day). | Quote every field; add a parse check to `lab_board.py`. | 0.5 |
| RG12 | medium | registry/rounds.csv:131 | `R310,2026-10-24,equations_v1` | R310, R311, R367, R370 and R466 are DONE with verdict PENDING. Their FINDINGS (where present) hold verdicts that the row does not. | Set verdicts by status event after reading each FINDINGS. | 1.5 |
| RG13 | medium | registry/rounds.csv:194 | `R408,2026-11-05,vrpsell_v1` | ABANDONED rows R347 and R408 have a PREREG and no FINDINGS, so the reason for abandoning is not on the folder. R408 also carries verdict NULL. | Require a one-line FINDINGS.md on ABANDONED (a `validate()` rule). | 0.5 |
| RG14 | medium | lab/registry.py:47-48 | `if row["status"] not in STATUS:` | `_check` does not verify that `path` exists, so the six rows with missing folders were accepted. Nothing checks FINDINGS presence on DONE. | On append, require the folder (or an explicit `path_missing` note); on DONE, require FINDINGS.md. | 1 |
| RG15 | low | registry/rounds.csv:2 | `Not actionable. FINDINGS and ROADMAP entry written.` | R143 is DONE with that note, but `experiments/funded` does not exist (R144 likewise). The FINDINGS the note refers to is not in the repo. | Restore or point to the file; if none, status ABANDONED. | 0.5 |
| RG16 | low | registry/rounds.csv:23 | `8320806,c2fc9afe` | R192 trial count needs a note saying how it is counted (grid, clock x crowd x market x flow, or bars). Without it RG04 cannot be judged. | Add a `trials_basis` note. | 0.5 |
| RG17 | low | registry/rounds.csv:76 | `R253,,optimizer_v1` | Blank date on R143, R144, R253; date order is not monotonic (R308 2026-10-22 before R258 2026-10-20). `date` means registration in some rows and something else in others. | Document `date`; backfill from git. | 0.5 |
| RG18 | low | experiments/ (directory listing, no line) | (listing: `copylead_data`, `forward_lag`, `propsim_v1`, `recorders`) | Four folders have no registry row (`copylead_data/hyperliquid`, `forward_lag/status.json`, `propsim_v1/cost_map.csv`, `recorders/journal`). Two of them hold data-like content. | Register each as a row (PLANNED/DONE with a note) or move it under `data/`. | 1 |
| RG19 | low | registry/rounds.csv:20 | `Draft PREREG, not frozen; no statistic computed.` | Of 58 PREREG-only folders, 20 are not forward-named. They include R184 battery_v1 (PLANNED, draft PREREG), R469 asiaclose_c and R521/R523 RUNNING, and R499, R501, R503, R504, R331 REGISTERED. Fine while running; none is in `refresh_queue`. Two (R347, R408) are ABANDONED (see RG13). | Lab board: list them with their read date. | 0.5 |
| RG20 | low | registry/methods.csv (21 path tokens) | `data/ownerfee/funding` | 21 path-like tokens in the `source` or `note` columns of methods.csv do not exist (e.g. M047 `data/ownerfee/funding`, M290 `lab/1`, M435 `data/rawtape/liq_raw.jsonl`). Some may be descriptive, not paths. | Check each by hand; fix or mark as descriptive. | 1 |

## Top 5 (ordered by value: what breaks money, truth of results, or the lab's rules first)
1. **RG03 (R180 ARMED go-real gate on a retired lane).** A row that still says ARMED with a go-real gate can drive a money decision from a lane that STATUS.md says was replaced.
2. **RG01 + RG06/RG07 (R391 CONFIRMED against its own FINDINGS, and a reads table that is wrong).** A truth claim in the registry contradicts its FINDINGS and is not caveated; the reserved-sample read counts are off, and the budget is the anti-overfitting guard.
3. **RG04 (program trial denominator, 85% from R192).** Every significance read against `program_trials()` is set by one row whose basis is not written.
4. **RG05 (no status ledger; 63 stale open rows and 5 DONE rows with PENDING).** The root cause of RG01, RG03, RG12: nothing can update a status.
5. **RG02 (R181 CONFIRMED with no folder).** A confirmed unlock-short result that cannot be audited.

## Enhancements (things not broken but worth building)
- **E01 Append-only status ledger.** Add `registry/status_events.csv` with columns `event_id, round_id, utc, field, value, reason, source` (source as path:line). `field` in status, verdict, trials, path_missing. `lab/registry.py` gains `set_status(...)` that appends an event under the same lock, and `current(rounds_path, events_path)` that returns the rounds rows with the last event per (id, field) applied. `validate()` runs on the merged view. Evidence: `lab/registry.py:60` is the only writer; git shows 0 in-place edits in 50 commits. Effort: 4 h for the ledger and `current()`; about 6 h to move the 29 `rounds.csv` readers (`grep -rln "rounds.csv" scripts lab` lists them) onto the view; about 2 h to backfill the 63 + 5 rows. Total about 12 h.
- **E02 Due dates for forecasts.** Add `due_utc` to `registry/forecasts.csv`, filled from each PREREG's read date (e.g. `experiments/xyzbal_fwd/PREREG.md:8`). `scripts/score_forecasts.py` lists overdue rows. Effort 1.5 h.
- **E03 Verdict vocabulary.** Put the PASS/FAIL words used in FINDINGS (R391 uses PASS) into one table mapped to `VERDICT`; currently `lab/registry.py:12` has no mapping. Effort 1 h.
- **E04 Path validation at append.** `_check` (lab/registry.py:47) should check that `path` exists or that a `path_missing` event exists. Effort 1 h.
- **E05 Reads table generated from rounds.** Build `docs/GATES.md` reads table from the notes and a per-sample counter; fail the build when they disagree (RG06). Effort 2 h.
- **E06 Refresh-queue as CSV.** Quote every field and add a parse test (RG11). Effort 0.5 h.
- **E07 Board checks.** `scripts/lab_board.py` lists: ARMED rows with missing folders, DONE with PENDING, overdue forecasts, open-status rows with FINDINGS. Effort 1.5 h.
