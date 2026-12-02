# Critic report, R539 (gex_close_v1)

Checked: every FINDINGS number against run.log, report.json and post_run_slices.log; recomputed the slopes, correlations and rule means from results/days.csv; checked the SqueezeMetrics file against ES; recounted negative-GEX days. Scratch in the session scratchpad only.

## What holds
- Every FINDINGS table value matches the logs. The verdicts follow the frozen rule: T1 NULL (post neg t 0.61 against 2.0), T2 FAIL (1 bp t -0.50 against 2.8; halves -5.5 and +0.8), T1m UNDECIDED (upper 0.222 above 0.160; lower -0.088 below it). T1m is also UNDECIDED against the 2011-19 baseline (rho 0.024).
- Look-ahead is clean. gex_prev takes the previous SqueezeMetrics row strictly before d (`scripts/run_gex_close.py:45-48, 58-60`). x uses close15 of d and close16 of the previous ES row (`run_gex_close.py:56`), so no 16:00 price of d enters. SM price matches ES 16:00 on the same date (daily-return correlation 0.996; lag plus or minus one, about -0.11), so the row dates are right. `days()` and `trades()` shift the same ES frame, so their rows agree. No scored day uses a holiday as its previous ES row.
- "2020" in the replication is 25 days from 2020-02-25 to 2020-04-06 (17 in March), not all of 2020. The window ends 2020-05-29. The five post-window 2020 negative days fall in Sep-Nov. Dropping the largest-|x| crash day (2020-03-12) leaves slope 24.9, t 3.03, so the result is not one day.

## Findings
1. **FINDINGS:1** "does split the S&P 500 close as Baltussen found, but only in the 2020 crash." The body says the split is t 2.5 with the crash and t 0.35 without it. Fix: "the replication flag is met only through 25 crash days, Feb-Apr 2020." Class: overclaim. Toward a cleaner story: yes.
2. **FINDINGS:59-60** "the split is NULL ... the close did not continue the day (slope -2.3)." The post-window negative-day slope is **+2.93** (t 0.61). The 2022 slope (-2.34, t -0.57) is a null, not a reversal. "The rule loses money at every cost" is measured on the whole post window (line 33), not on 2022. Fix: "no significant continuation (+2.9, t 0.6); 2022 -2.3, t -0.6." Class: overclaim. Yes.
3. **FINDINGS:36-38** "2022 ... drives it" is given as the best year. `report.json:195-197` has best_year 2025, share -0.47 (2025 is +173.7 bp in a negative total). 2022 is the worst year, and the FINDINGS does not say so. Fix: report the field as computed, and say the total is negative. Class: wrong label. Yes.
4. **FINDINGS:54** "the lab's first reproduction of any GEX effect." The replication window lies inside Baltussen's sample and uses the same GEX source (`research/intake/idea_wave8_20261112.md:56-63`). It is a re-analysis whose t 2.50 depends on the crash. Fix: drop "first reproduction". Class: overclaim. Yes.
5. **FINDINGS:23 against PREREG:48.** The PREREG counts were 180 and 167 negative days; the run scored 165 and 159. The 23 missing days are negative-GEX days where the ES bar or instrument check fails (roll-adjacent days, plus 2020-03-18 and 2022-03-14). The FINDINGS does not say this. The 2022 figures also differ: 97 scored (FINDINGS:59) against 104 raw, which the dossier uses for "41%" (gex.md:93). Fix: state the drop, its cause and both denominators. Class: omission. Direction: neutral.
6. **FINDINGS:52-53** "about 7 times more." This is a ratio of two point estimates. Using each slope's own standard error, the difference is about t 2.0 (approximate). Fix: say "about 7 times, difference t about 2". Class: wording.
7. **FINDINGS:65-66** "That fits the feedback algebra of R538: kappa only approaches 1 in extreme states." R538 does not state this. Its FINDINGS reports a median effect of 9-12%, which means kappa of about 0.1. Class: unsourced derivation, written as a finding.
8. **FINDINGS:64** "works in a crash and not otherwise." "Works" is a status word beyond the decided verdicts. Fix: "a 25-day Feb-Apr 2020 association." Class: status word.
9. **PREREG:38** "It is published after each close, so it is known by 15:00 on d." `docs/provenance/squeezemetrics.json` says the publication time "is not stated." The look-ahead risk is small but unsourced. Fix: label it an assumption. Class: unsourced.
10. **Calendar (minor, code).** When ES lacks a row that SM has (2014-06-12/13, 09-23/25, 12-31), x spans two or three sessions while neg uses the last SM row. Affected scored days: 2014-09-26 and 2015-01-02, neither negative. Fix: align both on one calendar. Class: code bug, minor.
11. **gex.md:36.** "Deribit's option market makers say ... ✓". The source is private correspondence, which cannot be checked on a downloaded text, yet gex.md:4 says the ✓ marks are checks on downloaded texts. Class: unsourced.
12. **gex.md:88.** "every lab test so far read the wrong venue for the hedge." The one source is a private remark about Deribit's own makers. It does not cover the CME tests (R528, R539) or equity hedging. Fix: scope it to the crypto tests and cite the remark. Class: overclaim. Yes.
13. **gex.md:89-90.** "by about x2 too large at large hedges." No source. Class: unsourced.
14. **gex.md:70 (rung d).** "climbed (R539): reproduced in 2011-2020." The same row says "only through 2020." Fix: "replication flag met, through 2020 crash days only." Class: status word. Yes.
15. **gex.md:97-98 (section 6, "Retained").** "GEX looks like a crash amplifier, not a daily regime." This is a hypothesis from one 25-day episode, filed as retained. Class: overclaim.
16. **gex.md:95.** The M308 claim is supported by `docs/reviews/room_20261202/audit_gex_choices.md:74-75`. Cite it there. Class: sourcing, minor.

The 62-day post-window slice (FINDINGS:61-62) is labelled post-hoc and is fine.

## Overall verdict
The numbers and the frozen verdicts are right (T1 NULL, T2 FAIL, T1m UNDECIDED). The narrative is cleaner than the data: "reproduced", "first reproduction", "after publication the split is NULL, the close does not continue" and "crash amplifier" each overstate a 25-day crash association and a null. Fix findings 1-4 and 14-15 before the dossier's "climbed" status stands.
