# Critic of the master plan, 2026-12-08

Id prefix CR. Target: `docs/reviews/repo_audit_plan_20261208.md`. Line numbers below are from the plan as it stands
now (316 lines). The plan changed while I worked: my first read had 308 lines, and T1-3, T1-4, P0-8 and section 8 were
then marked "done". I re-grepped every line I cite against the current file.

## Scope and what I checked

- Section 1 rows, every (V) item, and the cited lines of P0-1 to P0-8 and T1-1 to T3-10. I read cited lines with
  `sed -n`, and re-ran the counts with git, grep, sha256sum and a short Python parse of `registry/rounds.csv`.
- Frozen status: I counted PREREG hash lines (a line with a 64-hex sha and a path) and, separately, PREREG mentions,
  because the plan mixes the two.
- The eleven room reports: every high and critical row (I list them in section 3).
- Not checked: the unittest suite (not re-run: the room rules forbid running it, and it reads sealed journals), the
  lab integrity command, `scripts/lab_board.py`, the 9 broken links, the 22 PREREG-cited Gemini numbers, anything in
  `experiments/*/journal/`, `data/*/reserved/`, `paper_ledger/`, or the numbers in the proof and best-edge reviews.
  Room-only claims are marked "room" and were not re-opened by me.

## Section 1: numbers and cited lines

