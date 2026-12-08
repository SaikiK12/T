# GitHub Actions workflows audit, 2026-12-08

Area: `.github/workflows/` (32 files), CI, the paper-lane push plumbing, December read dates, commit history.
Id prefix: WF. Auditor: Haiku room member, read-only.

## Scope and what I checked / did not check

Checked:
- All 32 workflow files, by grep of trigger, checkout ref, concurrency, timeout, `uses:`, `secrets.`, push blocks. Full read of the push and commit blocks of `claude-flow-paper.yml`, `claude-carry-paper.yml`, `claude-usopen.yml`, `claude-asiaclose-c.yml`, `claude-cboe-recorder.yml`, `claude-xyz-books.yml`, `quant-runtime.yml`, `free-ai-agent.yml`, `checks.yml`.
- `git log -60` (per author, per day, bot vs human), `git show --numstat` of commits f61fafd80 and eee26da35, and `git show --shortstat` over the 47 bot commits in the last 60.
- Shared-lane check: the `experiments/<name>` strings written by each workflow, to find same-file writers.
- CI gate: `.github/workflows/checks.yml`, `scripts/check.py` (unittest entry), `lab/__main__.py` (integrity command), grep of `lab/` and `scripts/` for append-only guards, `scripts/precommit_guard.py`, `git config core.hooksPath` (unset).
- December dates in `docs/STATUS.md` and `docs/reviews/december_decision_20261125.md`, mapped to workflows by grep of the scripts they name.
- The default branch: the 30+ workflows check out `github.event.repository.default_branch` and push `HEAD:$br` to it. The local history shows bot ticks on `claude/yo-9a1k5w` (`origin/claude/yo-9a1k5w` = HEAD), so I infer that default branch is `claude/yo-9a1k5w`. This is an inference, not checked against the GitHub settings.

Not checked:
- No `gh`, no network: branch protection, repository rulesets, the GitHub default-branch setting, Actions run history and failures, secrets existence, and whether the four `quant-*` workflows still run were not verified.
- No file under `experiments/*/journal/`, `data/*/reserved/`, or `experiments/dexvault_v1/results/forward_status` was opened. Lane-to-R-number mapping (R278, R509, and so on) was not verified against journals; I only used the names in the workflow commit messages.
- I did not run any workflow, script, or the test suite.
- I did not read every line of the 23 workflows I checked only by grep.

## Table: the 32 workflows

Column key. Trig: trigger. Writes: branch and paths. Sec: secrets names. Grp: concurrency group (all have `cancel-in-progress: false` unless noted). TO: timeout-minutes. Pins: `uses:` style. "SHA" = pinned to a full commit SHA, "tag" = a tag or `@latest`.

