# FINDINGS: carry_reselect_v1 (R541). Re-choosing R275's carry book each year on past data (from a menu chosen with hindsight) earned +8.3%/yr at 2x cost out of sample (NW t 3.08, 2023-2026) and beat equal weight in 2024-2026 (t 2.74); at 3x cost its t is 1.89, below the 2.0 bar

**Verdicts** (frozen rule, `PREREG.md`, "Trials and decision"):

| Trial | Statistic | Verdict |
|---|---|---|
| T1 (the pick pays, 2023-2026) | pick1 +8.29%/yr at 2x, NW t 3.08 (lag 20) | **PICK_PAYS** |
| T2 (best book against all, 2024-2026) | pick1 − ew, NW t 2.74 | adds |
| T2b (best ten against all, 2024-2026) | top10 − ew, NW t 2.58 | adds |
| Selection | | **SELECTION_ADDS** |

- **The run.** One run on 2026-12-03, from PREREG `fdff3890`. The freeze was pushed in `08d40818` before the run.
  All 23 inputs matched (`run.log`).
- **Reproduction of R275:** on the 240 kept books, every per-book statistic matches to 0.000. Three pass flags differ
  through R275's family-wide reality check, as the pre-check found.
- **Gate 0, seen data, in a universe chosen with hindsight.** No money moves on this.
- **T1 is pooled** over 2023-2026 (`PREREG.md:105`). The script's docstring says "every hold year"; the code applies
  the pooled rule, and the script is a frozen input, so it stays as it is. Read per year, 2023 would fail (t 0.03).
- **Aggregation check, not an engine check:** I recomputed the 2024 pick and its out-of-sample net from the engine's
  own daily file. The same book (gate+hyperliquid L3d th20% K3, NW t 9.99) gives +9.14%/yr, and ew +2.19%, as the run
  does. The room's critic recomputed the 2025 and 2026 picks and the pooled t's with its own Newey-West, and every
  value matched (`docs/reviews/room_20261203/critic_r541_findings.md`).

## Numbers (`results/summary.json`, `run.log`)
**By year, 2x cost (annual %, NW t lag 20), read first:**

| Hold year | pick1 | top10 | ew | pick1 − ew | top10 − ew |
|---|---|---|---|---|---|
| 2023 (80 binance+gate books) | +0.02 (0.03) | +0.60 (0.60) | −3.97 (−3.36) | +4.00 (5.60) | +4.58 (7.68) |
| 2024 (240 books) | +9.10 (2.91) | +9.32 (4.23) | +2.09 (0.98) | +7.00 (4.60) | +7.23 (7.42) |
| 2025 | +8.45 (2.32) | +3.50 (1.47) | +2.58 (0.86) | +5.87 (1.41) | +0.92 (0.29) |
| 2026 (to 09-30) | +17.96 (1.62) | +20.19 (1.77) | +7.87 (1.23) | +10.10 (1.28) | +12.33 (1.67) |

- **Best year's share.** Weighted by days, 2026's nine months give 43% of pick1's sum over the four years, 2024 29%,
  2025 27% and 2023 0%. For pick1 − ew, 2026 gives 31%.
- **Calendar years against hold years.** This table groups rows by the calendar year of their date. Each hold
  period's last row is dated January 1 of the next year, so it lands in the next calendar year: one day per year
  moves. That is why 2026's ew here (+7.87%) differs slightly from the 2026 hold period's +7.84% below.
- **Signs.** pick1 − ew and top10 − ew are positive in 4 of 4 years. Four years are at most four independent pieces of
  evidence: four signs out of four has a one-sided sign-test p of 1/16.

**Pooled:**

| Series | 2x, 2023-2026 | 3x, 2023-2026 | 2x, 2024-2026 |
|---|---|---|---|
| pick1 | +8.29%/yr, NW t 3.08 (lag 10: 3.27; lag 40: 2.93) | +5.21%, t 1.89 | +11.29%, t 3.18 |
| top10 | +7.63%, t 2.92 | +5.29%, t 2.01 | +10.19%, t 2.94 |
| ew | +1.76%, t 1.03 | −3.54%, t −2.04 | +3.87%, t 1.74 |