| Plan item | Plan says | I found | Result |
|---|---|---|---|
| Commits since 11-24 (line 28) | 656: bot 475, Claude 179, SaikiK12 2 | `git log --since=2026-11-24 --format=%an \| sort \| uniq -c`: 475 / 179 / 2 | ok |
| Lines removed by the two Gemini commits (line 28) | 239 removed, 0 added (LESSONS, OWNER_LEDGER, GATES) | LESSONS 98+69, OWNER_LEDGER 32+32, GATES 8 = 239; 0 added | ok |
| checks.yml triggers (line 29) | pull_request and workflow_dispatch; "so it never runs" | `.github/workflows/checks.yml:3` `  pull_request:`; `:4` `  workflow_dispatch:` | triggers ok; "never runs" overclaim (CR-03) |
| Git hooks (plan line 31 area) | none installed | `.git/hooks` has only samples | ok |
| `pytest` (line 33) | absent from requirements lock | `grep -i pytest requirements*.lock` exit 1 | ok; the "11-30 plan" claim fails (CR-04) |
| Registry (line 34 area) | 326 rows: DONE 202, RUNNING 71, REGISTERED 46, ABANDONED 5, ARMED 1, PLANNED 1; 63 open rows with FINDINGS; 6 blank trials | counts match exactly; open rows with FINDINGS = 63; blanks R143, R144, R180, R181, R183, R184 | ok |
| DONE rows with PENDING verdict (T1-1) | 5 | R310, R311, R367, R370, R466 | ok |
| Program trials (line 35) | 9,785,839; R192 8,320,806 (85%) | recomputed sum 9,785,839; R192 8,320,806 | ok |
| Open forecasts (line 36) | 20, none with a due date | 72 forecast ids, 20 with no resolve or void row; no due column | ok |
| Workflows (line 37) | 32 | `ls .github/workflows \| wc -l` = 33 | minor mismatch (CR-32) |
| Lab modules hashed (line 38) | carrylane.py 22; gate.py 5 | hash lines: carrylane.py 13; gate.py 0 (its PREREG mentions are prose) | mismatch (CR-06) |
| Engine sources changed by 8d539fca8 (line 40) | 6 of 6 hashed files | data, spread, factors, events, stats, reserved changed; `engine/src/main.rs` hashed too and unchanged (2e523e2b…) | 6 of 7 (CR-05) |
| Engine sha for data.rs | 4f4ea1ae… becomes 3bcd726f… | `git show 8d539fca8^:engine/src/data.rs \| sha256sum` = 4f4ea1ae…; `git show 8d539fca8:…` = 3bcd726f… | ok |
| Frozen PREREGs hashing engine (line 41) | 10 (R271, R273, R274, R277, R282, R288, R391, R392, R541, R542) | 12 folders name engine/src: adds R275 (xfund_v1) and R276 (xvfac_v1); data.rs hash line in 11 PREREGs | mismatch (CR-05) |
| R541 freezes data.rs at 4f4ea1ae (P0-4) | yes | `experiments/carry_reselect_v1/PREREG.md:202` `4f4ea1ae3047…  engine/src/data.rs` | ok |
| Repo size (line 43) | .git 2.08 GB packed; 222 tracked logs | size-pack 2.08 GiB; `git ls-files \| grep -c '\.log$'` = 222 | ok |
| Docs (line 44) | about 41,200 lines; 5 dossiers absent | tracked docs/*.md = 41,018 lines; `docs/methods/` has README, carry, gex only, so vaults, flow, calendar_weekend, forced_flows, xsec_micro are absent | ok (low: CR-34) |
| Scripts (line 45) | 601 flat files | `ls scripts/*.py` = 601 | ok |
| Data manifest | 85 rows | `registry/data_manifest.csv` 86 lines with header | ok |
| P0-2 fetch lines | fetch_untested_26:55,122; fetch_deepened:49,109,134,142; prove_best_edge:298,325,344; live_paper_trader:293,304,321 | each line exists and holds the quoted call or constant | ok |
| P0-5 lines | prove_best_edge:828 fixed label; :668 haircut; :690-693 gross; proprietary_edge_lab:1609 | all present as cited | ok (see CR-31) |
| P0-7 lines | server.ts:20 binds 0.0.0.0; :191, :220 POST; :239-246 allow-list | bind is `server.ts:21`; POST routes :191 and :220 ok; :239 `app.get("/api/datasets/:id"` and :246 `res.json(datasets[id]);` ok | line 20 wrong (CR-12) |
| P0-6 date | STATUS.md:551 says 12-20 | 551 is a table separator; the row is `docs/STATUS.md:557` `\| about 2026-12-20 / 12-22 \| R510` | wrong line (CR-13) |
| P0-8 | STATUS:16 says R548 registers the pair | HEAD line 16: "R548 enregistre la paire avant sa lecture du 08-02-2027." (true at HEAD); the working tree already rewrote it | ok at HEAD; stale in working tree (CR-17) |
| T1-2 R180 reason | STATUS.md:532 | R180 is at `STATUS.md:527` and `:538`; 532 is a heading | minor (CR-16) |
| T1-4 | GATES reads table misses batches 2 and 3 | HEAD `docs/GATES.md` has only batch 1 and Kraken 1 rows; the working tree adds them | true at HEAD; "done" is uncommitted (CR-07) |
| T1-7 | blank trials | 6 blanks, as listed | ok |
| T1-12 | lab/xfund_v2.py:124, lab/xfund.py:198 | `lab/xfund_v2.py:124` `if (forced_fn(p, d) if forced_fn else (a.last_fresh < d or h.last_fresh < d)):`; `lab/xfund.py:198` same form; `last_fresh` set in `lab/xfund.py:81` from the whole array (`int(fr[-1])`) | ok; look-ahead confirmed |
| T1-21 | go-real counts finite days only; 20 scored days can pass | `lab/gate.py:28` `scored = np.isfinite(raw)`; `lab/config.py:21` `"min_scored": 20`; `lab/gate.py:58` `"enough_scored": n >= rules["min_scored"],` | ok |
| T1-9 | Q12: flat 7 bp below Gate's 7.5 bp fee | `registry/refresh_queue.csv` Q12 contains "Gate's taker fee alone is 7.5 bp" | ok |
| T1-17 | R381 cites an untracked PREREG | `scripts/run_negfundprior.py:2` cites `experiments/negfundprior_v1/PREREG.md`; not tracked; no R381 row | ok |
| T2-2 archive | origin/data-archive a656ebccb, 2026-11-09 | `git log -1 origin/data-archive` = a656ebccb 2026-11-09 | ok |
| T2-7 | claude-flow-paper.yml:175 hides failure with `\|\| true` | line 175 has `&&` and no `\|\| true` (only claude-xyz-books.yml:92 has it) | wrong (CR-14) |
| T3-8 | LESSONS 1,728 lines | `wc -l docs/LESSONS.md` = 1753 | wrong (CR-15) |
| 2.0 ERROR row | a test needs experiments/xfund_v1/results/trades.csv | no test names that path (CR-11) | unverified |
| 2.0 failing tests | two tests hashed by xfund_dhl_fwd and xfund_bfx_fwd PREREGs | `tests/test_forward_xfund_dhl.py` and `_bfx.py` each in one PREREG hash list | ok |
| 2.0 test cause | read live journals; 16 and 13 rows | `scripts/read_xfund_dhl_fwd.py:25` `LANE = ROOT / "experiments" / "xfund_dhl_fwd"` ok; the row counts I did not open (journals) | partly ok |
| P0-6 no scheduled runner | no workflow names the December reads | grep of `.github/workflows` for the four read scripts: no match | ok |
| P0-1 AGENTS rules | rules 3-4 "append-only", "one writer per file" | `AGENTS.md:8` "**Journals are append-only**"; `AGENTS.md:9` "**One writer per file.**" | ok (the rule covers journals and rounds.csv, not LESSONS: low) |
| Dates of December reads | R523 about 12-13; R527 12-15; R510 12-19/20; R521 12-22 | `docs/reviews/december_decision_20261125.md:36,37,38,39` give "about 12-13 / 12-23", "about 12-15 / 12-25", "about 12-19 / 01-03", "about 12-22 / 01-06" | ok (ranges, not single dates) |
| Methods dossiers | 5 advertised and absent | README links vaults.md, flow.md, calendar_weekend.md, forced_flows.md, xsec_micro.md; not on disk | ok |
| Integrity, unittest, board counts (data 27/17), 9 broken links | | not re-run | not checked |

## Findings

| id | sev | plan line | problem | evidence | suggested correction |
|---|---|---|---|---|---|
| CR-01 | high | P0-1 (line 60, fixes 1-5); T1-4; §5 | The plan restores GATES.md and proposes union merges on it without saying that the GATES text PREREGs cite is not HEAD. 69 PREREGs cite `docs/GATES.md` sha256 `e7dd02fa…`; HEAD is `aad7b27c…`. The 8 lines the Gemini account removed in f61fafd80 were Claude's own additions from 2b1b1a340 (12-07); Claude's restore eee26da35 re-added them, moving the file off the cited sha. | `git show 2b1b1a340 -- docs/GATES.md` adds "(Written by Claude under the existing per-venue rule; the"; `git show --numstat f61fafd80` has `0	8	docs/GATES.md`; `experiments/atlas_tape_v1/PREREG.md:143` "`docs/GATES.md` sha256 `e7dd02fa43747598…`"; `git show HEAD:docs/GATES.md \| sha256sum` = aad7b27c… | Owner or lab decision before any GATES commit. Keep the 12-07 paragraph and the Kraken 1 row as a new dated GATES version with its own sha, and say in the plan that the restore changed a cited hash. Drop the restore and the `merge=union` on GATES until then. |
| CR-02 | high | P0-1 (line 60) | "Its two merges (8d539fca8 on 12-07, f61fafd80 on 12-08)" is wrong: neither Gemini commit is a merge. The engine commit reached the lab branch through Claude's merge 3e23b892f (12-07), which merged 8d539fca8. The plan blames only the Gemini account. | `git log -1 --format='%h %an %P' 3e23b892f` gives parents 874fa1d7d… and 8d539fca8…; `git log -1 --format=%P 8d539fca8` gives one parent (6ef26cd1…); f61fafd80 one parent (18b25cbb1…) | Write "two commits by the Gemini account; a Claude merge (3e23b892f) brought the engine commit into the lab branch". Own the merge. |
| CR-03 | medium | §1 (line 29); P0-3 (lines 112-116); STATUS:26 | "so it never runs" overclaims. checks.yml fires on pull_request, and three workflows name pull_request. The evidence supports only "no run on a push to the working branch". | `.github/workflows/checks.yml:3` "  pull_request:"; `grep -l pull_request .github/workflows/*.yml` gives 3 files | Replace "never runs" with "does not run on a push to claude/yo-9a1k5w"; check the PR history before claiming no run at all. |
| CR-04 | medium | §1 (line 33) | "the plan of 11-30 still says `pytest -q`" has no evidence. No tracked file contains "pytest -q". The only hit is this audit plan, which is untracked. | `git ls-files \| xargs grep -ln "pytest -q"` returns nothing; `docs/reviews/repo_audit_plan_20261208.md:33` | Name the file that says it, or drop the claim. |
| CR-05 | medium | §1 (line 41); P0-4 (line 120); T1-13 | The frozen-engine list is incomplete and the count wrong. 12 PREREG folders name engine/src; R275 (xfund_v1) and R276 (xvfac_v1) are missing from the plan's list. data.rs appears in 11 hash lines. "6 of 6 hashed files" is wrong: carry_reselect_v1 hashes 7 sources and main.rs did not change. | `experiments/xfund_v1/PREREG.md:43` "engine/src/data.rs  4f4ea1ae3047…"; `experiments/carry_reselect_v1/PREREG.md:206` "engine/src/main.rs"; `git show 8d539fca8^:engine/src/main.rs \| sha256sum` and `git show 8d539fca8:engine/src/main.rs \| sha256sum` both give 2e523e2b… | List all 12 with ids; say "6 of 7 hashed sources changed; main.rs did not". |
| CR-06 | medium | §1 (line 38); T1-21 (line 198); T1-22 (line 199) | "hashed by" counts mix mentions with hash lines. Hash lines: carrylane.py 13 (plan says 22); gate.py 0 (plan says 5). gate.py appears in PREREG prose such as "**Code:** `lab/live.py`, `lab/flowfeat.py`, `lab/slices.py`, `lab/gate.py`". The rule to build new functions beside frozen modules stays sound. | counts from a strict regex (64-hex and path on one line); `grep -hF "lab/gate.py"` over PREREGs gives prose lines | Use "named in N, hashed in M". Keep the new-function rule for any named module. |
| CR-07 | medium | T1-3, T1-4 (lines 188-189); §8 (line 276) | "done 2026-12-08" describes uncommitted edits. `git status` shows M on docs/GATES.md, docs/LESSONS.md, docs/STATUS.md and label_caveats.md; untracked: .githooks/, .github/workflows/append-only.yml, scripts/append_only_check.py. The GATES edit moves the file off the sha in CR-01. | `git status --short`; `git show HEAD:docs/GATES.md \| sed -n 87,88p` shows the batch-1 and Kraken rows only | Mark "done in working tree, not committed". Commit nothing until CR-01 is decided. |
| CR-08 | high | §8 (lines 268-275); P0-1 | The order of work puts "P0-1 checks 2-4" on 12-09 with no step for the dirty tree. Those checks would commit on top of the uncommitted GATES and LESSONS edits, and the plan does not separate them. | `git status --short` (above) | Add a 12-08 step: review the working-tree diff and commit it in one reviewed commit, after the CR-01 decision. |
| CR-09 | medium | 2.0 table (line ~ 47-55); P0-3 | The plan does not say who wrote the two failing tests. `tests/test_forward_xfund_dhl.py` and `_bfx.py` were first added by Claude, so the failure is Claude's own. | `git log --diff-filter=A --format='%h %an %ad' -- tests/test_forward_xfund_dhl.py` gives 89fb5474c Claude 2026-11-21 | Name the author and write "our test, our fix". |
| CR-10 | medium | 2.0 table, row test_doc_indexes | "the Gemini agent's new docs among them" blames the wrong party. Of 204 docs not named in README (first 400 entries of `git ls-files docs/*.md`), 188 were first added by Claude, 9 by the Gemini account, 7 by the github-actions bot. | command: `git log --diff-filter=A --format=%an -- <doc>` per unlisted doc | Say that most unindexed docs are Claude's; 9 are the Gemini account's. |
| CR-11 | medium | 2.0 table, ERROR row | Cause unverified. No test names `experiments/xfund_v1/results/trades.csv`; `tests/test_run_carry_v2_audit.py:33` reads `spec.toml` only; `grep -rn "trades.csv" tests` finds only a_trades.csv in test_ltwknd_fwd.py. The suite was not re-run (room rules). | the grep output above | Quote the traceback from the last run log before naming a path. |
| CR-12 | low | P0-7 (line 169) | Wrong line. Line 20 is the port; the bind is on line 21. | `server.ts:20` "const PORT = Number(process.env.PORT) \|\| 3000;"; `server.ts:21` `const HOST = "0.0.0.0";` | Cite server.ts:21. |
| CR-13 | low | P0-6 step 3 (line ~163) | "STATUS says 12-20 (docs/STATUS.md:551)". Line 551 is a table separator. | `docs/STATUS.md:557` "\| about 2026-12-20 / 12-22 \| R510" | Cite :557. |
| CR-14 | low | T2-7 (line 221) | Cites claude-flow-paper.yml:175 as hiding failures with `\|\| true`. Line 175 has no `\|\| true`. | line 175: `if git pull -q --rebase --autostash origin "$br" && git push -q origin "HEAD:$br"; then echo "pushed"; exit 0; fi` | Drop line 175 or cite the real `\|\| true` lines (claude-xyz-books.yml:92). |
| CR-15 | low | T3-8 (line 237) | LESSONS length 1,753 lines, not 1,728. | `wc -l docs/LESSONS.md` = 1753 | Update the figure. |
| CR-16 | low | T1-2 (line 187) | R180 reason cited to STATUS.md:532; the R180 lines are 527 and 538. | `docs/STATUS.md:527` "R180, an old-session row with no code or folder in this repo" | Cite :527. |
| CR-17 | low | P0-8 (lines 177-178) | Both bullets describe HEAD. The working tree already fixes bullet 1 ("R548, qui devait tester la paire, a été retiré faute de puissance (aucune ligne au registre)") and rewrote the header. The header dates each section; it does not say "over content from 12-07". | `git diff -- docs/STATUS.md`; STATUS:3 in HEAD "the summary's head updated 2026-11-23" | Mark "fixed in working tree, uncommitted"; quote the header as it is. |
| CR-18 | high | §3 dropped (room GT-07, GT-08, GT-09, GT-10); P0-2 item 4 (lines ~ 101-106) | Four Gemini live-trader defects were dropped, while P0-2 item 4 advises that the same live trader may run before 12-22. (a) GT-07: a hard-coded APY when a pool is missing. (b) GT-08: Binance volume is a placeholder and the liquidity gate skips it. (c) GT-09: NAV charges entry cost only. (d) GT-10: the gate counts calendar dates and can emit a stake verdict. | `scripts/live_paper_trader.py:523` `gains_apy = pools.get("gains_gUSDC", {}).get("apy", 10.5)`; `:331` `"vol": 1e8}`; `:746` `state["nav_1x_eur"] = round(cap0 + total_accrued + total_basis_pnl - 1.0 * entry_c1, 4)`; `:229` `unique_days = len(set(state.get("scored_utc_dates", [])))`; `:246` `"ELIGIBLE_FOR_OWNER_CALIBRATION_STAKE",` (all four re-checked by me) | Before advising "yes", list these four as conditions: the trader's output is not evidence and cannot feed a stake verdict until fixed. Restore them to §3. |
| CR-19 | medium | §3 dropped (room RG02) | R181 is CONFIRMED with a folder that is absent. T1-2 covers only R180. | `registry/rounds.csv:5` "R181,2026-10-12,unlocks_deep"; `experiments/unlocks_deep` does not exist (`ls` error) | Add T1-2b: check for a CONFIRMED verdict cited elsewhere; downgrade or caveat until the folder is found. |
| CR-20 | medium | §9 (DP01 row); §3 dropped (room DP02) | DP02 (candle high/low fill in the passive-fill simulation) is not in the plan. §9 rejects DP01 by pointing at the frozen R514 rule, which does not explain DP02. | `scripts/run_passive_kraken.py:169` "tt, lo, hi = tr.t.to_numpy(), tr.low.to_numpy(), tr.high.to_numpy()"; run_passive_kraken.py appears in 4 PREREG hash lines | Add DP02 beside DP01 in §9: caveat the numbers that use it, edit nothing frozen. |
| CR-21 | medium | §3 dropped (room GC04, GC07, GC08, GC14, MT08; not re-checked by me) | Dropping these is not defensible for GC07 if the room is right. Room GC07 cites a look-ahead gate in `scripts/verify_literature_edges.py:454` (`passes_now = cost <= (gross / 3.0)`), computed from the same row's realized gross. GC14: thresholds fixed after the R2 failure with no record of the rest of the grid. GC04: one 106-day window with hand-set weights. MT08: `seen_rounds.py` in no CI job. | room audit_gemini_claims.md rows GC07, GC14, GC04; audit_methodology.md MT08 (room-cited, not re-opened) | Add one line each to §3 with the verdict, or note it as room-only. |
| CR-22 | medium | T2-3 (line 217); T2-6 (line 220); §3 severity (room DP09) | Severity. The room rates `lab/data.py:25` END = 2026-09-30 high, to be fixed "before any December read that uses them". The plan puts it in Tier 2 after 12-22. Whether a December read uses Binance data after 09-30 is not checked in the plan. | `lab/data.py:25` `END = "2026-09-30"  # last day of the research window` | Check the inputs of R509, R510, R520, R523, R527 for Binance data after 09-30. Any that uses them moves to Tier 0. |
| CR-23 | high | P0-4 (line 124); T1-12 (line 197); T1-24 (line 201) | Inconsistent. P0-4 says the December reads use `lab/xfund_v2.py`, yet the look-ahead exit (`xfund_v2.py:124`) and the mark fallback (`xfund_v2.py:94-95`) are scheduled after 12-22. Frozen reads cannot change code, so the pre-read step is a caveat on each read's output, with the delta measured afterwards. | `docs/reviews/repo_audit_plan_20261208.md:124` "The December reads do not use the engine (`read_*_fast.py`, `lab/xfund_v2.py`; grep)"; `lab/xfund_v2.py:124` (above) | Move a caveat line for both defects into Tier 0 for each December read. Keep the fix as a new version. |
| CR-24 | high | T1-12 (line 197) | Frozen-file break. "one causal stale-day rule shared by `xfund`, `xfund_v2` and `carrylane`" edits three modules that PREREG hash lines cover: `lab/xfund.py` 7, `lab/xfund_v2.py` 3, `lab/carrylane.py` 13. | strict hash-line counts (above) | Write a new function beside each module and keep the old one for frozen lanes. Name the new ids. |
| CR-25 | high | T1-13 (line 202) | Frozen-file break and breach of the plan's own engine rule. "filter rows by time in read_cols; reject symbols" edits `engine/src/data.rs:182` and `spread.rs:216`. Both are hashed: data.rs 11 hash lines, spread.rs 8. This contradicts P0-4 step 3. | `engine/src/data.rs:182` "let c = read_cols(&root.join(klines).join(format!(\"{sym}.parquet\")), &[\"t\", \"close\", vol])?;" | Build engine v2 from a tag and leave the old tag unchanged, per P0-4. |
| CR-26 | high | T2-3 (line 217); T1-21 (line 198); T1-23 (line 200) | Frozen-file breaks. `lab/data.py` is in 10 hash lines; `lab/config.py` (GO_REAL) in 2; `lab/flow.py` and `lab/flowfeat.py` in 1 each. T1-21 proposes an owner coverage floor that would change config. | `lab/config.py:21` `GO_REAL = {"min_scored": 20, "min_mean": 0.0, "min_hit": 0.55, ...}` | Keep old constants in place; read new keys only from new code. |
| CR-27 | high | P0-4 step 1 (line 133) | Frozen-file break. `scripts/qx_run_verified.py` is in 2 hash lines, and AGENTS.md says new lanes freeze that wrapper. The plan changes its build to read from a tag. | `AGENTS.md:6` "New qx lanes use `scripts/qx_run_verified.py` and freeze that wrapper" | Create `qx_run_verified_v2.py` beside it; the old file stays unchanged. |
| CR-28 | high | T1-9 (line 194) | Frozen-lane break. "runners refuse a cost below the fee" would refuse to re-run frozen v1 carry lanes that use the flat 7 bp (R278, per Q12). Reproduction of frozen results would fail. | `registry/refresh_queue.csv` Q12: "Gate's taker fee alone is 7.5 bp" | Apply the refusal to new ids only. Frozen lanes keep their numbers with a caveat. |
| CR-29 | medium | T3-9 (line 238) | Moving or renaming scripts breaks PREREG references. 284 PREREGs name a `scripts/` path; hashed scripts include `scripts/run_clockflow.py` (50 hash lines). Shims do not change the path a PREREG names. | strict hash-line counts; `git ls-files 'experiments/*/PREREG.md' \| xargs grep -l "scripts/" \| wc -l` = 284 | Do not move any script a PREREG names. Build an index only. |
| CR-30 | medium | P0-2 (lines 88-106) | The premise "sealed" has no cited rule. AGENTS.md contains no "sealed" (grep empty). The only rule found: "the content of any journal (sealed until the read dates)". That seals journal content, not public funding history. The 2026-11-18 cut-off used by the room (GT-01) has no source in the repo. | `docs/reviews/december_blocker_check_20261130.md:17` "the content of any journal (sealed until the read dates);" | Quote the owner's or lab's rule with path:line and its scope before calling any fetch a breach. Restate P0-2 with the scope. |
| CR-31 | low | P0-5 (lines 139-146) | "never applies" is right for a 15% haircut, but `scripts/prove_best_edge.py:689-691` applies a 0.75 factor to both hedged legs. The plan does not mention it, and a reader may take it for the promised haircut. | `scripts/prove_best_edge.py:689` "b_bp = 0.75 * (b_apy * 100.0 / 365.0 + 0.5 * btc_hl.get(today, 0.0) * 10000.0)" | Add a line: the 0.75 is a capital-efficiency factor, not a counterparty haircut. |
| CR-32 | low | §1 (line 37) | Workflows count. | `ls .github/workflows \| wc -l` = 33 | Use 33 or say which ones are not workflows. |
| CR-33 | low | P0-7 "Same family" (line ~ 170) | free-ai-agent.yml predates the Gemini commits: first added by github-actions[bot] (deae1dc9d, 2026-11-17). Grouping it under the Gemini agent misleads. | `git log --diff-filter=A -- .github/workflows/free-ai-agent.yml` | Say it predates the Gemini commits. Owner action stays. |
| CR-34 | low | §1 (line 44) | "about 41,200 lines" against 41,018 tracked. | `git ls-files docs \| grep '\.md$' \| xargs cat \| wc -l` = 41018 | Minor; use the measured figure. |
| CR-35 | low | 2.0 ("first sight of them") | "these are the first sight of them" has no evidence. L095 is the first record of the failures; I found no earlier run. | `docs/LESSONS.md:14-26` (L095) | Say "first recorded". |

