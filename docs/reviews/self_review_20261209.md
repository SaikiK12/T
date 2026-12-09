# Self-review 6, 2026-12-09: fifteen decided rounds, no money pass, and most of the yield was in finding my own artefacts

- **Previous:** `self_review_20261130.md` (self-review 5). It was due after ten cycles and came after about 29: the
  lessons run from L073 to L101.
- **The numbers come first.**
  - Rounds and verdicts: each lane's `FINDINGS.md` verdict line. The registry still says PENDING for all of them: the
    stale labels the board lists.
  - Forecasts: `scripts/score_forecasts.py`, run 2026-12-09 08:47 UTC.
  - Lessons: `docs/LESSONS.md`. The owner's words: `docs/OWNER_LEDGER.md`.

## Numbers
| Measure | Value | Source |
|---|---|---|
| Rounds registered 11-30 to 12-07 and decided | 15 (R532-R545, R547); R546 waits for R514's read | each `experiments/<lane>/FINDINGS.md` |
| Money passes among them | 0. One DATA_PASS (R536, a lenient data rule with no test statistic, `locked_carry_alts_v1/FINDINGS.md`) | same |
| Verdicts that were the lab's own artefacts | R544 INCOMPLETE and R545 ARTIFACT (candle-open, L088); R543 FRAGILE (fat-tailed misses, L087) | same |
| Forecast ledger | 73 forecasts, 51 resolved. Brier 0.185, now better than both base-rate references (0.215 in-sample hit rate, 0.224 leave-one-out); at self-review 5 it was worse than both (0.153 against 0.142 and 0.122, n 14) | `score_forecasts.py` |
| Calibration by bin | p 0-0.3: mean 0.12, hit 0.16 (n 25); 0.3-0.6: 0.46 and 0.40 (n 15); 0.6-1.0: 0.73 and 0.55 (n 11) | same |
| Lessons | 29 (L073-L101) | `docs/LESSONS.md` |
| Owner corrections in the period | 6 that became rules or lessons: 12-01 "proof the next step is logical" (L074), 12-01 quants (L075), 12-02 "not precise or ambitious on each method" (rule 16, L080), 12-03 "the yield per day" (L090), 12-07 "is each action the best way" (L091), 12-08 "you must watch the reels" (L097) | `docs/OWNER_LEDGER.md` |

## Where the lessons cluster (my grouping, from the titles and their "what I do differently")
| Family | Lessons | The way of thinking behind it |
|---|---|---|
| **A. I wrote the mechanism from my model of it, not from its primary record** | L077 (the venue's page or share was the cheap look), L084 (held data had changed), L088 (candle opens are the previous close), L097 (a reel's caption, not the video), L098 (a thin pair's close is at the bid), L099 (M508 quoted for what it does not say), L101 (the PT's payoff is the YT's code) | Once I can state a mechanism, I treat it as known. I then build on the statement, and the record that would correct it is read late or by a critic. |
| **B. Power and size judged on a test I imagined, not on the decision as written** | L079, L081, L086, L087, L101 | I size the effect and the noise in my head, then write a decision that differs from the one I sized. |
| **C. The lab's own record unread** | L076, L080, L082, L085, L086 | Memory after a compression feels complete. Fewer since `seen_rounds.py --pages` (12-01), but not gone. L099 is a misquote. This review's own first draft called the December decision table unwritten, although it has existed since 11-25. |
| **D. The owner's unit** | L090, L098 | I compared verdicts and t-stats, while the owner compares euros a day. Now a habit ("The yield first"). |
| **E. Guards and other agents** | L094, L095, L096 | Guards I trusted had never run. Now in hooks (`core.hooksPath`). |
| **F. A premise taken for granted** | L091, L092, L093 | The ten-minute check of the premise came after the route was chosen. |

## What went wrong
1. **Family A is the main one: seven lessons in nine days.** Each instance got its own rule: L077 venue pages,
   L088 data fields, L101 contract code. Three rules for one habit is the sign rule 11 names: "when a mistake recurs,
   change the way of thinking that produced it rather than adding a check."
2. **Family B came back on the newest round.** R549's first draft sized power on a gate it did not write. Its first
   fix, a cluster bootstrap, had size 0.41 at the bar.
3. **No money moved in nine days.** The yield of the period was negative knowledge: three artefacts found in the
   lab's own rules (L087, L088, L101), and the R513 maker saving withdrawn. That protects money. It does not make
   any.
4. **Infrastructure took the whole of 12-08:** the audit, CI, the Gemini sync and the brief. Each was asked for or
   needed. But the binding constraint named in the 12-09 choice was an idea with a measured rent, and none of that
   day's work moved it.

## What a better researcher would have done
- **Read the YT contract on 12-08, at rung a,** when the dossier first wrote "PT redeems to the accounting asset".
  Pendle's page says it, and the code says how. Two drafts and a critic would have been one draft.
- **Choose rung c before rung a+b.** The binding unknown of the Pendle question is the issuer failure rate. A book of
  40-100 issuers cannot estimate it, which is what the power table now shows. DefiLlama's stablecoin series cover
  hundreds of issuers. That rung should have been ranked first in `choice_20261209.md`; it was not on the table.
  - R549 still runs: it is the first replay of the agent's own paper filter through the failures.
  - Rung c is read only after R549's run, because it shares R549's outcomes.

## The change in how I think (rule 11; it replaces checks with one habit)
- **A mechanism is written by copying its primary record, with path:line, before any formula uses it.** The record
  depends on the mechanism:
  - for a venue rule, the venue's rule page;
  - for an on-chain payoff, the contract's source;
  - for a data field, the venue's raw records;
  - for a claim of the lab, the page it cites;
  - for a reel, the video.

  Until it is copied, the approach page labels the mechanism "assumed". This makes approach item 2 the home of
  L077, L088 and L101, and the separate mentions shrink to their examples.
- **The power simulation imports the runner's own decision function.** R549's `power_sim.py` calls
  `run_pendle_pt.decide` and `null_draws`. A power table for a decision that is not the one written does not count.

## Unasked work worth more than the plan
- **Rung c of Pendle, right after R549:** the failure rate of yield-bearing dollar stablecoins per issuer-year, from
  DefiLlama's series. It is the number that moves the Pendle verdict, and it serves any future credit-like carry
  (LST, RWA vaults, the lab's own venue-failure stress, Thorp's jump term).
- **The December reads are the only money decision before 2027.**
  - R523 reads on 12-13, R527 on 12-15, R510/R512 on 12-20 and R521 on 12-22.
  - The backup runner exists (P0-6), and so does the decision table per read (`december_decision_20261125.md:36-37`
    for R523 and R527, with its 12-03b addendum). My first draft of this item said the table was not written: I
    wrote it from memory, which is family C, inside the review that names it.
  - What is owed before 12-13 is a re-read of that table against the lanes' frozen rules, not a new page.
