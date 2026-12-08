# Repo audit and master plan, 2026-12-08

The owner asked on 2026-12-08: "seek all flaws or enhancements that need to be done in this repo; do the biggest plan or .md".

**Page status:** first commit before the room critic's read (`room_20261208/critic_plan.md`, pending); its corrections
follow in the next commit.

**Money first.** None of this changes today's yield. No book clears the stake's break-even live (1.52 bp a day,
`docs/reviews/yields_20261203.md:10`; cash 1.13 bp). The plan protects two things:
- the December reads, the next chance of a money decision: R523 about 12-13, R527 about 12-15, R510 about 12-19/20,
  R514 with R546 about 12-21, R521 about 12-22;
- the truth of every number the lab has already published.

**How it was made.**
- Eleven Haiku auditors each covered one area and wrote one report in [room_20261208/](room_20261208/): code and
  tests, data, registry, workflows, docs, methodology, the Gemini agent's trading code, its claims, secrets and size,
  the Rust engine, and scripts.
- I ran the lab board, the full unittest suite and `python -m lab integrity`, and measured the git history myself.
- Every item below marked **V** was checked by me on the file, at the line given.
- **R** means a room finding I did not re-check; it stays a lead until checked.
- Section 9 lists the room claims I rejected.

## 1. The numbers

| Item | Value | Source |
|---|---|---|
| Commits since 2026-11-24 | 656: github-actions bot 475, Claude 179, SaikiK12 (Gemini agent) 2 | `git log --since=2026-11-24 --format=%an` (V) |
| Lines the two Gemini commits removed from append-only files | 239 removed, 0 added (LESSONS, OWNER_LEDGER, GATES) | `git log --author=SaikiK12 --numstat` (V) |
| CI that runs tests and integrity | `checks.yml` triggers on `pull_request` and `workflow_dispatch` only; all work is pushed straight to `claude/yo-9a1k5w`, so it never runs | `.github/workflows/checks.yml:3-4` (V) |
| Git hooks | none installed; `scripts/precommit_guard.py` runs only when I call it | `.git/hooks` has only samples (V) |
| Integrity | 0 errors | `python -m lab integrity`, 2026-12-08 (V) |
| Unittest suite | 3,640 tests: 4 failures, 1 error, 3 skipped (section 2.0) | `.venv/bin/python -m unittest discover -s tests` (V) |
| `pytest` | absent from `.venv` and from `requirements-test.lock`; the plan of 11-30 still says `pytest -q` | `grep -i pytest requirements*.lock` empty (V) |
| Registry | 326 rows: DONE 202, RUNNING 71, REGISTERED 46, ABANDONED 5, ARMED 1, PLANNED 1; 63 open rows already have a FINDINGS; 6 blank trial counts | `registry/rounds.csv` (V for blanks; R for counts) |
| Program trials | 9,785,839, of which R192 alone is 8,320,806 (85%) | `lab/registry.py:99` (R) |
| Open forecasts | 20, none with a due date | lab board §5 (V) |
| Workflows | 32, about 26 push to the working branch; 27 distinct concurrency groups | room WF (R) |
| Lab modules hashed by frozen PREREGs (examples) | `lab/carrylane.py` 22, `lab/gate.py` 5: a fix to either must ship as a new function or module, never as an edit | `grep -l` over tracked PREREG.md (V) |
| Code audit of `lab/` | no critical bug; money arithmetic of `xfund_v2`, `carry`, `inference`, `sizing` traced consistent with its docstrings; 21 findings, 2 high | room CT (R) |
| Engine sources changed by the Gemini commit 8d539fca8 | 6 of 6 hashed files (`data`, `spread`, `factors`, `events`, `stats`, `reserved`) | `git show 8d539fca8^:engine/src/*.rs \| sha256sum` (V) |
| Frozen PREREGs that hash those engine files | 10 (R271, R273, R274, R277, R282, R288, R391, R392, R541, R542) | `grep engine/src experiments/*/PREREG.md` (V) |
| Data | 27 provenance records whose folder is absent; 17 whose folder differs; Binance histories end 2026-09-30; local recorders stopped 2026-11-06 | lab board §3-4 (V) |
| Repo size | `.git` 2.3 GB (2.08 GB packed); 222 tracked logs; 50 tracked files over 1 MB; `experiments/flow72_fwd2` history about 5.8 GB of unique blobs | `git count-objects -vH` (V); room SS (R) |
| Docs | about 41,200 lines; 9 broken relative links; 5 method dossiers advertised but absent | room DC (R); dossiers (V) |
| Scripts | 601 flat files; 22 define their own stats helper (six Newey-West variants, nine block bootstraps) | room SC (R) |