## Section 3: high and critical room findings the plan does not mention

Room rows I checked against the plan (all high or critical; room numbering):

- Covered: CT-02, CT-06, DP01, DP05, DP06, DP08 (corrected in §9), DP09 (severity: CR-22), DP18 (partly), DC01-DC07 (DC03 is in T3-7 but
  the Tier 3 placement is questioned: CR-22 and the DC03 note that CLAUDE rule 16 depends on the dossiers), EN01, EN02, EN04,
  EN09, GC01, GC02, GC03, GC05, GC06, GC09 to GC13, GT-01 to GT-06, GT-11, GT-14, GT-15, GT-24, MT01 to MT07, RG01, RG03
  to RG07, SC01, SC02, SC12, SS-05, SS-06, SS-07, SS-10, WF-01 to WF-06, WF-10.
- Dropped, with my verdict:
  - GT-07, GT-08, GT-09, GT-10 (live trader): not defensible, since the plan advises the same trader may run. See CR-18.
  - RG02 (R181 CONFIRMED, folder absent): not defensible. See CR-19.
  - DP02 (passive-fill simulation on candle high/low): not defensible as a silent drop. See CR-20.
  - GC07 (look-ahead gate, room-cited), GC04, GC08, GC14, MT08: room-only. Defensible only if they are named as unchecked. See CR-21.
  - DP18 (xfund_fwd and siblings absent and classed REFETCH, with history beyond the venue window): not named in the plan; the generic T2-1 item covers folders, not the REFETCH class. Defensible only if T2-1 is read to include it.
