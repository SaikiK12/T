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

## R559 (nq_absorb_conf_v1): the PREREG critic, before the freeze (2026-12-16)
A Haiku critic read the draft PREREG, the wrapper `scripts/run_nq_absorb_weeks.py`, its tests, R558's runner, PREREG
and FINDINGS. It ran the tests with the system Python and a synthetic null in the scratchpad, and opened no data.
Verdict: **NOT READY**, seven blocking items (condensed):
1. The pinned rows did not parse: the first cell held the path plus a description, so `pinned()` never found the
   runner or the wrapper, and the full run would have refused before any statistic.
2. Under pandas 3.0.5 (system Python), ISO strings with six fractional digits parse to microseconds and one test
   failed; the PREREG's "16 tests, OK" was stale.
3. The 10-26 drop was not the written rule: the quoted total of ten weeks (43.97 $) is within 47.22 $; 49.59 $
   counts a billed cut stream plus a re-buy. Write the branches; the sample covers January-September only.
4. Weekly regimes inflate the day-level gates (its synthetic null: t AND day flip 1.4% without a weekly shock, 6.8%
   and 8.5% with 3 and 6 bp; validation 2.9% and 9.7%). Add an exact week-level flip; state the validation's real
   false-positive rate.
5. "The gate cannot return PROMISING from one strong week" was not true of the code.
6. The by-week and by-day tables and the best-week share were promised but not produced.
7. The placeholders (counts, power, forecast, mutation line, wrapper hash, this line) had to be filled, with α from
   the simulated false-positive rate.

Notes: the warm-up removes Monday 00:00-12:00; the tie order was undefined; it is one split, not a walk-forward; the
flip is Monte Carlo; "about 16 a day" against "about 14"; check the TBBO page; pin the test file; empty segments
after `prep` would raise; a NaN t reads NULL.

## What I checked and did (R559)
- Item 1: confirmed by reading `pinned()`. The table now has bare paths in the first cell, a row for the tests, and
  a test (`RealPrereg`) asserts every needed file is pinned in the real PREREG.