## 2. Tier 0: this week, before the 12-13 read

### 2.0 Unittest result (V)
`.venv/bin/python -m unittest discover -s tests`, 2026-12-08: **3,640 tests in 609 s; 4 failures, 1 error, 3
skipped.** Nothing has run the suite on a push for two weeks (P0-3), so these are the first sight of them.

| Test | Cause | Fix |
|---|---|---|
| `test_forward_xfund_dhl.test_read_on_an_empty_journal`, `test_forward_xfund_bfx.test_read_on_an_empty_journal` | written when the R520 and R524 journals were empty; they read the **live sealed journals** (`scripts/read_xfund_dhl_fwd.py:25`, `read_xfund_bfx_fwd.py:25`) and now count 16 and 13 rows. Only a row count reaches the output, no money number | both test files are hashed by the frozen PREREGs of `xfund_dhl_fwd` and `xfund_bfx_fwd`, so they cannot be edited. Fix: CI and my runs exclude these two by name until 12-22; the next forward lane's tests read a temporary lane only (a rule for the lane template) |
| `test_doc_indexes.test_root_index_lists_every_doc` | 53 docs missing from the README index, the Gemini agent's new docs among them | `README.md` is the owner's and Gemini's file since 12-07: re-index through `scripts/catalog.py` after the owner's answer on P0-1 |
| `test_record_option_expiry` daemon loop | the recorder refuses to write below 2.5 GB free (`scripts/record_option_expiry.py:40`); this container has 2.1 GB free (`df`, 95% used), so the loop never calls (V; it passes after the cleanup below) | the test injects `free_gb`, as its sibling test does; the disk itself is near its allowance: 0.7 GB of an auditor's engine build were deleted on 12-08 (2.8 GB free after); keep it above 2.5 GB before the December reads |
| one ERROR | a test needs `experiments/xfund_v1/results/trades.csv`, a result file absent from this checkout (read by `scripts/run_carrycost_hist*.py:189-193`; the test is likely `tests/test_run_carry_v2_audit.py`, R) | skip when the result is absent, as the data tests do |

### P0-1. Two writers on one branch delete append-only history (V)
- **What happened.**
  - The Gemini agent commits to `claude/yo-9a1k5w` under the owner's name.
  - Its two merges (8d539fca8 on 12-07, f61fafd80 on 12-08) resolved conflicts by keeping its stale copy. That removed
    239 lines from `docs/LESSONS.md`, `docs/OWNER_LEDGER.md` and `docs/GATES.md`, and the newest lines of `CLAUDE.md`
    and `STATUS`.
  - The second commit's message calls this "Remove redundant logs from documentation and ledger files".
  - I restored the files twice (latest: eee26da35).
- **Why it matters.** These files are the lab's memory and its anti-overfitting budget: the GATES reads table counts how
  often a reserved sample has been read. AGENTS.md rules 3-4 ("append-only", "one writer per file") cannot hold with two
  agents merging into one branch.
- **Fix, in order.**
  1. The Gemini agent works on its own branch (`gemini/work`). Claude merges it with `git merge`, never by taking
     either side wholesale. Owner action: tell the Gemini agent, 5 minutes.
  2. **Done 2026-12-08.** `scripts/append_only_check.py` (with `tests/test_append_only_check.py`) fails when a change
     removes a line from `docs/LESSONS.md`, `docs/OWNER_LEDGER.md`, `registry/rounds.csv`, `registry/forecasts.csv`,
     `label_caveats.md` or a row of the GATES reads table. `.github/workflows/append-only.yml` runs it on push and
     pull request, only when one of those files changes, so bot ticks do not trigger it.
     - Replayed on history: it refuses f61fafd80 (98 lessons lines, 32 ledger lines, 1 reads row) and 8d539fca8 (69
       lessons lines, 32 ledger lines).
     - It passes my restore eee26da35, today's working tree, and every commit from 11-24 to f61fafd80's parent (no
       false alarm).
  3. **Done 2026-12-08.** A committed `.githooks/pre-commit` runs `precommit_guard.py` and the append-only check.
     `git config core.hooksPath .githooks` is set in this clone; the open step sets it in a new container.
  4. **Done 2026-12-08.** `.gitattributes` sets `merge=union` on the five append-only files, so a merge keeps both
     sides' lines (room WF E1). A union merge can duplicate a line, which the append-only check accepts.
  5. Branch protection on `claude/yo-9a1k5w` requiring the two checks. Owner action, in the GitHub settings.

