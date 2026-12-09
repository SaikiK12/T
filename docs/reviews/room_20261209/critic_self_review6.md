# Critic of self-review 6 (Haiku room, 2026-12-09), with my verification

The critic read `docs/reviews/self_review_20261209.md` (first version) and the files it cites. It reported two scope
breaches, which I record here:
- it ran `ls` on `data/defillama/reserved`, listing the name only; the command was then denied;
- it started a recursive grep under `data/` and stopped it.

It read no reserved contents. The rest of its reading was FINDINGS, PREREG, the draft, the registry, the ledger and
the lessons. Its prompt forbade both acts; the next room prompt repeats the ban on `ls` as well as reads.

## Verified correct by the critic
73 forecasts, 51 resolved, 1 void, 21 pending; Brier 0.185 and the bin table; the 29 lessons; the six owner-quote
links; 15 decided rounds (R532-R545, R547); R543 FRAGILE, R544 INCOMPLETE and R545 ARTIFACT; `power_sim.py` calling
`rp.decide` and `rp.null_draws`; the backup December runner.

## Its findings (condensed, its words) and my verification
| # | Finding | Verified | Applied |
|---|---|---|---|
| 1 | "Brier now better than the references" overclaims: my Brier rose 0.153 to 0.185; the references rose because the hit rate rose to 0.314 | Yes | Rewritten |
| 2 | F106 (R544-stale-gt-0.2, p 0.00, happened) adds about 0.02; Brier 0.169 without it; L088's rule "No forecast is written at 0 or 1"; the high bin is overconfident by 0.18 | Yes | Named |
| 3 | The bootstrap was draft 1's test, not a fix (DRAFT.md: "Draft 1's cluster bootstrap could not control size") | Yes | Fixed |
| 4 | "0 money passes" holds only by `base_rates.py:33`; PICK_PAYS and SELECTION_ADDS (R541) and CLEARS_CASH and CLEARS_ZERO (R542) unmentioned; 0-trial measurements counted as decided | Yes (R541 is carry_reselect_v1, R542 pick_costs_v1) | Listed |
| 5 | Family A inflated: L084 is held-data drift, L097 a tool choice, L099 a misquote | Partly: L084 and L099 moved; L097 kept (the video is the reel's primary record) | Six in A |
| 6 | Seven lessons unplaced (L073, L074, L075, L078, L083, L089, L100); L092 belongs in C | Yes | All placed |
| 7 | "Fewer since seen_rounds" is wrong: L082, L085, L086, L092, L098 came after | Yes | Rewritten |
| 8 | "Withdrawn" is not the repo's word (STATUS.md:181 "remplacé"); L087 and L101 are not lab rules | Yes | Fixed |
| 9 | R543's FRAGILE is a valid verdict; the artefact was its first write-up | Yes | Fixed |
| 10 | "Rung c" has two meanings in the dossier; DefiLlama stablecoins are not held; "ranked first" has no P×V/C row | Yes | Fixed |
| 11 | The rule change is written as adopted, but grep finds no "primary record" in CLAUDE.md | No: CLAUDE.md approach item 2 carries it; the critic read before that edit | Line names the change |
| 12 | "PT redeems to the accounting asset" in quotes is not in the repo (`pendle_pt.md:8` says "PT can be redeemed at 1:1 for the accounting asset") | Yes | Quoted exactly |
| 13 | December dates conflict between sources for R512 | Yes | Written out |
| 14 | The choice file says "an idea with a payer", not "a measured rent" | Yes | Quoted |
| 15 | Six owner messages is an unexplained selection | Yes | The others named |
| 16 | Two unmeasured patterns: the lean to a cleaner story (about ten lessons) and second-hand claims as entry point (eight) | Yes | Own section |
| 17 | Hooks hold only once core.hooksPath is set per container | Yes | Said |
