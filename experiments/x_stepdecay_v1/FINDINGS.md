# FINDINGS: x_stepdecay_v1 (R923), is CARRY_KHL's 2026 compression a step at Kraken's 2026-06-02 formula change?

- **Registry id:** R923, RUNNING / PENDING (T2's forward read opens on 2027-06-30T01:00Z).
- PREREG `PREREG.md` sha256 6aee8f3f, frozen in commit ca6d839e7 after `power.json` and before any statistic split at
  the event; forecasts F916-F919 in the same commit. Gate 0 run once by `scripts/run_x_stepdecay.py run`
  (`results/summary.json` records the PREREG and script hashes), seen rows < 2026-10-01 filtered at read time.
- Review for the owner: `docs/reviews/carry_step_or_decay_20261223.md`.

## Verdict at gate 0: T1 = NOT_STEP. H-STEP is rejected for the gap the carry earns.
Kraken's rule change did what the mechanism predicts to the **premium**, and the rate's sensitivity to it tripled.
The **funding gap** the book earns did not step down on that date. The allocator's decay model stands. The forward
money test (T2) stays open.

| series (daily, 2025-12..2026-09) | level shift c at 2026-06-02 | calibrated t | NW t | placebo rank (p) | class |
|---|---|---|---|---|---|
| S1 persistent gap: mean over pairs of abs(trailing 14-day mean D), bp/day | **+0.71** | 0.53 | 1.36 | 148 of 148 (1.00) | NONE |
| S2 premium dispersion: mean over pairs of abs(daily mean premium), bp | **-3.81** | -2.83 | -3.98 | 6 of 171 (0.035) | **STEP** |
| S3 HL control: S1's construction on HL's own funding, bp/day | -1.25 | -0.97 | -2.65 | 86 of 149 (0.58) | NONE |
| S1b daily abs(D), the brief's literal series (label), bp/day | **+4.92** | 3.06 | 3.73 | 170 of 170 (1.00) | STEP_UP |

- **S1, the gap the book sees (decisive).** The series was flat before the event: pre-event slope -0.03 bp/day per
  30 days (calibrated t -0.13). It did not drop at the event (+0.71). It declined after it: post-event slope -0.68
  per 30 days, slope change -0.64 (calibrated t -1.25, NW t -2.80). Decomposing the fitted January 15 to September 15
  fall of 1.80 bp/day: pre-trend +0.26, level shift -0.71 (a small rise), slope change +2.25. The observed level
  went from 7.76 (January) to 6.16 (September). By month: 7.23, 7.86, 8.18, 9.26 (Mar), 7.93, 7.69, 8.02 (Jun),
  7.75, 7.31, 6.16 (Sep). The event's shift is the most positive of all 148 placebo dates.
- **S2, the premium (mechanism).** The premium dispersion fell by 3.81 bp at the event, from about 8.0 (May) to 5.6
  (June). That is 79% of the fitted January-to-September fall (4.84), with no steeper slope afterwards (slope change
  calibrated t -0.45). The event ranks 6th most negative of 171 dates. All four parts of the frozen STEP rule hold.
- **S1b, daily |D|.** It jumped up by 4.92 bp/day (10.7 in May, 16.5 in June). Kraken's rate passes three times more
  of each hour's premium, including noise, so the daily gap got noisier while the persistent gap did not shrink.
  This is why the frozen decisive series is S1 and not S1b (PREREG, "The daily series").
- **S3, HL control.** HL shows no break at the event (placebo p 0.58), so the premium step is not market-wide calm.
- **T1 mapping (frozen):** S1 NONE -> NOT_STEP, whatever S2 shows. Every class is the same with NW t (robustness).
- **Post hoc P3 (`scripts/x_stepdecay_posthoc.py`, not frozen).** On the gap that 20 slots can hold (per day, the
  20 largest abs(trailing 14-day mean D), SEGMENT P5's statistic), the result is the same. Level shift +2.79
  (calibrated t 0.46), placebo rank 108 of 148. Of the fitted fall of 10.6 bp/day, the pre-trend accounts for 11.05.
  By month: 31.2 (Jan), 33.9 (Mar), 26.5 (Apr), 24.6 (Jun), 18.9 (Sep). A steady decline, no step.

## T3 (label): the rate's sensitivity to the premium jumped 2.67-fold on 2026-06-02 (replicates R920)
Pooled daily slope of 24 x Kraken's published rate on the premium, 30 largest pairs: 0.80 to 0.88 on every day from
2026-05-26 to 06-01, then 1.54 (06-02, the day of the switch), 2.10 (06-03) and 2.05-2.68 to 06-09. Monthly means:
0.71-0.88 from December to May, 1.98-2.11 from June to September. Ratio of the 30 days after to the 30 days before:
**2.67** ("about threefold", in [2, 4]). The formula n = 24 -> 8 predicts 3; the mark is a proxy for the impact mid.

## T2 (money): labels at gate 0, the decisive read is forward
R275's book (R508's 111 pairs, K 20, `lab.xfund` through R877's frozen helpers): 273 days (2025-12-31..2026-09-29),
176 trades, slots full every day.

| cost per leg side | before 2026-06-02 (153 d) | from 2026-06-02 (120 d) | after minus before |
|---|---|---|---|
| 7 bp (1x) | 7.21 (NW t 5.44) | 4.80 (t 5.42) | -2.41 (t -1.49) |
| 14 bp (2x) | 6.79 (t 5.09) | **4.31** (t 4.74) | -2.48 (t -1.51) |
| 21 bp (3x) | 6.37 (t 4.74) | 3.82 (t 4.07) | -2.55 (t -1.53) |

- In bp/day of capital, every cell is above cash (1.13) and the stake bar (1.52). In sample, at R508's costs.
- Monthly 2x net: 0.21 (Dec, 1 day), 10.31, 8.48, 7.79, 2.97 (Apr), 4.31 (May), 6.50 (Jun), 4.23, 4.43, 2.43 (Sep).
  The break model on the book's daily 2x net gives a level shift of **+2.98** (NW t 1.02) and a pre-event slope of
  -1.21 per 30 days (t -1.65). The money fell before the event (April-May), not at it.
- The frozen half-life label is uninformative. ln(monthly net) on the month index gives lambda -0.08, no half-life,
  because the one-day December month (0.21) drives the fit. Post hoc P1 on the full months 2026-01..09 gives a
  **half-life of 5.1 months** (lambda 0.136 per month, SE 0.044, 95% range 3.1-13.8 months). That is close to
  SEGMENT's 6.1 on R508's committed path.
- **Frozen forward numbers:** N_post = **4.311 bp/day** at 14 bp (120 days). Step forecast 4.31. SEGMENT-decay
  forecast 0.49599 x 4.311 = 2.14. **T2 passes if the 2026-10-01..2027-06-29 book nets >= 3.225 bp/day at 14 bp.**
  At N_post of about 4.3, the rule's power is 0.78 to 0.80 under either model (`power.json`).

## Disclosure added after the freeze (orchestrator, 2026-12-23; the PREREG is unchanged)
- Before this lane's freeze, the lab saw about 30 days of T2's forward window for the all-coin R275 book. The other
  session's R510 (`experiments/xfund_eea_fast`) look 1 ran on 2026-12-19 and read R509's journal for
  2026-11-20..2026-12-19: net_book 3.97 bp/day of two-leg capital at 1x measured costs, 2.91 with measured costs
  doubled (`experiments/xfund_eea_fast/FINDINGS.md`). The PREREG's disclosure named R510's December look without
  these dates. Days after 2026-12-19 were unseen at the freeze. R509/R510 looks after the freeze (about 2027-01-03
  and 2027-02-17) read days after the frozen prediction, which is allowed.
- At the read, T2 is reported both ways. The frozen decisive window is 2026-10-01..2027-06-29, read by
  `scripts/run_x_stepdecay.py forward`. A label covers the days unseen at the freeze, 2026-12-20..2027-06-29, read by
  `scripts/x_stepdecay_forward_label.py`, which is not frozen and has a known-answer test,
  `tests/test_x_stepdecay_label.py`. The label is the same replay from 2026-10-01 scored on its days from
  2026-12-20. It is compared with the frozen threshold (3.225 bp/day) and with the midpoint that uses the decay
  share of the label window itself. It runs only after the decisive read, and only once.

## What this changes
- **Allocator:** keep the decay model for CARRY_KHL. A 5-6-month half-life is the input (SEGMENT 6.1, this rebuild
  5.1 post hoc). Using the post-change level as a flat forward expectation is not supported.
- **Mechanism (interpretation):** rate = premium / n, so the two effects offset. The premium shrank by 30-40% (May
  8.0 to June 5.6; the fitted step is 41% of the fitted pre-event level). The rate per unit of premium rose
  2.7-fold. On the persistent gap the net effect is +0.71 bp/day, not significant. A reading consistent with this:
  funding is the price that clears the Kraken-HL flow imbalance, and the premium is how far the perp must move to
  charge it. A steeper formula then changes the premium, not the price. On that reading, the gap the carry earns
  is set by the flow imbalance, not by Kraken's formula. This lane does not test that reading directly.
- Nothing here is a money pass. Read against 9,787,464 program trials before this lane, plus 19 here.

## Forecast outcomes (F916-F919 are all forecast rows; the orchestrator numbers the resolve rows)
- F916 (T1 = STEP_FORMULA, p 0.07): **0**. F917 (S1 STEP, p 0.12): **0**. F918 (S2 STEP, p 0.30): **1**.
- F919 (T2 PASS, p 0.35): open until the forward read.

## Not checked
- The impact-mid premium itself (no public history). S2 and T3 use R920's mark proxy, which is noisy on thin books.
  The second-source check covers only the mark against traded prices (median 5.7 bp on 90 pairs, January).
- Whether the cap change (0.25 -> 0.5%/h) bound anywhere. Hourly caps were not inspected.
- The Monte Carlo errors assume AR(1) noise. The placebo ranks do not, and they give the same answer.
- One Trading's 2026-09-24 change (R566) touches neither leg.

## Cost sensitivity and trials
- 1x / 2x / 3x are in the T2 table. The verdict does not depend on cost: T1 measures funding and premia.
- Trials: 19 (PREREG "Multiplicity"). Post hoc P1-P3 are labels outside the count, reported as such.
