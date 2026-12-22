# Critic report: reading chain sections 6-8 and the 2026-12-03 addendum

Scope: `docs/archive/reading_chain_20261203.md` lines 75-173 (sections 6, 7, 8), the addendum at
`docs/archive/december_decision_20261125.md:167-185`, `scripts/stake_kelly.py`, `tests/test_stake_kelly.py`, the four
reader reports and the lab data named below. Written by the critic (Haiku room, 2026-12-03). Nothing else under the repo
was written. Line numbers are approximate where marked "~".

Prior lab coverage (`scripts/seen_rounds.py --pages`): Kan-Zhou appears in `docs/LESSONS.md` (3), `reading_chain_20261203.md`
(3), `december_decision_20261125.md` (1), `open_questions.md` (1). ADL and liquidation: `room_20261125/matrix_margin_liquidation.md`,
`room_20261126/hl_incidents.md`, `room_20261126b/scout_liquidation.md`, `reflection_20261126_tail.md`, several 12-03 readers.
Stake/Kelly with venue failure: `stake_dhl_20261123.md` (3 hits), `critic_chain_r541.md`, `STRATEGY_BOOK.md`. So the
ADL ranking table and the venue-failure framing are not new; the level choice and the Kan-Zhou scaling are.

## Findings

| # | path:line | quote | problem | fix | direction |
|---|---|---|---|---|---|
| 1 | `experiments/gap_breadth_v1/FINDINGS.md:31` (and `results/pair_daily_net_1x.csv`, my recompute) | FINDINGS: "kraken+hyperliquid \| R508 \| PASS \| +22.0" (1x, NW t 7.05, from 2025-12) | The same pair's in-sample level at 1x over its 304 days is 22.0%/yr (my mean 21.96%). Section 8's table uses only 7.5% (Oct-Nov, R535) and 6.0%, and omits this row. Monthly levels fell from 47% (Jan) to 12-19% (Jul-Sep), so decay is real, but the choice of level is never argued in the page. At 22% the model gives stake 1.00 and gain +22.9%/yr (rec 0). The "venue failure binds" verdict is conditional on the level picked. | Show the 22% row and the monthly series; say why the forward level is the Oct-Nov 7.5% (a 2-month window, t 2.44 per STRATEGY_BOOK line 54) and what the range of plausible forward levels is. | cleaner-story |
| 2 | `reading_chain_20261203.md:148-162` (section 8 table); `december_decision_20261125.md:176-178` | "Real costs are 2-3x the 1x assumption, so the measured autumn level sits near the bar, not above it." | The bar is "5.55% at real cost", but the table uses the 1x-cost level (7.5%) and the addendum compares the 3x row (3.5%, below the bar). The 2x row is absent. The "2-3x" claim comes from thin Gate legs (section 6, R498, 141.8 bp a pair), not from this pair: `STRATEGY_BOOK.md:52` gives measured Kraken 5 bp and HL 4,5 bp taker against a 7 bp 1x assumption. For this pair real cost may lie between 1x and 2x. The verdict "near the bar" is therefore not measured. | State which cost is "real" for Kraken+HL with its source; add the 2x row (R535 at 2x from its own file); drop the 2-3x generalisation or limit it to Gate legs. | cleaner-story (the bar's cost is unresolved; the page reads as settled) |
| 3 | `december_decision_20261125.md:180-181` | "The stake needs the pass's net at measured costs ... against 5.55% (4.23% with recovery)." | Section 6 step 4 says the edge to stake is 0.35-0.50 of the in-sample level (`reading_chain_20261203.md:91-92`). The addendum compares a raw pass net with the bar, with no haircut. The Kraken+HL pair was chosen in-sample (R508), so a pass only escapes selection if it is a forward window of this pair. If the pass is in-sample, the bar on the raw number is 5.55/0.556 = 10.0% (NW shrink) or 5.55/0.372 = 14.9% (iid shrink). | State whether R523/R527/R510 are forward windows of this pair (out of sample for the selection). If not, apply s to the pass before comparing. | cleaner-story (the bar looks lower than it is) |
| 4 | `reading_chain_20261203.md:91-92` | "The rule-choice haircut is measured at 0.37-0.56 on this window, not assumed at 0.5" | The ratio comes from four decisions with no interval; the page itself says decision by decision it was 0.00, 0.38, 0.52 and 1.86 (`carry_reselect_v1/FINDINGS.md`, "Realized shrink s"). "Measured" overstates a four-point estimate whose spread covers 0 to 1.9. The transfer of this ratio from R275's books to the design-gap pairs is labelled assumed in section 6 (line 93) but the 0.37-0.56 range is then used for the pair in section 8. | Write "four decisions, no interval; decision ratios 0.00-1.86" beside the range; state the transfer as an assumption wherever s is used. | cleaner-story |
| 5 | `reading_chain_20261203.md:164` | "The Kan-Zhou factor does not bind (c* × the plug-in fraction stays above 1 at level errors up to 5 points)" | The test is the wrong one: the relevant comparison is c* × plug-in against phi* (0.79 or 0.26), not against 1. My recompute (plug-in 27.1 at 7.5%, 18.5 at 6%): the factor binds only at a level error of about 27 points, not 5. The conclusion holds, but for a different reason than stated. Also the final stake is `min(phi*, c*·plug-in)` (`stake_kelly.py:137-138`), an ad hoc cap, not the joint optimum of growth with estimation error and jumps. | Replace "above 1" with the binding threshold (about 27 points) and say the min is a heuristic. | neutral (correct verdict, wrong stated reason) |
| 6 | `reading_chain_20261203.md:78` and `:149-151` | "with a simulation test that it maximises expected growth"; "log growth is linear in the true level" | `tests/test_stake_kelly.py:66-74` maximises the quadratic approximation `c*(L*mhat-r)/S*mu - 0.5*(...)^2*S`, not exact log growth. It checks algebra of c*, not optimality under log utility. Linearity in the level holds only in that quadratic/Gaussian small-return approximation; the exact E[log(1+phi R)] is not linear in m. | Say "maximises the quadratic growth approximation"; state the approximation in section 8 and in `kz_scale`'s docstring. | cleaner-story |
| 7 | `reading_chain_20261203.md:132` (step 3) and `:165` ("The venue failure binds") | "the jump is the losing leg's liquidation and the venue's failure, not ADL" | `stake_kelly.py` models only closure hazard (lines 52-72). Liquidation of the losing leg is not in any number. At L = 1.5 the reader's scenario (i) needs an adverse move of about 1/L minus the maintenance rate (tier tables not gathered; `reader_squeeze_adl.md:100`). "The venue failure binds" therefore means "the closure hazard binds in a model without liquidation". | Label the verdict "closure-only model"; list liquidation as unmodelled with its needed inputs. | cleaner-story |
| 8 | `stake_kelly.py:56-57`; `reading_chain_20261203.md:158-162` (section 8 table) | "Recovery given closure: about 47% where known (6 of 16 closures paid nothing, 5 in full, 5 in part)." | 47% follows only if partial recoveries average 50% (my check: (5 + 5*0.5)/16 = 46.9%). With partial averaging 0% the figure is 31%, at 100% it is 63%. Break-even at rec 31% is 4.68% (vs 5.55 at rec 0 and 4.23 at 47%). The sample is exchange closures, which may not match a stuck deposit at an exchange that stays open; Hyperliquid (on-chain) is not in it. | State the partial-recovery assumption and show the 31-63% range in the break-even line. | cleaner-story |
| 9 | `stake_kelly.py:59-60, 64-65, 68-72` | "Coins traded here are rough counts on 2026-11-24" (`:55`); Kraken = 350 coins | Kraken's hazard (2.85%/yr) comes from extrapolating a Cox hazard ratio 0.995 per coin from a median 16-coin exchange to 350 coins (exponent 334), with a coin count that has no source. At 100 coins Kraken's rate is 9.98%/yr and the break-even becomes 7.92% (rec 0) or 5.49% (rec 47); the 6.0% row then has stake 0. Hyperliquid's 5.53% rests on the same extrapolation with a crypto-only factor. The break-even 5.55% is quoted to two decimals as a bar. | Give the bar as a range (3.7-8.3% at rec 0 across the variants I ran: page inputs; Kraken 100 or 200 coins; base hazard doubled; Hyperliquid at 0) and source the coin counts. | cleaner-story |
| 10 | `stake_kelly.py:70-72`; `reading_chain` section 8 `:150-151` | "Hyperliquid ... is given the crypto-only rate of a 200-coin venue" | An assumption presented in the code comment, not in the page. It sets the Hyperliquid rate (5.53%, the larger term in the break-even) and the claim "the venue failure binds". | Move into section 8 as an explicit assumption with its effect (HL rate 0: break-even 3.70%). | cleaner-story |
| 11 | `reading_chain_20261203.md:91` vs `:94-96`; `december_decision_20261125.md:16-17` | "the December page's halved autumn level" (6.0%) | The December page says "about 1% a month at 1x, gross of the halving (cycles 7-8)" and "halved for Thorp, 6% a year at 1x". So 6.0% is half of an older 12%, not a halved R535 level. Placed next to R535's 7.5%, it reads as a second estimate of the same window. | Label 6.0% as "12% (cycles 7-8) halved by the lab's rule". | cleaner-story (mild) |
| 12 | `reading_chain_20261203.md:165` ("The venue failure binds.") and `:168` ("any haircut of 0.37-0.56 leaves the stake at 0") | "**The venue failure binds.**" | "Binds" holds only at the 7.5% and 6.0% levels and at leverage 1.5 with the venue split used. At 22% (finding 1) it does not bind (phi* = 1.00). The three-pair basket claim depends on the "dilute" argument and on the 6.67% in-sample level, not on a separate calculation. | Write "binds at 6-7.5% at 1x under the closure model"; give the level at which it stops binding. | cleaner-story |
| 13 | `december_decision_20261125.md:174-175` (addendum, approx.); `reading_chain_20261203.md:149-151` | "the optimal stake is zero whatever the pass's t" | True only if the posterior mean of the level is what enters (the quadratic model is linear in m). The "t" of a pass is not an input to `stake_kelly.py`, so the phrase suggests a test-statistic rule that the code does not implement. | Replace with "zero whenever the posterior mean net is below the bar". | cleaner-story (mild) |
| 14 | `reading_chain_20261203.md:82-88` (table); `stake_kelly.py:29` (`SHARES`) | "For Kraken + Hyperliquid ... at leverage 1.5" | The page does not say which venue shares were used. The module default `SHARES` (five venues, Hyperliquid 0.377) would give different stakes (at 7.5%, rec 0: 1.00, +2.5% instead of 0.79, +1.3%). My numbers use the 0.5/0.5 split from the task; the page's figures match that split. | State the split in the table caption. | neutral |
| 15 | `reading_chain_20261203.md:88-89` (table rows) and `:162` | "Stake (share of the money set aside)" 0.79 / 1.00 | The page gives a stake of 0.79 of investable money at 7.5%, rec 0, and 1.00 at rec 0.47, with no statement of the size the decision implies. At 0.79 one closure of Kraken (d = 0.5, rec 0) removes 39.5% of the money (log loss 4.2%/yr expected, against a variance term of 0.08%/yr, my arithmetic). The addendum's "€2,000 calibration stake" is never linked to these shares. No drawdown or owner-tolerance check exists. | Add the loss on one venue failure and the stake in euros for the owner's capital; state that no tolerance rule is applied. | harsher (missing caveat) |
| 16 | `reading_chain_20261203.md:150-155` (Thorp eq. 8.2 "smallest of the three here") | "is the smallest of the three here" | Verified in direction: variance term 0.08%/yr at phi = 0.79 against about 4.2%/yr log loss from closures. Neutral, verified. | None; keep. | neutral |
| 17 | `reading_chain_20261203.md:54` (Kan-Zhou row) | "For K books sized together the penalty is K/T against the combined Sharpe" | An extension, not Kan-Zhou. The reader's own report says the rank-one mean-error case was not verified (`reader_kan_zhou.md:112, 143`). It is stated as the paper's result in a table whose column reads "Source ... what I checked". | Label "my extension, unverified". | cleaner-story |
| 18 | `stake_kelly.py:75-80` and `:58-66`; `test_stake_kelly.py:61` | "(Kan-Zhou (2007, JFQA, eq. 42, its second term)" with `T, m, s = 3.0` | Eq. 42's first bracket (T-N-1)(T-N-4)/(T(T-2)) is negative at T = 3 (N = 1: (1)(-2)/3 = -0.67). The code uses only the second term silently, and the test uses T = 3 (years). The lab's T in years is outside the domain of the full formula. | Name the omitted bracket and the T domain (T > N+4 observations) in the docstring. | cleaner-story |
| 19 | `reading_chain_20261203.md:128` (section 7, t²/(t²+1)) and `reading_chain_20261203.md:88` (section 6, 1-1/t²); `docs/archive/SIZING_EVIDENCE.md:72-76` | section 7: "the lab's formula ... t²/(t²+1)"; section 6: "c = 1 − 1/t²" | Two different shrink formulas both called the lab's. At t = 3.08: 0.905 vs 0.895. At t = 1.89: 0.781 vs 0.720 (the 3x case, so it matters). `SIZING_EVIDENCE.md:76` itself gives 1−1/t̂² as the plug-in of c*. | Say which is used in which step and why. | neutral |
| 20 | `reading_chain_20261203.md:57` (fill row); `passive_kraken_v1/results/rows.parquet` | "the maker saving breaks even at a fill rate of 0.822. A shortfall of 3 points ... erases it" | The 0.822 is reproduced (0.8221, h = 6, thin = True, 12,376 orders). But `fill_cons` and `fill_opt` are identical in every statistic, so this file cannot test the touch-vs-queue question the paragraph cites. Side split: buy fill 0.880 (break-even 0.834), sell fill 0.824 (break-even 0.813), so the sell side has 1.1 points of margin, not 3. Day-clustered 95% CI of the pooled fill is 0.840-0.864 over 91 days (Aug 17-Nov 15 2026, Kraken only). | Report the side split and the two-fill-model identity; apply the Kraken rows to Gate or Hyperliquid only as a form, as section 6 already says. | cleaner-story |
| 21 | `reading_chain_20261203.md:57` | "each point costs at most 1.65 bp (the marginal misses are milder than the average miss)" | 1.647 bp per point is the two-point slope, not a bound. The "milder marginal misses" claim is not measured in the file. | Drop "at most"; write "about 1.6 bp per point on the two means". | neutral |
| 22 | `reading_chain_20261203.md:132` (ADL row) and `reader_squeeze_adl.md:120` | "$2.1bn liquidated in 12 minutes; 34,983 ADL executions" | The reader records an unresolved time conflict in the same paper (10:21 UTC vs 21:16-21:27 UTC) and its PDF table lists a second arXiv id (2602.15182) as unreadable. The page cites 2512.01112 "as the reader quotes it" but omits the conflict. | Add "time conflict in the source, unresolved". | cleaner-story (mild) |
| 23 | `reading_chain_20261203.md:54` (Kan-Zhou) and `:58` (MTZ) | Kan-Zhou eq. 42 "image-checked"; MTZ "errors in means cost 5.4, 22.5 and 56.8 times" | Consistent with the readers' reports (`reader_kan_zhou.md:52-56`; `reader_kelly_errors.md:98`). Not re-checked on the page image by me. | None beyond the caveat in "What I could not check". | neutral (not contradicted) |
| 24 | `reading_chain_20261203.md:58` (MTZ row) | "Half Kelly alone is no margin. The lab's rule ... is 0.25/s = 0.45-0.68 of true Kelly" | My arithmetic agrees (0.5/s = 0.89-1.35; 0.25/s = 0.45-0.68). But both depend on s from four decisions (finding 4) and on linearity of the Kelly fraction in the mean (quadratic model). The reader says the fractional-Kelly mapping holds only for lognormal assets (`reader_kelly_errors.md:53-55`). | Add "under the quadratic model and lognormal assets". | cleaner-story (mild) |
| 25 | `reading_chain_20261203.md:94-96` | "any haircut of 0.37-0.56 leaves the stake at 0 ... except at leverage 2 with 47% recovery and a haircut of 0.5 or more" | Not recomputed: the basket's in-sample level and the leverage-2 rows are not in the page's own table, and `BASES["3 forward pairs"]` uses the 1x drift 6.67% with s 1.99% (`stake_kelly.py:26`) while the Kraken+HL pair's s is 3.4%. The two scales are not comparable. | Give the basket row explicitly (drift, s, rows). | neutral (unchecked) |

## Recomputed numbers next to the page's

All with `scripts/stake_kelly.py` functions (`growth`, `best`, `break_even_lam`, `kz_scale`, `plug_in`), shares
{kraken 0.5, hyperliquid 0.5}, L = 1.5, `LAM_ADJUSTED` (kraken 2.849%, hyperliquid 5.527%), r = 4.13%, s from
`pair_daily_net_1x.csv` column kraken+hyperliquid (304 days, 2025-12-01 to 2026-09-30, daily SD x sqrt(365)).

| Quantity | Page | Recomputed (critic) |
|---|---|---|
| Daily SD, annualised | 3.4% | 3.42% (SD 0.001790 x sqrt 365) |
| Level 7.5%, rec 0: phi*, gain over cash at phi* | 0.79, +1.3 | 0.79, +1.33 |
| Level 7.5%, rec 0.47: phi*, gain | 1.00, +4.4 | 1.00, +4.41 |
| Level 6.0%, rec 0: phi*, gain | 0.26, +0.1 | 0.26, +0.09 |
| Level 6.0%, rec 0.47: phi*, gain | 1.00, +2.2 | 1.00, +2.16 |
| Level 3.5%: phi* | 0 | 0 (both recoveries) |
| Break-even level, rec 0 | 5.55% | 5.545% |
| Break-even level, rec 0.47 | 4.23% | 4.233% |
| Average adjusted closure rate (Kraken, HL) | 2.85%, 5.53% | 2.849%, 5.527% (mean 4.19%) |
| Plug-in fraction at 7.5% | (not given) | 27.1 |
| Kan-Zhou binding level error (vs phi*) | "up to 5 points" | about 27 points at 7.5% and at 6.0% |
| Level 22.0% (file's in-sample, same pair) | not in page | phi* 1.00; gain +22.9 (rec 0), +26.2 (rec 0.47) |
| Variance term vs closure log loss at phi 0.79 | "smallest of the three" | 0.08%/yr vs 4.2%/yr |
| Break-even at rec 31% (partial recovery 0%) | not in page | 4.68% |
| Break-even if Kraken has 100 coins | not in page | 7.92% (rec 0), 5.49% (rec 0.47) |
| Break-even fill rate (h = 6, thin) | 0.822 | 0.8221 |
| Observed fill rate | 0.852 | 0.8520 (day-cluster 95% CI 0.840-0.864) |
| Break-even fill, buy / sell | (not given) | 0.834 / 0.813 (observed 0.880 / 0.824) |
| Maker saving per order at observed fill | (not given) | 4.91 bp (taker 20.01, expected maker 15.09) |
| Recovery implied by 6/5/5 closures | 47% | 46.9% only if partial = 50% |
| R541 NW pick t, pick 8.29%, shrink 0.556, errors 4.62/9.34/9.93, 2026 share 43% | as stated | spot-checked against `carry_reselect_v1/FINDINGS.md` lines 34, 46-48, 58-63: match |
| Lab's c at t 3.08 / 1.89 | 0.90 / 0.72 (1-1/t²) | 0.895 / 0.720 (1-1/t²); t²/(t²+1): 0.905 / 0.781 |

Notes on the table: "gain" is the model's growth over cash at the stated phi, in %/yr. The 22.0% level is the lab's own
figure for this pair in `FINDINGS.md:31` and my mean of the same file, not a new estimate.

## Overall verdict

The arithmetic in section 8 reproduces exactly. The story is cleaner than the evidence in four places: (a) the level
is picked from one window while the lab's own 22% for the same pair is left out (finding 1); (b) the cost at which the
bar is stated is not the cost the page says applies to this pair (finding 2); (c) the bar is applied to a raw net with
no shrink (finding 3); (d) the venue closure is the only jump modelled, with a 47% recovery and a coin-count hazard
that together move the bar between 3.7% and 8.3% (findings 7-10). Before a stake is read off this table, the owner needs
the 2x row, the 22% row, the bar as a range, and the loss on one venue failure in euros (finding 15).

## What I could not check

- Correlations 0.19 / 0.51 / 0.32 and shared-variance shares 0-29%: the daily book rows for R541's 240 books are not in
  `experiments/carry_reselect_v1/results/` (only `summary.json`). I did not open `cache/engine`. Not recomputed.
- Kan-Zhou eq. 42 and the MTZ Table 1 values: taken from the readers' image checks; I did not view the PDFs.
- Closure-hazard sources (Mukherjee & Moore 2022; Moore, Christin & Szurdi 2018), the 16-closure recovery sample, and the
  "rough coin counts on 2026-11-24": no web fetch; the coin counts have no file I could find.
- `s` from the 0.372 iid ranking, the "0.48" card rule, and the R541 "errors 0.00-1.86" beyond the FINDINGS lines I read.
- The gap-breadth 2x and 3x level for the Oct-Nov window (R535): the page gives only 1x and 3x, so the 2x row is missing and
  I did not invent it.
- The "K/T" penalty for K books and the CPCV/PBO statements; the breadth-sweep priors (0.03-0.3, base rate 0.55); the
  R498 Gate numbers (`experiments/gatefill_fwd/FINDINGS.md:18-19, 27-28`); the Chitra arXiv paper.
- The December page's cost assumptions beyond lines 16-17 and 176-181.
- Tool hygiene, for the record: one recursive grep I ran over the repo (`grep -rln ... docs scripts`, and an earlier
  `grep -rn ... .` that reached `experiments/`) was refused by the permission classifier and ran no search; I then
  limited searches to `scripts` and `docs`. `scripts/__pycache__/stake_kelly.cpython-313.pyc` carries a 12-03 12:29
  timestamp, most likely from my first import (before I used `-B`); it is git-ignored, and I did not delete it. Tests
  were run with `-B` and passed (11 OK).
