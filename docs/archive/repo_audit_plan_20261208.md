# Repo audit and master plan, 2026-12-08

The owner asked on 2026-12-08: "seek all flaws or enhancements that need to be done in this repo; do the biggest plan or .md".

**Page status.** The room critic read the first version ([critic_plan.md](../reviews/room_20261208/critic_plan.md), 35
findings). This version applies them; section 9 lists each one.
- The critic found that I had blamed the Gemini agent for three things that were mine: the GATES lines, the merge that
  brought in its engine commit, and the failing tests and unindexed docs.
- It also found that several of my fixes would have edited frozen files.
- Both are corrected below. The frozen-file class now has a guard of its own (P0-4).

**Money first.** None of this changes today's yield. No book clears the stake's break-even live (1.52 bp a day,
`docs/reviews/yields_20261203.md:10`; cash 1.13 bp). The plan protects two things:
- the December reads, the next chance of a money decision: R523 about 12-13, R527 about 12-15, R510 with R512, R514 and
  R546 about 12-20, R521 about 12-22;
- the truth of every number the lab has already published.

**How it was made.**
- Eleven Haiku auditors each covered one area and wrote one report in [room_20261208/](../reviews/room_20261208/): code and
  tests, data, registry, workflows, docs, methodology, the Gemini agent's trading code, its claims, secrets and size,
  the Rust engine, and scripts.
- I ran the lab board, the full unittest suite and `python -m lab integrity`, and measured the git history myself.
- **V** marks an item I checked on the file at the line given. **R** marks a room finding I did not re-check; it stays
  a lead.

## 1. The numbers

