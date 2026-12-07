# Critic report: R547 FINDINGS (stockperp_gap_v1), 2026-12-07

Read: `experiments/stockperp_gap_v1/FINDINGS.md`, `PREREG.md`, `results/report.json`, `results/daily.csv`, the
trades files. PREREG sha256 matches `PREREG.sha256` (a3c1c4f5). Recomputed in python from `daily.csv` with
`lab.stats.newey_west_t` and from `report.json`. Not opened: `reserved/`, any `journal/`, hip3list rows. Runner not run.
Line numbers below are FINDINGS.md lines.

## (a) Numbers

Verified as matching: 1x mean 0.41, 2x 0.28; NW t 0.72, p 0.235; block p 0.243; iid t 0.81 (0.808); trimmed 0.72
(10 days each side, which is GATES); capital 0.70 and 0.58 bp; sd 9.7 bp; lag-1 acf -0.22; max dd -1.93%; 52%
positive days; 9 trades, 9 unobserved pair-days; funding +23.61%, price -1.41%; level within +-0.3% (max 0.286%);
the monthly table (all nine means and sums; total 93.3); Aug 75.6% (76%); July split -1.40 (92 d) / +1.61 (138 d);
per-pair days and Kraken-paid-more shares; mean gap -3.48; CRCL -0.57 bp/day; CRCL spike share 98.5% (189);
other eight pairs +0.04 to +0.38; C1 without spikes 0.67, t 1.52, p 0.065, 2x 0.54, 3x 0.41, LOO 0.20; C2 0.25, t 1.47,
2x -0.14, 3x -0.53, 27% capital, 63% short-Kraken; EUR gap -28.2, 31.4 vs 3.1, 584 spikes, 80%; reserved_all 0.10,
t 0.22; open set 0.47, t 2.15; gap-by-month table; F128 outcome -3.5.

Mismatches (FINDINGS line: text -> correct value):
1. L13, 3x: "0.15" -> 0.14 (0.1448).
2. L18, leave-two-out: "-0.12" -> -0.11 (-0.1146; report `l2co_mean_bp`).
3. L26, cadence lowest: "0.96" -> 0.99 (nine decided pairs: 0.9903, AMZN/kraken; all reserved pairs: 0.9895, COPPER/kraken).
   0.96 is PLTR/kraken (0.9615), an open-set pair, outside this scope.
4. L90, "With gold (GLD token) and copper": GOLD_GLD is not in this set (dropped by the level check, `level_excluded`).
   The set is the nine stocks plus copper. Reword to "with copper; GLD dropped".
5. L97-101, forecast "Result" column shows "0". Brier scores are 0.123 (F127), 0.303 (F128), 0.563 (F129).
6. L110, "the reserved window reversed for its first three months": the gap was positive Feb-Apr and June, -1.2 in
   May, negative from July (`funding_gap_by_month`). That is five months, not three.
7. L5 and L189 of PREREG, "stake's break-even (1.52 bp)": no file holds 1.52 (grep: only FINDINGS L5 and PREREG L189).
   The PREREG's own break-even is a cost drag of about 0.12 bp/day (PREREG L197). See must-fix 1.

## (b) Verdict

FAIL is the correct output of the frozen rule. Check 1 (p 0.235 > 0.05) fails. Check 2 (2x 0.275 > 0) passes.
Check 3 (trimmed 0.722 > 0) passes. Check 4 (leave-two-out -0.115 > 0) fails. PASS needs all four.
UNREADABLE conditions do not hold: 230 book days (>= 60); nine kept pairs (>= 5); cadence minimum 0.990 (>= 0.90,
`cadence_failures` empty). The estimator reproduces exactly (NW lag 10, 0.7223). The lane is spent, as the
sentinel `results/.read_started` shows.

## (c) Interpretation

Overclaims and unsupported statements:
- L105-106, "The gap is a demand regime, not a design constant" and "follows who crowds Kraken's book": no demand or
  open-interest measure was read. Label as hypothesis.
- L106-108, "From February to June ... NVDA, GOOGL and AAPL sat near xyz, and CRCL deeply negative": the per-pair
  gaps (`funding_gap_pct_yr`) cover the full window only, not February-June. Unsupported. "half floor" is jargon.
