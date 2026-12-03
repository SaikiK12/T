# Critic on R541's FINDINGS (room 2026-12-03, Haiku critic 2)

The critic returned its report as a message, not a file (its instructions were read as forbidding files). I saved its
text here and added my verification under each row. Its scratch scripts are in the session scratchpad
(`room_20261203/critic2/recompute.py`, `books.py`, `card.py`).

## Numbers
- **Values:** every number on the page matches `results/summary.json` or the critic's own recomputation. The critic
  recomputed from `cache/engine/daily.csv` with its own Newey-West, without importing the lab.
- **Its recomputation:**

  | Item | Page | Critic |
  |---|---|---|
  | 2024 pick's trailing NW t / OOS net | 9.99 / +9.14 | 9.995 / +9.137 |
  | 2025 pick | 7.98 / +8.45 | 7.979 / +8.446 |
  | 2026 pick | 7.34 / +17.99 | 7.336 / +17.991 |
  | pick1 − ew, 2024-2026 | t 2.74 | t 2.742 |
  | top10 − ew | t 2.58 | t 2.584 |
  | pick1 NW t, 2023-2026 | 3.08 | 3.080 |
- **Verdicts:** the frozen rule is applied correctly.

## Findings, with my check
| # | Where | Finding (critic) | My check | Applied |
|---|---|---|---|---|
| 1 | title | The +8.3% is four different picks stitched, not "R275's best book". "All 240" is wrong for 2023 (80). t 2.74 is 2024-26 only. 3x t 1.89 is below the 2.0 bar | Correct on all four points | Title rewritten |
| 2 | :17 | "Independent check" reuses the engine's own daily file | Correct: it checks the aggregation, not the engine | Renamed |
| 3 | :63 | The iid picks are K3, K10, K20, K20, not "K = 20 and K = 10" | Correct (2023 pick is K3, `FINDINGS.md:64`) | Fixed |
| 4 | :71 | "beat holding every book" in each year hides 2025-2026's t of 0.29-1.67 | Correct | Year t's given |
| 5 | :73-76 | MAE is scored on the same four decisions that define s. 0.37 is not the card's own s: the card's fixed rule gives 0.48 | I reran `card.py`: 0.48 (3 decisions, 2024-2026). But the card's rule was chosen on the whole window, so its 0.48 is time decay with no selection in it. The ordering "0.37 is nearer" is not established | Rewritten: card 0.48 reported, ordering untested |
| 6 | :79 | EB 9.34 against 9.93 is marginally better, not "no better" | Correct: 6% on four decisions | Fixed |
| 7 | :83 | CASI's "Which others?" is not answered by four decisions | Correct | "A plausible reading, untested" |
| 8 | :87 | The 2023 NW pick is K20 | Correct | Fixed |
| 9 | :88 | Two of four iid picks are K20 | Correct | Fixed |
| 10 | :130-131 | K3-5 wrong for 2023; "higher cost" not measured | Correct | Fixed |
| 11 | :130 | R275 chose among gate-passing books; this iid ranking applies no gate | Correct (`xfund_v1/PREREG.md:120-131`) | Added |
| 12 | :95-96 | "Many books trade rarely or lose" is not measured | I recounted: 19%, 30%, 48%, 20% of the 240 books lose at 2x by calendar year 2023-2026. "Trade rarely" was not measured | Shares given, "trade rarely" dropped |
| 13 | :58 | 2024's gap is 1.22 points | Correct | Fixed |
| 14 | :61 | The placebo share is a tail share of 500 draws, not a p-value; its Monte Carlo SE is about 1.4 points | Correct: √(0.118 × 0.882 / 500) = 0.014 | Reworded with the SE |
| 15 | :89 | The earlier critic asked for a mean / NW-SE ranking, not run | **Not applied.** The earlier critic's row 15 asks to "rank on NW t (lag ≥ 20), and show both rankings" (`critic_chain_r541.md:30`), NW and iid, which the page does. NW t is the mean over its NW standard error. A ranking by the mean alone is a different statistic; it is listed as an untested fork (row 16) | Fork listed |
| 16 | :125 | The 3 frozen trials leave out the forks: lag 20, NW against iid, the 2024 universe, the 560-book grid | Correct | Forks listed beside the count |
| 17 | `scripts/run_carry_reselect.py:12`, `:190` | The docstring says T1 is read "every hold year"; the frozen T1 is pooled (`PREREG.md:105`) | Correct. The code applies the pooled rule. The script is a frozen input, so it is not edited; the page says T1 is pooled | Noted on the page |
| 18 | :73-76 | s has no interval | Correct. With four decisions a bootstrap would be decoration; the page gives the per-decision ratios (0.00, 0.38, 0.52, 1.86) | Ratios given |

## Missing caveats the critic listed (beyond the rows)
- **The picks' contents, not reported:** per-pair contribution and coin count for the K3-K5 picks. Not measured; it
  is the decisive observation for costs (see below).
- **Costs at size:** R498's thin Gate legs cost about 71 bp a leg-side by taker, against 14 bp at 2x here. The page
  now says it.
- **Ranking lag:** fixed at 20 for the ranking. Lags 10 and 40 were reported for T1 only. Listed as a fork.
- **CSCV:** it has no purge, and the books share a common factor. Added to the PBO line.
- **The title** says "chosen from past data only" while the menu was chosen with hindsight. Fixed in the title.
