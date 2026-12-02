# FINDINGS: gex_close_v1 (R539). SqueezeMetrics' GEX meets the replication flag on the S&P 500 close only through 25 crash days (Feb-Apr 2020); after publication, negative-gamma days show no significant continuation

**Verdicts** (frozen rule, `PREREG.md`, "Trials and decision"):

| Trial | Verdict |
|---|---|
| T1 (mechanism) | NULL |
| T2 (money) | FAIL |
| T1m (size against our baseline) | UNDECIDED |
| Replication flag (reported) | met, through 25 crash days of Feb-Apr 2020 only |

- **The run.** One run on 2026-12-02, from PREREG `c2c408c2`. The freeze was pushed in `3f41f760` before the run.
  All 38 inputs matched (`run.log:1`).
- **The tests.** 4 unit tests passed before the freeze.
- **Post-run slices** (`post_run_slices.py`, `post_run_slices.log`) were computed after the by-year table showed one
  year carrying each window. They decide nothing.

## Numbers (`run.log`, `results/report.json`, `post_run_slices.log`)
Slope of y (last hour, bp) on x (the day's move to 15:00, %), Newey-West lag 5; the rule holds sign(x) at 1 bp.

| Window, days | n | Slope (t) | Correlation [95%] | Rule mean at 1 bp (t) |
|---|---|---|---|---|
| Replication 2011-05..2020-05, after negative GEX | 165 | +14.66 (+2.50) | +0.320 [+0.176, +0.451] | +11.76 (+1.30) |
| Replication, other days | 1,997 | +2.11 (+1.35) | +0.060 | — |
| Replication without 2020, negative GEX | 140 | +1.25 (+0.35) | +0.024 [−0.143, +0.189] | −2.46 |
| Replication 2020 only, negative GEX | 25 | +25.09 (+3.24) | +0.615 | +91.37 |
| **Post-publication 2020-06..2026-11, after negative GEX (decides)** | **159** | **+2.93 (+0.61)** | **+0.069 [−0.088, +0.222]** | **−2.31 (−0.50)** |
| Post-publication, other days | 1,372 | −0.56 (−0.41) | −0.017 | — |
| Post-publication 2022 only, negative GEX | 97 | −2.34 (−0.57) | −0.049 | −4.00 |
| Post-publication without 2022, negative GEX | 62 | +12.12 (+1.79) | +0.351 [+0.111, +0.552] | +0.32 |
| Bottom GEX decile, replication / post | 217 / 154 | +13.92 (+2.53) / +2.44 (+0.50) | +0.307 / +0.058 | — |

- **Days scored.** The PREREG counted 180 (replication) and 167 (post) negative-GEX days from SqueezeMetrics alone
  (`PREREG.md:48`). The run scored 165 and 159: the other 23 are days where R528's ES bar or instrument check fails
  (days next to a roll, plus 2020-03-18 and 2022-03-14). 2022 has 104 negative days in SqueezeMetrics and 97 scored.
- **"2020" in the replication** is 25 days, 2020-02-25 to 2020-04-06 (17 in March); the window ends 2020-05-29.
  Dropping the largest-|x| day (2020-03-12) leaves slope 24.9, t 3.03 (critic's recomputation).
- **Costs:** the post-publication rule at 2 bp is −3.31 bp, and at 3 bp −4.31 bp.
- **T1m:** the post-publication upper end (+0.222) is above 0.5 × 0.320 = 0.160, and the lower end (−0.088) is below
  it, so the size test is UNDECIDED.
- **The best year's share** of the rule's total P&L (`report.json`, `best_year`):
  - replication: 2020 makes 118% of it (25 days, +91 bp each);
  - post-publication: the best year is 2025 (+173.7 bp on 9 days), share −0.47 because the total is negative.
    The worst year is 2022 (97 days, −387.5 bp, −4.0 bp each).
- **Rule by year, post-publication** (days, mean bp at 1 bp):

  | Year | Days | Mean bp |
  |---|---|---|
  | 2020 | 5 | −5.2 |
  | 2021 | 16 | −8.5 |
  | 2022 | 97 | −4.0 |
  | 2023 | 22 | +7.1 |
  | 2024 | 1 | −4.0 |
  | 2025 | 9 | +19.3 |
  | 2026 | 9 | −16.1 |

## What it says (my reading; only the verdict lines are decided)
- **The replication flag is met, through the 2020 crash only.** Over 2011-05..2020-05, the slope after a
  negative-GEX day is about 7 times the slope after other days (14.7, t 2.5, against 2.1); the difference between
  the two slopes has t about 2.1. The window lies inside Baltussen's sample and uses the same GEX source, so this
  is a re-analysis of their data, not an independent confirmation.
- **The flag rests on the 2020 crash.**
  - Without 2020, the slope after negative GEX is 1.25 (t 0.35), and the rule loses 2.5 bp a day.
  - Its 140 negative days in 2011-2019 show nothing.
  - So the split is a 25-day association in Feb-Apr 2020, not a property of negative-gamma days in general.
- **After publication, no significant continuation** on negative-GEX days (slope +2.9, t 0.6). 2022 had the most
  scored negative days (97); its slope is −2.3 (t −0.6), a null, not a reversal. Over the whole post window the
  rule loses money at every cost.
- **The other 62 post-publication days lean the published way** (slope 12.1, t 1.79). That is a slice read after
  the run, and the rule earns +0.3 bp on it. I do not read it as an effect.
- **What this adds to the GEX ladder** (`docs/methods/gex.md`, rung d):
  - The original quantity, conditioned as the best paper does, shows a 25-day association in Feb-Apr 2020 and
    nothing on the other 274 scored negative days.
  - A hypothesis, not a finding: the multiplier 1/(1 − κ) on the feedback page is large only when κ nears 1, and in
    2023 crypto κ at s = 1 was 0.09-0.12 at the median and reached 1 only at ETH's 99th percentile
    (`docs/reviews/feedback_number_20261202.md`, section 4). If GEX matters only in such states, it would show in
    crashes and not on ordinary negative-gamma days. One episode cannot test that.
  - A crash-only rule would have a supply problem: one episode in fifteen years.

## Forecasts (`registry/forecasts.csv`)
| Forecast | Event | P | Outcome |
|---|---|---|---|
| F069 | T1 CONFIRMED | 0.10 | 0 |
| F070 | Replication reproduced | 0.55 | 1 (the flag is met, through 25 crash days) |
| F071 | T2 PASS | 0.03 | 0 |
| F072 | T1m DECAYED | 0.30 | 0 (UNDECIDED) |

## What could invalidate it
1. **The last hour, not the last half hour.** 15:00-15:30 dilutes Baltussen's window. Minute bars ($9.7-21 at
   Databento, R528) are the owner's decision and would test the exact window.
2. **SqueezeMetrics' sign convention** fixes dealers as long calls and short puts. Their 2022 GEX may misread a year
   in which customers sold calls heavily. This test cannot see it.
3. **Thin post-publication supply** outside 2022 (62 days). The interval on the correlation is wide.
4. **x includes the overnight move,** as in R528's rule B.
5. **The replication window is inside Baltussen's sample,** so the flag is not an independent confirmation.
6. **Publication time of SqueezeMetrics' GEX.** The PREREG says it is known by 15:00 on d; the provenance record says
   the publication time "is not stated" (`docs/provenance/squeezemetrics.json:9`). Using the previous day's value
   makes the risk small, but it is an assumption.
7. **Calendar (minor code issue).** When ES lacks a row that SqueezeMetrics has (2014-06-12/13, 2014-09-23/25,
   2014-12-31), x spans two or three sessions while neg uses the last SqueezeMetrics row. Two scored days are
   affected (2014-09-26, 2015-01-02), neither negative, so no verdict changes.

## Trials
- 3 (gate 0), counted by `registry.program_trials()` from this row.

## Corrections after the critic (`docs/reviews/room_20261202/critic_r539.md`)
I checked the items against `report.json`, `days.csv`, the PREREG and the provenance record, and accepted all
sixteen. Seven ran toward a cleaner story (items 1, 2, 3, 4, 12, 14, 15).

| # | Finding | Change |
|---|---|---|
| 1 | The title said GEX "does split" the close | The flag is met through 25 crash days only |
| 2 | "The close did not continue the day" in 2022 read a null as a reversal | Post slope +2.9 (t 0.6); 2022 −2.3 (t −0.6), a null |
| 3 | The best year was given as 2022 | `best_year` is 2025, share −0.47; 2022 is the worst year |
| 4 | "The lab's first reproduction of any GEX effect" | Dropped: a re-analysis inside Baltussen's sample |
| 5 | 180/167 counted against 165/159 scored, not explained | Stated, with the cause and both 2022 counts |
| 6 | "About 7 times" was a ratio of point estimates | Difference t about 2.1 added |
| 7 | "Fits the algebra of R538: κ only approaches 1 in extremes" is not in R538 | Reworded as a hypothesis, sourced to the feedback page |
| 8 | "Works in a crash" is a status word | "A 25-day association" |
| 9 | Publication time of the GEX file is unsourced | Listed as an assumption (item 6 above) |
| 10 | Calendar misalignment on five SqueezeMetrics dates | Listed (item 7 above); no negative day affected |
| 11-16 | The dossier (`docs/methods/gex.md`): an unverifiable ✓, an overbroad "wrong venue" line, an unsourced "×2", rung d's status word, "crash amplifier" filed as retained, M308's source | Corrected in the dossier |