- Rejected by the plan (§9): MT06, SS-01, DP01, DP08, EN02 severity, WF-10 framing. My check: the MT06 and DP08 rejections hold. DP01 holds as "frozen lane, do not edit", but needs the DP02 caveat (CR-20).
- Room mis-cites I found (not adopted by the plan, recorded for the room): RG01 cites `docs/STATUS.md:613` for "+0.7 to +2.5%/yr (R391, R392)"; the line is 619 (`docs/STATUS.md:619` "Blind replications earned +0.7 to +2.5%/yr (R391, R392)."). DC05 quotes STATUS:16 accurately at HEAD, but the working tree has changed it since.

## Section 2: misattribution and Claude's own flaws

- Gemini blamed for things Claude did or that predate it:
  - the GATES.md deletion that the plan treats as Gemini's: the 8 lines were Claude's (CR-01);
  - the engine commit: a Claude merge (3e23b892f) brought it in (CR-02);
  - the document-index failure: most unindexed docs are Claude's (CR-10);
  - the test failures in 2.0: the test files are Claude's (CR-09);
  - free-ai-agent.yml: predates Gemini (CR-33).
- Claude's flaws the plan does not own:
  - the 12-07 GATES additions that moved the cited sha (CR-01);
  - the two-week "CI runs the full gate" and "the guard runs before every commit" claims (L095 says so; the plan only lists them in P0-8 and P0-3);
  - the GATES table left incomplete with a note saying so (`git show 2b1b1a340` adds "this table was not updated for them"), and the reads counted from memory.
