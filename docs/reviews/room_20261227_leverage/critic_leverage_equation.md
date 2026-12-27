# Critic: leverage equation note (2026-12-27)

Read of `docs/reviews/leverage_equation_20261227.md` and `docs/STATUS.md` lines 14-16. Each cited line was opened. No sealed journal. No order.

## Verdict

CLEAN for the money figures. No sentence allows a stake or a leverage above 1.

## Lines opened

| Cite | Opened line holds |
|---|---|
| yields line 11 | 1.21 bp, 0.24 € |
| R510 FINDINGS line 19 | 3.97 |
| R510 FINDINGS line 26 | 3.38 |
| R510 FINDINGS line 87 | 1.8 bp, 0.36 € |
| allocator v4 line 14 | 1,33 pb |
| STRATEGY_BOOK line 78 | 1,8 pb, 0,36 € |
| SLOT2 open_questions line 109 | 2.3 ; 1.06 and 1.32 ; 0.90 and 0.93 |
| STATUS lines 210-212 | leverage 1 |
| STRATEGY_BOOK line 80 | levier 1 |
| morning_room line 332 | Kraken+HL K5/3d 2.31 / 2.25 |
| sizing_v2 lines 13 and 24 | 1,5x ; 2x |
| allocator line 25 | @2x |
| MODE_EMPLOI line 83 | 2x au plus |
| rebalance lines 30-31 | +2,87 ; hypothèse |
| fresh_sum line 6 | +1.85 |
| one_account line 13 | +0.70 |
| R595 FINDINGS line 8 | +3.51 |
| STATUS lines 97-98 | 3,51 ; frein coût |
| STRATEGY_BOOK lines 350, 353, 356 | 2,17 ; 0,72 ; pas une preuve |
| STRATEGY_BOOK line 333 | 1,64 |
| R943 PREREG line 48 | Costs 7 / 14 / 21 bp per leg-side (1x / 2x / 3x) |
| measure_slot_margin.py line 6 | L = 1 / max(m N - results) |

## Arithmetic

3.97 × 0.20 = 0.794 → 0.79 €. Times 1.5 = 1.19. Times 2 = 1.59.
3.38 × 0.20 = 0.676 → 0.68. Times 1.5 = 1.01. Times 2 = 1.35.
1.33 × 0.20 = 0.266 → 0.27. Times 1.5 = 0.40. Times 2 = 0.53.
1.8 × 0.20 = 0.36. Times 1.5 = 0.54. Times 2 = 0.72.
Rounding of 0.01 € does not change the owner's figure.

## Four questions

- R943 2x is a cost: "Costs 7 / 14 / 21 bp per leg-side (1x / 2x / 3x)."
- R595 verdict: "UNDECIDED after costs (t 1.99 for a bar of 2)". 3.51 is on FINDINGS line 8. 2026 is +1.29 on line 13, quoted by STATUS line 97.
- POOL4: "Ce que ce n'est pas | une preuve".
- STATUS lines 14-16: "Pas de mise. Levier de la mise : toujours 1."

## Smaller notes, not blocking

- The reader report `reader_live_yields.md` cites some STATUS lines from before the new bullet was inserted. The note itself cites the current lines.
- 3.51 € is for 2,000 € of contracts, not a proved net on the owner's stake.
