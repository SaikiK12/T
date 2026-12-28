# PREREG: x_ruleseq_v1 (R946). Is the lab's forward judging rule the best one?

Freeze with `lab.prereg.freeze()` before running anything. After that this file is never edited.

- **Registry id:** R946
- **Owner (single writer):** Kiro
- **Date registered (UTC):** 2026-12-26

## Question
The owner (2026-12-26): our basic rules were never shown to be the best ones. A common forward rule is "Newey-West
t >= 2.5 at day 90 or day 180" (R509). At the same chance of passing a book with no edge, does another rule on the
same daily series pass a real edge more often, or sooner?

## Made-up books (no lane's forward data is read)
Daily net in bp, sd about 18, mean mu in {0, 1.13, 3.33, 6.65}, 180 days.
- S: the demeaned days of R508 (`experiments/xfund_eea_v1/results/daily.csv`, `net_1x`), circular blocks of 10: the
  noise of the lab's own power page.
- C (rare big gains): 5% of days +78.5, else -4.13 (mean 0, sd 18), independent days, plus mu.
- H (hidden loss): 2% of days -126, else +2.57, plus mu.

## Rules
Common to all: a book fails if its cumulative net falls below -300 bp before it passes, or if its mean is at or below
0 on day 90 and it has not passed; a pass needs a maximum drawdown above -300 bp.
- R0 (in force): t (Newey-West, lag 10) >= 2.5 on day 90 or 180.
- R1: one look, day 180: t >= c.
- R2: days 60, 90, 120, 150, 180: t >= c * sqrt(180 / n) (O'Brien-Fleming shape).
- R3: every day from 30: the e-value of `lab.anytime`'s half-normal mixture >= K.
- R4: days 30, 40, ..., 180: posterior P(mu > 0) >= q, prior N(3.33, 3.33^2), from the mean and its NW standard error.
- Pooled: R0 on the mean of two S books whose noise is correlated 0.4.
- Reference, not a challenger: R514's rule as written (t lag 5 >= 2.0 on any day 30..60, fail on a mean at or below 0).

c, K and q are set on a calibration draw so that R1-R4 pass S at mu = 0 as often as R0 does. Everything is then
measured on a second, independent draw. 20,000 paths a cell in each draw.

## Decision
A challenger (R1-R4) beats R0 if, on S at mu = 3.33, it passes at least 5 points more often, or passes within 2 points
as often and at least 25% sooner on average; and on C and on H at mu = 0 it passes at most 1 point more often than R0.
Otherwise R0 stays.

## Forecasts (registry/forecasts.csv, this commit)
F1058: at least one of R1-R4 beats R0: 0.35.
F1059: the pooled arm passes S at mu = 3.33 more often than each of R0-R4: 0.9.

## Trials
7 (R0-R4, pooled, reference).