- No Gemini blame that I could confirm was wrong in these: server.ts (first added by SaikiK12 in 8d539fca8), the sealed-window fetch scripts (first added in f61fafd80), the 239 removed lines (numstat).

## Section 4: severity and order

- Tier 0 items that are not urgent: P0-7 (the bind) is Gemini's file and the owner's decision; the plan's own note says the risk is local network exposure. It can wait for the owner's yes without blocking 12-13.
- Items in Tier 2-3 that are urgent before the reads: CR-22 (Binance END, if any December read uses it); CR-23 (look-ahead and mark fallback in xfund_v2, which the reads use: a caveat is needed before 12-13); CR-18 (live trader conditions before any run).
- Order before 12-13: the plan's 20 hours are realistic only if the GATES decision (CR-01), the commit of the dirty tree (CR-08) and the frozen-file checks (CR-24 to CR-27) come first. As written, P0-4's tag builder (step 1) and T1-13 both change frozen files, and P0-1 step 4 changes GATES.md. These should not be on the 12-09 to 12-11 path. Only P0-6 (the dated reminders and a dry-run runner) has a date that cannot move.

## Section 5: fixes that would break a frozen file or an AGENTS rule

Counts are hash lines in `experiments/*/PREREG.md` (strict regex), except where marked as mentions.