| Item | Value | Source |
|---|---|---|
| Commits since 2026-11-24 | 656: github-actions bot 475, Claude 179, the Gemini agent (owner's account) 2 | `git log --since=2026-11-24 --format=%an` (V) |
| Lines the two Gemini commits removed from append-only files | 239, none added: LESSONS 98 + 69, OWNER_LEDGER 32 + 32, GATES 8. The 8 GATES lines were my own 12-07 additions, and they had moved GATES.md off the version 61 PREREGs hash | `scripts/append_only_check.py` replay; `git show 2b1b1a340 -- docs/GATES.md` (V) |
| How those commits reached the branch | 8d539fca8 and f61fafd80 are plain commits, not merges. My merge 3e23b892f (12-07) brought 8d539fca8, the engine commit, into the lab branch | `git log -1 --format=%P` (critic CR-02, V) |
| CI with tests and integrity | `checks.yml` runs on `pull_request` and `workflow_dispatch`, not on a push. All work is pushed straight to `claude/yo-9a1k5w`, so no push in two weeks ran it | `.github/workflows/checks.yml:3-4` (V) |
| Git hooks | none before today; `precommit_guard.py` ran only when I called it | `.git/hooks` samples only (V) |
| Integrity | 0 errors | `python -m lab integrity` (V) |
| Unittest suite | 3,640 tests: 4 failures, 1 error, 3 skipped (2.0) | `.venv/bin/python -m unittest discover -s tests` (V) |
| `pytest` | absent from `.venv` and from `requirements-test.lock`; the suite is unittest | `grep -i pytest requirements*.lock` empty (V) |
| Registry | 326 rows: DONE 202, RUNNING 71, REGISTERED 46, ABANDONED 5, ARMED 1, PLANNED 1; 63 open rows already have a FINDINGS; 5 DONE rows with verdict PENDING; 6 blank trial counts | `registry/rounds.csv` (critic recounted; V) |
| Program trials | 9,785,839, of which R192 alone is 8,320,806 (85%) | `lab/registry.py:99` (critic recounted; V) |
| Open forecasts | 20, none with a due date | lab board §5 (V) |
| Workflows | 33 files before this audit; 2 added today | `ls .github/workflows` (V) |
| Files a frozen PREREG hashes | 660 tracked files have at least one frozen version, among them `docs/GATES.md` (65 PREREGs over 3 versions), `lab/xfund.py` 30, `lab/carrylane.py` 22, `lab/xfund_v2.py` 13, `lab/data.py` 11, engine `data.rs`, `events.rs`, `stats.rs`, `main.rs` 11 each | `scripts/frozen_inputs_check.py --list` (counts lines with one tracked path and one hash) (V) |
| Engine sources the Gemini commit changed | 6 of the 7 hashed sources (`main.rs` unchanged); 12 PREREG folders name engine sources, R275 and R276 among them | `git show 8d539fca8^:engine/src/*.rs \| sha256sum` (V); critic CR-05 |
| Code audit of `lab/` | no critical bug; the money arithmetic of `xfund_v2`, `carry`, `inference` and `sizing` matches its docstrings; 21 findings, 2 high | room CT (R) |
| Data | 27 provenance records whose folder is absent; 17 whose folder differs; Binance histories end 2026-09-30; local recorders stopped 2026-11-06 | lab board §3-4 (V) |
| Repo size | `.git` 2.3 GB (2.08 GB packed); 222 tracked logs; 50 tracked files over 1 MB; `experiments/flow72_fwd2` about 5.8 GB of unique blobs in history | `git count-objects -vH` (V); room SS (R) |
| Docs | 41,018 lines of tracked markdown; 9 broken relative links; 5 method dossiers advertised but absent | critic CR-34 (V); room DC (R); dossiers (V) |
| Scripts | 601 flat files; 22 define their own stats helper (six Newey-West variants, nine block bootstraps) | room SC (R) |
| Disk | 2.1 GB free at the audit (95% used); 2.8 GB after deleting an auditor's 0.7 GB engine build | `df -h` (V) |

## 2. Tier 0: this week, before the 12-13 read

### 2.0 Unittest result (V)
`.venv/bin/python -m unittest discover -s tests`, 2026-12-08: **3,640 tests in 609 s; 4 failures, 1 error, 3
skipped.** These are the first failures on record. No push ran the suite for two weeks (P0-3).

| Test | Cause | Fix |
|---|---|---|
| `test_forward_xfund_dhl.test_read_on_an_empty_journal`, `test_forward_xfund_bfx.test_read_on_an_empty_journal` (mine, 89fb5474c, 2026-11-21) | written when the R520 and R524 journals were empty; they read the **live sealed journals** (`scripts/read_xfund_dhl_fwd.py:25`, `read_xfund_bfx_fwd.py:25`) and now count 16 and 13 rows. Only a row count reaches the output, no money number | both files are hashed by their lanes' frozen PREREGs, so they cannot be edited. The CI run and my runs exclude these two by name until 12-22. The lane template gains a rule: a test reads a temporary lane only |
| `test_doc_indexes.test_root_index_lists_every_doc` | docs missing from the README index. Of the unlisted docs the critic sampled, 188 are mine, 9 the Gemini agent's and 7 the bot's | `README.md` was last rewritten by the Gemini agent: re-index through `scripts/catalog.py` once its branch rule (P0-1) is in place |
| `test_record_option_expiry` daemon loop | the recorder refuses to write below 2.5 GB free (`scripts/record_option_expiry.py:40`); the container had 2.1 GB (V) | it passes after the cleanup (V). The test should inject `free_gb` as its sibling does; keep the disk above 2.5 GB before the reads |
| one ERROR, `test_carrycost_hist.EventsTest.test_sides` (traceback in the 12-07 run: it calls `scripts/run_carrycost_hist.py:189`, which reads `experiments/xfund_v1/results/trades.csv`) | `FileNotFoundError`: R275's result file is absent from this checkout (critic CR-11, now named) | skip when the file is absent; restore R275's results through the manifest (T2-1) |

### P0-1. Two writers on one branch (V)
- **What happened.**
  - The Gemini agent commits to `claude/yo-9a1k5w` under the owner's name.
  - Its two commits (8d539fca8 on 12-07, f61fafd80 on 12-08) wrote older copies of files that had changed since. That
    removed 239 lines from `docs/LESSONS.md`, `docs/OWNER_LEDGER.md` and `docs/GATES.md`, and the newest lines of
    `CLAUDE.md` and `STATUS`.
  - The second commit's message calls this "Remove redundant logs from documentation and ledger files".
  - I merged the first one myself (3e23b892f) and restored my files twice (latest eee26da35).
  - The 8 GATES lines it removed were mine, and removing them happened to restore the version 61 frozen PREREGs hash
    (P0-4).
- **Why it matters.** LESSONS and the owner ledger are the lab's memory. AGENTS.md rules 3-4 ("append-only", "one writer
  per file") cannot hold with two agents writing one branch.
- **Fix.**
  1. The Gemini agent works on `gemini/<topic>` branches and opens pull requests that I merge. The rules it receives
     are in [ROOM.md](../guides/ROOM.md), the Gemini section. Owner action: relay them.
  2. **Done.** `scripts/append_only_check.py` (with tests) fails when a change removes a line from `docs/LESSONS.md`,
     `docs/OWNER_LEDGER.md`, `registry/rounds.csv`, `registry/forecasts.csv`, `label_caveats.md` or
     `docs/GATES_ADDENDA.md`.
     - `.github/workflows/append-only.yml` runs it on push and pull request when one of those files changes. Its first
       run, on 80c1bcf07, succeeded.
     - Replayed on history: it refuses f61fafd80 and 8d539fca8, and passes every other commit from 11-24.
  3. **Done.** A committed `.githooks/pre-commit` runs `precommit_guard.py`, the append-only check and the frozen-inputs
     check (P0-4). `git config core.hooksPath .githooks` is set in this clone; the open step sets it in a new container.
  4. **Done.** `.gitattributes` sets `merge=union` on the five append-only files (not on GATES.md, which is frozen), so
     a merge keeps both sides' lines.
  5. Branch protection on `claude/yo-9a1k5w` that blocks force pushes and deletion only (corrected 2026-12-08, §7).
     Required status checks would refuse every direct push that has not passed them, and the bots push about 35
     paper lanes' journals straight to this branch: the December reads would stop. Owner action, in the GitHub
     settings (the session's proxy refuses this API write).

### P0-2. Data from the forward windows I keep unread (V for the code lines)
- **The rule, and whose it is.** The lab's own register says: never run a dispersion monitor "on Kraken, Hyperliquid,
  Deribit, Bitfinex or Binance pairs after 2026-11-18 before the December read dates (it would show the sealed lanes'
  main driver early)" (`docs/reviews/open_questions.md:29`). The forward journals are sealed until their read dates
  (`docs/archive/december_blocker_check_20261130.md:17`).
  - This is my discipline, written in my register. AGENTS.md has no such rule, and nobody had told the Gemini agent.
  - Its fetches broke no rule addressed to it. They do put numbers from those windows into the repo, where I could
    read them by accident.
- **The code.**
  - `scripts/fetch_untested_26_data.py:55,122`: Binance funding up to 2026-12-08.
  - `scripts/fetch_deepened_4venue_data.py:49,109,134,142`: Hyperliquid and Kraken funding up to 2026-12-08.
  - `scripts/prove_best_edge.py:298,325,344`: up to the run time.
  - `scripts/live_paper_trader.py:293,304,321`: live funding every tick.
- **Where the results went.** The Gemini reviews (`docs/reviews/*proof*`, `*proprietary_edge*`, `*best_edge*`) and the
  tracked `paper_ledger/*.json`.
- **What it touches.**
  - The frozen lanes stay valid: their rules were fixed before the data existed, and their journals are separate.
  - A Gemini "edge" chosen on those windows is not independent evidence for or against the December lanes.
- **Fix.**
  1. I do not open those reviews' numbers or `paper_ledger/` before 2026-12-22, and before 2027-01-20 for Hyperliquid
     funding (R278). The room was told the same, and quoted no number.
  2. The rule now reaches the Gemini agent through [ROOM.md](../guides/ROOM.md).
  3. `lab/sealed.py`, a table of these windows. Fetchers and the room prompts read it. Mine, 3 h, after 12-13.
  4. **The live paper trader, before any "yes"** (the owner's decision). Its output cannot feed a stake verdict until
     four defects are fixed (room GT-07 to GT-10, critic CR-18):
     - a hard-coded APY when a pool is missing (`live_paper_trader.py:523`);
     - a placeholder Binance volume the liquidity gate then skips (`:331`);
     - a NAV that charges the entry cost only (`:746`);
     - a gate that counts calendar dates (`:229`) and can print "ELIGIBLE_FOR_OWNER_CALIBRATION_STAKE" (`:246`).

     My advice: let it run only as a test of the plumbing, with its numbers kept out of docs until 12-22.

### P0-3. CI does not run on a push to the working branch (V)
- Add `push: branches: [claude/yo-9a1k5w]` to `checks.yml`, with `paths-ignore` for the journals and data branches
  that bot ticks touch. Mine, 1 h, 12-09.
- The local run (2.0) shows the gate would be red, so it lands after the fixes:
  - the two journal-reading tests are excluded by name until 12-22;
  - the ERROR is traced and skipped when its file is absent;
  - the expiry test injects its disk figure.
- **Done 2026-12-09.** All three fixes landed, with `push` and `paths-ignore` added to `checks.yml`. The local full gate
  ran (`python -m lab check --suite full`). Its only red was 12 recorder tests whose disk guard
  (`scripts/event_journal.py:46`, 2.0 GB) saw 1.6 GB free in this container. Once caches were cleared they pass, 28 of
  28. A CI runner has far more free disk; whether those tests should inject the disk figure is left as a note,
  not a fix. The first CI run on a push (00:06 UTC) ran 3,658 tests with 2 import errors. `requests` was missing from
  CI's locked environment, and two frozen fetch scripts import it at module level. A frozen PREREG hashes
  `requirements-test.lock`, so `requests` and its four dependencies get their own hashed lock (`requirements-net.lock`),
  which `checks.yml` installs after the first. The next push (61ab02538) ran green: run 48194455493.

### P0-4. Frozen files were edited, by both agents (V)
- **What happened.**
  - **The engine.** The Gemini commit 8d539fca8 changed 6 of the 7 engine sources that 12 PREREG folders hash. For
    example, R541 freezes `engine/src/data.rs` at `4f4ea1ae…`, and it had become `3bcd726f…`.
  - **GATES.md.** My own commit 2b1b1a340 (12-07) edited `docs/GATES.md`, which 61 PREREGs hash at `e7dd02fa…`. R547
    then froze the edited version (`aad7b27c…`). This morning's audit commit edited it again.
- **Content of the engine change** (room EN, checked on the diff):
  - `data.rs:198` sums several funding prints in one bar instead of keeping the last. The buffer starts at 0, so the
    sum is right when a bar spans several settlements; a duplicate print would be counted twice.
  - `factors.rs` charges full turnover after a gap.
  - The reserved-path check is slightly stronger for `gate_hist`.
  - `total_cmp` replaces panics on NaN.
- **Done 2026-12-08.**
  1. **The engine sources are back at their frozen versions** (`git show 8d539fca8^`).
     - The engine's own tests pass: 18 of 18, `cargo test --offline`.
     - The Gemini changes stay in history at 8d539fca8, as a candidate engine v2 to review on its branch.
     - Before any v2 carry number is quoted, the duplicate funding timestamps are counted per feed.
  2. **`docs/GATES.md` is back at `e7dd02fa…`** (61 PREREGs).
     - My 12-07 amendment (the Kraken, Lighter, Upbit and Bithumb samples) and the full reads table, batches 1-3 and
       Kraken 1, moved to [GATES_ADDENDA.md](../GATES_ADDENDA.md). That file is append-only and protected.
     - R547's version stays in history (`git show 2b1b1a340:docs/GATES.md`). R547 never runs again.
  3. **`scripts/frozen_inputs_check.py`** (with tests) reads every tracked PREREG and builds {file: frozen hashes}. It
     fails when a change moves a file off a frozen version to a version no PREREG holds.
     - It runs in the hook and in `.github/workflows/frozen-inputs.yml`.
     - Replayed on history: it refuses 8d539fca8 (six engine sources, frozen by 4 to 11 PREREGs each) and this
       morning's GATES edit (88935ce43). It would have refused 2b1b1a340 on the day; R547 froze that version since.
- **Consequence for every fix below.** A fix to a file with a frozen version ships as a new file or function beside it.
  Old lanes keep the old one. That covers the critic's CR-23 to CR-29: `lab/xfund.py`, `lab/xfund_v2.py`,
  `lab/carrylane.py`, `lab/data.py`, `lab/config.py`, `lab/flow*.py`, `scripts/qx_run_verified.py`, the engine and any
  script a PREREG names.
  - No script a PREREG names is moved. 284 PREREGs name a `scripts/` path, so T3-9 becomes an index only.

### P0-5. "Proved" labels without a registered round (V for the cited lines)
- **The claims.**
  - Seven Gemini reviews call edges "PROVED", "PROVEN CORE" or "verified". None has a row in `registry/rounds.csv` or a
    frozen PREREG (room GC01).
  - `prove_best_edge.py:828` writes the label as a fixed string.
  - The docstring promises a 15% counterparty haircut (`:668`) that the gross at `:690-693` does not apply. The 0.75
    at `:689-690` is a capital-efficiency factor for the hedged legs, not that haircut.
  - Room findings I did not re-open:
    - GC02: the "unseen" 2026-H2 split is the same 2026 cache that chose the parameters.
    - GC07: a cost gate computed from the same row's realised gross, a look-ahead.
    - GC04: one 106-day window, with weights set by hand.
    - GC14: thresholds fixed after a failed round, the rest of the grid unrecorded.
  - `docs/STATUS.md:15` says the vault payers are all in sample.
- **Fix.**
  - Nothing from those reviews enters `STRATEGY_BOOK`, the yield table or an owner message without a registered,
    frozen round.
  - Their titles should read "candidate", not "proved": the Gemini agent's files, through the owner.
  - After 12-22 I move the candidates worth a test into `docs/reviews/open_questions.md`, each with the window it was
    found on. Mine, 1 h.

### P0-6. The December reads depend on this one session (V)
- **The gap.** No workflow runs the four read scripts (grep: 0).
  - Four one-shot scheduled tasks bound to this session exist and are enabled (checked 2026-12-08): R523 on 12-13 at
    09:41 UTC, R527 on 12-15 at 09:13, R510 with R512 and R514 on 12-20 at 09:07, R521 on 12-22 at 09:17.
  - R546, frozen to run at R514's read, is now named in the 12-20 task.
- **What the reads do not depend on.**
  - The forward lanes are written by `lab/carrylane.py`. Its exits use a causal rule: 3 stale days or a delisting
    seen live (`lab/carrylane.py:691-697`).
  - So the replay look-ahead (T1-12) and the v2 mark fallback (T1-24) do not touch the December journals. The reads
    import neither `lab/xfund_v2.py` nor the engine (grep).
  - The lanes fetch their own windows, not `lab/data.py`'s 2026-09-30 history (no `data.END` in `carrylane.py`). That
    answers the critic's CR-22 and CR-23.
- **Fix.** A backup `claude-december-reads.yml` that runs each script on its frozen date and commits the output; each
  script keeps its refusal before its date. Mine, 3 h, written and dry-run before 12-13. The R510 date is the frozen
  PREREG's, quoted in STATUS (`docs/STATUS.md:557` says about 12-20) and in the decision page (`:38`, about 12-19).

- **Done 2026-12-08:** `scripts/december_reads_backup.py` and `.github/workflows/claude-december-reads.yml` (daily at
  09:47 UTC, 12-13 to 01-31, after the journal ticks). It counts each lane's scored days first and runs a read only
  once its first look is reached, because the R510, R512, R514 and R521 scripts print interim statistics whenever
  they run. It writes a read's JSON to `docs/reviews/december_reads/` only when the verdict is new, with a status of
  dates, counts and verdict words. R546 stays manual. Dry run on 12-08 with the date set to 12-22: R510 19 scored
  days, R512 18, R514 8, R521 16, so R514's 30-day read is likely in January, not on 12-20. Tests: 5 of 5.

### P0-7. A local server open to the network (V)
- **The code.** `server.ts:21` binds `0.0.0.0`, and `server.ts:191` and `:220` are unauthenticated POST routes that
  start the paper traders. The dataset route is an allow-list (`:239-246`), so there is no path traversal.
- **Fix.** Bind `127.0.0.1` unless `HOST` is set, and add an in-flight guard on `:191`. It is the Gemini agent's file,
  so it goes through the owner (rule 8 in ROOM.md). Not urgent before 12-13.
- **Related, older.** `free-ai-agent.yml` dates from 11-17 (before the Gemini commits). It runs
  `anomalyco/opencode/github@latest` with `contents: write` and two model keys, and has no concurrency group.
  - Owner action: pin it to a SHA and add a concurrency group.

### P0-8. My own stale status lines (V)
**Done:** the STATUS header now dates each section; the R548 line says it was withdrawn; R547's FAIL and this audit
are in "En bref".

## 3. Tier 1: truth of results (December and after)

Every fix in this table that touches a file with a frozen version ships beside it (P0-4).

| Id | Flaw | Evidence | Fix | Hours |
|---|---|---|---|---|
| T1-1 | No status update path: rows stay REGISTERED forever (63 with a FINDINGS; 5 DONE with PENDING) | `lab/registry.py:60` only `append` (R); board §2 (V) | `registry/status_events.csv` (event_id, round_id, utc, field, value, reason, source) + `set_status()` + `current()` merged view; backfill from FINDINGS headers | 12 |
| T1-2 | R180 ARMED with a go-real gate on a retired lane, folder absent; R181 CONFIRMED with its folder absent | `rounds.csv` rows R180, R181 (V); `docs/STATUS.md:527` | both already caveated (`docs/reviews/room_20261125/label_caveats.md:95-101`); status events once T1-1 exists; any page citing R181 as evidence names the caveat | 1 |
| T1-3 | R391 CONFIRMED in the registry, "PASS, but small" in its FINDINGS; dYdX and Lighter days were rarely fresh | `experiments/reserved_batch2/FINDINGS.md:3` (V) | **done:** caveat appended to `label_caveats.md` | 1 |
| T1-4 | Reads table stopped at batch 1 | `docs/GATES.md` (V) | **done:** the full table is in `docs/GATES_ADDENDA.md`; generate it from the registry later | 1 / 2 |
| T1-5 | Freeze-before-run is not checked: the sidecar proves the spec did not change, not that it came first | `lab/prereg.py:19` (V) | integrity check: the commit adding `PREREG.sha256` precedes the first commit touching `results/` | 3 |
| T1-6 | PREREG forecast, power, break-even and pre-mortem are required in text only | `templates/lane/PREREG.md:57` (R) | integrity ERROR for a new frozen PREREG missing them, and for a forecast id absent from `forecasts.csv` | 3 |
| T1-7 | Blank trial counts pass and count 0 | `scripts/check_research_integrity.py:163` (V); R143 R144 R180 R181 R183 R184 (V) | refuse blank at append; status events for the six | 1 |
| T1-8 | One row (R192) is 85% of the multiple-testing denominator; no effective count | `lab/registry.py:99` (V) | `effective_trials()` by family, in a new function; R192's basis written | 3 |
| T1-9 | Flat 7 bp cost below Gate's 7.5 bp taker fee in v1 carry lanes (Q12) | `registry/refresh_queue.csv` Q12 (V) | `lab/venue_costs.py`: fee and measured book cost per venue; new lanes refuse a cost below the fee; frozen lanes keep their numbers with a caveat (CR-28) | 3 |
| T1-10 | Identity guard is correlation only; another instrument passes (Q13) | `lab/carrylane.py:47`, `lab/xfund.py:139` (R) | a level check in a new function (R547's rule: ratio within 2% on 20 days), used by new lanes | 2 |
| T1-11 | Dead-market zero-funding rows read as free legs (Q14) | `refresh_queue.csv` Q14 (V) | funding counts only on days with a fresh price; a new check beside `lab/freshness.py` | 2 |
| T1-12 | Look-ahead "dead" exit in backtests: the Python replay and the engine's legacy default exit the day after the series' last fresh day in the whole history | `lab/xfund_v2.py:124`, `lab/xfund.py:198` (V); `engine/src/spread.rs:393` (R) | a causal stale-day rule as a new function, the same as the paper lanes' (`lab/carrylane.py:691-697`); re-run the carry headlines (R508, R525, R533, R541) with it as new ids and report the delta by year. The delisting price is the last print either way, so the delta is expected small, but it is unmeasured | 6 |
| T1-13 | Reserved guard checks the spec's start date, not the rows read; symbols joined into paths unchecked | `engine/src/data.rs:182`, `spread.rs:216` (R) | in engine v2 only: filter rows by time, reject `/`, `\`, `..` in symbols, fixture tests | 4.5 |
| T1-14 | No loader contract test (day start, candle open); the lesson recurred three times (L010, L011, L088) | room MT11 (R) | one test per venue loader comparing one window of candles with raw trades, from held fixtures | 4 |
| T1-15 | The haircut table (HLZ t > 3, Bonferroni by family) appears in 4 of 262 FINDINGS | room MT06 (R count); `scripts/registry_haircut.py` runs (V) | the FINDINGS template carries the script's line; CI runs it | 1.5 |
| T1-16 | 1x/2x/3x costs and the best-year share are checked by memory | AGENTS.md:39; room MT09-MT10 (R) | FINDINGS lint in integrity | 2 |
| T1-17 | A runner for an unregistered round: R381 cites an untracked PREREG | `scripts/run_negfundprior.py:1-2`; no R381 row (V) | find whether it ran; register it or note it | 1 |
| T1-18 | Forecasts have no due date | `registry/forecasts.csv` (V) | a `due_utc` field through a forecast-amend row type; the board lists overdue ones | 1.5 |
| T1-19 | Duplicated stats helpers that differ (NW lag caps, Sharpe ddof) | room SC04, CT-09 (R) | parity test per variant; new code imports `lab/stats.py` / `lab/inference.py` | 6 |
| T1-20 | The seen-before search is free text in the PREREG template, and `seen_rounds.py` is in no CI job | `templates/lane/PREREG.md:64` (R, room MT08) | integrity requires its output in a new PREREG | 1 |
| T1-21 | The go-real gate counts only finite days and reports no coverage: 20 scored days out of 2,000 can pass | `lab/gate.py:28-31,58` (V) | a new function returning `n_missing` and coverage; the owner sets a floor in a new key, the old constants untouched (CR-26) | 2 |
| T1-22 | A paper carry lane can enter a coin whose listing check failed | `lab/carrylane.py:722` (R) | an opt-in flag for new lanes; the running lanes are read as frozen | 2 |
| T1-23 | Missing funding prints read as 0 in eligibility and P&L; missing order-flow days never re-fetched; `lab/flowfeat.py` (18 scripts) has no test | `lab/carry.py:17,53`, `lab/flow.py:100,110` (R) | coverage counts in new functions; `tests/test_flowfeat.py` | 10 |
| T1-24 | A missing mark file silently switches valuation to last trade in v2 replays | `lab/xfund_v2.py:94-95` (R) | record the valuation source, in a new version | 1 |
| T1-25 | The passive-fill simulation fills on candle high and low, like R514's forward rule | `scripts/run_passive_kraken.py:169` (critic CR-20, V) | a caveat on the numbers that used it; R546 re-measures on executions at R514's read; nothing frozen is edited | 0.5 |

## 4. Tier 2: reproducibility (data and recorders)

| Id | Flaw | Evidence | Fix | Hours |
|---|---|---|---|---|
| T2-1 | 27 provenance records name a folder absent here; lanes that read them cannot be re-run on a fresh container | board §3 (V) | extend `registry/data_manifest.csv` (85 rows, all restore scripts exist) with `depends_on`, `end_date` and coverage (first and last bar, count, holes) instead of bytes; `scripts/handover.py rebuild --plan`. The REFETCH class of forward inputs (room DP18) is part of it | 6 |
| T2-2 | RECORDED data (unlocks, news first-seen times) exists only in the archive | `registry/data_manifest.csv:47,61` (R) | the archive is the `origin/data-archive` branch, last commit a656ebccb on 2026-11-09 (V); test one restore of `data/unlocks` into the scratchpad and record its hash | 2 |
| T2-3 | Two end dates for one dataset: `lab/data.py:25` END 2026-09-30, the manifest restores to 2026-10-20 | (V for `lab/data.py:25`) | the end date moves into the manifest; `lab/data.py` is frozen (11 PREREGs), so a new reader uses it | 1 |
| T2-4 | Byte-based drift alarms cry wolf: `settlelit1h_1m` "40 missing" not reproduced; `macro` has 32 unrecorded files | room DP13-DP14 (R) | coverage-based alarms; re-record `macro` provenance | 2 |
| T2-5 | Local recorders all stopped 2026-11-06; data branches are alive (cuho, futroll, okx-xperp, xyz-books, hl-vaults on 12-06/07) | board §4 (V) | name the open question that needs each dead recorder; restart none without one (Q10 rule) | 1 |
| T2-6 | Binance histories end 2026-09-30 | board §3 (V) | extend to 2026-11-18 only, and only when a registered question needs it | when needed |
| T2-7 | Push-retry loops can lose a snapshot: a failed `pull --rebase` hidden by `\|\| true`, no `rebase --abort` | `claude-xyz-books.yml:91-92` (R) | one shared loop script with abort and `::error::`; one push-only concurrency group | 2.5 |
| T2-8 | Four idle hourly `quant-*` workflows still scheduled (96 runs a day, gated to tick nothing) | `quant-runtime.yml:4` (R) | remove their `schedule:`; keep dispatch | 0.5 |
| T2-9 | Clippy is not installed; the engine has no lint | room EN (R) | `rustup component add clippy` in CI | 0.5 |
| T2-10 | TypeScript has no test or typecheck in CI | `package.json` scripts; room SC02 (R) | the Gemini agent: `npm test` and `tsc --noEmit` job | 1 |

## 5. Tier 3: hygiene (size, docs, scripts)

| Id | Flaw | Evidence | Fix | Hours |
|---|---|---|---|---|
| T3-1 | 475 of 656 commits in two weeks are bot ticks on the working branch; they bury the lab's own history and every merge | `git log` (V) | move forward-journal ticks to a `paper-ticks` data branch (the recorders already use data branches) | 6 |
| T3-2 | `.git` 2.3 GB; `experiments/flow72_fwd2` dominates history; chunk tarballs up to 61.7 MB | room SS-06, SS-07 (R) | stop the growth first (T3-1); untrack tarballs with `git rm --cached`; a history rewrite only with the owner's yes and a `git filter-repo --analyze` dry run, since it changes every SHA and may break recorded hashes | 3 |
| T3-3 | 222 tracked logs; 5 tracked files that `.gitignore` already ignores | room SS-05 (R) | `git rm --cached` (files kept on disk) after `frozen_inputs_check.py --list` shows no PREREG holds them | 1 |
| T3-4 | No size guard on new files | (V: none in `precommit_guard.py`) | refuse new blobs over 5 MB unless allowed by name | 0.5 |
| T3-5 | `paper_ledger/` live state and journal tracked in git without a decision | `git ls-files paper_ledger` 10 files (V) | the owner and the Gemini agent decide; my advice: keep reports, move live state to a data branch | owner |
| T3-6 | Nine overlapping maps and status pages (MAP, EDGE_MAP, EDGE_SCOREBOARD, DIRECTION, RESEARCH_HANDOFF, HANDOVER, MASTER_REPO_CATALOG, GITHUB_SYNC, CARTE) | room DC (R) | STATUS is the one status page; CARTE the owner's map; the rest `git mv` to `docs/archive/` with an index line, after checking inbound links and frozen hashes | 4 |
| T3-7 | 9 broken links (README.md, docs/methods/README.md); 5 method dossiers advertised and absent | room DC01-DC03 (R); dossiers (V) | link check in `scripts/verify_citations.py`, in CI; write the five dossiers (rule 16) or mark them "not written" | 1 + 6 |
| T3-8 | `docs/LESSONS.md` is 1,753 lines | critic CR-15 (V) | split by month, newest file read at the open step; the append-only check covers each part | 1 |
| T3-9 | 601 flat scripts; 475 patch `sys.path` | room SC (R) | an index by family only: no script a PREREG names is moved (284 PREREGs name one) | 2 |
| T3-10 | Registry folder hygiene: 4 experiment folders with no row; 6 rows pointing at missing folders; 58 PREREG-only folders | room RG (R) | status events (T1-1) and a board line | 1 |

## 6. Tier 4: enhancements (capability, not repair)

1. **Status ledger as a product.** With T1-1, the board and the owner's map show the true state of every round.
2. **A sealed-window table** (P0-2) that fetchers, the board and room prompts read. "Do not peek" becomes code, not
   memory.
3. **Run receipts.** Each run writes into `report.json`:
   - rows read by year;
   - dropped non-finite values;
   - the engine version;
   - the data manifest hash.

   A reproduction can then be checked line by line (room EN E2-E3).
4. **Dated read runners** (P0-6) for every frozen read date in the registry, refusing early and running on time.
5. **One venue cost table** (T1-9) with fee, measured book cost at $250/$1k/$5k and date, read by new lanes instead of
   scattered constants (room MT13).
6. **A claims linter.** In docs, "proved", "verified", "PASS" or "edge" next to a number fails unless a registry
   verdict row is cited (room DC E2).
7. **`effective_trials()` and a family haircut column** on the strategy cards (T1-8, T1-15).
8. **The Gemini agent as a reviewed contributor.** Its useful parts go through its branch, a PR, CI and a room critic,
   like any lane:
   - the `total_cmp` fixes and the stricter `gate_hist` check, as engine v2;
   - the dashboard;
   - a live paper trader with a hash-chained journal.

## 7. Owner-only actions

| Action | Why | Time |
|---|---|---|
| Relay the Gemini section of `docs/guides/ROOM.md` to the Gemini agent | P0-1, P0-2, P0-4 | 5 min |
| Branch protection on `claude/yo-9a1k5w`: block force pushes and deletion, **no required status checks** (they would refuse the bots' direct journal pushes). The proxy refused Claude's API write (HTTP 403) | P0-1 | 5 min |
| **Decided 2026-12-08** (the owner delegated it): the live paper trader may run as a test of the plumbing. Its numbers are not evidence and stay out of docs and messages until 12-22 and until its four defects are fixed (P0-2 step 4) | P0-2 | done |
| Ask the Gemini agent for "candidate" titles and the `server.ts` bind fix | P0-5, P0-7 | 5 min |
| `free-ai-agent.yml`: the concurrency group is **done** (one run per issue or PR). Pinning `anomalyco/opencode/github@latest` to a commit SHA stays the owner's: this session may not read that repository | P0-7 | 5 min |
| **Decided 2026-12-08** (delegated): no history rewrite. `paper_ledger/` stays tracked for now; the Gemini agent moves its live state to a data branch on its next change, and keeps its reports in git | T3-2, T3-5 | done |

## 8. Order of work (mine)

| When | Items | Hours |
|---|---|---|
| 12-08, done | P0-1 steps 2-4; P0-4 (engine and GATES restored, frozen-inputs guard); P0-8; T1-3; T1-4; R546 named in the 12-20 task; ROOM.md rules for the Gemini agent | 6 |
| 12-09 | P0-3 (the three fixable test failures, then CI on push) | 3 |
| 12-10 to 12-12 | P0-6 backup workflow, dry-run; T1-5; T1-7 | 7 |
| 12-13 to 12-22 | the December reads on their dates (nothing may delay them); between reads: T1-1, T1-9, T1-10, T1-11 | 20 |
| After 12-22 | P0-2 step 3; P0-5 register of the Gemini candidates; T1-12 onwards; Tier 2; Tier 3 from T3-1 | 80 |

## 9. The critic's findings and what changed

| Critic | Verdict | Change |
|---|---|---|
| CR-01 GATES.md is frozen by 61 PREREGs; the 8 lines were mine | accepted | GATES.md restored; amendments and reads table in `GATES_ADDENDA.md`; P0-4 |
| CR-02 the Gemini commits are not merges; my merge brought the engine commit in | accepted | §1, P0-1 |
| CR-03 "never runs" overclaims | accepted | "not on a push" |
| CR-04 "the plan of 11-30 says pytest -q": no tracked evidence | accepted | dropped (the line is in my plan-mode file, outside the repo) |
| CR-05, CR-06 engine and module counts | accepted | counts from `frozen_inputs_check.py --list`, method named |
| CR-07, CR-08 "done" items were uncommitted | accepted | committed in 88935ce43 and this commit; the GATES edit reverted |
| CR-09, CR-10 the failing tests and most unindexed docs are mine | accepted | 2.0 |
| CR-11 ERROR cause unverified | accepted | the test is named from the 12-07 traceback: `test_carrycost_hist.EventsTest.test_sides` |
| CR-12 to CR-16 wrong lines and counts | accepted | fixed |
| CR-17 STATUS bullets already fixed in the working tree | accepted | P0-8 |
| CR-18 live-trader defects dropped while advising it may run | accepted | P0-2 step 4 |
| CR-19 R181 | accepted | T1-2 |
| CR-20 DP02 | accepted | T1-25 |
| CR-21 GC04, GC07, GC14, MT08 dropped | accepted | P0-5 (room, not re-opened); T1-20 |
| CR-22 Binance END before the December reads | checked | the forward lanes fetch their own windows; no `data.END` in `carrylane.py` |
| CR-23 the reads use `xfund_v2` with its look-ahead | rejected after checking | the paper lanes exit causally (`lab/carrylane.py:691-697`) and the reads import no `xfund_v2`; the look-ahead is a backtest issue (T1-12) |
| CR-24 to CR-29 fixes that edit frozen files | accepted | P0-4 consequence; every row in §3-5 ships beside the frozen file; T3-9 index only |
| CR-30 the 11-18 "seal" has no cited rule | accepted in part | the source is my register (`open_questions.md:29`), not AGENTS.md; P0-2 says so, and the rule now reaches the Gemini agent through ROOM.md |
| CR-31 the 0.75 factor | accepted | P0-5 |
| CR-32, CR-34, CR-35 counts and wording | accepted | fixed |
| CR-33 `free-ai-agent.yml` predates Gemini | accepted | P0-7 |

Room claims I rejected earlier, still standing:
- MT06: the haircut script runs in `.venv`, where scipy is installed.
- SS-01: the `api_key` literal is a test sentinel.
- DP01: R514's frozen rule is known, and R546 re-measures it.
- DP08: the archive is the `origin/data-archive` branch.

## 10. What was not checked, and room conduct

- **Not checked by me:**
  - the room's R items beyond the lines named;
  - the contents of `paper_ledger/` and the Gemini reviews' numbers (P0-2);
  - any journal, any reserved folder;
  - `parallel_paper_arena.py` in full;
  - whether R192's 8.3 million trials are real.
- **Room conduct:**
  - The data auditor's scratch `os.walk` listed the entries of `reserved/` directories (counts printed, no file
    opened). The secrets auditor's first scan touched `paper_ledger/` before stopping (output not viewed).
  - Three auditors made a stray tool call, none with an effect. The code auditor wrote a scratch file outside the
    scratchpad, then deleted it.
  - The next room prompt adds: "use `find -prune` on `reserved` and `journal`; never `os.walk` a data venue folder".
- **Unittest:** two of my own tests printed row counts of the R520 and R524 journals (16 and 13), no money number.
  They are excluded from runs until 12-22.
