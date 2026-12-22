# The seven reports behind the step-back of 2026-11-16, in one page

Merged unchanged on 2026-12-22 from `docs/reviews/stepback_20261116/`; the review that uses them is
[stepback_20261116.md](../reviews/stepback_20261116.md). Links inside the reports keep their old relative paths as text.

---

## File A_epistemics_sonnet.md

# Epistemics and purpose review (Sonnet, 2026-11-16)

Method: I read the fact pack, AGENTS.md, docs/GATES.md, the first 175 lines of docs/archive/EDGE_SCOREBOARD.md, a scan of registry/rounds.csv, and the FINDINGS of brute5k_v1, carry_holdout and ltroll_v1. I did not read the whole corpus. Speculation is labelled.

## 1. What does the lab actually know?

**Accumulated is not the same as learned. Here is what has been learned.**

- **One reproducible positive: cross-venue funding carry.** It is small, and it is not "only the edge confirmed on reserved samples" in a strong sense. Evidence: R275/R277/R288 and R391 replications on venues never read, and R437/R438 re-ran the headline books on a second engine, where all 7 survive (registry/rounds.csv notes for R437). R483 (same file) checked six forward books against a benchmark (sUSDe) and the notes show several beat it. Plain single-venue carry is about 1%/yr since 2025 (experiments/carry_holdout/FINDINGS.md, "economically small", t 2.07 at 1x, t 1.14 at 2x).
- **Costs are the wall. This is the lab's biggest finding about the world.**
  - The fact pack quotes the OpenHands summary of "1-15 bp/day gross against 9-19 bp/day cost" (FACTS.md).
  - The scoreboard repeats it row after row. Slow factors have gross below 3 bp/day. Fast ones have gross that exists but is below the taker round trip. Examples: R287 PCA reversion, gross +18.8 against cost 18-76; R300, gross +72 against a 34 bp/day round trip (docs/archive/EDGE_SCOREBOARD.md).
- **Backtest costs were wrong in the optimistic direction.** The 2026-11-04 audit F1 found that R354, R356 and R363 "PASS" results recompute to -26.2, -6.6 and -35.9 bp a hop at measured cost (docs/archive/EDGE_SCOREBOARD.md item 1). That is a lesson about the lab's own instruments: modelled fills and costs fail exactly where the edge looks biggest.
- **Mechanisms replicate gross but die at net.** Round-number reversal (R249), the Friday settlement reversal (R289), the funding forecast (R353/R354) and flow cells (R197 to R216) are all real-looking effects below cost or concentrated in a few coins and days (scoreboard).
- **Decay and concentration are the typical failure.** The best "walk-forward" (R263) goes from +5.76 bp/day in 2021H2 to negative by 2025 (brute5k_v1/FINDINGS.md). R349 decays to +0.59 bp a trade since 2025-07. R304's ML ranker "passed" because of a metrics leak (R332).
- **The reserved-sample discipline works.** The lab can say which results are gate 0 and which are not, and it demoted its own CONFIRMED rows (docs/GATES.md).

**What it has merely accumulated.**

- **"9.8 million trials" is a misleading number.** Computed from rounds.csv: the sum is 9,785,313, but the top five rounds (R192 8.3M, R195 0.64M, R185 0.34M, R386 0.30M, R182 0.14M) contribute nearly all of it. The median round has 3 trials. So it is not a measure of multiple testing in any usable sense. Whether it is used as a Bonferroni denominator anywhere is something I did not check. It should not be read as "we searched very hard"; the search count that matters is roughly the number of distinct ideas, perhaps 500 to 1,000 (speculation).
- **Forty method rows come from reels or social posts** (grep of registry/methods.csv for "reel|tiktok": 40 rows). I did not read their outcomes. The scoreboard rows that name a reel or TikTok origin (R283, R293, R306, R307 and others) are all NULL.
- **Many verdicts are "PASS by frozen rule (recorded PARTIAL)"** at gate 0 on seen data. They read as hits in the registry and as nulls in the audits.

**Honest tally.** Zero forward passes. Zero strategies that survive measured cost on unseen data other than carry (small). The lab knows a great deal about where edges are not.

## 2. Is the objective realistic?

The objective is "reproducible positive net return at executable costs and comparable capital/risk" (AGENTS.md).

- **Read literally, it is already met in a thin form.** Carry is positive net at 1x and 2x in the replications. The binding questions are different: capacity, margin, venue access and fees.
  - From the fact pack, OpenHands measured carry clearing cost only at about $1k-$5k per leg, not $10k (FACTS.md; I did not verify, since it is an unmerged PR).
  - Carry needs two venue accounts and cross margin (EDGE_SCOREBOARD row 86).
  - Funding carry in 2025-26 is about 1%/yr on the simple version (carry_holdout).
- **So the reachable edge is small.** My estimate (speculation): single-digit percent per year on a few thousand dollars, which is tens to low hundreds of euros a year. That is real but is not a "trade for a living" outcome.
- **A wiser objective** has three parts.
  1. **Preserve capital and learn at near-zero cost.** Keep paper carry running with an honest net-of-measured-cost ledger.
  2. **Reach one decision** about whether carry at the owner's real size clears real costs. That decision needs live-book costs, not backtest bands.
  3. **Treat everything else as research for its own sake**, with an explicit budget, not as a path to income.
- **"Comparable capital/risk" is under-defined.** Comparable to what? A savings account or T-bill (about 3-4%) is the correct hurdle and the lab already uses a bill hurdle in some lanes (ltroll_v1). Carry at 1-3%/yr does not beat that after tax and effort. The honest answer may be "the owner should not expect profit; the product is knowledge plus a small optional carry book."

## 3. Is the hunting process sound?

Mostly no, with some strong parts.

**Strong.**
- Freeze-before-measure, reserved samples, audit lanes (F1, R437/R438) and reality checks (brute5k_v1 uses a White reality check and a random-selection null).
- Nulls are recorded with the same care as hits (AGENTS.md rule 8). ltroll_v1 shows this: a clean 4-trial NULL with a documented hypothesis.

**Weak.**
- **Pre-registration as ritual.** Freezing a PREREG proves the test was fixed, not that the idea was good. When a lane tests a post hoc lead on seen data and calls it "gate 0, PASS recorded PARTIAL", the ritual is satisfied while the evidence is weak. The R354-R363 chain began from a post hoc look at R353's data and then reused the same hops in R356 and R363 ("Not blind: R362 read those hops' Binance seconds", scoreboard item 1).
- **Garden of forking paths across agents.** Claude, Codex, OpenHands, Kiro and others each add lanes. Each lane is individually frozen. The family-wise error rate across agents is controlled by nothing except the registry's trial counter, which (see section 1) is dominated by a few giant rounds.
- **Idea source.** Forty queue rows come from reels, term lists and podcast guests. Social-media ideas are popular ideas. Popular ideas are crowded or wrong more often than not (speculation, but consistent with every reel-sourced row I saw being NULL).
- **Base rate.** About 275 rounds; 13 CONFIRMED, and 6 of those (R181, R185, R190, R192, R195, R197) were demoted to in-sample (docs/GATES.md). Of the remainder, 6 are carry variants, so there is effectively one surviving idea family. The hit rate for "a new idea that survives cost and unseen data" is about 1 in 150 to 1 in 270 rounds (my arithmetic from rounds.csv).
- **New lanes against closed decisions.** 170 rows in October and 102 in November to the 16th (FACTS.md). 67 are RUNNING or REGISTERED, 46 PENDING and RUNNING, and some in containers that no longer exist. The queue of undecided work grows faster than it closes.
- **Forward lanes are mismatched to power.** The lab's own note says 90 days detect only Sharpe 5 (docs/archive/EDGE_SCOREBOARD.md "What paper trading can prove"), and a Sharpe 1.5 book needs about 1,000 days. The settlement-hop lane needs about 8 months for 40 hops (scoreboard item 1). Most decisions land in 2027. So the forward system mostly cannot confirm a small edge; it can only catch a broken one.
- **Does more searching have positive expected value?** On present evidence, probably not for new hypothesis-hunting on public Binance/Lighter-class data. Each new lane costs attention and automation, and the posterior that a fresh idea nets positive at executable cost is below 1%. Marginal value is higher in (a) measuring true costs and capacity of the existing carry book, and (b) closing or abandoning undecided lanes.

