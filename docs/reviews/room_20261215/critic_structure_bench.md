# Room critic on the repo-structure benchmark (2026-12-15)

One Haiku critic read the results section of [repo_structure_20261209.md](../repo_structure_20261209.md) (section of
12-15) and this folder's `structure_bench_*` files before the owner saw anything. Its report is copied below as it
returned it, with two paths shortened (its scratch folder and the transcripts' folder), followed by what I checked and
did.

## Pass 1 (NOT READY: eleven blocking items)

> CRITIC REPORT: "## 2026-12-15: measured" in docs/reviews/repo_structure_20261209.md (lines 304-377). Read-only. Scratch in the session scratchpad (critic_bench/). Self-disclosure: a mistyped command of mine created docs/reviews/room_20261215/null at 16:27; I deleted it. Nothing else was written under the repo.
>
> Method: recomputed everything from structure_bench_scores.csv with voids applied (15 (rep,task) cells void in all arms; 59 paired per arm). I reran structure_bench_score.py on scratch copies, and it reproduced the printout and CSV exactly. The scorer's outside-root check printed no VOID? lines. I also read the navigator transcripts under the session's subagents folder, and hand-checked all 177 non-void answers against the keys.
>
> ## 1. Numbers (section line numbers)
> - L317-319 mean strict calls A0 3.29 / A1 3.83 / A2 3.20: MATCH (3.288, 3.831, 3.203).
> - L318 A1 +16%, p 0.82: MATCH (+16.5%, one-sided Wilcoxon 0.821). L319 A2 -3%, p 0.33: MATCH (-2.6%, 0.333).
> - L317-319 raw calls 2.03 / 2.05 / 1.97: MATCH (2.034, 2.051, 1.966).
> - L315-319 "Found in <= 2 calls" 78% / 71% / 76%: MATCH on the count (46, 42, 45 of 59), but MISMATCH on the label. Those counts include failed answers. Correct and <= 2 calls is 73% / 63% / 73%. Example: A1 B6 rep 1 has raw 1 and is wrong.
> - L317-319 strict success 53 / 51 / 53: MATCH. Hand-checked 58 / 58 / 57: MATCH with my own hand check, but no hand-check record is in room_20261215, so it cannot be reproduced from the evidence.
> - L321-324 run totals A0 183, A1 184 (+1%, lower in 3 of 6), A2 163 (-11%, lower in 5 of 6): MATCH.
> - L326 "Without A0's replicate-1 batch-2 run ... A2 is -7%": MATCH only on the paired-cell reading (A2 129 vs A0 139). Read literally against A0's total it would be about +17%. Reword.
> - L339 and L345-346 replicate 2 totals A0 79, A1 85, A2 82: MATCH.
> - L327 power n about 700 (742, 695): MATCH.
> - L328 90% CI: A2 -37% to +32%, A1 -19% to +52%: MATCH, but these are t-intervals on per-task differences and ignore the clustering that the prereg itself says overstates evidence.
> - L338 replicate 1 alone, -24%, p 0.095, 3 of 3 cells lower: MATCH (24 pairs, not 25; run totals 104 vs 81). Amendment 2 (prereg L86-88) says 25 pairs and -18%: MISMATCH with the CSV.
> - L331-332 mechanism check on 55 unmoved pairs: +0.018 (A1), -0.073 (A2), A0 2.036: MATCH. Those 55 are the pairs minus G1-G3, the only tasks whose answer file A2 moved (verified against the moves map).
> - L329 "Navigators listed folders 0-2 times per run": MISMATCH. Transcripts show 0-9 listing commands per run in replicate 1 (ls, find, or Glob, including ones chained with &&) and up to 12 in replicate 2. Example: A1 rep 1 batch 3 has 9.
> - L329 "A1's navigators opened INDEX.md once per run at most": true for replicate 1. In replicate 2 batch 2, A1 has two INDEX.md references in one run (minor).
> - L335-337 "A0's replicate-1 batch-2 navigator" as the instrument failure: understated. Transcripts and the CSV show three runs with lost markers: A0 rep 1 batch 1 (F11 unmarked, A1 voided), A0 rep 1 batch 2 (10 unmarked after G3), and A2 rep 2 batch 1 (B4 unmarked, B6 voided). Amendment 2 (L71) also says 43 raw calls; the CSV gives 42.
> - L335-337 "As first scored ... A1 -39% (p 0.006), A2 -52%": NOT REPRODUCIBLE. The scorer with --orig-keys --keep-void gives A1 -19% (p 0.095) and A2 -29% (p 0.012). With current keys it gives -24% and -35%.
> - L344-345 "With the original keys ... A1 +12%, A2 -2%": MATCH (--orig-keys run).
> - L358 "Across 177 answers": MATCH (59 x 3).
> - Omitted from the section: per-replicate strict per-task means. Replicate 1: A1 -1%, A2 -24%. Replicate 2: A1 +32%, A2 +17% (3.89 and 3.43 vs A0 2.94).
>
> ## 2. Decision and amendments
> - L350-352 decision (no arm qualifies; A1 not kept; A2 -3%): the decision follows the primary rule and the pooled check (A2 -11%, 5 of 6 cells, fails the 15% test). MATCH.
> - Condition 4 of the rule (prereg L46, 0 new broken links) is never evaluated. Amendment 1 (prereg L34-35) says A2 leaves 9 more broken links, 2 of them folder links. That is the cleanest reason A2 is not adopted, and the section does not use it.
> - L353 "no difference seen" contradicts the prereg's power rule (prereg L51: "the verdict is 'underpowered', not 'no difference'").
> - TIMING (the central issue). Transcript timestamps: replicate 1 navigators finished 16:10-16:12. Amendment 2 is at 16:16:04 (clock note, prereg L91-93). Replicate 2 started at 16:17:57. So the void rule, the key changes (A4, D3, D1, G2) and the rep-1 hand check were all written after the first scoring had shown A1 and A2 "significant" (prereg L71-72). They were made within roughly 4 minutes, and the hand-check record is not in the folder.
> - SENSITIVITY NOT DISCLOSED. Scorer with voids not applied (current keys, --keep-void): A0 74 pairs, A1 -24% (p 0.089), A2 -35% (p 0.012), success A0 66 / A2 65. Conditions 1-3 of the rule hold for A2 in that case. The verdict depends on the post-look void rule. Voids cover 15 of 74 cells, 13 of them in replicate 1, and are chosen by A0's own marker failures.
> - Task set. Amendment 1 (prereg L30-31) says 36 tasks in 3 batches of 12. tasks.json has 39 tasks (kinds A5 B6 C3 D6 E3 F13 G3), and the runs use 13 per batch. G1-G3 appear in no prereg text. They are also the only tasks whose answer file A2 moved. The prereg (L17) says "5 of each kind". The timing of the G tasks is undocumented.
> - Prompt changed between replicates (prereg L84-85: one extra sentence). The pooled analysis mixes two prompt versions, and the section does not say so.
> - Zero-call answers: six non-void answers came with 0 tool calls, so the navigator was answering from earlier output in the batch (for example A1 rep 1 B3, A2 rep 2 F7, A2 rep 2 A1, A2 rep 2 B1, A0 rep 2 D5, A0 rep 2 F13). They count as 0 calls and are not disclosed as warm answers.
>
> ## 3. Hand check (all 177 non-void answers; at least 5 per arm)
> Strict false fails (my hand says correct; scorer ok=0). All are path-rule cases unless noted:
> - A0: B2 r1 (STRATEGY_BOOK.md:24, "half Kelly"); B3 r2 (forward_lag.py:31, "Up to 60 minutes"); B6 r1 (METHOD_LIBRARY.md:185, Harvey addendum with Student's t); G2 r1 (stepback_20261116.md:4, "The tick e-mails"); F5 r2 (accept "0 of 20" misses "0 passed of 20", which is an accept-string failure).
> - A1: B3 r1 and B3 r2 (forward_lag.py:31); B2 r2 (LESSONS.md:1855); B4 r1 (gap_combo_fast/PREREG.md:46 states 2.5; verified by grep); B6 r1 (december_decision:152); F11 r2 (INDEX.md:59 names INFRA_GAP.md); F2 r2 (INDEX.md:431, "Two reviewers").
> - A2: B2 r2 (LESSONS.md:1855); B3 r1 and B3 r2 (forward_lag.py:31); B6 r1 (december_decision:132).
> Hand-correct and strict-correct fails: A5 A1 r2 ("64 trials"); F3 A0 r2 ("Not found"); F13 A2 r2 ("Not found: no statement"); B5 A2 r2 ("Not found as stated").
> Strict false passes: none clear. Borderline: E3 A1 r1 and A1 r2 pass on "vanna" alone. The ledger says "vamma ou vanna", and A1 r2 says no other Greek is named, which is contrary to the ledger.
> Lenient (ok_sup) false passes: A2 B5 r2 (passes because the 7-line window holds "25%"); A2 F13 r2 (accept "no" matches "no statement"). Also A2 F2 r1 ("One reviewer ... two passes", accept "two"), but that cell is void.
> Lenient false fail: A0 F5 r2 (sup=0, hand=1).
> Consequence: hand-checked success is A0 58, A1 58, A2 57, which is 5, 7 and 4 above the strict counts. Hand-corrected strict-primary mean calls (raw for hand-correct, 15 otherwise): A0 2.20, A1 2.25 (+2%), A2 2.32 (+5%). Per replicate, A2 is -19% in replicate 1 and +22% in replicate 2. This is my judgment, so treat it as a sensitivity, not a result.
>
> ## 4. Overclaims and unsupported statements
> 1. L353-355 "no difference seen ... leave room for an effect up to about a third either way": A1's upper bound is +52% (L328). The prereg forbids the label.
> 2. L346-347 "The loose accept strings ("no", "two") gave A2 two false passes, and the strict path rule gave A0 one false fail": wrong. The hand column is above strict in every arm. A0 has four path false fails (B2, B6, G2, B3) plus one accept failure (F5). A2 has no strict false passes. Its lenient false passes are F13 ("no") and B5 (window and "25%"). The "two" case is in a void cell.
> 3. L351-352 "It is worse on both metrics by point estimate": on the section's own hand column, A1 ties A0 on success (58 vs 58). "Worse" holds only for the strict path-rule metrics.
> 4. L358-364 "the real misses are": several are scorer artifacts (B3, B4, B6 and F2 are hand-correct). Two are in void cells (the mlrank A1 answer at L359 is rep 1 batch 1, voided; D6 A1 rep 1 at L363 is voided). The real non-void hand errors are 4 of 177 (A5 A1 r2, F3 A0 r2, F13 A2 r2, B5 A2 r2).
> 5. L365-367 "The lever for findability is therefore content ... No folder move is needed for agents": no arm varied content, so this is untested. The null covers three trees.
> 6. L370-372 "the owner's 'nested' is a human-view complaint" and "The owner browsing GitHub clicks folders": unsupported. The ledger line (OWNER_LEDGER.md:430) is about minimalism and sorting. Human clicking is an assumption.
> 7. L353-354 "A cold agent finds a fact in about 2 calls in every tree": strict means are 3.2-3.8. The "about 2" is a median, or an uncapped raw mean that includes failures.
> 8. L376-377 "A tree cannot save much from a miss rate that small": a failure rate is not search cost. The same usage file's wrong-folder check counts 9 of 48 failed paths that exist today under another path, which is exactly what a tree changes.
> 9. L335-337 understates the marker failures (three runs, see section 1).
> 10. L338-339 "Replicate 2 did not repeat it": replicate 2 reversed it (strict A2 +17%, A1 +32%).
> 11. L306 quotes the owner as "empirically"; the ledger line (OWNER_LEDGER.md:434) reads "emprically" and begins "Continue and so". CLAUDE.md requires verbatim ledger quotes. Minor.
> 12. L327-328 intervals are t-based on per-task differences. The prereg's own clustering note says per-task tests overstate evidence, so these intervals are too narrow. Say so.
> 13. The room_20261215 files are untracked (git status ??), so the section's links point to uncommitted files. Minor.
>
> ## 5. Usage counts vs section 3 (usage_counts.txt)
> - Missing-path Bash: 15 (main) + 19 (sub) = 34. Nav-class Bash: 2448 + 2129 = 4577. 34/4577 = 0.74%, reported as 0.7%: MATCH (L375).
> - Read, Grep, Glob: 64+361 + 10+67 + 1+1 = 504. Failures: Grep no-match 1+2, Read read-error-other 1+4, total 8: MATCH (L376).
> - Not reconciled: the wrong-folder check counts 48 failed-path events, but the table sums to 34+5+3 = 42. Unexplained inside the file.
>
> ## Verdict: NOT READY
> Blocking items:
> 1. Disclose that the void rule, the key changes and the hand check came after the first scoring showed A1 and A2 effects (prereg L71-72; timestamps 16:12-16:16). Give the counterfactual: without voids, A2 is -35% (p 0.012), success 65 vs 66. The "no arm qualifies" result depends on that post-look correction.
> 2. Reconcile the task set: 39 tasks in tasks.json and runs (13 per batch, including G1-G3, the only tasks whose answer file A2 moved) against the prereg's 36 tasks in 3 batches of 12 (L30-31). Document when G1-G3 were added and why.
> 3. Correct amendment 2 (prereg L86-88: 25 pairs, -18%; the CSV gives 24 pairs, -24%). Reproduce or drop "as first scored -39%/-52%", which the shipped scorer does not reproduce.
> 4. Replace "no difference seen" (L353) with the prereg's label (underpowered). State the intervals (A1 -19% to +52%, A2 -37% to +32%) and the per-replicate strict means (replicate 2: A1 +32%, A2 +17%).
> 5. Rewrite the gap explanation (L346-347). Report the hand-corrected primary (A1 +2%, A2 +5%) as a sensitivity, say the strict path rule counts 15 for hand-correct answers, and commit the hand-check record.
> 6. Remove or correct the mechanism premise "listed folders 0-2 times per run" (L329). Transcripts show 0-9 in replicate 1.
> 7. Remove "The lever for findability is therefore content" and "No folder move is needed for agents" (L365-366), which are untested. Reduce the "real misses" list (L358-364) to the four non-void hand errors and drop the void-cell examples.
> 8. Remove the owner human-view claim (L370-372).
> 9. Remove "A tree cannot save much from a miss rate that small" (L376-377), or measure search cost.
> 10. Evaluate prereg condition 4 for A2 (9 new broken links, prereg L34-35). It is the rule's clean reason for non-adoption.
> 11. Disclose the three marker failures, the six zero-call answers, and the prompt change between replicates.
>
> Non-blocking: the "Found in <= 2" label (L315), the quote spelling (L306), the untracked evidence files, and the "43 raw calls" figure in amendment 2 (prereg L71).

## What I checked and did (after pass 1)
- **Item 3, "−39% / −52% not reproducible".** That printout was replicate 1 alone. The critic ran both replicates. The
  scorer now takes `--rep`, and `--orig-keys --keep-void --rep 1` reproduces −39% (p 0.006) and −52% (p < 0.001). It
  is the last block of `structure_bench_score_out.txt`.
- **Items 1-11.** Each is applied in the page's section of 12-15:
  1. the post-look void rule, with its counterfactual and why that count is impossible (42 calls spent against a
     charge of more than four times that);
  2. the G1-G3 timing, now also in the PREREG's correction note;
  3. the amendment-2 figures;
  4. "underpowered", the intervals with their clustering caveat, and the replicate means;
  5. the hand check, as the critic's own record in this file, and the hand-corrected sensitivity;
  6. the listing count;
  7. the content claims, now a hypothesis, and only the four non-void misses;
  8. the human-view claim, removed;
  9. the miss-rate sentence, removed; the 9 of 48 moved-or-created paths added;
  10. condition 4, evaluated: 9 new broken links (7 in the append-only LESSONS.md, 2 folder links), so A2 fails it as
      built;
  11. the three marker failures, the six zero-call answers and the prompt change.
- **Not changed: the critic's claim that the 9 of 48 paths "exist today under another path".** The usage file says only
  that the basename is in the repo today. The page says "moved or created since".

## Pass 2 (NOT READY: five blocking items), as returned, with the scratch path shortened

> 1. Pass-1 blocking items: 1 NOT FIXED (hand-check timing relative to the first look not disclosed; the
> "impossible" arithmetic wrong). 2-11 FIXED, with caveats: "the PREREG never said so" is contradicted by the PREREG's
> correction note; "cite another page stating the same fact" does not fit F5 (an accept-string miss); "Two of the
> four come from a question whose words differ from the page's title" names no two (F3 fits, A5 plausible); the "9 of
> 48" causal sentence is unsupported; the checker counts only PREREG files as frozen, so the "9 new broken links"
> definition should be stated; the zero-call explanation is wrong for some.
>
> 2. Recomputed, all match: the table; 59 pairs, 15 void cells (13 in replicate 1); the per-replicate figures; the
> run totals; replicate 2 alone A0 79, A1 85 (+8%), A2 82 (+4%, lower in 2 of 3); five cells without replicate 1
> batch 2: A0 139, A2 129 (−7%), A1 139 (0%, omitted); the no-void counterfactual; original keys; the mechanism
> check; the hand-corrected sensitivity; power; the four misses; the usage counts. 65 listing calls of 530, 0-12 per
> run.
>
> 3. Failed-run arithmetic: the failed run has 44 counted calls, not 42 (42 is G3's own count; C1's 2 come before it).
> With A4 dropped, 12 tasks are scored: 10 unmarked plus G3. The no-void charge on the 11 cells is 165 (167 with C1),
> 3.75-3.8 times 44, not "more than four times".
>
> 4. Story checks: N1 the run-total check was designed in amendment 2 with replicate 1's totals in view; its only
> fresh evidence is replicate 2 (A2 +4%, lower in 2 of 3). N3 INDEX.md: 2 tool calls and 3 answers citing it, in 4 of
> 6 A1 runs, not "opened 5 times in 6 runs" (same in LESSONS L115). N4 of the six zero-call answers, two (A0 r2 D5,
> A2 r2 A1) have no earlier tool output with their accept string. N5 the five-cell figure omits A1 (0%). N6 "moved or
> created since; a move causes the first kind" is not measured. N7 the broken-link definition. N8 F5. STATUS: "2
> appels bruts" without the strict 3.2-3.8, and "39 faits" while 37 are scored. LESSONS L115: "files that grep does
> not care about" is not measured; "the only one run under fixed rules" omits the added prompt sentence.
>
> Verdict: NOT READY. Blocking: (1) hand-check timing; (2) the failed-run arithmetic, also in the PREREG's correction
> note; (3) the run-total check described as fixed before replicate 2; (4) the INDEX.md claim in the page and L115;
> (5) the zero-call explanation.

## What I checked and did (after pass 2)
- **All five blocking items, and N5-N8, applied in the page.**
  1. Hand-check timing: the key corrections came from my own check of replicate 1 after the first look; the full check
     is the critic's, after both replicates.
  2. Arithmetic: 44 calls; 11 scored cells charged 15 each, 165 calls, about 3.8 times. The PREREG's correction note
     says G3 had 42 calls without the hand-back. That is G3's count, not the run's, so the note is right as written.
  3. The run totals are now labelled as designed after replicate 1, with replicate 2's own figures beside them.
  4. INDEX.md: 2 calls and 3 answers in 4 of 6 runs.
  5. Zero-call answers: the cause is not established, and two have no earlier output that shows the answer.
- **STATUS:** 37 facts scored of 39 asked; the strict 3.2-3.8 is given beside the raw 2.
- **L115:** the entry is append-only, so a correction line follows it. It covers INDEX.md, the unmeasured "grep does
  not care", the prompt sentence, and replicate 2's run totals.
- **Not changed: "the PREREG never said so" (G1-G3).** The PREREG said nothing until the correction note, which was
  written after the critic. The page's sentence is about the plan as it stood before the runs.
- **Tests (3,812, run twice):** 6 failures and 9 errors, none in a file this work touched.
  - The recorder tests stop at their own disk guard ("not recording: free disk 1.7 GB < 2.0 GB").
  - Two forward-lane tests expect an empty local journal and found rows (20 in one). They depend on the lane's state,
    not on code; I did not open the journals.
  - One Pendle test expects a lane that has already run once.