### P0-2. Sealed forward windows were fetched and published (V)
- **The code.**
  - `scripts/fetch_untested_26_data.py:55,122`: Binance funding up to 2026-12-08.
  - `scripts/fetch_deepened_4venue_data.py:49,109,134,142`: Hyperliquid and Kraken funding up to 2026-12-08.
  - `scripts/prove_best_edge.py:298,325,344`: unbounded, up to now.
  - `scripts/live_paper_trader.py:293,304,321`: live funding every tick.
- **Where the results went.** The Gemini reviews (`docs/reviews/*proof*`, `*proprietary_edge*`, `*best_edge*`) and the
  tracked `paper_ledger/*.json`.
- **What it touches.**
  - The windows are the ones the December reads (R509/R520 family) and R278 (2027-01-20) will read.
  - The frozen lanes stay valid: their rules were fixed before the data existed, and their journals are separate.
  - What breaks is the blindness of whoever reads those reviews before the reads.
  - A Gemini "edge" chosen on that window is not independent evidence for or against the December lanes.
- **Fix.**
  1. I do not open those reviews' numbers or `paper_ledger/` before the last read that shares their window:
     2026-12-22 for the December carry reads, 2027-01-20 for Hyperliquid funding (R278). The room was told the same,
     and quoted no number.
  2. A one-line banner at the top of each affected review: "contains data from sealed forward windows; not evidence
     for R509-R530 or R278". It is the owner's or Gemini's file, so this is proposed to the owner.
  3. `lab/sealed.py`: a table of sealed windows (venue, field, start, read date). Fetchers call `assert_unsealed()`, and
     `precommit_guard` greps new `fetch_*` scripts for an end date past a sealed start. Mine, 3 h.
  4. Owner decision: may a live paper trader on Kraken, Hyperliquid and Binance funding run before 12-22? My advice:
     yes, if its output stays unread by me until then and is never cited as confirmation of R509-R530.

### P0-3. CI never runs on the working branch (V)
- Add `push: branches: [claude/yo-9a1k5w]` to `checks.yml`. Bot tick commits are skipped with `paths-ignore` on
  `experiments/*/journal/**` and the data branches. Mine, 1 h.
- The full gate has not run on any commit of the last two weeks; the local run (2.0) shows it would be red.
  - The two tests that read sealed journals are excluded by name until 12-22.
  - The other three are fixed first, so the first push run is green and a red run means something new.

### P0-4. The frozen engine was edited (V)
- **The change.** 8d539fca8 changed all six engine sources that 10 frozen PREREGs hash. For example, R541's PREREG
  freezes `engine/src/data.rs` at `4f4ea1ae…`, the pre-Gemini file; it is now `3bcd726f…`.
- **Consequences.**
  - A re-run of any of the 10 fails its input check, or, worse, runs on a new engine if the check is skipped.
  - The December reads do not use the engine (`read_*_fast.py`, `lab/xfund_v2.py`; grep), so they are not affected.
- **Content of the change** (room EN, checked on the diff):
  - `data.rs:198` now sums several funding prints in one bar instead of keeping the last. The buffer starts at 0
    (`data.rs:190`), so the sum is right when a bar spans several settlements. It overstates carry if a file holds a
    duplicate print.
  - `factors.rs` now charges full turnover after a gap.
  - The reserved-path check is slightly stronger for `gate_hist`.
  - `total_cmp` replaces panics on NaN.
- **Fix.**
  1. Tag the pre-Gemini engine (`git tag engine-frozen-20261207 8d539fca8^`). `scripts/qx_run_verified.py` builds from
     the tag whenever a PREREG's hashes match it. Mine, 2 h.
  2. Keep Gemini's changes as engine v2, reviewed. Count duplicate funding timestamps per feed (a count, no reserved
     folder) before any v2 carry number is quoted. Mine, 2 h.
  3. Rule: engine sources change only with a version bump and a line in `docs/GATES.md`.