| # | File | Trig | Checks out / pushes | Writes | Sec | Grp | TO | Pins |
|---|---|---|---|---|---|---|---|---|
| 1 | checks.yml | pull_request, dispatch | PR head; no push | artifact only | none | checks-PR (cancel true) | 30 | SHA (checkout, setup-python, upload-artifact) |
| 2 | claude-asiaclose-c.yml | cron `41 7 1-4 2 *`, dispatch | default; pushes default | `experiments/asiaclose_c/results` | none | asiaclose-c-single-writer | 60 | SHA |
| 3 | claude-book-costs-recorder.yml | dispatch only (cron removed 2026-11-30) | default; pushes `claude/book-costs-data` | book-cost data branch | none | book-costs-single-writer | 30 | SHA |
| 4 | claude-carry-paper.yml | cron `29 0-7 * * *`, dispatch | default; pushes default | 12 carry lanes `journal/` | none | carry-paper-single-writer | 150 | SHA + cache@v4 (tag) |
| 5 | claude-cboe-recorder.yml | cron `12 13 * * 1-5`, `33 21 * * 1-5` | `claude/cboe-chain-data` | `.cboe-data` branch | none | cboe-recorder-single-writer | 20 | SHA |
| 6 | claude-clock.yml | cron `3 */3 * * *`, dispatch | default; no push; dispatches others via `gh workflow run` | none | GITHUB_TOKEN | claude-clock | 355 | no `uses:` |
| 7 | claude-cuho-recorder.yml | cron `29 4,16 * * *` | `claude/cuho-data` (orphan start) | `.cuho-data` branch | none | cuho-recorder-single-writer | 20 | SHA |
| 8 | claude-flow-paper.yml | cron `17,32,47 * * * *`, dispatch (clock) | default; pushes default | 13 flow lanes `journal/`, `mexc_seq/results` | none | flow-paper-single-writer | 150 | SHA + cache@v4 (tag) |
| 9 | claude-futroll-recorder.yml | cron `23 4,16 * * *` | `claude/futroll-data` | `.futroll-data` branch | none | futroll-recorder-single-writer | 20 | SHA |
| 10 | claude-futroll.yml | cron `47 7 15-18 5 *`, `47 7 13-16 11 *` | default; pushes default | futroll `results/` | none | futroll-single-writer | 120 | SHA |
| 11 | claude-gatefill.yml | cron `47 */2 * * *` | default; pushes default | `experiments/gatefill_fwd/journal` | none | gatefill-single-writer | 45 | SHA |
| 12 | claude-hip3carry.yml | cron `41 6 13-16 2 *`, `41 6 15-18 5 *` | default; pushes default | hip3carry `results/` | none | hip3carry-single-writer | 240 | SHA |
| 13 | claude-hlvaults-recorder.yml | cron `13 9 * * 0` | `claude/hl-vaults-data` | `.hlv-data` branch | none | hlvaults-recorder-single-writer | 330 | SHA |
| 14 | claude-ltwknd-tick.yml | cron `15,45 22,23 * * 0`, `15,45 0,1,2 * * 1` | default; pushes default | `ltwknd_fwd/journal/tickets.csv` | none | ltwknd-tick-single-writer | 100 | SHA |
| 15 | claude-ltwknd.yml | cron `37 6 * * *` | default + reads `claude/xyz-books-data`; pushes default | `ltwknd_fwd/journal/{a,b}_trades` | none | ltwknd-score-single-writer | 30 | SHA |
| 16 | claude-oilwknd.yml | cron `43 5 * * *` | default + reads data branch; pushes default | `oilwknd_fwd/journal` | none | oilwknd-single-writer | 30 | SHA |
| 17 | claude-okx-recorder.yml | cron `37 2,14 * * *` | `claude/okx-xperp-data` | `.okx-data` branch | none | okx-recorder-single-writer | 100 | SHA |
| 18 | claude-tltcarry.yml | cron `23 6 13-16 2 *`, `23 6 15-18 5 *` | default; pushes default | tltcarry `results/` | none | tltcarry-single-writer | 30 | SHA |
| 19 | claude-usopen-dex.yml | cron `17 3 * * *` | default + data branch; pushes default | `usopen_dex_fwd/journal` | none | usopen-dex-single-writer | 45 | SHA |
| 20 | claude-usopen.yml | cron `1,31 13,14 * * 1-5`, `47 0 * * *` | default; pushes default | `usopen_fwd/journal` | none | usopen-single-writer | 90 | SHA |
| 21 | claude-venue-probe.yml | dispatch only | none (read-only probe) | none | none | claude-venue-probe (cancel true) | 10 | no `uses:` |
| 22 | claude-xperp-reads.yml | cron `23 4 * * 1`, dispatch | default + data branch; pushes default | 7 lanes `results/`, 2 `journal/` | none | xperp-reads-single-writer | 45 | SHA |
| 23 | claude-xvroll.yml | cron `53 8 15-18 5 *`, `53 8 13-16 11 *` | default; pushes default | xvroll `results/` | none | xvroll-single-writer | 120 | SHA |
| 24 | claude-xyz-books.yml | cron `7,27,47 * * * *` | `claude/xyz-books-data` (no default push) | `.xyz-data` snapshots | none | xyz-books-single-writer | 25 | SHA |
| 25 | claude-xyzbal.yml | cron `41 6 * * *` | default + data branch; pushes default | xyzbal journal | none | xyzbal-score-single-writer | 30 | SHA |
| 26 | claude-xyzwknd-tick.yml | cron `10,40 22,23 * * 0`, `10,40 0,1,2 * * 1` | default; pushes default | `xyzwknd_fwd/journal/tickets.csv` | none | xyzwknd-tick-single-writer | 100 | SHA |
| 27 | claude-xyzwknd.yml | cron `19 6 * * *` | default + data branch; pushes default | `xyzwknd_fwd/journal/{a,b}_trades` | none | xyzwknd-score-single-writer | 30 | SHA |
| 28 | free-ai-agent.yml | issue_comment and PR review comment, owner-only `/gemini /cohere /oc` | default; agent may push | agent-chosen | GITHUB_TOKEN, GEMINI_API_KEY, COHERE_API_KEY | **none** | 180 | checkout@v6 (tag); opencode `@latest` |
| 29 | quant-paper-priority.yml | cron `17 * * * *`, dispatch | default; pushes `codex/quant-runtime-state` | `.runtime-state` | none | quant-runtime-single-writer | 25 | SHA |
| 30 | quant-participant-runtime.yml | cron `37 * * * *`, dispatch | same branch | `.runtime-state` | none | quant-runtime-single-writer | 25 | SHA |
| 31 | quant-quote-runtime.yml | cron `47 * * * *`, dispatch | same branch | `.runtime-state` | none | quant-runtime-single-writer | 25 | SHA |
| 32 | quant-runtime.yml | cron `17 * * * *`, dispatch, issue_comment `/quant-tick` on issue 7 (owner) | same branch | `.runtime-state` | none | quant-runtime-single-writer | 25 | SHA |

