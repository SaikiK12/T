# FINDINGS: `resting_1x_v1` (R1457). With gross capped at 2,000 EUR, the served weekend book prints 1.76 EUR a day

**Label: in-sample, already-opened data, not a test.** No sealed weekend was read. No verdict word.

**Label for the published 4.32: leverage 1, in-sample only, young venue (trade.xyz), excluded from real-money ranking; not a new lane.** The shrink study gives 0.08 for young venues (`docs/reviews/shrink_20270102/README.md:11`). R1425 is read on 8 June 2027 with its own frozen runner. R1458 is withdrawn before any read.

The uncapped served line is reproduced exactly ([served.txt:4](../far_still_v1/results/served.txt), [insample.txt](results/insample.txt)): 244 of 265 fills, +175.2 bp, t +4.38, **+4.32 EUR a day** on 2,000 EUR. That book uses R1425's frozen size, `SHARE .30`, `LEVERAGE 5`, `MOST 14` (`scripts/run_resting_fwd.py:25`), and the frozen 700 dollar served filter (`experiments/resting_served/PREREG.md:11`, `scripts/check_resting_served.py:21`). Net exposure stays at most one line one way (`experiments/resting_fwd/PREREG.md:12`); gross can still accumulate to 14 × 30% = 4.2× until the reopening.

The cap keeps the 30% size and takes served fills in time order. A fill that would push gross above 2,000 EUR is skipped. Peak taken on one weekend: 3 fills, 1,800 EUR.

| Book, 49 weekends already opened | bp a weekend | t | EUR a day on 2,000 |
|---|---|---|---|
| no cap, 700 $ served | +175.2 | +4.38 | **+4.32** |
| gross cap 2,000 EUR | +71.6 | +3.08 | **+1.76** |
| without the five best weekends | +44.3 | +2.06 | +1.09 |
| without the largest coin (COIN) | +65.3 | +2.82 | +1.61 |
| costs ×2 | +66.1 | +2.86 | +1.63 |
| costs ×3 | +60.6 | +2.62 | +1.49 |
| cash | | | 0.24 |

114 of the 244 served fills were taken. The capped figure stays above cash on this opened window, including at triple costs and without the five best weekends. This is not a test: the same weekends chose R1425.

R1422 and R1426 use a different frozen size, 15% a fill and the first 19 (`experiments/resting_weekend_v1/PREREG.md:20`, `scripts/run_resting_weekend.py:22,61-64`; `resting_ns_v1/PREREG.md:17` on `cursor/resting-fill-cost-d8f4`). They are not this account.

## Correction, 2027-01-02: the 1.76 was the wrong order

The frozen page asked for time order. The first walk sorted by `minute` before `bar`, and `minute` is counted from the start of the fill's own four-hour bar ([ERRATA](ERRATA.md)). That line is kept below, marked wrong order. The corrected walk sorts by bar, then minute, then coin, then side. Both are in-sample, already-opened data, not a test.

| Book, 49 weekends already opened | bp a weekend | t | EUR a day on 2,000 |
|---|---|---|---|
| no cap, 700 $ served | +175.2 | +4.38 | **+4.32** |
| gross cap, wrong order | +71.6 | +3.08 | **+1.76** |
| wrong order, without the five best weekends | +44.3 | +2.06 | +1.09 |
| wrong order, without the largest coin (COIN) | +65.3 | +2.82 | +1.61 |
| wrong order, costs ×2 | +66.1 | +2.86 | +1.63 |
| wrong order, costs ×3 | +60.6 | +2.62 | +1.49 |
| gross cap, corrected order | +90.3 | +3.46 | **+2.23** |
| corrected, without the five best weekends | +52.9 | +2.55 | +1.31 |
| corrected, without the largest coin (EWZ) | +82.9 | +3.80 | +2.05 |
| corrected, costs ×2 | +84.8 | +3.26 | +2.09 |
| corrected, costs ×3 | +79.3 | +3.06 | +1.96 |
| cash | | | 0.24 |

Corrected: 114 of 244 served fills taken, peak 3 fills. The corrected figure stays above cash on this opened window, including at triple costs and without the five best weekends.

Limits of this in-sample read: the 21 fills that were touched but not served (265 − 244) are dropped before the cap; in real trading some of them would fill and take cap. A knock in the same bar as a later fill frees its place even if the knock happens after that fill, which is optimistic.