### P0-5. "Proved" labels without a registered round (V for the cited lines)
- **The claims.**
  - Seven Gemini reviews call edges "PROVED", "PROVEN CORE" or "verified". None has a row in `registry/rounds.csv` or a
    frozen PREREG (room GC01).
  - `prove_best_edge.py:828` writes the label as a fixed string.
  - Its docstring promises a 15% counterparty haircut (`:668`) that the gross at `:690-693` never applies.
  - The "unseen" 2026-H2 split in `proprietary_edge_lab.py:1609` is part of the same 2026 cache that chose the
    parameters (R).
  - `docs/STATUS.md:15` says the vault payers are all in sample.
- **Fix.** Nothing from those reviews enters `STRATEGY_BOOK`, the yield table or an owner message without a registered,
  frozen round. I propose to the owner (Gemini's files) to rename the titles "candidate", not "proved". The candidates
  worth a test go into `docs/reviews/open_questions.md` as hypotheses, with the window they were found on. Mine for the
  register: 1 h after 12-22, since reading their numbers waits for the reads (P0-2).

### P0-6. The December reads depend on one session (V)
- **The gap.** No workflow calls `read_combined_gap_fast.py`, `read_combined_gap3_fast.py`, `read_xfund_dhl_fast.py`
  or `read_xfund_eea_fast.py` (grep: 0).
  - What exists: four one-shot scheduled tasks bound to this session, all enabled (checked 2026-12-08). R523 at
    12-13 09:41 UTC, R527 at 12-15 09:13, R510 with R512 and R514 at 12-20 09:07, R521 at 12-22 09:17.
  - The reads therefore happen only if this session can still be woken.
  - R546, frozen to run at R514's read, was not named in the 12-20 task (added 2026-12-08).
- **Fix.**
  1. Keep the four tasks; name R546 in the 12-20 one (done with this plan).
  2. A `claude-december-reads.yml` as a backup that runs each script on its frozen date and commits the output. Each
     script keeps its own refusal before its date. Mine, 3 h; written and dry-run before 12-13.
  3. Settle the R510 date: STATUS says 12-20 (`docs/STATUS.md:551`), the decision page says about 12-19
     (`december_decision_20261125.md:38`). The frozen PREREG decides; quote it in both.

### P0-7. A local server open to the network (V)
- **The code.** `server.ts:20` binds `0.0.0.0`. `server.ts:191` and `:220` are unauthenticated POST routes that spawn
  the paper traders. The dataset route is an allow-list (`:239-246`), so there is no path traversal.
- **Fix.** Bind `127.0.0.1` unless `HOST` is set; add an in-flight guard on `:191`. Proposed to the owner (Gemini's
  file), 0.5 h.
- **Same family.** `free-ai-agent.yml:36` runs `anomalyco/opencode/github@latest` with `contents: write` and two model
  keys, and has no concurrency group.
  - Pin it to a SHA, add a concurrency group, and push to an agent branch (P0-1).
  - Owner action: it is the owner's workflow and secrets.

### P0-8. My own stale status lines (V)
- `docs/STATUS.md:16` says R548 registers the HLP+LLP pair; R548 was withdrawn on power and has no row.
- `docs/STATUS.md:3` says "Last rewrite: 2026-11-18" over content from 12-07.
- **Done 2026-12-08** (STATUS header, R548 line, R547 result, a line on this audit).

## 3. Tier 1: truth of results (December, before new tests)

| Id | Flaw | Evidence | Fix | Hours |
|---|---|---|---|---|
| T1-1 | No status update path: rows stay REGISTERED forever (63 with a FINDINGS; 5 DONE with PENDING) | `lab/registry.py:60` only `append` (R); board §2 (V) | `registry/status_events.csv` (event_id, round_id, utc, field, value, reason, source) + `set_status()` + `current()` merged view; backfill from FINDINGS headers | 12 |
| T1-2 | R180 still ARMED with a go-real gate, lane retired, folder absent | `rounds.csv` row R180 (V) | already caveated (`docs/reviews/room_20261125/label_caveats.md:95-101`); a status event ABANDONED once T1-1 exists | 0.5 |
| T1-3 | R391 CONFIRMED in the registry, "PASS, but small" in its FINDINGS, and its audit note says dYdX and Lighter days were never counted fresh | `experiments/reserved_batch2/FINDINGS.md:3` (V) | **done 2026-12-08:** caveat appended to `label_caveats.md`; a status event once T1-1 exists | 1 |
| T1-4 | GATES reads table misses batches 2 (R391) and 3 (R392); R392's row says the 2020 and Gate samples were read 2 of 4 | `docs/GATES.md:85-91` (V) | **done 2026-12-08:** rows for batches 2 and 3 added from the registry and R391's FINDINGS; generate the table from the registry later | 1 / 2 |
| T1-5 | Freeze-before-run is not checked: the sidecar proves the spec did not change, not that it came first | `lab/prereg.py:19` (V) | integrity check: the commit adding `PREREG.sha256` precedes the first commit touching `results/` | 3 |
| T1-6 | PREREG forecast, power, break-even and pre-mortem are required in text only | `templates/lane/PREREG.md:57` (R) | integrity ERROR for a new frozen PREREG missing them, and for a forecast id absent from `forecasts.csv` | 3 |
| T1-7 | Blank trial counts pass and count 0 | `scripts/check_research_integrity.py:163` (V); R143 R144 R180 R181 R183 R184 (V) | refuse blank at append; status events for the six | 1 |
| T1-8 | One row (R192) is 85% of the multiple-testing denominator; no effective count | `lab/registry.py:99` (R) | `effective_trials()` by family (correlated variants count once per lane); R192's basis written | 3 |
| T1-9 | Flat 7 bp cost below Gate's 7.5 bp taker fee in v1 carry lanes (Q12) | `registry/refresh_queue.csv` Q12 (V) | `lab/venue_costs.py`: fee and measured book cost per venue; runners refuse a cost below the fee | 3 |
| T1-10 | Identity guard is correlation only; another instrument passes (Q13) | `lab/carrylane.py:47`, `lab/xfund.py:139` (R) | level check beside it (the R547 rule: ratio within 2% on 20 days), unit-tested | 2 |
| T1-11 | Dead-market zero-funding rows read as free legs (Q14) | `refresh_queue.csv` Q14 (V) | funding counts only on days with a fresh price; `lab/freshness.py` gains a funding check | 2 |
| T1-12 | Look-ahead "dead" exit in every backtest: the Rust engine's legacy default and the Python replay both exit the day after the series' last fresh day in the WHOLE history, which a live book cannot know; the paper lanes use a causal stale-day rule | `lab/xfund_v2.py:124`, `lab/xfund.py:198` (V); `engine/src/spread.rs:393` (R) | one causal stale-day rule shared by `xfund`, `xfund_v2` and `carrylane`; re-run the carry headlines (R508, R525, R533, R541) with it as new ids and report the delta by year. The delisting price is the last print either way, so the delta is expected small, but it is unmeasured | 3 + 3 |
| T1-21 | The go-real gate counts only finite days and reports no coverage: 20 scored days out of 2,000 can pass | `lab/gate.py:28-31,58` (V) | return `n_missing` and coverage beside the checks; the owner sets a coverage floor. `lab/gate.py` is hashed by 5 PREREGs, so the change is a new function, the old one kept | 2 |
| T1-22 | A paper carry lane can enter a coin whose listing check failed (no forced exit, unfiltered entries when every listing call fails) | `lab/carrylane.py:722` (R) | treat an unknown listing as not enterable. `lab/carrylane.py` is hashed by 22 PREREGs, running forward lanes among them: the fix ships as an opt-in for new lanes only, and the December reads are read as frozen | 2 |
| T1-23 | Missing funding prints read as 0 in eligibility and P&L; missing order-flow days never re-fetched, gaps silent in the 18 scripts that use `lab/flowfeat.py`, which has no test | `lab/carry.py:17,53` (R); `lab/flow.py:100,110` (R) | coverage floors and counts of unbooked settlements; re-fetch missing keys; `tests/test_flowfeat.py` | 10 |
| T1-24 | A missing mark file silently switches valuation to last trade in v2 replays | `lab/xfund_v2.py:94-95` (R) | record the valuation source in the output; refuse when marks were requested | 1 |
| T1-13 | Reserved guard checks the spec's start date, not the rows read; symbols joined into paths unchecked | `engine/src/data.rs:182`, `spread.rs:216` (R) | filter rows by time in `read_cols`; reject `/`, `\`, `..` in symbols; fixture tests | 4.5 |
| T1-14 | No loader contract test (day start, candle open): the lesson recurred three times (L010, L011, L088) | room MT11 (R) | one test per venue loader comparing one window of candles with raw trades, held fixtures only | 4 |
| T1-15 | The haircut table (HLZ t > 3, Bonferroni by family) appears in 4 of 262 FINDINGS | room MT06 (R count); `scripts/registry_haircut.py` runs (V) | FINDINGS template line filled by the script; CI runs it | 1.5 |
| T1-16 | 1x/2x/3x costs and the best-year share are checked by memory | AGENTS.md:39; room MT09-MT10 (R) | FINDINGS lint in integrity | 2 |
| T1-17 | A runner for an unregistered round: R381 cites an untracked PREREG | `scripts/run_negfundprior.py:1-2`; no R381 row (V) | find whether it ran; register it or archive the script with a note | 1 |
| T1-18 | Forecasts have no due date | `registry/forecasts.csv` (R) | `due_utc` column via a forecast-amend row type; board lists overdue | 1.5 |
| T1-19 | Duplicated stats helpers that differ (NW lag caps, Sharpe ddof) | room SC04 (R) | parity test per variant, then import from `lab/stats.py` / `lab/inference.py`; no new local copies (lint) | 6 |
| T1-20 | Gemini's own statistics: DSR trial spread estimated on the tested cells; three different PROVEN_OOS rules; missing APY or funding read as a fixed value or 0 | `verify_100_enhancements.py:442`; `prove_best_edge.py:562,723` (R; `:723` area V) | documented in P0-5; any candidate re-tested under T1-5/T1-6 rules | in P0-5 |

## 4. Tier 2: reproducibility (data and recorders)

| Id | Flaw | Evidence | Fix | Hours |
|---|---|---|---|---|
| T2-1 | 27 provenance records name a folder absent here; lanes that read them cannot be re-run on a fresh container | board §3 (V) | extend `registry/data_manifest.csv` (85 rows, all restore scripts exist) with `depends_on`, `end_date`, coverage (first/last bar, count, holes) instead of bytes; `scripts/handover.py rebuild --plan` | 6 |
| T2-2 | RECORDED data (unlocks, news first-seen times) exists only in the archive | `registry/data_manifest.csv:47,61` (R) | the archive is the `origin/data-archive` branch, last commit a656ebccb on 2026-11-09 (V); verify one restore of `data/unlocks` into the scratchpad and record its hash | 2 |
| T2-3 | Two end dates for one dataset: `lab/data.py:25` END 2026-09-30, the manifest restores to 2026-10-20 | (R) | one end date in the manifest, read by `lab/data.py` | 1 |
| T2-4 | Byte-based drift alarms cry wolf: `settlelit1h_1m` "40 missing" not reproduced; `macro` has 32 unrecorded files | room DP13-DP14 (R) | coverage-based alarms; re-record `macro` provenance | 2 |
| T2-5 | Local recorders all stopped 2026-11-06; data branches are alive (cuho, futroll, okx-xperp, xyz-books, hl-vaults on 12-06/07) | board §4 (V) | name which open question needs each dead recorder; restart none without one (Q10 rule) | 1 |
| T2-6 | Binance histories end 2026-09-30 | board §3 (V) | an extension to 2026-11-18 only (never past it before 12-22), and only when a registered question needs it | when needed |
| T2-7 | Push-retry loops can lose a snapshot: `pull --rebase` failures hidden by `\|\| true`, no `rebase --abort` | `claude-xyz-books.yml:91-92`, `claude-flow-paper.yml:175` (R) | one shared loop script (`scripts/ci_push.sh`) with abort and `::error::`; one push-only concurrency group | 2.5 |
| T2-8 | Four idle hourly `quant-*` workflows still scheduled (96 runs a day, gated to tick nothing) | `quant-runtime.yml:4` (R) | remove their `schedule:`; keep dispatch | 0.5 |
| T2-9 | Clippy is not installed; the engine has no lint | room EN (R) | `rustup component add clippy` in CI (network there) | 0.5 |
| T2-10 | TypeScript has no test or typecheck in CI | `package.json` scripts; room SC02 (R) | owner or Gemini: `npm test` and `tsc --noEmit` job | 1 |

## 5. Tier 3: hygiene (size, docs, scripts)

| Id | Flaw | Evidence | Fix | Hours |
|---|---|---|---|---|
| T3-1 | 475 of 656 commits in two weeks are bot ticks on the working branch; they bury the lab's own history and every merge | `git log` (V) | move tick commits of forward journals to a `paper-ticks` data branch (the recorders already use data branches); the lab reads them by `git show origin/paper-ticks:<path>` | 6 |
| T3-2 | `.git` 2.3 GB; `experiments/flow72_fwd2` dominates history; chunk tarballs up to 61.7 MB | room SS-06, SS-07 (R) | stop the growth first (T3-1); untrack tarballs with `git rm --cached`; a history rewrite only with the owner's yes and a `git filter-repo --analyze` dry run, since it changes every SHA and may break recorded hashes | 3 |
| T3-3 | 222 tracked logs; 5 tracked files that `.gitignore` already ignores | room SS-05 (R) | `git rm --cached` (files kept on disk), after checking no frozen PREREG hashes them | 1 |
| T3-4 | No size guard on new files | (V: none in `precommit_guard.py`) | refuse new blobs over 5 MB unless allowed by name | 0.5 |
| T3-5 | `paper_ledger/` live state and journal tracked in git without a decision | `git ls-files paper_ledger` 10 files (V) | owner and Gemini decide; my advice: keep reports, move live state to a data branch like the other lanes | owner |
| T3-6 | Status page is stale and overloaded; nine overlapping maps and status pages (MAP, EDGE_MAP, EDGE_SCOREBOARD, DIRECTION, RESEARCH_HANDOFF, HANDOVER, MASTER_REPO_CATALOG, GITHUB_SYNC, CARTE) | room DC (R) | STATUS is the one status page, dated per section; CARTE the owner's map; the rest `git mv` to `docs/archive/` with an index line, after checking inbound links and frozen hashes | 4 |
| T3-7 | 9 broken links (README.md, docs/methods/README.md); 5 method dossiers advertised and absent | room DC01-DC03 (R); dossiers (V) | link check in `scripts/verify_citations.py`, run in CI; write the five dossiers (rule 16) or mark them "not written" | 1 + 6 |
| T3-8 | `docs/LESSONS.md` is 1,728 lines | room DC (R) | split by month, newest file read at the open step; append-only check covers all parts | 1 |
| T3-9 | 601 flat scripts; 475 patch `sys.path` | room SC (R) | keep the generated index (`catalog.py --check` already in CI); family subfolders with one-line shims for the 71 workflow-run and registry-cited names, one family per commit | 8 |
| T3-10 | Registry folder hygiene: 4 experiment folders with no row; 6 rows pointing at missing folders; 58 PREREG-only folders | room RG (R) | status events (T1-1) and a board line | 1 |

## 6. Tier 4: enhancements (capability, not repair)

1. **Status ledger as a product.** With T1-1, the board and the owner's map can show the true state of every round.
   This ends the "63 stale labels" class.
2. **A sealed-window registry** (P0-2) that the fetchers, the board and room prompts all read. Then "do not peek" is
   code, not memory.
3. **Run receipts.** Each run writes rows read by year, dropped non-finite values, the engine tag and the data manifest
   hash into `report.json` (room EN E2-E3). Then a reproduction can be checked line by line.
4. **The December runner** (P0-6) generalised. Every frozen read date in the registry gets a scheduled job that refuses
   early and runs on time.
5. **One venue cost table** (T1-9) with fee, measured book cost at $250/$1k/$5k and date. Lanes read it instead of
   their own constants (MT13: `COST_BP = 12.0`, `UNIT_COST_BP = 10.0` scattered).
6. **A linter for claims.** In docs, "proved", "verified", "PASS" or "edge" next to a number fails unless a registry
   verdict row is cited (room DC E2).
7. **`effective_trials()` and a family haircut column** on the strategy cards (T1-8, T1-15).
8. **The Gemini agent as a reviewed contributor.** Its useful parts:
   - the `total_cmp` fixes;
   - the stricter `gate_hist` reserved check;
   - the dashboard idea;
   - a live paper trader with a hash-chained journal.

   They go through its own branch, a PR, CI and a room critic, like any lane.

## 7. Owner-only actions

| Action | Why | Time |
|---|---|---|
| Tell the Gemini agent to work on its own branch (`gemini/work`) and never resolve a conflict by taking its copy wholesale | P0-1 | 5 min |
| Branch protection on `claude/yo-9a1k5w` requiring `checks` and `append_only` | P0-1, P0-3 | 10 min |
| Decide whether Gemini's live paper trader may poll sealed-venue funding before 12-22 | P0-2 | 2 min |
| Approve banners on the Gemini reviews and the `server.ts` bind fix, or ask Gemini to do them | P0-2, P0-5, P0-7 | 5 min |
| Pin `free-ai-agent.yml` to a SHA, add a concurrency group | P0-7 | 10 min |
| Decide on `paper_ledger/` tracking and on any history rewrite (none advised before T3-1) | T3-2, T3-5 | 5 min |

## 8. Order of work (mine), with hours

| When | Items | Hours |
|---|---|---|
| Today, 12-08 | done: P0-8 (STATUS lines), T1-3 and T1-4 (caveat, GATES table), P0-6 step 1 (R546 named in the 12-20 task) | 3 |
| 12-09 | P0-3 (CI on push, after the three fixable test failures) | 3 |
| 12-10 | P0-4 (engine tag, builder from tag); P0-6 workflow written and dry-run | 5 |
| 12-11 to 12-12 | P0-2 `lab/sealed.py`; T1-5, T1-7; T1-1 ledger start | 8 |
| 12-13 to 12-22 | the December reads on their dates (nothing else may delay them); between reads: T1-1 finish, T1-9, T1-10, T1-11 | 20 |
| After 12-22 | P0-5 register of Gemini candidates (numbers readable then); T1-12 to T1-14, T1-21 to T1-24; Tier 2; Tier 3 from T3-1 | 80 |

Total for Tiers 0-3 about 160 hours. The first 20 hours are before 12-13.

**One rule this audit adds.** A module or engine file hashed by a frozen PREREG is frozen with it. A fix ships as a new
version beside it, and old lanes keep the old one. `scripts/lab_board.py` lists the frozen files, so a fix can see
which lanes it would break before it is written. This is what the Gemini engine edit (P0-4) broke, and what a quick fix
to `lab/carrylane.py` (T1-22) would break next.

## 9. Room claims rejected or corrected after checking

| Claim | Check | Verdict |
|---|---|---|
| MT06: `registry_haircut.py` cannot run, scipy missing | `.venv/bin/python -c "import scipy"` works; the script prints its table; scipy is in `requirements-test.lock:410` | rejected (the auditor used the system python) |
| SS-01: a possible leaked `api_key` in `tests/test_fee_evidence.py:116` | a 17-character test sentinel in a test that checks secrets are not echoed | rejected |
| DP01: the Kraken passive forward lane fills on candle high/low, fix before the next read | `scripts/forward_passive_kraken.py:160` is R514's frozen rule; the artifact is known (L088) and R546, frozen, re-measures it on executions at R514's read | not a new action; editing a frozen lane is forbidden |
| DP08: the data archive's location is not written down | the lab board lists `origin/data-archive` (a656ebccb, 2026-11-09) | corrected: it is a branch; a restore test is still owed (T2-2) |
| EN02 severity high: duplicate settlements would double-count | the buffer starts at 0, so summing is right for several prints per bar; only true duplicates overstate | kept, as a count to run (P0-4 step 2) |
| WF-10 framed as "nothing writes the December reads" | the reads were always mine to run by hand on their dates | kept as a single point of failure (P0-6) |

## 10. What was not checked, and room conduct

- **Not checked by me:**
  - the room's R items in sections 3-5 beyond the lines named;
  - the contents of `paper_ledger/` and of the Gemini reviews' numbers (sealed, P0-2);
  - any journal, any reserved folder;
  - `parallel_paper_arena.py` in full;
  - whether R192's 8.3 million trials are real.
- **Room conduct:**
  - The data auditor's scratch `os.walk` listed the entries of `reserved/` directories (counts printed, no file
    opened). The secrets auditor's first scan touched `paper_ledger/` before stopping (path:line output not viewed).
  - Three auditors made a stray tool call (one refused `archive_session`, one documentation read). None changed
    anything. The code auditor wrote a scratch count file outside the repo and the scratchpad, then deleted it.
  - The next room prompt adds: "use `find -prune` on `reserved` and `journal`; never `os.walk` a data venue folder".
- **Unittest:** section 2.0. Its two journal-reading tests printed row counts of the R520 and R524 journals (16 and 13),
  no money number. The December reads are unaffected, but the next suite run reads them again until the exclusion lands.