- `docs/GATES.md`: 22 hash lines in strict count; 69 PREREGs cite sha `e7dd02fa…`. Broken by: P0-1 steps 2-4 (`merge=union`, append-only check against GATES), T1-4 "complete the table by hand", the restore in P0-1 (CR-01).
- `engine/src/data.rs` (11), `spread.rs` (8), `factors.rs` (8), `events.rs` (11), `stats.rs` (11), `reserved.rs` (4), `main.rs` (11): broken by T1-13, T1-12 (the shared stale-day rule), and any P0-4 change made in place (CR-25).
- `lab/carrylane.py` (13), `lab/xfund.py` (7), `lab/xfund_v2.py` (3): broken by T1-12 and T1-24 done in place (CR-24, CR-23).
- `lab/data.py` (10): broken by T2-3 (CR-26).
- `lab/config.py` (2): broken by the T1-21 floor done in config (CR-26).
- `lab/flow.py` (1), `lab/flowfeat.py` (1): broken by T1-23 done in place (CR-26).
- `scripts/qx_run_verified.py` (2): broken by P0-4 step 1 (AGENTS.md:6; CR-27).
- `scripts/run_passive_kraken.py` (4), `scripts/forward_passive_kraken.py` (1): broken by any DP01/DP02 "fill on executions" edit in place (CR-20).
- `tests/test_forward_xfund_dhl.py` (1), `tests/test_forward_xfund_bfx.py` (1): the plan already says they cannot be edited. Its CI exclusion does not edit them, so it is safe.
- `scripts/run_clockflow.py` and 284 other PREREG-named scripts: broken by T3-9 moves (CR-29).
- Frozen cost constants: T1-9 refusal breaks reruns of frozen v1 lanes (CR-28).
- AGENTS.md rule 3 ("Journals are append-only") covers `registry/rounds.csv` and forecasts: P0-1 and T1-1 keep to appends and status events, which is consistent. T3-8 splits LESSONS, which AGENTS does not name, so it is consistent with AGENTS.
- The plan's P0-2 advice to let the live trader run conflicts with no AGENTS rule I could find, but it relies on a seal rule with no cited source (CR-30).

