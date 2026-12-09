# Self-review 6, 2026-12-09: fifteen decided rounds, no money pass, and most of the yield was in finding my own artefacts

- **Previous:** `self_review_20261130.md` (self-review 5). It was due after ten cycles and came after about 29: the
  lessons run from L073 to L101.
- **The numbers come first.**
  - Rounds and verdicts: each lane's `FINDINGS.md` verdict line. The registry still says PENDING for all of them: the
    stale labels the board lists.
  - Forecasts: `scripts/score_forecasts.py`, run 2026-12-09 08:47 UTC.
  - Lessons: `docs/LESSONS.md`. The owner's words: `docs/OWNER_LEDGER.md`.
- **A Haiku critic read the first version** (`room_20261209/critic_self_review6.md`). It found 17 items, nearly all
  toward a cleaner story. This version applies them. The table at the end says how.

## Numbers
| Measure | Value | Source |
|---|---|---|
| Rounds registered 11-30 to 12-07 and decided | 15 (R532-R545, R547), of which three are measurements with no trial (R536 a Gate 0 data rule, R542 and R544 with trials 0). R546 waits for R514's read | each `experiments/<lane>/FINDINGS.md`; `registry/rounds.csv` |
| Money passes among them | 0 by `scripts/base_rates.py:33`, which counts only PASS, SURVIVE, REPLICATES and CONFIRMED. Positive verdicts under other words: R541 T1 PICK_PAYS (pick1 +8.29%/yr at 2x, NW t 3.08) and SELECTION_ADDS (`carry_reselect_v1/FINDINGS.md:7`); R542's CLEARS_CASH and CLEARS_ZERO (`pick_costs_v1/FINDINGS.md:3-4`); R536's DATA_PASS (a lenient data rule, no test statistic) | same |
| Verdicts that were the lab's own artefacts | R544 INCOMPLETE and R545 ARTIFACT (candle opens, L088). R543's FRAGILE held as frozen; its first write-up was wrong (L087) | same |
| Forecast ledger | 73 forecasts, 51 resolved, 1 void. Brier 0.185 (n 51); 0.169 without F106 (R544-stale-gt-0.2, written at p 0.00, which happened). At self-review 5 it was 0.153 (n 14) | `score_forecasts.py`; `registry/forecasts.csv` |
| Against the references | 0.215 (always forecasting the hit rate, 0.314) and 0.224 (leave-one-out). My score did not improve: it rose from 0.153 to 0.185. The references rose more, because the hit rate rose from about 0.14 to 0.31. With 51 items the difference is within noise | same |
| Calibration by bin | p 0-0.3: mean 0.12, hit 0.16 (n 25); 0.3-0.6: 0.46 and 0.40 (n 15); 0.6-1.0: 0.73 and 0.55 (n 11). The high bin is overconfident by 0.18, as at self-review 4 | same |
| Lessons | 29 (L073-L101) | `docs/LESSONS.md` |
| Owner messages that became a rule | 6: 12-01 "proof the next step is logical" (L074), 12-01 quants (L075), 12-02 "not precise or ambitious on each method" (rule 16, L080), 12-03 "the yield per day" (L090), 12-07 "is each action the best way" (L091), 12-08 "you must watch the reels" (L097). Others became lessons without a rule: 12-01 10:34 "jveux juste rien rater" (L076), 12-01 17:24 "fais tout les trucs en parallèle" (L078), 12-02 07:46 (L079), 12-03 12:07 (L085), 12-07 19:09 the Gemini conflicts (family E) | `docs/OWNER_LEDGER.md` |

