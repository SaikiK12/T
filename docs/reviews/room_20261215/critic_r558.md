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