## Section 6: overclaims

- "never runs" (§1 line 29; P0-3): evidence shows no push trigger only (CR-03).
- "Its two merges ... resolved conflicts" (P0-1 line 60): not merges; "resolved conflicts" unverified (CR-02).
- "fetched and published" sealed windows (P0-2): "sealed" has no cited rule (CR-30).
- "hashed by 22 / 5" (§1, T1-21): mentions, not hashes (CR-06).
- "done 2026-12-08" (T1-3, T1-4, §8): uncommitted (CR-07).
- "the plan of 11-30 still says pytest -q" (§1): no evidence (CR-04).
- "the first sight of them" (2.0): not shown (CR-35).
- "verified" (V) marks on lines that are wrong: server.ts:20, STATUS.md:551, claude-flow-paper.yml:175, LESSONS 1,728 (CR-12, CR-13, CR-14, CR-15). The (V) marks do not match the evidence on these lines.
- "The 15% haircut ... never applies" is right, but the 0.75 factor is not mentioned (CR-31).

## Verdict

The plan gets its headline right. The append-only losses are real, the engine commit changed six hashed sources, no CI runs on a push to the working branch, the December reads have no scheduled runner, and the Gemini server binds all interfaces. Those rows hold against the repo.

It is not ready for the owner, for four reasons:

1. It gets the attribution wrong in the place that matters most. The GATES restore and the union-merge plan touch a file that 69 frozen PREREGs cite, and the 8 lines Gemini removed were Claude's own additions. The engine commit came in through a Claude merge.
2. Its frozen-file counts mix mentions with hashes, and its fixes would edit at least eight frozen modules or scripts in place (CR-24 to CR-29).
3. It drops money-relevant Gemini findings (the live trader's APY, volume, NAV and gate) while advising that the trader run before 12-22.
4. Several line citations and counts are wrong, and two "done" items are uncommitted.

Before the owner sees it: decide the GATES version (CR-01); add the caveats for the December reads (CR-23) and the Binance check (CR-22); restate the live-trader advice with conditions (CR-18); make every fix that touches a hashed file a new version beside it; correct the attribution and counts in the list above. The December reads must not wait for any of this, and nothing in P0-2 or P0-4 should land before 12-13.
