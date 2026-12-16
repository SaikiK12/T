# FINDINGS: nq_absorb_conf_v1 (R559), R558's absorption fade on nine unseen 2026 NQ weeks

**Verdict (frozen rule): NULL.** The split-sample optimisation **FAILS** (FAILS means "not VALIDATES":
`scripts/run_nq_absorb_weeks.py:309`, PREREG "Split-sample optimisation").
- **Confirmation (primary).** W 10 s, 99th percentile, all events, 15 minutes, MNQ 1x, nine weeks pooled:
  - n 698, net −0.69 bp a trade (`results/summary.csv:20`, `results/run.log:87`);
  - all four gates fail:
    1. net −0.69 ≤ 0.5;
    2. day-clustered t −1.46 < 2.24 (iid −0.93);
    3. day flip p on the net 0.917 > 0.0125;
    4. week flip p 0.871 > 0.05.
  - NULL follows from net ≤ 0.
  - The 95% interval of the net, from the day-clustered SE of 0.475 bp, is about −1.62 to +0.24 bp. So the data
    exclude an effect of +0.5 bp or more on this cell. They do not exclude a small positive one.
- **The gross is about zero.** At 15 minutes it is −0.22 bp, with a day-clustered SE of 0.475 and a 95% upper bound
  of about +0.71 bp. At 1 and 5 minutes it is −0.13 bp (`summary.csv:2`, `:11`).
  - The 1x round trip costs 0.47 bp (`results/post_run.txt:28`):
    - the fee is 0.22 bp (0.603 pt at each trade's price, mean 27,770);
    - the spread is 0.26 bp.
  - At the point estimate, no cost route is positive. A maker fill would pay the fee but not the spread: about
    −0.44 bp at the estimate, and about +0.49 bp at the gross's upper bound. So **the maker route is not excluded by
    this sample; it is untested here** (PREREG blind zones), and a fade's resting orders would also be adversely
    selected.
  - What is closed is the taker cell R558 measured, at 1-15 minutes, on these nine weeks.
- **R558's two signatures are not reproduced.**
  - Longs net −0.33 bp at 15 minutes, SE 1.15 (`summary.csv:23`), against +7.26 on R558's week.
  - At a volume-profile node (n 76): net +0.22 bp, day t 0.11 (`summary.csv:272`).
- **Optimisation.**
  - The choice was made on the five training weeks, by the largest day-clustered t among 54 configurations: W 60 s,
    99.5th percentile, 5 minutes, longs only. Training: n 34, net +3.04 bp, day t 1.38 (`summary.csv:258`).
  - Read once on the four validation weeks: n 38, net +1.73 bp, day t 0.68, day flip p 0.287, so FAILS
    (`summary.csv:267`, `run.log:88`).
  - The best training t of the 54 was 1.38: no configuration reached t 2 in sample.
- **The wrapper reproduces R558's week exactly.** Run on R558's own week, the frozen wrapper gives R558's numbers to the
  fourth decimal: n 72, net +3.7017, longs +7.2573 (`results/post_run.txt:1-10`, against
  `experiments/nq_absorb_v1/results/summary.csv:58`, `:74`). That week is one contract (NQZ6). The other three
  contracts used here are not checked against a reference.

**Files.**
- PREREG `PREREG.md`: sha dc4ceb3d, frozen in commit d45503c78 and pushed before the run.
- Wrapper `scripts/run_nq_absorb_weeks.py` (3d718ebc) and its tests (e74056f3), both pinned in the PREREG. R558's
  runner is imported unchanged (3aa06aae).
- Outputs: `results/summary.csv`, `events.csv`, `by_week.csv`, `by_day.csv`, `run.log`.
- Post-run diagnostics, not part of the decision: `post_run.py`, whose output is `results/post_run.txt`.

## Numbers (primary cell: W 10 s, 99th percentile, all events, MNQ fees at 1x unless written)

### By week (read first; `results/by_week.csv`, `results/post_run.txt` section 2)
- The dollar column is on one MNQ, at each trade's own price. The dollar value of 1 bp runs from 4.97 to 6.19 $ across
  the weeks.
- The last column is the week's mean absolute 15-minute move, in bp.

| week | part | n | gross bp | net bp | net sum (bp) | $ on one MNQ | mean abs 15-min move bp |
|---|---|---|---|---|---|---|---|
| 01-05 | train | 37 | −1.68 | −2.09 | −77.5 | −400 | 10.36 |
| 02-02 | train | 71 | −3.89 | −4.39 | −312.0 | −1,569 | 16.85 |
| 03-02 | train | 114 | +1.78 | +1.23 | +140.5 | +699 | 13.75 |
| 04-13 | train | 87 | +0.78 | +0.34 | +29.8 | +149 | 8.21 |
| 05-11 | train | 109 | +0.74 | +0.32 | +35.1 | +209 | 11.24 |
| 06-22 | validate | 99 | −0.64 | −1.21 | −119.4 | −725 | 18.90 |
| 07-20 | validate | 68 | −1.57 | −2.05 | −139.5 | −807 | 12.86 |
| 08-17 | validate | 43 | +1.14 | +0.73 | +31.4 | +184 | 9.18 |
| 09-28 | validate | 70 | −0.67 | −1.05 | −73.5 | −455 | 12.24 |
| **all** | | **698** | **−0.22** | **−0.69** | **−485.0** | **−2,715** | |

- **Weeks positive:** 4 of 9.
- **Best week's and best day's shares:** undefined, because the summed net is −485 bp (the wrapper prints nan).
- **Without the best week (03-02):** n 584, net −1.07 bp, day t −2.02 (`run.log:66`).
- **Days:** 45, and 44% of them have a positive dollar sum (`post_run.txt:27`).
  - Worst day: −891 $ on one MNQ (2026-06-23, 34 events).
  - Best day: +442 $ (2026-06-26).
  - In bp, the worst day is 2026-02-06 (−152.1 bp summed, 15 events; `results/by_day.csv`).
- **Volatility.** Across the nine weeks, a week's gross correlates with its mean absolute 15-minute move at −0.47.
  - R558's week sat at 11.90 bp, inside the nine weeks' range of 8.21-18.90 (`post_run.txt:24-25`).
  - So R558's week was not an unusual regime by this proxy, and the two most volatile weeks (06-22, 02-02) lost. With
    nine points this is a description, not a test.

### Horizons, sides and costs (all nine weeks)
| row | n | gross bp (SE) | net bp 1x | net 2x | net 3x | day-clustered t (1x) | day flip p (net) | source |
|---|---|---|---|---|---|---|---|---|
| 1 min, all | 709 | −0.13 (0.20) | −0.60 | −1.07 | −1.54 | −3.94 | 1.000 | summary.csv:2-4 |
| 5 min, all | 703 | −0.13 (0.41) | −0.60 | −1.07 | −1.54 | −1.83 | 0.962 | summary.csv:11-13 |
| **15 min, all** | **698** | **−0.22 (0.75)** | **−0.69** | **−1.17** | **−1.64** | **−1.46** | **0.917** | **summary.csv:20-22** |
| 15 min, long | 333 | +0.14 (1.15) | −0.33 | −0.81 | −1.28 | −0.35 | 0.630 | summary.csv:23-25 |
| 15 min, short | 365 | −0.55 (0.97) | −1.02 | −1.50 | −1.97 | −1.01 | 0.837 | summary.csv:26-28 |
| 15 min, at a node | 76 | +0.68 (1.90) | +0.22 | | | +0.11 | 0.456 | summary.csv:272 |
| 15 min, off a node | 622 | −0.33 (0.80) | −0.81 | | | −1.55 | 0.934 | summary.csv:273 |
| 15 min, train weeks | 418 | +0.03 (0.86) | −0.44 | | | −0.71 | 0.751 | summary.csv:35 |
| 15 min, validation weeks | 280 | −0.60 (1.34) | −1.07 | | | −1.55 | 0.903 | summary.csv:44 |

### The band at 15 minutes, 1x (the PROMISING count; all events)
| cell | n | gross bp | net bp | day-clustered t | week flip p | source |
|---|---|---|---|---|---|---|
| W 10, 99.5 | 517 | −0.38 | −0.85 | −1.25 | 0.918 | summary.csv:65 |
| W 30, 99 | 367 | −0.14 | −0.61 | −0.73 | 0.840 | summary.csv:110 |
| W 30, 99.5 | 260 | +0.86 | +0.39 | +0.47 | 0.184 | summary.csv:155 |
| W 60, 99 | 236 | +0.77 | +0.30 | +0.41 | 0.430 | summary.csv:200 |
| W 60, 99.5 | 146 | +1.50 | +1.04 | +0.74 | 0.301 | summary.csv:245 |

- Three of the five cells have net > 0, and none has a t above 0.74. The band count matters only when the primary
  passes its gate, and it did not.
- The coarser cells (W 30-60 s, 99.5th percentile) lean positive, by +0.3 to +1.0 bp. That is the direction the
  optimisation chose, and it failed on the validation weeks.

## The yield line (the owner's frame: out of sample, nine 2026 weeks, frozen rule)
- **On one MNQ:** −3.89 $ a trade, and −60.3 $ a day over 45 days (about 15.5 trades a day), at each trade's own
  price.
  - The capital basis is about 4,600 $. CME's maintenance margin is 4,152 $ long and 3,910 $ short (read
    2026-12-16), and the PREREG assumed a 110% initial margin (PREREG "Fermi size").
  - On that basis the loss is about −131 bp a day, against cash at +1.13 bp.
  - 44% of days are positive. The worst day is −891 $, the best +442 $, and the worst week (02-02) −1,569 $.