- Item 2: the lab's `.venv` has pandas 2.2.3, where the 20 tests passed, and Databento's CSV carries nine fractional
  digits (R558's seen week, `2026-11-30T00:00:00.026691375Z`), so the real run was not exposed. Still: fixtures now
  use nine digits, the wrapper refuses timestamps outside 1.7e18-2.0e18 ns (tested), and the PREREG records pandas.
- Item 3: right. The PREREG now gives the three billing branches. Nine weeks is a spending decision that stays under
  the owner's cap in every branch, taken before any return; the coverage reads January-September.
- Item 4: my own null check before the fix (2,000 draws, no weekly shock) gave the t AND day flip at 0.0135-0.0145, as
  the critic found. With a weekly shock it rises. Added gate 4, an exact sign flip of the nine weekly sums at ≤ 0.05
  (at 0.0125 its power would be too low with nine weeks). Simulated through the wrapper's own `decide`: at zero effect
  0.008 / 0.022 / 0.058 for a weekly shock of 0 / 2 / 4 bp (the day gates alone: 0.008 / 0.022 / 0.082). The PREREG
  states this α range and uses it in the forecast; the validation's rate (0.037-0.102) is stated, and VALIDATES never
  upgrades the confirmation.
- Item 5: the sentence is replaced; the week flip makes one strong week unlikely to pass (a test: one week of +20 bp
  and eight mixed weeks give p > 0.3), and the gate's numbers without the best week are printed.
- Item 6: `breakdown()` writes `results/by_week.csv` and `results/by_day.csv` and prints the best week's and best
  day's shares, the weeks with a positive mean, and n, net and day t without the best week (hand-computed test).
- Item 7: filled (counts from `--count-only`, power and α from simulations through the wrapper's code, forecasts).
- Notes: empty segments after `prep` are dropped (tested); the tie order is written; the optimisation is called a
  split; the flip is called Monte Carlo; the TBBO page was read in the browser (2026-12-16) and agrees with the
  runner's side convention; the test file is pinned; a NaN t reading NULL is stated.

## R559, second critic pass (before the freeze)
The critic re-checked the files. It ran the 28 + 29 tests, matched every hash and every quoted price against the
manifest, and ran an end-to-end smoke of `main()` on synthetic data in the scratchpad. **Its verdict: the code is
sound**, but NOT READY on five text-and-record items:
1. the owner's yes was not in the ledger;
2. "fixed before any data was fetched" misstated the order of the purchases;
3. the false-positive claim "0.8-5.8%, not the nominal 1.25%" was wrong in direction at zero shock;
4. the mutation counts and two earlier simulation runs were not saved;
5. the validation's α of "0.05" matched no simulated cell.

Its notes:
- the fee is 0.23 bp at 26,268;
- "cannot reach 0.0125 with useful power" was not simulated;
- the p > 0.3 test is a special case;
- `day_se` gives a tiny SE for a constant net;
- record the power seed.

## What I did (R559, second pass)
1. Refreshed `docs/OWNER_LEDGER.md`: "Vasy mais essaye d'optimiser" is the entry of 2026-12-16 08:16 UTC, and the
   PREREG cites it.
2. The PREREG now gives the real order, from file times and the manifest: quotes 08:19:42; the fetch script naming
   the ten weeks, 08:20:21; purchases 08:21:12-08:23:54; the cut of 10-26 about 08:24; nine weeks chosen after it.
   The quotes in `results/` are a later copy.
3. False positives at zero effect, with no weekly shock: 0.8% (600 draws, SE 0.4 points) and 1.35-1.45% (2,000
   draws, SE 0.25 points). Both are stated as "about nominal", with the range up to 5.8% as simulated in one Gaussian
   model.
4. `results/design_checks.txt` holds the outputs and scripts of the 400-draw run, the 2,000-draw null check and the
   mutation pass, with the three later kills.
5. The validation's α is now 0.053 (at a 2 bp weekly shock), so F176 stays 0.09; at the mean of the three cells it
   would be 0.10. The F176 note in `registry/forecasts.csv` says so.

Notes, all applied:
- the fee reads 0.22-0.23 bp;
- the 0.0125 power claim is replaced by what was simulated;
- the special case is named;
- the `day_se` artefact is in the blind zones;
- the seed line heads `results/power_sim.txt`.

## R559 FINDINGS critic (after the run, 2026-12-16)
A Haiku critic read `experiments/nq_absorb_conf_v1/FINDINGS.md` against `summary.csv`, `run.log`, `by_week.csv`,
`by_day.csv`, `post_run.txt`, the PREREG, the wrapper and R558's summary. It wrote nothing under the repo.
- **Verdicts:** correct. NULL follows from net ≤ 0, and FAILS is "not VALIDATES" (wrapper line 309).
- **Numbers:** about 190 checked, about 183 matched at the page's precision. Hashes, the optimisation choice, the
  weekly and horizon tables, the band, the baseline and the yield arithmetic all check.
- **Blocking (4):**
  1. "The fade does not exist… at any of the six cells, on either side": three band cells are positive, and the
     primary's 95% interval reaches +0.24 bp.
  2. "No execution route (maker…) can lift" the gross: its 95% upper bound (+0.71) is above the 1x cost (0.47), and
     the PREREG lists the maker route as untested.
  3. The post-hoc lead was quoted by its passing week flip (0.029) only. Its day t (1.39) and day flip (0.085) fail.
  4. The purchase cost "330 $ at 5.9 $ a week" used the October-November quotes. The nine weeks cost 4.26 $ each,
     and 55 weeks exceed the 32 unused eligible 2026 weeks.
- **Minor (17):**
  - −0.6949 rounds to −0.69, not −0.70.
  - The band range is +0.3 to +1.0.
  - "gone" should be "not reproduced".
  - The baseline covers one contract only.
  - The percentile look-ahead's sign is unknown.
  - R558's 12-04 had both sides winning.
  - The worst day's date and dollars were not in a file.
  - The fee's price basis was not stated.
  - The 110% margin factor was not stated.
  - 9-10 trades a week, not 9.
  - The selected effect is inflated.
  - FAILS was undefined.
  - All four gates should be listed.
  - Missing invalidators: the side convention, power (a minimum detectable net of about 1.06 bp), the Monday warm-up
    and the cost model.
  - "Pushed" was unchecked.
  - The 0% claim had no source.

## What I did (R559 FINDINGS)
- **All four blocking items are fixed on the page:**
  - the primary's 95% interval is stated, and "no cell passes the frozen gate" replaces "does not exist";
  - the maker route is "not excluded by this sample, untested", with its net at the estimate (−0.44) and at the upper
    bound (+0.49);
  - the lead gets all four gate values;
  - the purchase reads about 240 $ at 4.26 $ a week, and more than the unused 2026 weeks.
- **All minor items are applied.**
  - `post_run.py` now prints the worst and best days with their dates, $ per day, and the fee's basis (0.219 bp at
    each trade's price, mean 27,770; spread 0.255 bp; total 0.473). The page cites these lines.
  - The base rate is cited from `scripts/base_rates.py` (micro 1 of 8, 2026-12-16) and the 0% from CLAUDE.md step 4.
  - "Pushed" was checked: d45503c78 is on `origin/claude/yo-9a1k5w`.
- **The same corrections went to STATUS, the NQ1 register row, REELS_TRANSCRIPT and L118:**
  - −0.69;
  - the taker cell closed, the maker route open.
