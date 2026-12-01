# DEVIATIONS: locked_carry_alts_v1 (R536)

## 1. The single run stopped on the first history coin (written 2026-12-01 13:10 UTC, before any re-run)
- **What happened.** `python scripts/run_locked_carry_alts.py --run` started at 13:09:40 UTC. The PREREG was
  verified and all 170 inputs matched. BNB, XRP and SOL (the three coins that decide) completed all three hurdles,
  and their rows are in `run.log`. On ADA, the first history coin, the run stopped with an `IndexError` in R335's
  `summarize()` (`scripts/run_locked_carry.py:177`). `results/summary.json`, `locks.csv` and `calendar.csv` were not
  written.
- **Cause.** R335's calendar summary takes percentiles of each calendar year's best offer. ADA's last quarterly
  expired on 2025-09-26, so 2026 holds no eligible hour and the percentile of an empty array fails. BTC and ETH always
  had a contract listed, so R335 never met this case. My tests did not cover it either.
- **What I saw before writing this.** The printed rows of BNB, XRP and SOL (`run.log`) are the decided statistics.
  No ADA, BCH, DOT, LINK or LTC number was printed.
- **What I do, and why it is not a second look at the decision.**
  - The decision uses only BNB, XRP and SOL at h = 3%, and their rows were complete before the stop. The verdict is
    read from those rows as printed.
  - The five history coins decide nothing (PREREG, "Decision"). To report them as promised, a post script
    (`scripts/run_locked_carry_alts_post.py`) re-runs the frozen code with one change: a calendar year with no
    eligible hour gets an empty calendar row instead of a percentile, and the engine, the books and the checks are
    untouched. It verifies the PREREG and every input hash first, as the frozen runner does.
  - Its BNB, XRP and SOL rows must equal `run.log` exactly. If any differs, the FINDINGS uses `run.log` and says so.
- **The frozen runner is not edited** (its hash is an input). This lane's files keep the crash in `run.log`.

## 2. Correction and outcome (written after the post run)
- The heading above first said 13:12 UTC. The file was written at 13:10:06 UTC (file time) and committed at 13:10:32
  (`7ab91ea0`); the post run started at 13:10:40.
- The post run's BNB, XRP and SOL rows equal `run.log` line for line (`diff` of the JSON rows: identical). The
  FINDINGS reads the verdict from those rows.