- L108-109, "the three names listed on 2026-08-05 joined in that phase": the six original pairs already flipped in
  July (-20.1, six pairs), before AMZN, COIN and META were listed. The listing is not the cause. Say so or drop.
- L112-113, "Both are one regime's sign" and "would have earned until June": no net long-Kraken book is in the
  files. Only the gross funding sign is. State it as the gross sign, unmeasured net.
- L114, "The sign-following book is cost-bound": costs are assumed (15 bp), and R275 is positive at 1x.
  L87, "its costs took the gain" overstates it. Say "lost at 2x costs".
- L117-118, "Closed (this rung)": overclaim. The 1x point estimate is 0.41 bp/day with SE 0.56 (NW), so the 95% CI is
  [-0.70, +1.51] bp/day (my computation). The PREREG power table gives P(PASS) = 0.31 if the effect is half the open
  level. The FAIL fits a positive effect of about 0.4 bp/day. The rule in CLAUDE.md (a null closes only what it
  measured) also applies. Write "not passed at this rung; open".
- L121, "Lighter at zero fees" and the deployer list (cash, flx, io, km, mkts): no source path given.
- L128, EEA exclusion: second-hand (reader 1e summary). Label it as read from a reader summary.

Missing from "What could invalidate this" (L131-137):
- TSLA alone is 0.38 of the 0.41 bp/day (`by_coin_bp_per_day`). Without TSLA the mean is +0.02 bp/day. The most
  fragile fact in the report, and it is not stated.
- Dividends cut against C1 (PREREG L150-153), unmeasured.
- Whether xyz credits its longs on ex-dates is unknown (PREREG L152).
- The venue rules rest on WebFetch summaries (readers 1c, 1e, 2a), and the core page says 0.0005 for c, not 0.0003.

Open set (L94): the pilot (t 2.15, p 0.016, checks 1 and 2 pass on seen data) is reported only as a reproduction. Say
that the sample it came from is gate 0 and that the reserved sample did not reproduce its sign.

## (d) Yield line

0.41 bp x 2,000 EUR = 0.082 EUR/day. "0.08" is correct. Cash 1.13 bp = 0.226 EUR/day ("0.23" is correct).
The gap is 0.72 bp/day, or 0.14 EUR/day, below cash. Break-even 1.52 bp (0.30 EUR/day) has no source (must-fix 1).
The owner's yield rule also asks for the worst month (June: -3.09 bp/day, -92.7 bp in total) and for the window's
label (the first look at the reserved sample, forward-only for later use). Neither is in the yield line.

## (e) MUST-fix, in order

1. Remove "stake's break-even (1.52 bp)" from FINDINGS L5 and PREREG L189, or derive it from a file (no file holds it).
2. Replace "Closed (this rung)" (L117) with "not passed; open". Add the CI [-0.70, +1.51] bp/day and the power line.
3. Delete or label the period claims (L106-109): the per-pair gaps are full-window. Remove the listing-cause implication.
4. Fix L110: positive Feb-Apr and June, about zero in May, negative from July (not "first three months").
5. Fix L26: cadence lowest 0.99 for this set (0.96 is an open-set pair).
6. Fix L90: copper only; GLD dropped by the level check.
7. Fix L13 (3x 0.14) and L18 (leave-two-out -0.11).
8. State the TSLA fragility (0.38 of 0.41; ex-TSLA +0.02) in the numbers and in "could invalidate".
9. Label "demand regime", "who crowds Kraken's book", "one regime's sign" and "would have earned until June" as
   hypotheses or gross-only, not measured.
10. Fix L87 "its costs took the gain" to "lost at 2x costs".
11. Add dividends and the xyz-credit unknown to "could invalidate", and say the venue rules are reader summaries.
12. Add worst month and the window label to the yield line.
13. Forecast table: write the Brier scores, not "0".

Nice-to-have: give a path for "Lighter at zero fees" and the deployer list; drop "half floor"; replace "earned" in
L4 with "measured"; state the contrast (24.8, PREREG reported item) so the EUR control is visible; name that
PLTR and SKHX sit outside this set.

## Rules

No rule broken. I did not read reserved/, any journal, or hip3list rows at t >= 2026-11-16. I did not run the
runner. I made no MCP calls. Scratch went to the session scratchpad. The only file written in the repo is this report.