## 4. What would a wise researcher do now?

- **Consolidate and narrow.** Pick the one family with replicated evidence (cross-venue funding carry) and drive it to a gate-2 answer at the owner's real size using live order-book costs. Everything else goes on hold.
- **Change the question.** From "which strategy makes money?" to "does carry at $1k-5k per leg net positive after measured costs, margin and operational friction, and is that worth the owner's time?" This is answerable in months, not years.
- **Stop.** Stop new hypothesis lanes except by an explicit budget. Stop social-media sourcing as a feeder. Stop spawning lanes whose decision is 6-12 months out unless they are the carry decision. Stop reporting "program trials" as a rigor signal.
- **Close the backlog.** Mark the RUNNING rows whose containers are gone as ABANDONED, with a note. This is a records fix; I did not verify which ones.
- **Change the horizon.** Accept that forward evidence at this capital is slow. Either use a cheaper statistical standard (a sequential test with a stated small effect) or accept a decision based on mechanism plus measured cost rather than on Sharpe.
- **Stop believing:**
  - that gross edges are close to net edges,
  - that a PASS recorded PARTIAL at gate 0 is evidence,
  - that more lanes means more progress,
  - that backtest cost bands approximate live books.

## 5. Proposed principles for choosing work

1. **Decision-first.** Every lane names the decision it feeds and who will act on it. If nothing would change on either answer, do not run it.
2. **Cost and capacity before signal.** Measure executable cost at the owner's size on live books before testing whether a signal exists. A signal below measured cost is a null before it starts.
3. **A closure budget.** Open no more lanes than were closed in the previous period. Undecided lanes older than their stated date are closed or explicitly renewed by one writer.
4. **One owner per family, one multiplicity count per family.** A family (carry, flow, settlement hop) has one writer at a time and one honest trial count. The program total is not used.
5. **Name the purpose honestly.** The product is (a) knowledge about what does not work and (b) maybe one small carry book. State the hurdle (bill rate plus effort) and the expected income range. Review that statement every quarter, not only on 2027-04-20 as docs/GATES.md currently plans.

## What I would tell the owner in three sentences

After about 275 rounds the lab has learned that costs eat nearly every edge, and it has one small, replicated edge (cross-venue funding carry) whose real-size profit may be tens to low hundreds of euros a year. More idea hunting almost certainly has negative expected value now, so the right move is to stop opening lanes, close the undecided ones, and answer one question: does carry clear measured costs at your real size. If it does not, the honest outcome is a documented, low-cost research archive rather than a trading business.

---

## File B_organisation_sonnet.md

# Organisation, operations and sustainability review (reviewer B)

Read-only review, 2026-11-16. Evidence: the fact pack, AGENTS.md, README.md, docs/guides/ROOM.md, HANDOVER.md, OPERATIONS.md, guides/OPERATIONS.md, handover/SCHEDULED_CHECKS.md, loop/STATE.md, heads of DIRECTION.md and PANEL.md, .github/workflows/, registry/rounds.csv and `git log`. Speculation is labelled.

## 1. The actual operating system

**Writers.** Commits in the last 7 days: github-actions[bot] 225, Claude 163, Kiro Agent 38, SaikiK12 3, openhands 2 (`git log --since='7 days ago'`). Bots are the largest writer, ahead of every agent. The 27 scheduled workflows in `.github/workflows/` (29 have `workflow_dispatch`) are the only durable runner. They write recorder data to `claude/*-data` branches and journals to the default branch `claude/yo-9a1k5w`. Four Codex `quant-*` workflows write to `codex/quant-runtime-state`.

**Where state lives.**
- Decisions and science: `registry/rounds.csv` (275 rows), `registry/methods.csv` (444 rows), frozen PREREGs and FINDINGS under `experiments/`.
- Live data and journals: data branches and `codex/quant-runtime-state`.
- Coordination: issue #7 (88-line ROOM.md protocol, 600+ comments), plus issue #71 and PR #8.
- Narrative state: about 10 docs that each claim to describe "now" (see section 2).

**Single points of failure.**
1. **Ephemeral containers.** `docs/guides/HANDOVER.md` says "the chat container sleeps between sessions, so no recorder or daemon runs in between". `docs/archive/DIRECTION.md` records a roughly 3.1-day outage on 10-30 to 11-02. Any lane whose writer was a container daemon has no writer now.
2. **One scheduled operator who is gone.** README.md still calls Codex "the single scheduled writer". `docs/archive/OPERATIONS.md` and `docs/guides/HANDOVER.md` say the owner reported on 2026-11-09 that Codex is unavailable, and that its dispatch ends 2026-11-19 00:00 UTC. In three days the R420, R429 and R428 runtime workflows stop with nobody assigned. This is the nearest hard cliff.
3. **Default branch equals the bot's push branch.** `claude/yo-9a1k5w` is the default branch and every recorder pushes to it. This caused the email flood (PR #1 head = default branch) and the 17 `action_required` CI runs. Closing PR #1 fixed that symptom. The structural cause remains: any future PR opened from the default branch, or any notification rule, reproduces it. About 88 bot commits in 48 hours also make the default branch hard to review.
4. **GitHub Actions.** It is the only durable runner, and the roughly 300 runs a day are an estimate from the crons. Quota, secret changes, a scheduled-workflow auto-disable after 60 days of repo inactivity, or an owner account problem would silence all forward evidence at once. Check the 60-day rule; I am working from general knowledge.
5. **Owner attention.** The owner is non-technical, French-speaking, and gets email for pushes. Notification volume is the main attention drain. There are two ways to fail: the owner mutes everything and misses a real decision, or the owner is asked to check things they cannot judge.
6. **Claude cloud sessions.** The hourly wake-up is paused. Duties assigned to "Claude when the owner opens a session" (R404 close on 11-18, R392 reads) depend on someone opening a session. The one-shot check-in `trig_014YT...` for 11-16 11:20 is also session-bound.

**Dependency chain (condensed).** frozen PREREG, then a workflow, then data branch or journal, then FINDINGS, then a row in rounds.csv, then a methods.csv status, then panel and README catalogs. The panel is rebuilt by a tick that has stopped (last rebuilt 2026-11-14 05:02), so the tail of the chain is already stale.

## 2. Sources of truth

Documents that claim to say "what is current":