## Where the lessons cluster (my grouping, from the titles and their "what I do differently")
| Family | Lessons | The way of thinking behind it |
|---|---|---|
| **A. I wrote the mechanism from my model of it, not from its primary record** | L077 (the venue's page or share was the cheap look), L083 (named a net's mechanism before splitting it by source), L088 (candle opens are the previous close), L097 (a reel's caption, not the video), L098 (a thin pair's close is at the bid), L101 (the PT's payoff is the YT's code) | Once I can state a mechanism, I treat it as known. I then build on the statement, and the record that would correct it is read late or by a critic. |
| **B. Power and size judged on a test I imagined, not on the decision as written** | L079, L081, L086, L087, L101 | I size the effect and the noise in my head, then write a decision that differs from the one I sized. |
| **C. The lab's own record unread or misquoted** | L076, L080, L082, L085, L086, L089 (R278 held the same book and was never read), L092 (held files not opened), L098 (a blocker taken from a scout's line), L099 (M508 quoted for what it does not say) | Memory after a compression feels complete. `seen_rounds.py --pages` (12-01) did not stop it: five cases came after it. This review's own first draft called the December decision table unwritten, and misquoted the dossier (below). |
| **D. The owner's unit and the owner's proof** | L074 (no proof the next step was logical), L075 (right place, wrong unit), L090, L098 | I compared verdicts and t-stats, while the owner compares euros a day and asks why this step. Now habits ("The yield first", the choice table). |
| **E. Guards and other agents** | L094, L095, L096, L100 (a frame step nearly carried the outcome in) | Guards I trusted had never run. Now in hooks, which hold only once `core.hooksPath` is set in each new container (CLAUDE.md step 1). |
| **F. A premise taken for granted** | L073 (a validity rule that depends on the outcome), L078, L084 (held data had changed under a frozen round), L091, L093 | The ten-minute check of the premise came after the route was chosen. |

## Two patterns across the families
- **The first version leans toward the cleaner story.** About ten of the 29 lessons record a first draft or a
  critic reading that favoured the result: L075, L076, L077, L084, L087, L089, L091, L096, L098, L099. This review's
  first version did it again (17 items, nearly all favourable). Self-review 4 counted 90% of directional errors as
  favourable; nothing has changed that.
- **Second-hand claims were the entry point.** A scout's, reader's or pasted Gemini claim started L078, L085, L091,
  L092, L095, L096, L098 and L099. The primary-record habit below covers these too: the claim is an index, the record
  is the source.

## What went wrong
1. **Family A is the main one: six lessons in nine days.** Each instance got its own rule: L077 venue pages,
   L088 data fields, L101 contract code. Three rules for one habit is the sign rule 11 names: "when a mistake recurs,
   change the way of thinking that produced it rather than adding a check."