- **On the owner's 2,000 € stake:** not reachable. One MNQ's margin is above the stake, as the PREREG says.
- **The optimised configuration on its validation weeks:** +1.73 bp net on 38 trades over 4 weeks (about 9-10 a
  week), day t 0.68. That cannot be told from zero, and it is not a yield.

## What it means
- **No cell passes the frozen gate on 2026 NQ.** The primary is negative (−0.69 bp, 95% about −1.6 to +0.2). The data
  exclude an effect of +0.5 bp or more on the primary. Three coarser cells are slightly positive, with t ≤ 0.74.
- **R558's +3.70 bp did not carry over.** That result was one week: one day (12-04) made 75% of it, and longs carried
  it (`experiments/nq_absorb_v1/FINDINGS.md`). The forecasts were F175 0.06 for the gate and F176 0.09 for the
  optimisation, and both resolve 0.
- **"Optimise" was done on held-out weeks and found nothing.** The training weeks' best of 54 configurations had a t
  of 1.38, which fell to 0.68 on new weeks. A rolling walk-forward (the next rung named in the PREREG) has little to
  roll: no configuration reached t 2 even in sample.
- **One lead stays, chosen after the data.** It is the W 60 s, 99.5th percentile, long-only cell at 5 minutes, pooled
  over all nine weeks (`summary.csv:239`): n 72, net +2.35 bp.
  - It fails two of the four frozen gates: day t 1.39 < 2.24 and day flip p 0.085 > 0.0125. It passes net ≥ 0.5 and
    week flip p 0.029 ≤ 0.05.
  - It is one of 54 rows, and its own training half chose it, so as a test it is spent, and its +1.7 to +2.4 bp is a
    selected, inflated estimate.
  - A decisive t of 2.5 at a true +1.7 bp would need about 55 weeks ((1.69/0.68)² × 9), and more at a shrunk
    effect. That is about 240 $ at the nine weeks' average cost of 4.26 $ a week (38.34 $ / 9). It is also more than
    the 32 unused eligible 2026 weeks, so it would reach into 2025.
  - It does not earn that purchase on the family's prior. The micro family stands at 1 pass in 8 decided tests
    (`scripts/base_rates.py`, 2026-12-16), and outside carry no past pass has survived a confirmation (CLAUDE.md
    step 4, "Forecast before the freeze").
