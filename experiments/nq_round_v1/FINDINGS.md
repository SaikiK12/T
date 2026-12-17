# FINDINGS: R562 nq_round_v1, round NQ levels as first passages — NULL

- **Frozen** 2026-12-17, PREREG sha256 `23546832…` (commit 38bddf044); run once the same day; output
  `results/run_output.txt`, tables `results/summary.csv`, `results/primary_by_week.csv`. The events file
  (`results/events.csv.gz`, 4.9 MB) is not committed: the frozen command rebuilds it from the pinned inputs.
- **A pilot on seen weeks** (R558/R559 read these ten weeks for another signal). A NULL here closes the taker fade and
  the 5-point cross at these barriers on NQ in 2026; it does not close M232 (maker), other venues or other barriers.

## Numbers (from `results/summary.csv`; bp of the entry mid; day-clustered or day-paired, 50 days)
| cell (control) | n round | gross round | net 1x (t) | net 3x | diff round − control (t) | target-hit round / control |
|---|---|---|---|---|---|---|
| **fade_20_20 (half)**, primary | 6,752 | −0.19 | −0.41 (−5.38) | −1.55 | −0.12 (−0.71) | 0.495 / 0.485 |
| fade_10_10 (half + 4 off-grid) | 6,754 | −0.26 | −0.48 (−10.6) | −1.62 | +0.03 (+0.44) | 0.484 / 0.481 |
| fade_5_20 (half), convex fade | 6,755 | −0.31 | −0.53 (−12.8) | −1.67 | −0.09 (−1.38) | 0.196 / 0.204 (driftless 0.200) |
| cross_7_17 (half), convex follow | 5,473 | −0.44 | −0.66 (−9.19) | −1.80 | +0.05 (+0.57) | 0.272 / 0.282 (driftless 0.292) |
| absorb_10_10 (half + 4 off-grid) | 526 | −0.38 | −0.60 (−4.22) | −1.61 | −0.37 (−2.13) | 0.690 / 0.692 |

- Holm over the four secondaries on the one-sided diff p: 1.0 for each (`results/summary.csv`, column diff_p_holm).
- **Decision: NULL** (net ≤ 0 and diff t < 1), per the PREREG rule.
- **The primary diff in δ units** (a ±20 first passage grosses 16δ bp): 95% interval with t(49) = 2.01, −0.45 to
  +0.21 bp, so δ between −0.028 and +0.013. The day-paired target-hit difference is −0.004 (SE 0.011). Osler's gap
  on FX spot 1996-2000 (59.3% against 54.8% reversals), used only as an analogy for δ ≈ 0.045, is outside the
  interval, and so is δ ≥ 0.02.
- **The sign depends on the weighting, and both are near zero.** Pooled over trades, round grosses −0.19 bp and the
  half-step −0.31 bp (round minus control +0.12 bp), and the target-hit shares are 0.4945 against 0.4851 (+0.009).
  Paired by day, as frozen, the difference is −0.12 bp and −0.004. Days with many touches weigh more in the pooled
  figure; neither weighting separates round from control beyond about one SE.

## Read before the headline
- **By week** (`results/primary_by_week.csv`): the primary's net is negative in 9 of 10 weeks; only 2026-03-02 is
  positive (+0.17 bp a trade). The largest week by net loss (2026-11-30, −557 bp; 2026-06-22 has the most trades,
  1,375) carries 20% of the total net; without it the net is −0.38 bp (day t −4.59).
- **Multiples of 100 against odd 50s** (reported, not decided): −0.49 bp (t −4.60, target-hit share 0.489) against
  −0.33 bp (t −3.12, 0.500). The "rounder" levels do no better.
- **Halts:** 0.18% of primary round holds spanned a gap above 5 minutes; dropped trades 3 to 6 per grid (data end,
  roll or no quote; the runner does not split them).
- **Cross firing rate** (seen before the freeze, disclosed): round 0.810, controls 0.790-0.797. More touches of a
  round level go 5 points through before 20 back, but the trade after the cross does no better than at the
  half-step (diff +0.05 bp, t 0.57), and its target-hit share is no higher than the driftless baseline on either
  grid.
- **Absorption** has the only diff with |t| > 2, and it is negative (−0.37 bp, t −2.13): when volume absorbs at a
  round level for 10 s, the fade does worse there than at arbitrary levels. It is one of four secondaries, its
  one-sided p is 0.98, and it is post hoc as a two-sided reading; it is reported, not claimed.

## Rule 17: no prediction excess in the convex cells
Neither convex cell hits its target more often than a driftless path would (fade_5_20: 0.196 against 0.200;
cross_7_17: 0.272 against 0.292; no SE is computed for these shares, and the driftless figure ignores that entry is at
the quote 1 s later, not at L), nor more often than its control grid. Their break-even hit rate with cost,
(s + c)/(s + T) with c about 1.1-1.8 points (fee 0.6 plus one spread), is about 0.24-0.27 for fade_5_20 and
0.34-0.37 for cross_7_17. Round levels add no information that a convex payoff could harvest at these barriers.

## Yield line
- Not computed as a net per day: the fades overlap (about 135 a day) and one contract takes one at a time, so a book's
  daily figure would depend on a selection rule this test did not freeze. Per trade the primary loses 0.41 bp net at
  1x (cash: +1.13 bp of capital a day). There is no positive book to size, and skew and the best month do not apply.

## Forecasts resolved (rows written to `registry/forecasts.csv`)
| id | event | p | outcome |
|---|---|---|---|
| F204 | primary MECHANISM or PROMISING | 0.29 | 0 |
| F205 | primary PROMISING | 0.03 | 0 |
| F210 | fade_5_20 net at 1x > 0 | 0.06 | 0 |
| F211 | cross_7_17 diff > 0 | 0.50 | 1 (+0.05 bp, t 0.57) |

F215's note in `registry/forecasts.csv` says t 0.10 (the SE, misread); erratum row F216 gives t 0.57.

## What could invalidate this
- **The control.** If quarter levels (the half-step grid) attract orders themselves, the control hides part of a round
  effect. The 10-point cells also use four off-grid controls, and they agree (fade_10_10 diff +0.03, t 0.44).
- **The barriers.** Osler's reversal lasts under 30 minutes and covers a few pips; ±10 and ±20 NQ points may be too
  wide or too slow. The ±10 cell is NULL too.
- **The fill.** Taker 1 s after the touch; a maker resting at L (M232) sits in a different queue and is not tested.
- **Seen weeks.** The weeks were chosen by R558/R559's sampler, not for round numbers; a NULL on them is still a NULL
  of this rung.

## What it changes
- RANGE1 (`docs/reviews/open_questions.md`): the taker first-passage fade is closed at ±20 points with a 1 s taker
  entry, on these ten seen 2026 weeks; the 95% upper bound of δ is about 0.013. The ±10 and convex cells are NULL too.
  Open rungs: the maker version (M232: queue position at round levels, which needs MBO depth data), other barriers
  and other venues, and the owner's "absorption ping-pong", where the absorption diff here (t −2.13) is post hoc and
  not significant after correction (Holm 1.0).
- The lab's round-number line now reads: crypto hourly crossings reverse (R246, post hoc), the crypto fade's
  difference survived on unseen data but not cost (R249), and on NQ ticks round touches run through 5 points more
  often (0.810 against 0.79-0.80), but neither the fade nor the follow after them pays or beats the control (R562).
