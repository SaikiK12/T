# FINDINGS: pendle_pt_v1 (R549). ARTIFACT: the exit index was read in raw units on 53 markets

**Verdict: ARTIFACT.** The frozen runner printed PROMISING with Y_book = 1.45 × 10¹³ bp per capital-day. That number
is a unit error, not a yield. No economic reading is drawn from this run. The forecasts F134 and F135 are void: their
event, the frozen rule's verdict, is undefined on a broken valuation.

## What happened
- The run (frozen 09bbd60d, run once on 2026-12-09 with `PYTHONPATH=.`; L102) read all 349 markets and wrote
  `results/markets.csv`, `by_year.csv` and `summary.json`.
- The headline was absurd, so I read the largest and smallest exit values in `markets.csv` before anything else.
  - The eight largest E were all near 10¹², on Midas (mAPOLLO, mMEV, mHYPER) and YieldFi (yUSD) markets.
  - Their index was about 1.1 × 10⁻¹² where the SY's own rate is about 1.1.

## The cause
- `SY.exchangeRate()` and `YT.pyIndexStored()` are in raw units: accounting-asset base units per SY base unit, times
  10¹⁸. When the SY and its accounting asset have different decimals, the rate read as a plain 18-decimal number is
  off by 10^(SY decimals − asset decimals).
- The YT pays `assetToSy(index, amountPY)` = amountPY × 10¹⁸ / index (`PendleYieldToken.sol`, quoted in the PREREG),
  so one PY base unit is one accounting-asset base unit. The value of one unit of face is therefore
  V = ratio × p_yield / I, with I = max(exchangeRate, pyIndexStored) / 10¹⁸ × 10^(SY decimals − asset decimals).
- The runner divided by the raw I. On the 53 markets whose decimals differ, V was 10^(SY − asset decimals) too large:

  | SY decimals / asset decimals | Markets | Factor |
  |---|---|---|
  | 18 / 18 | 233 | 1 |
  | 6 / 6 | 63 | 1 |
  | 18 / 6 | 47 | 10¹² |
  | 27 / 18 | 4 | 10⁹ |
  | 8 / 6 | 2 | 10² |

  - 34 of the 53 are in the book, and 28 of those redeemed "ok". Each one alone carries Y_book to absurd values.
  - The asset decimals are SY.assetInfo()'s, held in `data/pendle_census/accounting_20261209.csv` (column
    `asset_decimals`). The SY decimals are the run's own cached reads.
  - With the factor applied, every corrected index lies in 0.5-3, except three that are genuine share prices
    cancelled by their own yield-token price: Flux's fUSDC (0.022), atvUSDC (102.7) and eACRED (1,101.6).
- **Why the tests missed it.** The fake chain used 18 decimals everywhere, and the live market checked before the
  freeze had 18/18. A single end-to-end read of a 6-decimal market before the freeze would have shown it (L103).

## What was seen, and what follows
- **Seen:** the printed headline (verdict word, n 203, Y_book, the null's percentiles), the index, decimals and exit
  value of the eight largest and five smallest positions, and the count of mis-scaled markets. Nothing else was read.
  In particular the by-year table and the corrected yield were not computed.
- **Next:** R551 re-runs the same frozen rule with only the units fix, on the same universe and the same cached
  responses (`experiments/pendle_pt_fix_v1/`). It is a seen-data correction, not a blind test: its PREREG says what was
  seen.

## Files
| File | sha256 |
|---|---|
| `results/markets.csv` | a38a0950c392bf9cf90a787f8d5a88ef91ad2ac7019287a7d7de35a352b1d5e7 |
| `results/summary.json` | 480958ebc7ddaa8315cc1d0bdd5cedbbb0663f6595b68d3024f98221f12af915 |
| `results/raw.tar.gz` (the 2,718 cached responses; `results/raw/` is not tracked) | 9160ab04274229bcd506d7ba9accb60eaa12209ebf9c0f75e50fc3f8c94a92a3 |

## What could invalidate this reading
- A second unit error of the same kind elsewhere in the valuation (the previewRedeem ratio and the prices are in
  display units by construction; R551's critic re-checks them).

## Correction (2026-12-09, later the same day): the decimals rule above is not general
- "The cause" above says the index is off by 10^(SY decimals − asset decimals) wherever the decimals differ. That
  holds for the Midas, YieldFi, Flux and Concrete SYs of this universe, which follow the SY standard ("exchangeRate *
  syBalance / 1e18 must return the asset balance", `experiments/pendle_pt_fix_v1/source/IStandardizedYield.sol:96`).
- It fails on contracts that normalise their index to 10¹⁸ although their PT declares fewer decimals: xSolvBTC (SY
  18, PT 8) and RLP (SY 18, PT 6), two matured markets outside this universe, where the rule valued the PT at 0 and
  R549's code was right (L103).
- So no decimals field says which convention a contract follows. R551 measures the unit per market at its entry
  instead (`experiments/pendle_pt_fix_v1/`). The 53 count and the decimals table above stay as a description of the
  universe, not as the rule.
