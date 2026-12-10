# Critic of R553 lst_discount_v1 FINDINGS after the run (Haiku, 2026-12-09)

A Haiku critic recomputed every number in `experiments/lst_discount_v1/FINDINGS.md` from the result files, read-only.
Its report is summarised by finding, with its exact quote and value. My checks and actions follow.

## Report (findings as returned)
- **Verified, no finding:**
  - the yield table at 1x (+0.92, +0.87, +0.52, -0.53 bp/day; 0.18, 0.17, 0.10, -0.11 € a day);
  - the positive-day shares and worst months, and the 2025-26 rates (+0.80, +0.69, +0.21);
  - every by-year cell, trip count and best-year share (0.46, 0.41, 0.37);
  - the frozen decision table and all 16 cost cells;
  - the fitted gross ranges (WBETH 15.03-33.58, BNSOL 22.69-31.00, median 30.0), with no negative gross in any row;
  - the Poisson diagnostic (SE 0.077, 0.134, 0.078; t 1.65, 3.94, 6.1);
  - the fill-check shares and 344 fills with a trade through, and the tail-week nets (+12.29, +1.99);
  - the denominator (1,271 of 1,279 days on WBETH, 754 of 762 on BNSOL).

  The PASS follows the frozen gates on three rows.
1. Lower bound 24/47 and 28/45, bounds 0.468 and 0.322: matches.
2. **BLOCKING.** "the fill check ... does not change the verdict". Under the partial-fill bound, WBETH fitted
   (0.32) is under the 0.39 bar. Only BNSOL fitted (0.47) clears it, and the gates were not recomputed on that
   subset.
3. MINOR. The stake (0.7 WBETH, 15 BNSOL) is assumed. WBETH's bound is 0.37 at 0.5 WBETH and 0.29 at 1.0; BNSOL's is
   0.55 at 10 BNSOL. State it as a range.
4. MINOR. WBETH Gemini 2025-26 "-0.32" is -0.327, so -0.33.
5. MINOR, favourable. "My Fermi of 5-20 trips a year was right (13-22)". Recomputed: 12.9 and 22.8 a year, but WBETH
   ran 7 in 2025 and 3 in 2026, below the range.
6. MINOR, favourable. The headline adds cash to the overlay although the idle capital is not cash. The 1.52 was not
   opened.
7. MINOR, favourable. "F133 ... happened" counts an in-sample PASS as the resolution of a forward-looking forecast.
8. MINOR. The pilot's 48-60% is not in the results. "Floors" holds only because trips below the stake count as zero.
9. Not checked: the PREREG hashes, the 1.52 source, the pilot figures.

## My checks and actions
- **2: verified and fixed.** I recomputed the frozen gates on the full-fill subset:

  | Row | Trips | bp/day | t | Best year | Poisson t vs bar |
  |---|---|---|---|---|---|
  | BNSOL -30/0 | 24 | 0.469 | 49.5 | 0.59 | 0.83 |
  | WBETH -30/0 | 28 | 0.315 | 25.8 | 0.52 | -1.26 |

  The verdict line and the weakest link now say that only BNSOL fitted holds up under partial fills, with weak count
  evidence.
- **3: fixed.** The bound is given over 0.5-1.0 WBETH (0.28-0.36) and 10-20 BNSOL (0.47-0.55), from my own rerun.
- **4, 5, 7: fixed.** -0.33; the Fermi sentence names the recent WBETH counts; F133 is marked as resolved on an
  in-sample read.
- **6: fixed.** The overlay section states the question's framing, gives both rows' sums, and keeps the idle-capital
  caveat.
- **8: no change.** The 48-60% is quoted from the pilot page (`lst_discount_count_20261208.md`, "The bounce"), and
  the zero-count assumption is stated in the bound's definition.