- **The reel (reel 26)** claims absorption at a key level, then a fade. On 2026 NQ that gave +0.22 bp at a node
  (n 76) and −0.81 off one. The field's evidence was the better guide: Frey and Sandås find a smaller continuation,
  not a reversal (L117).

## What could invalidate this
1. **The sample.** Nine of 41 eligible 2026 weeks were drawn systematically (PREREG "Week sample").
   - Roll and expiry weeks were excluded by design. October and November are missing: 10-26 was cut by the full disk,
     and 11-23 was dropped for the budget.
   - A fade that lives only in roll weeks or in a Q4 regime would not be seen. R558's week (11-30) was not a roll
     week, and its volatility proxy sat mid-range.
2. **Power.** The primary's day-clustered SE is 0.475 bp, so the smallest net the gate could pass (t 2.24) is about
   1.06 bp. A true net of +0.5 bp would read NULL or WEAK here. This NULL excludes the R558-sized effect, not a small
   one.
3. **Costs and fills.** The costs are R558's: the MNQ fee (0.603 pt a round trip) plus the touch, with the touch move
   taken as the fill. This is R558's cost model, not checked again here.
   - The taker verdict does not depend on it, because the gross is −0.22 bp.
   - The maker route depends on fills this test cannot see.
4. **The side convention.** The TBBO side field (B for a buy aggressor) was read on Databento's page on 12-16 and is
   mapped by R558's runner. It is checked here only through the one-week baseline. A reversed side would reverse every
   trade, but it would then also have reversed R558's result, which reproduces.