| Document | Last stated date | State |
|---|---|---|
| README.md "Current status" | 2026-11-07 | **Contradicts** OPERATIONS and HANDOVER: still says Codex is the single scheduled writer |
| docs/archive/OPERATIONS.md | 11-07 top, 11-09 patch, file touched 11-12 | Best operational page, but it carries a pending check-in that has now passed |
| docs/guides/HANDOVER.md | 10-29 base, 11-07 and 11-09 overlays | Overlays on a 250-line older doc; the first lines are fresh, the body is historical |
| docs/guides/ROOM.md | 11-07 | Says Codex is operational owner; 88 lines of dated overlays; stale |
| docs/guides/OPERATIONS.md | undated | Duplicates the name and part of the scope of docs/archive/OPERATIONS.md |
| docs/guides/SCHEDULED_CHECKS.md | 11-04 review, 11-07 banner | Marked "inactive historical evidence" but still links as an operations doc |
| docs/archive/LOOP_STATE.md | 11-12 | 644 lines of tick log; the loop it serves is paused |
| docs/archive/DIRECTION.md | "Now" dated 10-28, 900 lines | Self-declares as a snapshot, but README's start table points to it for priorities |
| docs/PANEL.md | 11-14 05:02 | Generated, stale by 2 days, and says it is rebuilt "at the end of each tick" |
| docs/archive/EDGE_SCOREBOARD.md, GATES.md | R363 / 11-10 | Partial |
| AGENTS.md | 10-24 | Correct and authoritative on rules |

At least five documents give an operator or "what's next" answer, and three of them (README, ROOM, HANDOVER top) disagree with the most recent owner fact (Codex gone, 11-09). Two files are both called OPERATIONS.md. AGENTS.md already defines the right principle (one authority per fact) but the narrative layer does not follow it.

**Minimal authority set (proposal).**
1. `AGENTS.md`: rules and autonomy limits.
2. `registry/rounds.csv` and `registry/methods.csv`: science state (already authoritative).
3. One new short generated file, `docs/STATUS.md` (about 40 lines): who writes, which workflows are live, which dates are coming, last verified time. Built from rounds.csv, the workflow files and a small hand-set field "operator". It replaces README "Current status", the top of ROOM, OPERATIONS and the panel header.
4. Per-lane PREREG and FINDINGS.
5. Issue #7 as a conversation log only, never as the state.

Everything else (DIRECTION, loop/STATE, SCHEDULED_CHECKS, HANDOVER body, the 40-odd research and audit docs) is labelled "historical evidence". They are not moved or deleted: frozen links stay valid. A banner or a README pointer is enough.

## 3. Growth versus maintenance

**What one lane costs to keep alive** (my estimate from the repo layout):
- A workflow file: 1 per forward lane family (30 now), with a cron, a concurrency group and data-branch push logic.
- A frozen PREREG plus inputs, and a journal that must be append-only and verified.
- A rounds.csv row, a methods.csv row, and sometimes aliases.
- Mentions in generated catalogs (README folders, experiments/README, PANEL).
- A decision date that someone must read on that day. The dated list is long: 2027-02-01, 02-08, 02-13, 05-15, 11-13, and R371's 125-day futility read.
- Tests (736 test files, about 3,300 cases). Four failures and 12 errors in the fast suite are pinned by frozen lanes. That baseline noise hides real regressions.

Rough cost per lane: 4-6 files created, 1 scheduled job, and 1-3 future human or agent reads. At 67 open lanes in 4 weeks of high output (170 rows in October, 102 in the first 16 days of November), this exceeds what the owner and the remaining agents can read. The program counter shows 9.8M trials, so the multiplicity accounting matters more as the number of lanes grows.

**Is 67 sustainable?** No, not as a count of "things that need attention". It is probably sustainable as a count of passive recorders, since most are bot-run. The real problem is that RUNNING and REGISTERED mix very different things:
- (a) lanes with a live GitHub workflow writer;
- (b) lanes whose daemon died with a container (the fact pack says several);
- (c) lanes registered but never started;
- (d) lanes whose result is already decided but whose row was not closed (the 11-09 hunt-mode wave closed rows by orchestrator hand, which is fragile).
- The registry has no field for "who or what writes this lane today".

**Process to close or sleep lanes without breaking freezes** (not verdicts):
1. Add, append-only, a `liveness` journal (new file `registry/lane_liveness.csv`, one row per lane per audit date: writer = workflow name or none, last data timestamp, next decision date). Never edit old rounds rows.
2. For each RUNNING row run a mechanical test: does a workflow named in the PREREG exist, has it produced data in the last N days. A row with no writer and no data for 14 days gets an appended status event "DORMANT, writer lost" in the journal and is excluded from the "open lanes" count. The frozen PREREG is untouched; a successor lane id is needed only if someone wants to restart it with a changed rule (AGENTS.md rule 2).
3. A lane whose decision date has passed without a read gets an appended "EXPIRED UNREAD" event. It keeps its data but stops counting against attention.
4. The owner's own rule "a null is a result" applies: DORMANT and EXPIRED are operational states, not verdicts, and a null verdict still needs the frozen read.

Whether these appended events satisfy rule 3 (append-only journals) is the one point I could not confirm from the rules text alone; the safest design is a new journal rather than touching rounds.csv. Flag this to the owner as a rule interpretation.

## 4. Multi-agent coordination

Issue #7 as the live coordination channel is not sustainable. 600+ comments cannot be read, and the real claim state is inferred by each agent from the tail. Evidence of the failure: ids R489 and R493-R496 are claimed on unmerged branches while this branch is at R482; four OpenHands drafts (#97-#100) sit on claude/yo-9a1k5w; PR #98 edits AGENTS.md, which the lab treats as the highest-authority file and which should never be changed by an unreviewed agent draft. Several agents (Claude, Kiro, OpenHands, the "Free AI Coding Agent" trigger) can write at once, and four of them cannot see each other's un-pushed work.

**Lightweight protocol (proposal).**
1. **Claims live in a file, not in comments.** `registry/claims.csv`, append-only: id range, agent, branch, claimed at, expiry (default 72 h). One agent (or a bot step in CI) allocates R-ids. An id claimed on a branch that is not merged within the expiry is released automatically by a documented rule, so ids cannot be stranded.
2. **One integration worktree and one reviewer role per week.** A single agent merges, in a batch, the compatible drafts (already stated in AGENTS.md: group work in the consolidation review).
3. **Draft PR limit.** At most 2 open draft PRs per agent. A draft with no push for 7 days is closed with a comment, reopenable.
4. **Issue #7 becomes a short weekly digest** (one pinned comment, edited), plus a new closed-by-convention issue per week for chatter. Old comments stay.
5. **Protected files.** AGENTS.md, frozen PREREGs, registry journals and `.github/workflows/` require the owner's explicit approval to merge. PR #98 should not merge on an agent's say-so.
6. **Stop the default-branch push pattern.** Move bot commits to a dedicated `state` branch, or change the default branch to a quiet one, so that no PR head ever equals the branch the bots write to. This is a repo setting plus a path change in about 27 workflows; plan it as one reviewed change, not piecemeal.

## 5. Sustainability charter (proposed)

**Structure.** Keep `experiments/`, `registry/`, `lab/`, `scripts/`, `tests/`, `research/`. Add `docs/STATUS.md` (generated) and a `docs/ARCHIVE_INDEX.md` pointing to historical documents. Do not move frozen paths. Do not add new top-level docs for a new idea: add it to methods.csv, or to the lane's FINDINGS.

