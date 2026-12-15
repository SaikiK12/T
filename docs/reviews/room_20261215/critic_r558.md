# Critic on R558 (nq_absorb_v1) before the freeze

A Haiku critic read `experiments/nq_absorb_v1/PREREG.md`, `scripts/run_nq_absorb.py` and its tests on 2026-12-15,
before the freeze. It wrote nothing under the repo; it ran the tests, the data hash, `--count-only` and a
feature-only scratch check (candidate counts and quote gaps, no returns). Its report, condensed, then what I did.

## The report (condensed)
- **Verified:** the fee arithmetic (0.603 and 0.2236 points); the spread is inside the touch and not counted twice; no
  look-ahead at entry (next_s + 2 s); the profile uses trades before the trigger second; the Bonferroni t 2.24; the
  reel-size rejection range 0.48-0.71 under a zero effect; the counts match the PREREG table; the data hash matches.
- **Blocking:**
  1. The band rule was ambiguous ("4 of the 6" against "the other five are the band"), and the code counted the
     primary, which always votes yes when it passes.
  2. Costs were not reported at 1x/2x/3x (CLAUDE.md step 4), and the MNQ spread assumption had no sensitivity.
  3. The fee and contract rows had no URL or quote; whether clearing and NFA fees are included was not checked.
  4. The refill test was worded as if it observed icebergs; tbbo's one snapshot per trade (median 1 lot) cannot.
     The filter binds (181 events without it, 73 with it), so it is a proxy, not a vacuous test.
  5. The t gate assumes independent events; events cluster and short and long trades can overlap.
  6. The runner was not pinned: only the PREREG's hash was checked.
- **Notes:** 7 plateau nodes widen "at a key level" to about ±4 ticks; 8 the week-wide floor is not tradable live;
  9 no cap on the gap to the confirming second (largest gap 3 s in the data); 10 n differs by horizon; 11 a missing
  quote would make a cell NaN silently; 12 the gross needed for a pass is 1.7-2.1 bp, not 1.9-2.3; 13 F171's value
  and the key-level subset's figure (0.3-0.45); 14 "4.5 days" against "five days"; 15 the 1.96 bound labelled
  "upper 95%"; 16 the primary is the most permissive cell; 17 the hold-rule change after a count of 1 is disclosed
  and acceptable; 18 the FINDINGS should compare the yield with cash.
- **Verdict:** NOT READY (1-6).

## What I checked and did
1. Band: the votes now exclude the primary (`band_votes`), 3 of the other 5 must agree; PREREG worded the same; a test
   builds a table where counting the primary would give 3 and checks 2.
2. Costs: every cell is reported at MNQ 1x, 2x, 3x (spread paid and fee both multiplied) and NQ 1x; the decision is
   MNQ 1x. The 2x line is the sensitivity for an MNQ spread up to twice NQ's.
3. Pages: I re-read the IBKR commissions page in the browser and added its URL and quoted lines, and the URLs of the
   IBKR CME fee page, the two CME specs pages and the CME order qualifiers page. Neither IBKR page says whether
   clearing and NFA fees are inside; written as not checked, covered by 2x/3x.
4. The refill is now described as a proxy, with the critic's 181/73 count.
5. A sign-flip test on the mean gross (20,000 draws) is part of the pass, beside the t; the day-clustered SE and the
   number of overlapping short-long pairs are reported. The power was re-simulated with the sign-flip gate.
6. The runner's sha256 is in the PREREG's data table, and the runner refuses to run if its own hash differs.
7-15. Written in the PREREG (effective width, the live rung, MAX_GAP_S = 5 s with a test, n per horizon, missing
   quotes dropped with a test, the break-even range, F171's derivation and the subset figure, 4.5 trading days, the
   bound's wording). 16 is written. 18 goes in the FINDINGS.
- Mutation pass after the fixes: 12 new mutations of the new lines, all killed; 39 of 39 that still apply.

## The FINDINGS critic (after the run, first pass)
A second Haiku critic read `experiments/nq_absorb_v1/FINDINGS.md` against `results/summary.csv`, `events.csv` and
`run.log`. It confirmed every table row, the by-day table, the decision line (`run.log:111`), the hashes, the forecast
values and the Harvey arithmetic, and that WEAK follows from the frozen rule. NOT READY on six blocking items:
1. The day-clustered t I wrote (1.70) was the gross; the net is 1.50.
2. The sign-flip p (0.009) is one-sided and iid; the PREREG never says one-sided; a flip blocked by day gives p 0.25
   two-sided. "Would have passed" overstated the gate.
3. "Not the week's drift": the drift is estimated from the same five days; the residual's day-clustered t was missing.
4. The yield line lacked bp of capital and € a day, positive days and the worst day, and the currency of each figure.
5. The power ranges in "Next" overstated the low ends (0.81-0.99, 0.30-0.57, 0.52-0.85).
6. "With this runner and rule unchanged, decided at t ≥ 1.96" is a new rule: it needs its own PREREG and id.
Notes 7-18: the Bonferroni near-miss sentence; the trimmed mean (3.55 with 7 a tail, not 3.23); the spread claim had no
cited check; the round-number remark was post-hoc with n 2; the by-day script lived in the scratchpad; the side split is
a secondary cut; the reel's point estimate; leverage 27x in dollars without FX; "forward" Bayes floor was in-sample; the
30-trade horizon had no trades-per-minute number; "key level" is an HVN proxy; one positive band vote has n 12.

## What I checked and did (FINDINGS)
- Moved every post-run number into `experiments/nq_absorb_v1/post_run.py` (output `results/post_run.txt`), run once:
  day-clustered net t 1.51 (gross 1.70); exact day-blocked flip p 0.125 one-sided, 0.25 two-sided; drift residual
  +4.34 bp, iid t 2.48, day-clustered t 1.75; trimmed mean 3.55 (7 a tail); spread paid 0.25-1.875 points; 1,026
  trades a minute in RTH (30 trades in about 2 s); $ by day on one MNQ.
- Rewrote the verdict, the yield line (FX 1.15 assumed), the power ranges, the next step (a new PREREG and id), and
  labelled the side split and the diagnostics as post-hoc. Deleted the round-number remark. "Key level" now reads
  "volume-profile node (HVN proxy)" with an invalidator line. My own trimmed mean used 7 and 8 trades a tail; the
  critic's 3.55 is the symmetric rule.

## The FINDINGS critic, second pass
It verified every new number against `results/post_run.txt`, `summary.csv`, `events.csv` and `run.log`. NOT READY on
one blocking item: "Next" lowered the confirmation's bar to t ≥ 1.96, exactly the bar at which this week would have
passed, chosen after the result. Notes: −42% not −40%; 1.8 s not 2 s; 0.86 not 0.85; two overclaims ("the pattern a
single regime makes", "no test can tell"); name the id; the script's path; the basis of −2.6%; cite cash; cite the
Databento quotes.

## What I did (second pass)
- Kept t ≥ 2.24 for the confirmation and recomputed its power at that bar (four weeks 0.73-0.98 at the in-sample effect,
  0.21-0.45 at half; eight weeks 0.96-1.00 and 0.41-0.79), so eight weeks is the purchase that can decide. The NQ1 row
  and F174 (not yet committed) say the same.
- Saved the free quotes in `results/quotes_20261215.txt`; applied every note.