**Each decision** (in-sample = all the book's rows up to the date):

| Date | Eligible | pick1 (NW t) | In-sample | Out of sample | EB prediction | Rank of pick1 among eligible, out of sample |
|---|---|---|---|---|---|---|
| 2023-01-01 | 80 | binance+gate L14d th5% K20 (6.71) | +8.28% | +0.01% | +8.17% | 55th percentile |
| 2024-01-01 | 240 | gate+hyperliquid L3d th20% K3 (9.99) | +24.18% | +9.14% | +22.96% | 89th |
| 2025-01-01 | 240 | gate+hyperliquid L14d th20% K5 (7.98) | +16.12% | +8.45% | +15.03% | 79th |
| 2026-01-01 | 240 | binance+hyperliquid L7d th5% K3 (7.34) | +9.65% | +17.99% | +9.40% | 80th |

- **Realized shrink s** (pooled out-of-sample over day-weighted in-sample): **0.556**. Four decisions, so no
  interval is given; decision by decision the ratio was 0.00, 0.38, 0.52 and 1.86.
- **Which prediction of the pick's next-year net erred least** (mean absolute error, annual points, day-weighted):
  "keep half" 4.62; empirical Bayes 9.34; "keep all" 9.93. These are scored on the same four decisions that give s.
- **Empirical Bayes barely shrank.** The posterior sat within 1.2 points of the in-sample net each year (2024: 1.22),
  because the spread across books (τ 5.7-9.0%/yr) is large against each book's standard error.
- **Random-pick placebo** (500 draws, one random eligible book per date): 11.8% of random picks did as well as
  pick1 over all years (Monte Carlo SE about 1.4 points), and 13.2% as well as top10 (2024-2026: 12.8% and 15.4%).
  This is pick1's rank among random picks (about the 88th percentile), not a p-value. Random picks' pooled nets run
  from −7.8% (5th percentile) through +0.7% (median) to +13.0% (95th).
- **The iid-t ranking** (reported): its picks were K = 3, 10, 20 and 20 (binance+gate L14d th5% K3 in 2023, then
  binance+hyperliquid L7d th5% K10, gate+hyperliquid L14d th5% K20, binance+hyperliquid L14d th5% K20). pick1 +4.88%
  (t 4.35), top10 +5.17% (t 3.56); verdict PICK_PAYS / SELECTION_NEUTRAL; realized shrink **0.372**.
- **The card's own rule, fixed** (gate+hyperliquid L14d th5% K20; the room's critic, rerun by me): measured the same
  way on its own rows at the 2024-2026 decisions, s = **0.48** (ratios 0.50, 0.29, 0.76). R275 chose this rule on the
  whole window, so this is the decline in time of a fixed rule, with no selection in it.
- **CSCV probability of backtest overfitting:** 0.009 on the 240 books (2023-05-26..2026-10-01, 1,225 days) and
  0.0001 on the 80 binance+gate books (2021-01-23..2026-10-01, 2,078 days). CSCV has no purge here, and the books
  share coins and venues.

## What it says (my reading; only the verdict lines are decided)
- **Within these three venue sets, choosing the rule from past data kept an edge.** Each year the chosen book sat above
  the median book out of sample (55th to 89th percentile). The chosen book and the best ten were ahead of holding every
  book in each of the four years, but only 2023 and 2024 are significant on their own: pick1 − ew t 5.60, 4.60, 1.41
  and 1.28, top10 − ew t 7.68, 7.42, 0.29 and 1.67.
- **About half the in-sample level survived the choice.**
  - s = 0.56 for the NW-t ranking and 0.37 for the iid-t ranking, each from four decisions.
  - "Keep half" erred least of the three predictions, scored on the same four decisions.
  - The A cards' rule (gate+hyperliquid L14d th5% K20) was R275's best by 1x t among the books that passed R275's
    gate; this iid ranking applies no gate. The card's fixed rule declined to 0.48 of its level by itself, with no
    selection. Whether the cards' haircut sits nearer 0.37 or 0.56 is not established.
  - Thorp's "at most half the in-sample level" is not too cautious on this evidence.
- **The level moved in time, with all books at once.** Shrinking each book toward the other books (empirical
  Bayes, the James-Stein form) predicted only slightly better than no shrinking (9.34 against 9.93, on four decisions).
  - From in-sample to the next year, the pick moved −8.3, −15.0, −7.7 and +8.3 points; the equal-weight book moved
    −9.8, −10.7, −4.4 and +3.3, the same sign in all four years.
  - A move shared by every book cannot be seen by shrinking toward the mean book.
  - A plausible reading of CASI's question "Which others?", untested here: for this rule, the "others" to learn from
    are the book's own later years, not its neighbours.
  - So, as a lead, the sizing shrink is a time haircut, measured at 0.37-0.56 on this seen window, and not an
    empirical-Bayes pull toward the mean book.
  - **Checked later the same day** (`docs/reviews/reading_chain_20261203.md` §7): the shared move is in the averages.
    Book by book, the next-year errors are mostly each book's own (the part shared by all books in a year is 0-29% of
    their variance), and in 2025 the binance+gate books rose while the Hyperliquid books fell.
