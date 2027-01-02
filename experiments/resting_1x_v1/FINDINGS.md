# FINDINGS: `resting_1x_v1` (R1457). With gross capped at 2,000 EUR, the served weekend book prints 1.76 EUR a day

**Label: in-sample, already-opened data, not a test.** No sealed weekend was read. No verdict word.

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
