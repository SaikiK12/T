# PREREG: `resting_1x_v1` (R1457). The weekend resting account with gross notional capped at 2,000 EUR

- **Registry id:** R1457. **Family:** calendar. **Method:** M677 (parents M647, M667; rounds R1425, R1447).
- **Written:** 2027-01-02 (UTC), before any capped statistic. Never edited after the freeze.
- **Label:** in-sample, already-opened data, not a test. No sealed window is opened.

**In plain words.** The notebook's 4.32 EUR a day on 2,000 EUR is the served replay of R1425 on 49 weekends already read (`experiments/far_still_v1/results/served.txt:4`). That account is not leverage 1. This page writes the cap first: keep each lane's frozen per-fill size, take fills in time order, and skip any fill that would push gross notional above 2,000 EUR.

## Frozen sizes, read from the pages, used unchanged
The cap does not change a fill's size. Each lane keeps the share its frozen file already uses.

| Lane | Per-fill size | Cap on the number of fills | Source |
|---|---|---|---|
| R1422 `resting_weekend_v1` | 15% of capital | first 19 fills, so at most 2.85 of notional per euro | `experiments/resting_weekend_v1/PREREG.md:20`, `scripts/run_resting_weekend.py:22,61-64` |
| R1426 `resting_ns_v1` | 15% of capital | first 19 fills | `experiments/resting_ns_v1/PREREG.md:17` on `cursor/resting-fill-cost-d8f4` (lane not on this base) |
| R1425 `resting_fwd` | 30% of capital a line, isolated, 5x, 6% locked | 14 lines a closure | `experiments/resting_fwd/PREREG.md:13`, `scripts/run_resting_fwd.py:25,51-73` |

The 4.32 figure is R1425's served replay, so this recompute uses R1425's 30% (`scripts/run_resting_fwd.py:25`) and `served.py`'s account (`experiments/far_still_v1/results/served.py:24`). On 2,000 EUR that is 600 EUR of notional a fill. R1422 and R1426 are quoted so their 15% is not mixed into this account.

## The cap rule
- **Capital:** 2,000 EUR. **Gross cap:** notionals of fills still held, at any moment, at most 2,000 EUR.
- **Time order, first come first served.** A fill's time is the minute the 700 dollars beyond its price were reached (`served.py` column `minute`). Ties: earlier bar, then coin name, then side. The candle book of R1425 has no minute: there the time is the bar, then the frozen book's own emission order (`scripts/run_resting_fwd.py:69`).
- **Skip, do not choose.** Walk the fills in that order. Take a fill only if gross already held plus this fill's frozen notional is at most 2,000 EUR. Otherwise skip it. A skipped fill is never taken later. Fills are never ranked by gain, by dollars beyond, or by any later price.
- **Held** from the fill until the frozen exit (last trade before Monday 04:00 UTC), or until the frozen 15% knock ends the line (`scripts/run_resting_fwd.py:26,72-73`). A line that has ended frees its notional.
- **Size unchanged:** each taken fill still contributes `SHARE * (bare - cost)` with the frozen `SHARE` and `COST` of its lane. The knock stays the frozen 5x knock, so the uncapped served book can still print 4.32.
- **Served filter, same as the 4.32 line:** a fill counts only if at least 700 dollars traded strictly beyond its price. Unserved fills are left out before the walk, as `served.py:26` already does.
- **No cap:** the same served fills, no skip, must print the published 4.32.

## Window
The same 49 weekends as `served.py:21`: Fridays 2025-12-05 to 2026-11-06, `F.closures("2025-12-05","2026-11-06")`. Already opened by R1425 and R1447.

Not read: weekends from 5 December 2026 (R1411, R1416), and every 2027 closure (R1425, R1430, R1453, R1444, R1429). No file dated after 2026-11-09 is opened.

## What is printed
One line: EUR a day on 2,000 EUR at this cap, same annualisation as `scripts/run_resting_weekend.py:85` (`mean bp * 45/365 * 0.2`). Beside it, with no word:
- without the five best weekends;
- without the largest coin (the coin whose taken fills add the most to the account; a tie keeps the name that sorts first);
- costs at 1x, 2x and 3x of 7.85 bp;
- cash at 0.24 EUR a day.

Every figure is labelled **in-sample, already-opened data, not a test**.

## What this page does not do
No verdict word. No stake. No order. The forward companion of R1425 is a later page, with its own id, and it reads no 2027 data here.