- **The ranking statistic decides the verdict.** By NW t the picks were K = 20 in 2023, then concentrated books (K = 3
  or 5) with higher nets, and the selection adds. By iid t the picks were K = 3, 10, 20 and 20, with lower nets, and
  the selection is neutral. The NW ranking was fixed before the run (the pre-freeze critic's row 15), but a rule change
  of this kind is exactly what a single walk-forward path can flatter (López de Prado, pitfall 9).
- **Costs decide whether it is money.** At 3x (21 bp per leg-side) the pick earns +5.2% with t 1.89, and the
  equal-weight book loses 3.5%. Binance, Gate and Hyperliquid legs are not measured at the books' sizes, and K = 3-5
  books hold few, wide-spread coins, where thin books cost the most (R498, 33 thin Gate contracts hedged on Binance at
  $5k: 141.8 bp a pair by taker, 34.9 by resting the Gate leg).
- **A low PBO says the ranking is stable, not that the top book's level is.** By calendar year 2023-2026, 19%, 30%,
  48% and 20% of the 240 books lost money at 2x. The CSCV statistic ranks by in-sample Sharpe, and the best Sharpe
  lands above the median out of sample almost always. That is consistent with the selection result and says nothing
  about the level.

## What could invalidate it
1. **Hindsight in the universe.** The 560-book grid, the venues and the 240 kept after the MEXC exclusion were all
   chosen after R275 was read. The walk-forward removes look-ahead in the choice, not in the menu.
2. **Gate 0, seen data.** R275 read every day of this window.
3. **Costs.** Unmeasured at size on these venues; at 3x the pick's t is 1.89. On R390's thin Gate contracts, R498
   measured about 71 bp a leg-side by taker and 17 by resting the Gate leg (one crossing per venue at $5k), against
   14 and 21 here at 2x and 3x. Which coins the picks trade was not measured.
4. **One year carries much.** 2026's nine months give 43% of the pick's sum; 2023 gives none.
5. **Four years.** The pooled t treats 1,369 days as the sample; four years are four draws of the regime.
6. **The ranking statistic.** The selection verdict depends on NW against iid t (ADDS against NEUTRAL).
7. **The data.** Several folders were extended or rebuilt after R275 (`scripts/lab_board.py`, section 3). The
   reproduction is exact on R275's own statistics, but R275's daily rows were never saved, so the daily rows here
   could not be compared with R275's.
8. **The empirical-Bayes posterior** assumes independent books; the 240 share coins and venues.

## Forecasts (`registry/forecasts.csv`)
| Forecast | Event | P | Outcome |
|---|---|---|---|
| F085 | T1 PICK_PAYS | 0.60 | 1 |
| F086 | SELECTION_ADDS | 0.10 | 1 |
| F087 | SELECTION_HURTS | 0.10 | 0 |
| F088 | s below 0.5 | 0.50 | 0 (0.556) |
| F089 | PBO below 0.5 | 0.60 | 1 |

F086 (0.10, outcome 1) was the low-probability call. I wrote it from the portfolio family's base rate (0 of 8). On
this evidence the persistence of parameter quality was underrated, but one outcome does not calibrate a bin.

## Trials
- 3 (gate 0), counted by `registry.program_trials()` from this row.
- **Forks not counted there:** the ranking lag (20; lags 10 and 40 were reported for T1 only), NW against iid t, a
  ranking by the mean alone (not run), the 2024 universe, the 560-book grid and the MEXC exclusion.

## What it changes (each as a lead, not a rule)
- **Chain step 4 (sizing):** s enters as a time haircut between 0.37 and 0.56 (the card's fixed rule alone: 0.48),
  not as an empirical-Bayes pull toward the mean book.
- **The A cards:** their rule is the iid-style choice (among gate-passing books). A yearly re-choice by NW t would
  have picked K = 3-5 books from 2024 on, with higher nets; their costs were not measured. That is a forward-test
  candidate only after the coins they hold and those coins' costs at size are measured, not a change to the frozen
  December reads.
