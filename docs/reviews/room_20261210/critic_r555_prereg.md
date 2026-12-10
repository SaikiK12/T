# Critic of R555 lst_fwd_v1 before the freeze (Haiku, 2026-12-10)

A Haiku critic read `experiments/lst_fwd_v1/PREREG.md` (draft), `scripts/run_lst_fwd.py`, `tests/test_run_lst_fwd.py`
and `.github/workflows/claude-lst-fwd-read.yml`, read-only. It ran `power` and the tests, and recomputed R553's
numbers from `experiments/lst_discount_v1/results/`. It did not fetch, run `scheduled`, or open any journal.
Its findings are summarised with their quotes. My checks and actions follow.

## Report (findings as returned)
- **Verified, no finding:**
  - the power table, all seven rows, reproduced exactly;
  - 19 tests OK;
  - no fetch before the due date (`fetch` and `read` both check `due`);
  - no day at or after the window end requested (`range(FAIR_FROM_MS, end, D)` and `assert d < end`);
  - `.read_started` created after the fetch and before the compute;
  - no look-ahead in the fair (closes k-168..k-1) or the quote (last close before the hour; post-fill quote live from
    the next minute);
  - R553 figures: 47 trips, 754 days, 24 full, 14.7 bp, 0.47 bp a day, 11.6 full a year;
  - the commit scope is `experiments/lst_fwd_v1/results` only.
1. **BLOCKING.** The Inputs table is empty, and there is no sidecar.
2. **BLOCKING.** A crash after `.read_started` spends the stage with no summary. Example: a repeated header row raises
   `ValueError: could not convert string 'open_time' to float64` in the loader. The PREREG's "Caught by the candle
   check as VOID_DATA" is not what the code does. A crashed interim with no summary also lets the final run.
3. **BLOCKING.** `due()` has no upper bound. The monthly fallback line could read the 182-day interim late, for
   example on 2027-07-14, and a STOP would skip the final. This contradicts "the final runs alone".
4. **BLOCKING.** The error rates (α 0.07, the DEAD and STOP rates in F152) use R553's in-minute flags. The decision
   uses the wider window flags. "The power is a floor" holds for power only.
5. MINOR.
   - The quarters drop 2026Q3's zero: two empty quarters, not one.
   - "818 BNSOL" is the quote column, 817.6 SOL, about 755 BNSOL.
6. MINOR. "`.read_started` is created after every file is fetched and checked": the candle check ran after it.
7. MINOR. A CHECKSUM 404 is accepted silently ("none published").
8. MINOR. Missing fair-input days (2026-12-04..10) are not counted. The check requires only one hour before START.
9. MINOR. `yields_20261203.md:10` gives 1.13 and 1.52, not 0.39.
10. MINOR. The power timeline uses 25 blocks and drops trips after day 749.
11. MINOR. If all pushes fail, the stage reads again. "One read" means one committed read.
12. **Kinder than the data.** "The margin is fixed by the fee arithmetic, not fitted" omits that it was chosen after the
    pilot's counts at -30/-5.
13. **Kinder than the data.** "BNSOL held in 2025 and 2026 (0.71, 0.89, upper model)". On the full-fill subset it is
    2025 0.58 and 2026 about 0.36, under the bar, with a 2026 full share of 40% against 82% in 2025.
14. **Kinder than the data.** "The interim already stops a dead pair at half-time". The STOP fires at ≤ 1 full trip;
    it is 0.075 under a half margin.
15. **Kinder than the data.** "Lower bound": the full-trip filter is ex post with no queue, so it is not a bound.
16. **Kinder than the data.** F152's "0.75 × 0.5" is not in the table (0.39-0.45).
- **Blind zones not listed:**
  - the post-only guard uses the last trade, not the book;
  - the exit leg's window can run for days.
- **Not checked by the critic:**
  - `lab.prereg.freeze`;
  - the seen_rounds pages;
  - the base rate and registry ids;
  - the 2026-11-10 format check;
  - the venue probe log;
  - GitHub's 60-day rule;
  - a live Binance file.

## My checks and actions
- **1: fixed at the freeze.** The Inputs table holds five files.
- **2: fixed.** `build` (the loader and candle check) now runs before `_start`, so a loader error starts nothing.
  A crash after the start writes `summary.json` with VOID_ERROR and the error's type. Tests:
  - `test_a_loader_failure_starts_nothing`;
  - `test_a_crash_after_the_start_is_recorded`.
- **3: fixed.** The interim is skipped from 2027-08-12 (60 days after due); the final then runs alone. Test:
  `test_late_interim_is_skipped_and_the_final_runs_alone`.
- **4: fixed.** `power` prints a second block with every trip full. The PREREG gives both tables. Read at the matching
  true yield, false PROMISING at a true 0.23 is 0.037-0.097 (in-minute flags) and 0.081 (all full). So α 0.04-0.10
  holds under both; the power at a true 0.46 is 0.56-0.64.
- **5, 6, 7, 9, 11: fixed in the PREREG text.**
- **8: fixed.** A missing fair-input day now voids the read (`fair_input_days_missing`). Test:
  `test_a_missing_fair_input_day_voids`.
- **10: no change.** The effect is small; it is stated in the PREREG.
- **12-16: fixed.** I recomputed 13 myself from R553's files:

  | Year | Full trips | All trips | Net of full trips | Full-fill yield |
  |---|---|---|---|---|
  | 2024 | 2 | 10 | 30 bp | 0.39 bp/day (76 days) |
  | 2025 | 14 | 17 | 210 bp | 0.59 |
  | 2026 | 8 | 20 | 114 bp | 0.36 |

  π went from 0.25 to 0.20, P(PROMISING) from 0.21 to 0.18, F152 to 0.38 and F153 to 0.50. "Lower bound" became
  "full-fill yield".
- **Blind zones added:** the post-only guard and the multi-day exit window.
- **23 tests pass** after the fixes.