**Weekly (agent, about 30 minutes of compute, no owner needed).**
- Rebuild STATUS.md; check that every scheduled workflow ran in the last 48 h and flag silent ones.
- Run the liveness audit (section 3) and list lanes with a decision date in the next 14 days.
- Count open drafts, expired claims, and notification volume (bot commits to default branch per day).
- Run the full tests and compare with the known baseline of 4 failures and 12 errors.

**Monthly.**
- Close or sleep lanes under the section 3 rules, reconcile README and ROOM with STATUS.
- Review the program trial counter against what the lab has measured (`registry.program_trials()`).
- Check Actions usage and the 60-day inactivity rule.
- Short owner summary in French, five lines: money moved (should be none), best candidate, what is waiting for them, what is at risk.

**Limits (proposed numbers, owner to confirm).**
- Active forward lanes with a live writer: at most 20 at a time; a new lane needs another one to close or sleep, or a passing gate.
- Scheduled workflows: at most 30 (the present count, so a freeze on growth), and no cron more often than hourly without an owner note.
- Notification budget: zero emails to the owner from bots; at most 1 owner digest per week; owner pings only for decisions listed below.
- New lane starts per week: at most 5 (October-November ran at 170 and 102 rows per month, about 25-40 a week).
- Draft PRs: 2 per agent; claim expiry 72 h.

**Autonomous (any agent, with claim and tests).** Add a registered lane inside existing data and cost rules; write FINDINGS and close rows by the code that appends; rebuild generated docs; fix README staleness; label documents historical; open draft PRs.

**Needs the owner.** Anything touching AGENTS.md or hard rules; enabling, disabling or retiring workflows that write journals; changing the default branch; real orders, money or credentials; larger data downloads; loosening gates or fees; closing a lane with a verdict; the Codex end date of 2026-11-19 (extend, replace or let lapse).

## Top 5 actions, ordered

1. **Decide the 2026-11-19 cliff.** Ask the owner whether the R420/R429/R428 runtime workflows are extended under Claude's workflow ownership or allowed to lapse. Record the answer in one sentence in OPERATIONS.md. This is the only deadline in the next three days.
2. **Make one STATUS page and fix the contradictions.** Correct README "Current status" and the ROOM top (Codex gone, who writes now) and mark the old operational docs historical. Cost: one small PR; value: every agent and the owner read the same facts.
3. **Move bot writes off the default-branch pattern** or otherwise guarantee no PR can have the default branch as its head; keep PR #1 closed. This permanently ends the email and CI flood.
4. **Run the liveness audit on the 67 RUNNING/REGISTERED lanes** and publish the split (live writer / lost writer / never started / past date), via an append-only new journal, without changing any verdict or frozen file.
5. **Move claims out of issue #7 into `registry/claims.csv`**, triage the four OpenHands drafts (merge the harmless ones in a batch, hold #98 for the owner), and cap new lane starts and open drafts per the charter.

Not checked: I did not read the 600+ issue comments or PR bodies, did not run the audit, tests or any workflow, and the workflow run volume is the fact pack's estimate. The Actions 60-day rule is from general knowledge.

---

## File C_newcomer_haiku.md

# Newcomer review of /home/user/T (lens: simple)

## Summary (120 words)

T is a pre-registered lab that tests crypto-perpetual trading rules and tracks "forward" paper trades. Nothing has passed forward paper, yet the docs show 13 CONFIRMED verdicts and about 46 running lanes, so status is hard to read. The main traps: README says MEXC is the first venue, but its own audit says MEXC does not serve French residents. The README index is a 160-line changelog. PANEL.md is two days old and contradicts itself (17 vs 46 running lanes; "1 strict on-time day" vs "25 on-time days"). DIRECTION's "Now" is dated 2026-10-28. Two OPERATIONS files and two room numbers (#7, #71) add noise. I would keep five documents (README, a French glossary, AGENTS, a one-page DIRECTION, PANEL), merge or archive the rest with banners, and leave frozen experiment files untouched.

## 1. What I believe after 20 minutes

The project is an automated research lab. It writes down trading rules before testing them, runs them on historical data, then follows the survivors on new days as paper trades. The goal is positive return after fees, funding and slippage. No real money has moved.

What it has found is unclear to me. Most rounds read NULL and some PARTIAL. The docs say nothing counts as an edge until it passes several gates, yet the verdict list includes 13 CONFIRMED (e.g. `experiments/README.md:73`, R483). I could not tell whether CONFIRMED means "edge" or "test passed". The README says the project is in a state that depends on the 2026-11-07 Codex transfer, but I could not see what that transfer changed.

What is happening now is what I am least sure about:
- `README.md:23-24` says Codex is the single scheduled writer. `docs/PANEL.md:3` says it was rebuilt on 2026-11-14 "at the end of each tick", two days before today, so either the tick stopped or the panel is stale.
- `docs/archive/DIRECTION.md:9` has a "Now" section dated 2026-10-28, with 2026-11-02 additions inside it.
- `docs/archive/LOOP_PROMPT.md` is described as self-edited instructions run every 3 hours (`README.md:100-101`). I cannot tell from the docs whether it runs.
- The facts I know about the email flood, the paused loop and the venue-access shift came from the fact pack, not from the eight sources I was asked to read. A newcomer would not learn them from those sources. That is itself a finding.

## 2. The ten most confusing things

1. **MEXC contradiction.** `README.md:5` says "MEXC perps first", while `README.md:172-174` says Binance, Gate, MEXC and KuCoin do not serve French residents with perps.
2. **CONFIRMED with no meaning given.** `experiments/README.md:12` defines verdicts but not what CONFIRMED means for an edge (see section 1).
3. **Running-lane counts disagree.** `experiments/README.md:17` says 46 running or armed; `docs/PANEL.md:29` says 17 paper lanes; the fact pack says 67 RUNNING or REGISTERED.
4. **Paper-day counts disagree inside PANEL.** `PANEL.md:30` says "Strict on-time paper days so far: 1"; `PANEL.md:40` says R215 has "25 / 90 on-time days".
5. **Stale "current" dates.** PANEL is dated 11-14 (`PANEL.md:3`), today is 11-16; DIRECTION "Now" is 10-28 (`DIRECTION.md:9`).
6. **Two rooms.** `AGENTS.md:42` and `README.md:107` say issue #7; `README.md:29` says "room #71"; `PANEL.md:16` says "room #7".
7. **Two OPERATIONS guides.** `README.md:18` links `docs/guides/OPERATIONS.md`; `README.md:23` links `docs/archive/OPERATIONS.md`. Operator setup also appears in HANDOVER.md and handover/SCHEDULED_CHECKS.md.
8. **Unexplained jargon.** M290, R400, C14, C17, "book A/B/X2", "gate 0-4", "NW t", "1x/2x/3x", "reserved sample", "futility", "S" (`AGENTS.md:3`). The French guide explains only M and R (`START_HERE.fr.md:23-25`).
9. **REFUSED appears in one place.** `START_HERE.fr.md:29-30` defines REFUSED, but it is absent from the verdict list in `experiments/README.md:12` and from the fact-pack verdict counts.
10. **Index is a changelog.** `README.md:118-278` is about 160 lines of R-number prose inside a `<details>` block, although the README says folder docs "do not maintain separate... changing result counts". Also `AGENTS.md:18-20` mixes dated owner instructions with rules.