Summary of the table: all 32 have a `timeout-minutes`. 31 have a concurrency group; only free-ai-agent.yml has none (`grep -L concurrency`). Only free-ai-agent.yml uses secrets. Two files use no `uses:` at all (clock, venue-probe). Every checkout and setup-python step is SHA-pinned except one `actions/checkout@v6` in free-ai-agent.yml; the cache and agent pins are listed in WF-12.

## Findings

| id | sev | path:line | quote | problem | fix | hours |
|---|---|---|---|---|---|---|
| WF-01 | high | .github/workflows/checks.yml:3 | `pull_request:` | The only CI that runs the full gate (`lab check --suite full`, unittest over `tests/`, `lab integrity`) triggers on pull requests only. Direct pushes to `claude/yo-9a1k5w`, which is where all commits land, run no test and no integrity check. `scripts/check.py:124` says "full suite remains the commit gate", but nothing enforces it. | Add `push: branches: [claude/yo-9a1k5w]` to checks.yml. Use `paths-ignore` for `experiments/**/journal/**` if tick runs should not pay the gate (the bots then never get checked; accept that explicitly). | 1 |
| WF-02 | high | .github/workflows/free-ai-agent.yml:36 | `uses: anomalyco/opencode/github@latest` | Third-party action on a moving tag, run with `contents: write` (line 22) and two model API keys (lines 39-40). An owner-only comment gate limits who triggers it, but a changed upstream release runs code with write access to the branch. | Pin to a full commit SHA with a version comment. Reduce `contents: write` to what the agent must push, and push to an `agent/*` branch, never to the default branch. | 1.5 |
| WF-03 | high | .github/workflows/free-ai-agent.yml:1 | `name: Free AI Coding Agent` | The agent has no `concurrency` group (the only workflow without one). Two `/gemini` comments run in parallel, and both can push to the same branch. | Add `concurrency: { group: free-ai-agent-${{ github.event.issue.number }}, cancel-in-progress: false }`. | 0.25 |
| WF-04 | high | docs/LESSONS.md (commit f61fafd80, `git show --numstat`) | `0	98	docs/LESSONS.md` (and `0	32	docs/OWNER_LEDGER.md`, `0	8	docs/GATES.md`) | The one commit that cut the three append-only files, by SaikiK12 on 2026-12-08, removed 98, 32 and 8 lines. Eee26da35 restored them. No CI step refuses removed lines. `grep -rn "LESSONS\|OWNER_LEDGER\|GATES" .github` returns nothing, and `lab/` holds no append-only guard (its only one, `lab/runtime_takeover.py:69`, guards the runtime's own state). | Add the append-only check in the enhancements section below, as a required check. | 3 |
| WF-05 | high | scripts/precommit_guard.py:10 | `usage: python scripts/precommit_guard.py [--allow PATH ...]` | The commit guard is opt-in. `git config --get core.hooksPath` is unset and there is no `.githooks/`, so no git hook calls it. The lab's own rule (CLAUDE.md, rule 3) names it as run "before every commit". Nothing runs it for a commit by SaikiK12 or Gemini. | Install a `pre-commit` hook (committed under `.githooks/` with `git config core.hooksPath .githooks` in the setup script), and run the same append-only check in CI (WF-04). | 1 |
| WF-06 | high | .github/workflows/claude-xyz-books.yml:91 | `if git push -q origin HEAD:claude/xyz-books-data; then echo "pushed"; exit 0; fi` (then line 92: `git pull -q --rebase origin claude/xyz-books-data \|\| true`) | Same pattern in claude-cuho-recorder.yml:50-51, claude-futroll-recorder.yml:49-50 and claude-hlvaults-recorder.yml:48-49. The push runs before any pull, and a failed rebase is hidden by `\|\| true`. The retry then runs inside a half-finished rebase. After 3 tries the job exits 1 and the snapshot of that run is lost, silently for the data. | Use the same loop as the other workflows (`pull --rebase` then push, five tries), and on a failed pull run `git rebase --abort` before the next try. Fail loudly with `::error::`. | 1.5 |
| WF-07 | medium | .github/workflows/claude-flow-paper.yml:175 | `if git pull -q --rebase --autostash origin "$br" && git push -q origin "HEAD:$br"; then echo "pushed"; exit 0; fi` | Same loop in about 20 workflows. A conflicting pull leaves the rebase in progress, and the next `pull` fails on it. The five tries all fail, the commit is stranded on the runner, and nothing outside the job log reports it. Conflicts are unlikely today because lanes are disjoint (see the shared-lane check below), but a manual edit of a shared file (WF-04) makes one possible. | On pull failure, run `git rebase --abort` and report `::error::`. Add `.gitattributes` with `docs/LESSONS.md merge=union` and the same for `docs/OWNER_LEDGER.md` and `registry/*.csv` (enhancement E1). | 2 |
| WF-08 | medium | .github/workflows/claude-carry-paper.yml:20 | `group: claude-carry-paper-single-writer` | 27 distinct concurrency group names (quant-runtime shared by four files) all write one branch. Their groups do not exclude each other, so they race. The retry loop is the only serialisation. The name "single-writer" is misleading: each group is single-writer only for its own lanes. | Add one push-only group shared by all writers, `group: push-claude-yo-9a1k5w`, on a separate short job that does the commit and push (not the whole 150-minute job, which would block the hourly flow clock). | 2 |
| WF-09 | medium | .github/workflows/claude-flow-paper.yml:31 | `group: claude-flow-paper-single-writer` | Flow runs up to 150 minutes (line 37) and is the time-critical hourly writer (its header says a missed hour is computed late). A shared group, if applied to the whole job, would queue it behind the carry run (also 150). WF-08's push-only group avoids that. | Use WF-08's design; do not widen the whole-job group. | (in WF-08) |
| WF-10 | high | scripts/read_combined_gap_fast.py:1 | `"""Combined fast read of two independent design-gap forward lanes (R523)` | The December decision's dated reads (R523 about 12-13, R527 about 12-15, R510 about 12-19, R521 about 12-22) run `read_combined_gap_fast.py`, `read_combined_gap3_fast.py`, `read_xfund_dhl_fast.py` and `read_xfund_eea_fast.py`. No file in `.github/workflows/` names any of them (grep: 0 matches). Nothing in CI writes these reads on their dates. A frozen money read with no scheduled writer depends on someone running it by hand. | Add `claude-december-reads.yml`: a dated schedule that runs the four scripts on their frozen dates (guard each with the date in the script, not the cron), commits the output with the WF-08 push group, and writes `summary.json` with a verdict. Or name in the registry who runs it by hand. | 3 |
| WF-11 | medium | docs/STATUS.md:551 | `about 2026-12-20 / 12-22 \| R510 (R509's fast read) and R521` | The decision doc says R510 is "about 12-19 / 01-03" (docs/reviews/december_decision_20261125.md:38, `**R510** (about 12-19 / 01-03)`). STATUS says 12-20 for R510 and 12-22 for R521 (decision doc :39: `about 12-22 / 01-06`). Two sources disagree on the due date of a frozen read. | Pick one (the decision doc is the frozen one) and change STATUS.md:551 to match. Put a single date table in one file that the workflow reads. | 0.5 |
| WF-12 | medium | .github/workflows/claude-carry-paper.yml:50 | `uses: actions/cache/restore@v4` | Tag pins, not SHA, for the cache actions (carry-paper lines 50-180, flow-paper lines 78 and 154), and for `actions/checkout@v6` (free-ai-agent.yml:28) and `anomalyco/opencode/github@latest` (WF-02). The other 42 checkouts and 24 setup-python steps are SHA-pinned, but without the version comment except checks.yml:20 (`# v4, resolved 2026-10-23`). | Pin the cache actions and checkout v6 to SHA with comments. Add Dependabot for `github-actions`. | 1 |
| WF-13 | medium | .github/workflows/quant-runtime.yml:4 | `- cron: '17 * * * *'` | Four hourly workflows still run the paper runtime (quant-runtime.yml:4 `17 * * *`, quant-paper-priority.yml:4 the same minute, quant-participant-runtime.yml:4 `37`, quant-quote-runtime.yml:4 `47`). docs/STATUS.md:547 says the four `quant-*` workflows should only report health and then be retired by the `active_contract` route. They are gated by `manifest.json` `active_contract == 'R420'` (the admission step), so they tick nothing, but they still spawn about 96 runs a day, and two run at the same minute. | Remove the `schedule:` block from the three that are idle, or set `if: false` on the job. Keep `workflow_dispatch`. Confirm the gate in the admission step before deletion. | 0.5 |
| WF-14 | medium | .github/workflows/claude-flow-paper.yml:48 | `ref: ${{ github.event.repository.default_branch }}` | About 26 workflows check out and push to the repository's default branch, and the local log shows that branch is `claude/yo-9a1k5w`. Bot ticks, agent commits and the owner's commits share one branch with no PR. I could not check whether branch protection or rulesets apply (no gh). | Move the paper ticks to `paper/ticks` (or the existing per-lane `claude/*-data` pattern) and keep the default branch for reviewed work. Add branch protection that requires the WF-01 checks. | 3 |
| WF-15 | medium | .github/workflows/claude-xyz-books.yml:22 | `- cron: '7,27,47 * * * *'` | Three runs an hour to a data branch, so 72 commits a day from this workflow alone. Bot ticks (all workflows) are 47 of the last 60 commits (78%), and those 47 commits added 23,704 lines in the same 60 (see the history section). The xyz-books share of those commits was not counted. The history is hard to read, and clones grow with every tick. | Commit snapshots to an artifact or a per-day orphan branch, or squash each day's ticks into one commit with a job that runs once a day. Keep journals and scores in git, snapshots out of it. | 3 |
| WF-16 | medium | .github/workflows/quant-runtime.yml:75 | `git push origin HEAD:refs/heads/codex/quant-runtime-state` | The reservation, snapshot and state pushes of the four quant workflows make one attempt, with no retry or pull. The reservation (line 75) fails closed under `set -eu`, which is safe. The snapshot push after a partial task failure (line 103) has no retry, so a rejected push drops that tick's state silently. | Use the retry loop, and fail the job if the snapshot is not pushed. | 1 |
| WF-17 | low | .github/workflows/claude-clock.yml:86 | `fire next claude-clock.yml` | The clock chains itself for 5 h 45 min. If that dispatch fails, the 3-hourly cron is the only restart, so the chain can have up to 3 h of gap. The flow-paper header records such a gap (08:53-09:56 UTC). The dispatch error is a `::warning::` (line 53), not a failure. | Make the failed `fire next` fail the job, so the run is red and visible. Keep the cron as the second path. | 0.5 |
| WF-18 | low | .github/workflows/free-ai-agent.yml:39 | `GEMINI_API_KEY: ${{ secrets.GEMINI_API_KEY }}` | Secret names used: GITHUB_TOKEN, GEMINI_API_KEY, COHERE_API_KEY (free-ai-agent.yml:38-40). The job has `contents`, `pull-requests` and `issues` write (lines 21-23). The keys are passed into an action that can run model-written commands, so a prompt-injected comment from the owner could use them. Low because only the owner can trigger it. | Scope the job to the minimum permissions, and drop the write scopes the agent does not need. | 0.5 |
| WF-19 | low | .github/workflows/claude-usopen-dex.yml:2 | `Daily scoring of R457 ... R371's US-open picks (experiments/usopen_fwd/journal/` | Shared-lane check: `usopen_fwd` is read by usopen-dex and written by usopen only. `ltwknd_fwd` and `xyzwknd_fwd` have two workflows each (tick writes `tickets.csv`, score writes `{a,b}_trades`): no same file. Race is only at the branch push (WF-07/WF-08). Recorded so that nobody re-checks it. | None needed beyond WF-08. | 0 |
| WF-20 | low | .github/workflows/claude-cboe-recorder.yml:61 | `if git pull -q --rebase origin claude/cboe-chain-data && git push -q origin HEAD:claude/cboe-chain-data; then` | The five recorder loops (cboe, cuho, futroll, hlvaults, xyz-books) all use `for i in 1 2 3`. Cboe pulls before it pushes; the other four push first and run the pull with `\|\| true`, so only cboe has the safe order. | One loop template for all recorders, the cboe order (WF-06 fix). | 1 |
| WF-21 | low | .github/workflows/claude-venue-probe.yml:5 | `workflow_dispatch:` | Venue probe is dispatch-only and read-only, with `contents: read` (line 7). Fine. Listed so the table is complete. | None. | 0 |

Note on WF-08 numbers: the 27 group names were counted by hand from the `group:` lines, not by script.

## Question checks (step 2 of the brief)

- Workflows that push to the default branch: 26 of 32 (every `claude-*` lane writer except the recorders and xyz-books, which push data branches, plus quant-* which push `codex/quant-runtime-state`, and `free-ai-agent` which may push). The rejected-push handling is: 5 tries with `sleep $((i*10))` and `pull --rebase --autostash` (most lanes), 3 tries with the pull after a failed push and `\|\| true` (the five recorders and xyz-books, WF-06), and 1 try (quant state, WF-16).
- Can two race? Yes. They are in different concurrency groups, so they run in parallel and push to one branch. The rebase-and-retry loop makes a plain rejected push succeed on a second try. It fails when the rebase conflicts (WF-07).
- Can they overwrite each other's files? I found no same-file writers. Each lane's `journal/` or `results/` is written by one workflow (the shared-lane check). Overwrite risk would come from a manual commit, not from two workflows (WF-04).
- Bot commits never touch `docs/LESSONS.md`, `docs/OWNER_LEDGER.md`, `docs/GATES.md` or `registry/`. Among the last 60 commits, the bot commits touch only `experiments/` (484 path entries). The reverts of the append-only files came from a non-workflow commit (f61fafd80, SaikiK12), not from CI.

## Step 3: CI for tests and integrity

- Tests: `checks.yml:35` runs `lab check --suite full`, which runs unittest discovery over `tests/` (`scripts/check.py:118`), plus `cargo test` (checks.yml:31-ish). So the test suite already runs in CI, but only on `pull_request` (WF-01).
- Integrity: `checks.yml:38` runs `.venv/bin/python -m lab integrity` (`lab/__main__.py:25`, check_research_integrity.py and check_method_intake.py). Whether it covers append-only files: I did not find an append-only check in either script (grep of `lab/` and `scripts/` for "append" finds only comments and the runtime guard).
- Proposed append-only workflow: see enhancement E2.

## December read dates (step 4)

Dates from docs/STATUS.md:547-557 and docs/reviews/december_decision_20261125.md:36-39.

| Read | Date | Lane / script | Workflow that writes the inputs | Workflow that runs the read |
|---|---|---|---|---|
| R523 combined (R509 + R520) | about 12-13 / 12-23 | `scripts/read_combined_gap_fast.py` | claude-carry-paper.yml (R509, R520 in its commit message, line 194) | none (WF-10) |
| R527 combined (R509 + R520 + R524) | about 12-15 / 12-25 | `scripts/read_combined_gap3_fast.py` | claude-carry-paper.yml | none (WF-10) |
| R510 (R509 fast) | about 12-19 or 12-20 (WF-11) | `scripts/read_xfund_dhl_fast.py` | claude-carry-paper.yml | none (WF-10) |
| R521 (R520 fast) | about 12-22 | `scripts/read_xfund_eea_fast.py` | claude-carry-paper.yml | none (WF-10) |
| Carry first looks R278 (A,B,C), R279 (A,B), R294 | 2027-01-20 / 01-21 (STATUS.md:554) | carry lanes | claude-carry-paper.yml (commit message names R278 R279 R294, line 194) | the carry workflow's own script; the look-rule was not read |
| R441-R447 reads, frozen look | 2027-02-08 (STATUS.md:557) | xperp reads | claude-xperp-reads.yml:74 `for look in "90 2027-02-08" "180 2027-05-09"; do` | claude-xperp-reads.yml (matches the date exactly) |

Checked OK: the 2027-02-08 look is in `claude-xperp-reads.yml:74` and matches STATUS.md:557. The carry lanes are written by a running workflow.

Not OK: the four combined and fast reads, WF-10 and WF-11.

## Step 5: commit history (`git log --format='%h %an %ad %s' --date=short -60`)

Per author per day, last 60 commits:

| Day | Claude | SaikiK12 | github-actions[bot] |
|---|---|---|---|
| 2026-12-07 | 10 | 1 | 22 |
| 2026-12-08 | 1 | 1 | 25 |

Totals: 47 bot (78%), 11 Claude, 2 SaikiK12. Bot commits by family: 31 "Flow paper lanes" ticks, 3 "Carry paper lanes" ticks, 12 single-lane ticks (R371, R457, R459, R463, R467, R498, R530), 1 X-Perp weekly read.

Bloat: bot commits added 23,704 lines and removed 1,997 in those 60 commits (`git show --shortstat`). The tick volume is large but not yet a size problem by `git count-objects` (garbage 0). It is a readability and clone-time problem, which is WF-14 and WF-15.

## Top 5 (ordered by value: money, truth of results, lab rules)

1. **WF-10 (high): the December money reads have no writer.** The four combined and fast reads that gate the December stake decision (R523, R527, R510, R521) run from scripts that no workflow calls. The R510 and R521 scripts are matched by name (`read_xfund_dhl_fast.py`, `read_xfund_eea_fast.py`), not by a header that names the R number; that match is unchecked. Fix: `claude-december-reads.yml` on the frozen dates, with a verdict file. 3 h.
2. **WF-01 (high): the test and integrity gate never runs on the branch that gets every commit.** Add `push` to `checks.yml`. 1 h.
3. **WF-04 and WF-05 (high): append-only files have no guard, and the commit guard is opt-in.** The f61fafd80 revert cut 98 lines from `docs/LESSONS.md` and 32 from `docs/OWNER_LEDGER.md`. Add the append-only check as a required check (E2) and a committed `.githooks/pre-commit`. 4 h.
4. **WF-06 and WF-07 (high/medium): the push-retry loops can lose a snapshot silently.** Use one loop template with `git rebase --abort` and `::error::`. 2.5 h.
5. **WF-02 and WF-03 (high): the AI agent runs an unpinned action with write permission, and has no concurrency group.** Pin to SHA, narrow permissions, add a concurrency group, push to an agent branch. 2 h.

## Enhancements

- **E1. Union merge for append-only text (not broken; prevents the next revert from becoming a conflict).** Add to `.gitattributes`:
  ```
  docs/LESSONS.md merge=union
  docs/OWNER_LEDGER.md merge=union
  docs/GATES.md merge=union
  registry/*.csv merge=union
  ```
  `merge=union` keeps both sides' added lines when a rebase meets a conflict, which is the case WF-07 cannot recover from today. Evidence: docs/LESSONS.md, docs/OWNER_LEDGER.md and docs/GATES.md exist and were cut in f61fafd80 (`git show --numstat`). Effort 0.5 h. Limit: `union` does not stop a whole-file overwrite (the f61fafd80 case); E2 does.

- **E2. Append-only check, as a required workflow.** Proposed `.github/workflows/append-only.yml`:
  ```yaml
  name: Append-only guard
  on:
    pull_request:
    push:
      branches: [claude/yo-9a1k5w]
  permissions:
    contents: read
  concurrency:
    group: append-only-${{ github.ref }}
    cancel-in-progress: true
  jobs:
    guard:
      runs-on: ubuntu-24.04
      timeout-minutes: 5
      steps:
        - uses: actions/checkout@11d5960a326750d5838078e36cf38b85af677262   # pin the SHA used elsewhere
          with:
            fetch-depth: 0
        - name: Refuse removed lines in append-only files
          env:
            BASE: ${{ github.event.pull_request.base.sha || github.event.before }}
            HEAD: ${{ github.event.pull_request.head.sha || github.sha }}
          run: |
            set -eu
            case "$BASE" in 0000000*) echo "new branch: nothing to compare"; exit 0;; esac
            bad=0
            for f in docs/LESSONS.md docs/OWNER_LEDGER.md docs/GATES.md registry/*.csv; do
              git cat-file -e "$BASE:$f" 2>/dev/null || continue
              del=$(git diff --numstat "$BASE" "$HEAD" -- "$f" | awk '{s+=$2} END {print s+0}')
              if [ "$del" -gt 0 ]; then echo "::error file=$f::$del line(s) removed"; bad=1; fi
            done
            exit $bad
  ```
  Design notes: the check counts deleted lines, so an edit that changes a line also fails (what an append-only file should do). For a deliberate correction, add an override label or a `Append-only-override:` trailer, checked by the same job and logged. Effort 3 h including a test on a throwaway branch (not run here). Evidence: no append-only check exists (WF-04).

- **E3. One shared push group and one push template (WF-08, WF-07).** A single `push-claude-yo-9a1k5w` group on a short commit job that does `fetch`, `rebase` (with `--abort` on failure), and push. Lanes compute in their own groups, and only the push serialises, so the 150-minute flow job is not blocked.

- **E4. Data branches for tick journals.** The recorders already write `claude/*-data` branches (cboe, cuho, futroll, hlvaults, okx, xyz-books). The paper-lane journals (flow, carry, usopen, ltwknd, xyzwknd, oilwknd) do not. Moving them to `claude/paper-ticks` cuts the default branch by about 78% of its commits (WF-15), at the cost of one more checkout. Evidence: `claude-cboe-recorder.yml:61` pushes to `claude/cboe-chain-data`.

- **E5. Pin actions and let Dependabot update them.** Add `.github/dependabot.yml` with `package-ecosystem: github-actions` and pin the 8 tag or `@latest` uses (WF-12). Effort 1 h.

- **E6. Reconcile the December date table.** Keep one table (the decision doc, which is frozen) and have STATUS.md link to it, to stop the R510/R521 disagreement (WF-11). Effort 0.5 h.

- **E7. Retire the idle quant workflows.** Remove their schedules (WF-13) once the admission check is confirmed, so the hourly runs stop. Effort 0.5 h.

- **E8. Branch protection (not verified, needs owner or gh).** On `claude/yo-9a1k5w`: require the checks job and the append-only job; allow bot pushes only through a bypass actor limited to the lane bots. This is the one control that also stops a manual whole-file overwrite (WF-04). I could not read its current state from here.

- **E9. Per-agent branches.** Claude sessions, Gemini (free-ai-agent) and the owner should commit to `agent/<name>` branches, with a merge step, not to the same branch as the bots. The Gemini action's `contents: write` (free-ai-agent.yml:22) is the path that makes this matter.