2. **Family B came back on the newest round.** R549's first draft sized power on a gate it did not write, and its
   own test was a cluster bootstrap with size 0.41 at the bar (`experiments/pendle_pt_v1/DRAFT.md`, "Draft 1's
   cluster bootstrap could not control size"). The fix was the simulated null, with size 0.01-0.06.
3. **No money moved in nine days.** The yield of the period was mostly negative knowledge:
   - one loader convention in the lab's tools found wrong (candle opens, L088), which replaced R513's PASS
     (`docs/STATUS.md:181`, "Le PASS de R513 est remplacé");
   - errors caught before they reached money, in a write-up (L087) and a draft (L101).

   The positives (R541's PICK_PAYS at t 3.08, R542's CLEARS_CASH) are not money passes by the lab's rule, and no
   forward lane reads them before 2027. This protects money. It does not make any.
4. **Infrastructure took the whole of 12-08:** the audit, CI, the Gemini sync and the brief. Each was asked for or
   needed. But the binding constraint named in the 12-09 choice was "an idea with a payer"
   (`choice_20261209.md:21`), and none of that day's work moved it.

## What a better researcher would have done
- **Read the YT contract on 12-08, at rung a,** when the dossier first wrote "PT can be redeemed at 1:1 for the
  accounting asset" (`docs/methods/pendle_pt.md:8`, added in fa5f22c7f, 2026-12-08 23:48 UTC). Pendle's page says
  it, and the code says how. Two drafts and a critic would have been one draft.
- **Put the failure-rate rung on the choice table.** The dossier uses "rung c" for two things:
  - the forward rung on the recorder's markets (`pendle_pt.md:45`);
  - the issuer failure rate from DefiLlama's stablecoin series (`pendle_pt.md:199`).

  I mean the second. The binding unknown of the Pendle question is the issuer failure rate, and a book of 40-100
  issuers cannot estimate it, as the power table now shows. The lab does not hold the series:
  `data/defillama/manifest.json` has only `perps`. So it needs a fetch, and whether its coverage shows the failures
  is unknown. It was not on the 12-09 choice table. Whether it should have ranked first needs that table's row
  (P × value ÷ cost), which I have not written. It goes on the next choice table.
  - R549 still runs: it is the first replay of the agent's own paper filter through the failures.
  - The failure-rate rung is read only after R549's run, because it shares R549's outcomes.

## The change in how I think (rule 11; it replaces checks with one habit)
- **A mechanism is written by copying its primary record, with path:line, before any formula uses it.** The record
  depends on the mechanism:
  - for a venue rule, the venue's rule page;
  - for an on-chain payoff, the contract's source;
  - for a data field, the venue's raw records;
  - for a claim of the lab, the page it cites;
  - for a reel, the video;
  - for a scout's or reader's claim, the source it names.

  Until it is copied, the approach page labels the mechanism "assumed". CLAUDE.md's approach item 2 now says this
  (changed with this review). The separate mentions of L077, L088 and L101 shrink to their examples.
- **The power simulation imports the runner's own decision function.** R549's `power_sim.py` calls
  `run_pendle_pt.decide` and `null_draws`. A power table for a decision that is not the one written does not count.
- **No forecast at 0 or 1** (L088's own rule, which F106 broke before it was written). The high bin is still
  overconfident: a forecast above 0.6 names the evidence that lifts it above the family's base rate.

## Unasked work worth more than the plan
- **The failure-rate rung of Pendle, right after R549:** the failure rate of yield-bearing dollar stablecoins per
  issuer-year, from DefiLlama's series (a fetch first). It is the number that moves the Pendle verdict, and it serves
  any future credit-like carry (LST, RWA vaults, the lab's own venue-failure stress, Thorp's jump term).
- **The December reads are the only money decision before 2027.**
  - The sources give: R523 about 12-13 and R527 about 12-15; R510 about 12-19 or 12-20, in one scheduled task with
    R512's 30-day monitor and R514; R521 about 12-22 (`december_decision_20261125.md`, `repo_audit_plan_20261208.md`,
    `docs/guides/PASSATION.fr.md`). R512's full looks are in February-May 2027 (`december_decision_20261125.md:40`).
    The sources do not agree on R512, and this is why.
  - The backup runner exists (P0-6, `.github/workflows/claude-december-reads.yml`), and so does the decision table
    per read (`december_decision_20261125.md:36-37` for R523 and R527, with its 12-03b addendum). My first draft of
    this item said the table was not written: I wrote it from memory, which is family C, inside the review that
    names it.
  - What is owed before 12-13 is a re-read of that table against the lanes' frozen rules, not a new page.

## Answers to the critic
| Item | Answer |
|---|---|
| 1 Brier framing | Rewritten: my score rose, the references rose more; within noise at n 51 |
| 2 F106 at p 0.00 | Named, with the Brier without it; the no-0-or-1 rule restated |
| 3 bootstrap inverted | Fixed: the bootstrap was draft 1's test, the null its fix |
| 4 money-pass count | The tool's rule named; the positive verdicts under other words listed; 0-trial measurements named |
| 5 family A size | Six, after moving L084 to F and L099 to C, and adding L083 |
| 6 unplaced lessons | All 29 now placed (L073, L074, L075, L078, L083, L089, L100 added; L092 moved to C) |
| 7 C after seen_rounds | Rewritten: five cases came after it |
| 8 "withdrawn", "lab rules" | STATUS.md's own word "remplacé"; only L088 was a lab tool convention |
| 9 R543 | Its verdict held; the first write-up was the error |
| 10 rung c | Both meanings named; the data is not held; no ranking claimed without the row |
| 11 rule status | CLAUDE.md approach item 2 does carry it (the critic read before that edit); the line names the change |
| 12 misquote | The dossier's own words, with path:line |
| 13 December dates | The disagreement between the sources written out |
| 14 wording | "an idea with a payer", quoted |
| 15 owner messages | The others named, with their lessons |
| 16 two patterns | Added as their own section |
| 17 hooks | Conditional on core.hooksPath per container, said |