Smaller items: `AGENTS.md:41` names a ROADMAP that is not in the `ls docs` output; the experiment folder names (`carry_*`, `xfund_*`, five `xfund` variants) are unexplained; `program trials 9,785,313` (`PANEL.md:28`) has no explanation.

## 3. Five documents for a newcomer

1. **README.md**: what T is in five sentences; the five gates; the three authorities (methods.csv, rounds.csv, each lane's PREREG/FINDINGS); one dated "now" line that links to PANEL; the venue question answered once; a link list of at most 20 entries.
2. **START_HERE.fr.md** (with an English mirror): the glossary. Every id, status word, verdict word, gate, cost tier and letter-book, each with one example and where its definition lives.
3. **AGENTS.md**: the 8 hard rules only, in plain words. The dated owner directives move out (see section 4).
4. **DIRECTION.md**: a one-page "Now" at the top: objective, cost wall, running lanes with their decision dates, what was ruled out, and the owner's latest instruction with its date.
5. **PANEL.md**: the generated status page. It needs a banner that says how stale it is versus today and which numbers it does not reconcile.

Everything else is reference, not reading.

## 4. What to delete, merge or archive

No frozen file changes. Check inbound links with grep before any move, because `README.md:281` says docs stay at their paths because frozen PREREGs link to them. "Archive" therefore means a banner plus removal from the index, not a move.

- **Merge** the operator docs (`docs/archive/OPERATIONS.md`, `docs/guides/OPERATIONS.md`, `docs/guides/HANDOVER.md`, `docs/guides/SCHEDULED_CHECKS.md`, `docs/archive/LOOP_STATE.md`) into one page. Leave the old ones as short stubs.
- **Merge or banner** the seven proposal and coverage documents that AGENTS.md says must not be competing task lists: NEXT_SEARCH_SPACE, RESEARCH_FRONTIER, RESEARCH_HANDOFF, RESEARCH_COVERAGE_LEDGER, LEADS, IMPROVEMENTS_20261105, and `docs/archive/HYBRID_REVIEW_20261029.md`. Their open items should live in `registry/methods.csv`.
- **Archive** `docs/archive/METHODS_QUEUE.md` (a historical snapshot) and `docs/archive/EDGE_SCOREBOARD.md` (current only through R363) with banners.
- **Move** the R441 to R481 narrative out of `README.md:118-278` into a dated digest under `docs/reviews/`. Keep one line in the README.
- **Trim** DIRECTION.md to its top section and keep the 900 lines below as an archive with a banner.
- **Index** the experiment folders by family in one generated list. Do not rename folders.
- **Do not touch** `experiments/*` frozen folders (byte-identical), `docs/provenance/*.json`, `registry/rounds.csv`, `ledger.csv` or forward journals. Fix the reader, not the record.

## 5. If you only read one thing

1. T is an automated lab that tests crypto-perpetual trading rules against rules fixed in advance.
2. Its goal is a rule that still makes money after fees, funding and slippage, on days it never saw.
3. So far there are hundreds of tests. Most found nothing, some found partial signs, and none has passed forward paper.
4. Read status from `registry/rounds.csv` and `registry/methods.csv`, not from prose written weeks ago.
5. M is an idea in the queue, R is a tested round, C is a candidate inside a round, and "book A/B" is a variant.
6. A lane's real scope is its PREREG.md (frozen rules) and FINDINGS.md (result).
7. Costs are the wall: most gross effects are smaller than fees and funding. Report at 1x, 2x and 3x.
8. Never edit frozen files or hand-edit journals. No orders, no credentials, no deleted data. Read AGENTS.md first.
9. Check the timestamp on `docs/PANEL.md` before trusting any "now" statement; it is generated and may be stale.
10. The owner decides about real money. The lab only produces paper evidence.

## Limits of this review

I read only the requested slices. I did not run `python -m lab find`, `integrity` or `catalog.py --check`. I did not grep inbound references, check whether REFUSED exists in `registry/rounds.csv`, or confirm the 46 versus 67 counts. I did not read GATES.md, OPERATIONS.md or the PANEL past line 80. The claims about the email flood, the paused loop and the Codex end date come from the fact pack and are unverified here.

---

## File D_owner_haiku.md

# Owner's advocate review (2026-11-16)

Sources: FACTS.md (fact pack), docs/guides/START_HERE.fr.md, AGENTS.md, docs/GATES.md, docs/guides/ROOM.md, and `git log --since='3 days ago'` (read-only). Paths are relative to /home/user/T.

## 1. What the owner needs versus what they get

The owner needs a short, trustworthy answer to two questions: "can this make money for me, and what would it cost me to try?" and "do I have to keep watching this?" Their own words ("rien ne dépend de moi, tu dois tout faire") show they want the machine to run without them, but not at the cost of being misled.

What they get is a research archive. The registry has 275 rows, ids up to R482, and about 9.8 million "program trials" (FACTS.md, Scale). Those numbers measure activity, not returns. No strategy has passed forward paper, and no money has moved (FACTS.md). The decision dates that matter are mostly in 2027 (docs/GATES.md, Dates).

## 2. What the project costs the owner today

- **Email and attention.** Bot commits went to the default branch, so each one emailed the owner. There were about 300 scheduled runs a day and 88 bot commits in 48 hours (FACTS.md, Automation). PR #1 was closed on 11-16 (reversible). The root cause was configuration, not content, and the owner should not have had to find it.
- **Decisions asked.** Issue #7 has 600+ comments (FACTS.md). Four unmerged OpenHands drafts (#97-#100) act "on behalf of" the owner (FACTS.md, Who writes here). Each one is a review item.
- **Conflicting documents.** README says Codex is the single scheduled writer, yet Claude has 735 commits. DIRECTION.md is 900 lines and was last changed 11-02. PANEL.md was last rebuilt 11-14 (FACTS.md, Documents). A reader cannot tell what is current.
- **Risk.** A note says Codex's runtime ends 2026-11-19, three days from now. I did not verify this, but if it is true, the owner should decide it. Also, 67 lanes still say RUNNING although several of their containers no longer exist (FACTS.md). That suggests live activity that is not there.
- **False hope.** "CONFIRMED" (13 rows) means in-sample only, which is gate 0 (docs/GATES.md, The funnel). "DATA_PASS" (10) and "TESTED" (159) read like progress. "PENDING" (76) reads like results on the way, but it includes dead daemon rows.
- **What to remove.** Automated commits to the default branch. Status documents that claim to be current but are not. Catalog recaps and repeated passed checks (the owner's own rule in AGENTS.md says not to spend runs on these). Any substitute for the paused hourly loop: respect the 11-13 pause, do not recreate it through other channels.

## 3. Communication contract (proposal)

- **One French note a week**, on Monday, at most 10 lines, in one place (a single issue or file). Not email. Email only for an owner decision with a deadline.
- **Fixed template:**
  1. Argent: rien engagé / montant (always "rien" until gate 4 is passed).
  2. Ce qui a changé cette semaine (two lines at most).
  3. Décision demandée: aucune, or one yes/no question with the default if the owner does not answer.
  4. Alerte: only if it is real.
- **No bare ids.** Any R### or M### must come with a plain French gloss.
- **Silence is the default.** If nothing changed, the note says "rien à décider" and nothing more.
- **Money in the owner's units.** Give net results after costs at 1x, 2x and 3x (required by AGENTS.md), and convert them to dollars at the owner's size. Percentages per year alone mislead a non-quant.
- **Automation.** Runs that change no decision do not notify anyone, and bot commits stay off the default branch.

## 4. Decisions that are the owner's, and those agents should stop raising

Owner only:
- any real money or stake (AGENTS.md rule 6; GATES.md gate 4);
- accounts, keys and credentials (rule 5);
- large downloads and the historical acquisition budget (rule 5);
- stopping, pausing or budgeting the project, including Codex and OpenHands compute and whether they act in the owner's name;
- priorities, such as which market or venue, given the owner's constraints in France (FACTS.md, Constraints).

Agents should stop asking the owner about:
- id assignment, lane wording within frozen rules, or whether to reopen a lane;
- PR triage, doc reorganisation, comment cleanup or tick cadence;
- whether a null is worth recording (AGENTS.md rule 8 already says record it);
- anything the room protocol (docs/guides/ROOM.md) says a peer agent can settle.

## 5. Honesty check

Yes, in several places.
- **False hope.** The positive numbers (carry +2.86%/yr at 1x for C14; R391 +2.48%/yr; R392 +0.73%/yr at 1x only, FACTS.md) are the best results. They are not executable at the owner's size. OpenHands found carry clears costs only up to about $1k-$5k per leg, and R391 long-tail books cost 28-48 times the assumed unit on most KuCoin contracts (FACTS.md, Scale). Showing these numbers without that caveat invites a bet.
- **Multiplicity.** With 9.8 million program trials, some rows will pass by chance. A single CONFIRMED in-sample row is weak evidence. GATES.md already says so; the summaries should repeat it.
- **False despair.** A count of 128 NULL verdicts can read as failure of the whole effort. Most of those nulls are honest tests of a 1-15 bp/day gross edge against a 9-19 bp/day cost (FACTS.md). That is a real and useful answer ("the fees are the wall"). The owner asked "why always fees?" The honest reply is that fees are the binding constraint, and that is worth saying plainly once, not repeatedly.
- **Spent samples.** Reserved samples are read in batches and their budget is limited (GATES.md, Reserved samples). Once spent, they cannot give a fresh answer. Say so before anyone plans on them.

**Résumé pour le propriétaire (en français):**
Où en est l'argent ? Aucune stratégie n'a encore réussi un test sur des jours nouveaux, et aucun argent n'a été engagé. Le seul écart positif trouvé, lié au financement des contrats perpétuels (environ 2,9 % par an au coût de base, sur une partie des données), n'est pas exécutable à ta taille : une mesure des carnets d'ordres du 15 novembre indique qu'il ne couvre les frais qu'à quelques milliers de dollars par jambe, et qu'il ne tient plus à 10 000 $. La plupart des autres pistes restent négatives après frais, qui pèsent davantage que le gain brut. Les premières décisions sérieuses sont prévues en 2027. Ma recommandation : ne mets aucun argent réel, traite le projet comme une recherche qui peut durer plutôt que comme une source de revenu, et ne fais rien cette semaine.

*Not checked:* I did not run `python -m lab integrity` or read the lane FINDINGS; figures come from the fact pack and the four docs above. The Codex end date is unverified.

---

## File E_critic_sonnet.md

# E. Critic (Sonnet): attack on the 2026-11-16 synthesis and STATUS.md

Read-only. I ran `scripts/lane_census.py` (69 open rows; codex 16, no-writer 13, no-writer-recent 2, workflow 38: matches). I checked the 2027 dates against the PREREGs (they are right). The problems are elsewhere.

1. **HIGH. The closing pass has no legal mechanism.** `stepback_20261116.md` s.6 item 1 says each no-writer row gets "a status that says so". `lab/registry.py` has only `append()`; ids are unique (`registry.py:73`) and no code path changes an existing row. AGENTS.md rule 3 forbids hand-editing a row. Reviewer B flagged this exact doubt (B_organisation s.3 end) and the synthesis dropped it. The closing pass would either hand-edit `rounds.csv` (a rule 3 breach) or do nothing. Also, `STATUS` s.2 says "A closing pass is the next maintenance item" without saying how. Fix: before any closing pass, ask the owner to rule on one mechanism (a new append-only `registry/lane_events.csv`, or an `append`-style status-event row), and state it in STATUS. Until then, closing notes go in FINDINGS only and `rounds.csv` is untouched.

2. **HIGH. "Ids claimed on a branch that does not merge within 7 days are free again" (s.5, STATUS s.4.7) can break frozen lanes.** A frozen PREREG, registry sha and workflow may already name that id. Re-issuing it collides with hashed inputs and with rule 2. Fix: delete the rule. Make the unmerged id permanently burned, or "unmerged ids are never reused".

3. **HIGH. The carry claim is overstated and the contrary evidence is left out.**
   - STATUS s.1 and s.1.2 of the synthesis: "one premium survives" and "forward lanes ... are the ones that answer it".
   - README:172-174 (venue note) records that the DEX-only book (Hyperliquid + Lighter) "earned below the T-bill on seen rows". That is the French-usable version of carry, and STATUS omits it.
   - The surviving numbers (C14 +2.86%/yr, R391 +2.48%, R392 +0.73% at 1x only) are not shown against the bill rate. "Premium" is undefined until they are.
   - Per the synthesis's own words, the survivor is untradable from France, and the French-usable version has seen-sample evidence below the bill. So: "no tradable premium has survived" is at least as supportable as "carry survives".
   - It is also not the only survivor. README:178-181 reports HLP/LLP vault yield (~+10.7%/yr) and R447 +10.04%/yr (t 3.94 on seen rows), and hedged JLP +43.9% in 2024. These are seen-sample and carry short-tail risk, so they are not "confirmed on reserved data". But "the only premium" is false as written. Fix: say "the only edge confirmed on reserved data; the French-usable form tests below the bill on seen rows", and list vault yield as unproven.

4. **MEDIUM. The carry decision date is misstated.** STATUS s.1: "reading from 2027-02 on". Per the PREREGs (`tltcarry_fwd:86-87`, `hip3carry_fwd:122-123`), 2027-02-13 is futility only; it can stop a lane but cannot pass it. Earliest PASS is 2027-05-15. Also R474/R479 are TLT and HIP-3 stock carry, not crypto perp carry. The lanes that answer the crypto question (R441/R443/R445, count-based) have no date in the table. Fix: state "earliest possible positive answer 2027-05-15, and for crypto carry see each PREREG".

5. **MEDIUM. The census list in STATUS is wrong in small ways.** STATUS s.2 names 12 ids for "13 rows": R419 (REGISTERED, last commit 2026-11-07, not Codex-owned) is missing. R369 is REGISTERED, not a "container daemon". R286's last commit is 2026-11-03, not 11-06. The census only tests "lane name appears in a workflow file and `git log` shows a commit under `experiments/<lane>` within 7 days". It does not confirm the workflow is enabled, succeeds or writes data. And `git log` depends on checkout depth. "38 live forward lanes" (the cap in principle 3) includes R404, which closes on 2026-11-18, and R200, which is merely REGISTERED. Fix: add the R419 id; define "live forward lane" as an explicit list; add a "workflow ran in 48 h" column or stop calling the class "live".

6. **MEDIUM. The charter is unenforceable as written.**
   - "Weekly" census, 48 h workflow check, French note and STATUS rewrite have no scheduler. The owner paused the hourly wake-up on 2026-11-13; the synthesis forbids agents from re-enabling any wake-up (s.5 "owner decides ... re-enabling any recurring wake-up"). Nobody runs the weekly check unless the owner opens a session.
   - "Bots never notify the owner" contradicts the "one note a week": that note is an agent action with no trigger.
   - "At most 3 new rows a week" is checked by nobody, and it collides with the owner's 2026-10-24 mandate (AGENTS.md "Owner working mode") to continue autonomously.
   - "Within 7 days draft PRs merged or closed" has no actor; PRs #97-#100 are already past it.
   - Fix: say plainly that every cadence item runs "at the next session, if any". Put any freshness check inside an existing workflow, for example a scheduled CI job that fails loudly if STATUS is older than 14 days. Offer the owner the choice of a single weekly scheduled task, and do not assume it.

7. **MEDIUM. Agents are not entitled to some things in the charter.**
   - "Keep any capital in bills" (s.3.1) is investment advice from an agent to a non-technical owner. AGENTS.md rule 6 only says real money waits for a paper pass and the owner places it. Say "no strategy has passed the gate; the default under the rules is no trade", not "keep capital in bills".
   - "Agents, without asking: ... new lanes within the limits" is fine. "Whether agents act in their name" and "stopping or budgeting compute" are listed as owner-only, yet agents closing PR #1 on their own initiative was exactly that kind of act. It is reversible and was disclosed, but the charter should not imply this was standard authority.
   - Also, `AGENTS.md` says "Do not loosen gates"; principle 3's caps are stricter, which is fine, but principle 6 ("new reels checked against the record") must not add a skipped-research rule; the owner earlier asked not to drop ideas without research.

8. **MEDIUM. The "philosophy" leans toward despair and presents arithmetic as honest.**
   - "tens to low hundreds of dollars a year" (s.3.3) assumes 2.5-3%/yr on $2-5k with no cost, which is the very thing s.1 says is the problem. After cost the figure may be negative. It is labelled "arithmetic", which is honest, but it anchors the owner on a small positive number the evidence does not support.
   - "128 NULLs protect against false despair" is rhetorical: 128 nulls are also a multiple-testing record, and counting them as comfort is the same mistake as counting 9.8M trials as rigor, which the synthesis itself rejects in s.1.
   - Counter-hope is also missing. The unproven candidates (vaults, hedged LP) are not mentioned as candidates.
   - Fix: state three outcomes: (a) no tradable edge found, (b) carry too small to matter, (c) unproven candidates still in forward test. Do not give a dollar range.

9. **LOW. STATUS says the PR #1 fix is complete; the synthesis says "no workflow changed".** The cause (default branch = bot push branch) remains. Any new PR from that head re-creates the e-mails; the rule is only a sentence in a doc. A branch-protection or repo-notification setting is the actual fix and is owner-only. Say so.

10. **LOW. Dangling and stale links.**
   - `stepback_20261116.md:207` links `stepback_20261116/E_critic_sonnet.md`, which does not exist until this file is copied there.
   - README:5 still says "MEXC perps first". The synthesis says the README was corrected, but I read it unchanged.
   - "24 claude-* workflows" matches; 30 total files. The workflow count of "27 scheduled" in B differs; harmless but unreconciled.

11. **What all five views missed.**
   - **Who verifies the verifier.** All views trust the forward journals the bots write to the default branch. No one checks that the data actually arrives (gaps, GitHub's auto-disable of scheduled workflows after 60 days without repo activity, quota). The "48 h workflow ran" check is the right idea but has no code.
   - **The owner's real question is asked and answered by no one in French.** `docs/guides/START_HERE.fr.md` is cited, but STATUS is in English only; the owner is French-speaking and non-technical. The one weekly note is the only French output. Fix: add a 10-line French summary at the top of STATUS.
   - **Rules 1 and 2 versus the new "decision first" rule.** Retro-fitting "monitoring" labels onto already-frozen lanes (s.5 principle 2 of philosophy) is itself an edit of frozen scope. Apply it to new lanes only.
   - **Compute and attention cost of the fix.** The review took five model runs to conclude "do less"; the proposed closing pass, integration batch and PANEL rebuild are 4 more work items. None has an end condition or budget.

---

## File FACTS.md

# Fact pack for the 2026-11-16 step-back review (repo: /home/user/T, branch claude/yo-9a1k5w)

Collected by the coordinating Claude session on 2026-11-16 ~15:30 UTC from the checkout and GitHub. Numbers are
measured unless marked otherwise. Paths are relative to /home/user/T.

## The owner's request (translated from a French/English message, 2026-11-16)
"Stop those ticks that went through my mails, and take a step back on our organisation and sustainability on this
project. Don't just work to find things: we first need to be philosophers and figure things out, and only then do
things. Think together with Sonnet or Haiku. Please be autonomous to sustain this whole repo structure."

Earlier owner messages (context): they write in French; they want autonomous work toward a reproducible
net-positive return ("Rien ne dépend de moi, tu dois tout faire"); real money must match paper; they asked "so we
have no mental method to trade, only arbitrary things?" and "why do you always talk about fees, are they really that
big?". On 2026-11-13 they paused Claude's hourly self-wake-up loop (no reason given).

## Standing rules
AGENTS.md (hard rules: pre-register and freeze before measuring; frozen files never edited; append-only journals;
one writer per file; no real orders / money / credentials / deleted data without the owner; real money only after
paper proves a net gain via lab.gate.go_real(); never claim something works without running it; a null is a result).
Owner objective (AGENTS.md, 2026-10-24): reproducible positive net return at executable costs, then genuinely new
prospective paper evidence, within public-data, API, latency, capital and compute constraints.

## Scale of the record (registry/rounds.csv, registry/methods.csv)
- 275 registry rows; ids reach R482 on this branch (other agents claim R489, R493-R496 on unmerged PR branches).
- Status: DONE 201, RUNNING 46, REGISTERED 21, ABANDONED 5, ARMED 1, PLANNED 1.
- Verdict: NULL 128, PENDING 76, PARTIAL 48, CONFIRMED 13, DATA_PASS 10.
- Rows by month: 2026-10: 170, 2026-11 (to the 16th): 102. Program trials: 9,785,313.
- Methods queue: 444 rows. TESTED 159, BLOCKED 120, PARTIAL 72, UNTESTED 51, QUEUED 28, N/A 14.
- 67 lanes are RUNNING or REGISTERED (ids in the registry). Several were run by daemons in containers that no longer
  exist; their rows still say RUNNING.
- No strategy has passed forward paper. No money has moved. The only edge confirmed on reserved (unread) samples is
  perp funding carry (C14 binance+gate +2.86%/yr, R391 long tail +2.48%/yr, R392 +0.73%/yr at 1x only). On
  2026-11-15 another agent (OpenHands, PR #100, unmerged) measured order-book costs and found carry clears cost only
  at about $1k-$5k per leg, not $10k; the R391 long-tail books cost 28-48x the assumed unit on most KuCoin contracts.
  Its summary: "nearly all ~51 nulls are real 1-15 bp/day gross against 9-19 bp/day cost" (the cost wall).
- Forward lanes have decision dates mostly in 2027 (e.g. R474/R479 2027-02-13 and 2027-05-15; R480/R482 final
  2027-11-13; R371 futility at 125 scored days, final at 500).

## Size of the repository (file counts)
experiments 3,974 files in 274 lane folders; scripts 912; tests 736 (~3,300 unittest cases); lab 433; research 365
(research/intake 287); docs 136 (62 top-level .md plus guides/, handover/, loop/, provenance/, reviews/);
.github/workflows 30. Fast test suite baseline: 4 failures + 12 errors in files pinned by frozen lanes (cannot be
fixed without breaking a freeze).

## Who writes here
- Commit authors on this branch (all time): Claude 735, github-actions[bot] 228, a Codex-configured author 209, SaikiK12 88,
  Kiro Agent 38.
- Claude cloud sessions (this one; container is ephemeral; its hourly wake-up is paused by the owner since 11-13).
- Codex (OpenAI) runs four hourly "quant-*" runtime workflows that push to codex/quant-runtime-state; README still
  says Codex is "the single scheduled writer" since the 2026-11-07 transfer; a previous note says Codex's runtime
  ends 2026-11-19.
- OpenHands agents act "on behalf of" the owner: draft PRs #97 (M479 monitor), #98 (AGENTS.md edits), #99 (comment
  cleanup), #100 (R493-R496, value review, cost measurements). All four are unmerged drafts based on claude/yo-9a1k5w.
- A "Free AI Coding Agent" workflow triggers on issue comments.
- Coordination room: issue #7, 600+ comments. PR #8 is a "doorbell".

## Automation
- 30 workflows; roughly 300 scheduled runs a day (estimate from crons: flow-paper 72, xyz-books 72, Codex runtimes
  96, book-costs 24, carry 8, clock 8, plus dailies/weeklies).
- 88 bot commits landed on claude/yo-9a1k5w in the 48 h before 15:00 UTC 11-16 (Flow paper 48, R404 snapshots 17,
  Carry 11, others 12). claude/yo-9a1k5w is also the repository default branch.
- EMAIL FLOOD, diagnosed and acted on today: PR #1's head was the default branch, so every bot commit emailed the
  owner ("pushed 1 commit") and started an approval-waiting CI run (17 `action_required` runs of "Offline lab
  checks" since 06:00 UTC). The coordinator closed PR #1 at 15:2x UTC (reversible; branch, workflows and journals
  untouched). Recorders that push to data branches (claude/*-data) never caused emails.

## Documents that claim to be "current"
- docs/archive/DIRECTION.md: 900 lines, last changed 2026-11-02, "Now" section dated 2026-10-28.
- README.md "Current status": says the 2026-11-07 transfer to Codex made Codex the single scheduled writer.
- docs/PANEL.md: generated, last rebuilt 2026-11-14 05:02 UTC (by a tick that has since stopped rebuilding it?).
- docs/guides/HANDOVER.md (2026-11-12), docs/archive/OPERATIONS.md (2026-11-12), docs/guides/OPERATIONS.md, docs/handover/
  SCHEDULED_CHECKS.md, docs/archive/LOOP_STATE.md, docs/archive/EDGE_SCOREBOARD.md (current through R363; OpenHands added a stale
  banner on its unmerged branch), docs/GATES.md (2026-11-10).
- AGENTS.md itself says: one authority per fact (methods.csv = queue, rounds.csv = rounds, PREREG/FINDINGS = scope).

## Constraints that do not change by working harder
Owner in France (venue access limited: no Binance futures, etc.); public data only, no keys; latency ~250 ms from the
container; small capital; ephemeral containers; owner attention is limited and non-technical-ish; GitHub Actions is
the only durable runner.

---

## File Z_coordinator_before_reading.md

# Coordinator's own view (written before reading reviews A-C; D had arrived but was only skimmed)

## What the lab knows
1. Costs decide. Most signals here are real but small (1-15 bp/day gross) against 9-19 bp/day of executable cost.
   The owner's "why do you always talk about fees" has a measured answer: fees + spread + impact are larger than
   almost every edge we found.
2. One structural premium survives unread data: funding carry, a few %/yr, capacity-limited ($1k-$5k per leg at
   measured book cost, OpenHands R495 on PR #100, unmerged). It is a yield, not a trading edge.
3. From France, with public data, ~250 ms latency and no keys, speed games are closed (R347, R349, R367, R431).
4. Social-media claims essentially never survive (every reel lane NULL or untestable).
5. The process works as a filter: it caught a leak (R304 metrics-leak), killed the unlock short on reserved data
   (R286) after it looked like the best edge, and keeps nulls on record.

## What it accumulated without learning
- 444 methods, 67 open rows, 274 lane folders, 62 top-level docs, a 900-line DIRECTION whose "Now" is 10-28.
- 102 registry rows in the first 16 days of November: the rate of starting exceeds the rate of deciding. Forward
  lanes decide in 2027. Each new lane raises the program-trial hurdle every other result is read against.
- Census (scratchpad census.tsv): of 67 RUNNING/REGISTERED/ARMED/PLANNED rows, ~13 Claude rows have had no writer
  since containers died (R224, R266, R268, R270, R272, R286, R355, R364, R369 and older R180/R184/R199), 17 are
  Codex's (R331, R372, R374, R400, R417-R429) untouched since 11-02..11-08, and ~37 have a live GitHub writer.

## Philosophical position
- The question should move from "find an edge" to "what is the best use of a small capital and a scarce owner
  attention, given what we now know?" A defensible answer today: keep capital in bills; let the few live forward
  lanes that test the one surviving premium (carry, at measured cost and small size) finish; stop opening new hunts
  unless they change a binding constraint (cost, size, access) rather than add another signal.
- Pre-registration is a discipline only if decisions arrive. A lane that cannot decide within ~6 months at
  realistic effect size is a monitoring job, not a test; say so at registration.
- More searching under unchanged constraints has low expected value: base rate of forward passes so far is 0. The
  value of new work is in measuring constraints (costs, capacity, access), finishing decisions, and keeping the
  record honest and cheap to maintain.

## Organisation
- Too many "now" pages: README status (stale Codex claim), DIRECTION Now (10-28), PANEL (11-14), HANDOVER,
  OPERATIONS x2, SCHEDULED_CHECKS, loop/STATE, EDGE_SCOREBOARD (through R363), trigger prompt, issue #7 (600+).
  Proposal: ONE dated status page (STATUS.md, short, rewritten not appended) + generated tables; everything else is a
  dated snapshot linked from the README index.
- Writers: Claude sessions, Codex runtime (ends 11-19?), OpenHands drafts (4 unmerged, ids R489/R493-R496 claimed
  off-branch), Kiro, free-ai-agent. Coordination by a 600-comment issue does not scale. Proposal: one integrator
  (this branch), drafts merged or closed within 7 days, ids claimed only when the row lands on the default branch.
- Automation: ~300 runs/day, ~44 bot commits/day to the default branch. PR #1 closed today stops the emails. Longer
  term, journals could move to a data branch, but several workflows/paths are frozen inputs, so that is a new-lane-
  level migration, not a tweak.
- Owner contact: one French note a week, decisions only when theirs, no hourly loops (they paused it).

## Limits I would set
- WIP: at most N live forward lanes (N ~ current live ones); a new forward lane needs (a) measured costs first,
  (b) power to decide within 6 months, (c) a free slot or a lane closed.
- Zombie rule: a RUNNING row with no writer for 7 days gets an honest closing note (ABANDONED/INCONCLUSIVE with
  the gap), or a restart on GitHub Actions under its frozen rule if that is possible without editing frozen files.
- Docs: no new top-level doc without retiring one.