5. **The detection rule is R558's, unchanged:**
   - a 10 s window;
   - the week's 99th percentile;
   - 3x the shown size;
   - no print beyond the level;
   - the next second not crossed.

   Other definitions of absorption, such as iceberg refills counted from order-by-order (MBO) data, are a different
   rung, not tested. MBO data is not held.
6. **The week's percentile threshold** is computed on the whole week, as in R558, so it uses the week's later prints.
   Its effect on the return has no known sign.
7. **Segments and warm-up.** There is one front contract per week, chosen by volume. The 12-hour warm-up drops each
   week's first 12 hours (Monday 00:00-12:00 UTC, about a tenth of the week's hours; PREREG "Rules").

## Forecasts
- F174 (a confirmation passes, 0.2): resolves 0.
- F175 (gate, 0.06): resolves 0.
- F176 (the split validates, 0.09): resolves 0.

All three are appended to `registry/forecasts.csv` as resolve rows F177-F179.

## Critic
- A Haiku critic read this page against the files (`docs/reviews/room_20261215/critic_r558.md`, R559 FINDINGS
  section). It checked about 190 numbers and found 183 that matched, plus 4 blocking items.
- The blocking items were three overclaims that favoured a cleaner story and a wrong cost basis for a purchase. All
  four are fixed above, as are the minor items.

## Next
- **NQ1 is closed at this rung:** the taker fade at 1-15 minutes on R558's six cells, on 2026 NQ.
- **Two routes stay open, each a different rung:**
  - the maker route, which needs real fills;
  - iceberg detection on MBO data, which is not held.
- **The money question moves to the queue:**
  - FM1: the pre-announcement premium on held ES 1h before NFP, ISM, GDP and FOMC, 2018-06..2026-11, out of the
    published samples (Hu, Pan, Wang and Zhu 2022; Kurov, Wolfe and Gilbert 2021);
  - GX6;
  - AL1;
  - the due reads: R510 about 12-19/20, R521 about 12-22, R523 about 12-23, R527-R530 about 12-25.
