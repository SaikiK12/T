# Critic: gap cost latest (2026-12-27)

Checked the page against both `summary.json` files, R510 FINDINGS, SLOT1 line 108, STATUS 200-214, archive 32-33. Recomputed from gap-cost rows (n=105). Median of 20 = mean of 10th and 11th.

## Recomputed (page matches)

- Median side $50: Kraken 12.294 bp (12.29); HL 6.613 (6.61).
- Median two-leg RT $50 and $250: 19.777 bp (19.78).
- Vol > $1M, n=20: median fund 0.2622 bp/day (0.26); median RT 12.365 (12.37; bullet 12.4).
- Gap ≥ 5%/yr and vol ≥ $10k: 51. Median repay days 14.05; 26 need > 14.
- Five POPCAT NOT SAGA MOODENG GALA: fund 6.950; RT 39.862; fund−RT/14 = 4.103 bp/day; 0.821 €. /30: 5.621; 1.124 €.
- Twenty: fund 3.757; RT 30.743; /14 = 1.561; 0.312 €. /30: 2.733; 0.547 €.
- Median |px_gap| after k-unit: 6.561 (6.6). |px|≥50: RUNE only. GALA RT 56.23.
- dYdX median side, 19 paired: 34.038 (34.04).

Live bucket `>1M` median 0.2694 is PUMP alone. True median 0.2622. Page 0.26 follows the rows. Euro = bp/day × 0.2. Cash 1.21 bp, 0.24 €.

## Flags

**Net.** Remainder figures are labelled “pas un net” / “avant prix”. R510 3.97 bp, 0.79 € is a measured net (`FINDINGS.md:19`, `:24`). No unlabelled net.

**Stake.** Cash, “Rien à mettre”, leverage 1. No new stake. SLOT1 8.92 vs 4.39: line 108.

**Citations.** FINDINGS 19 and 24 hold. FINDINGS 45 is **before fees** (18.0, 7.6); 23 and 12 with fees is line 46 only. STATUS 200-201 (R567) holds. STATUS 202-214 holds; 8.92/4.39 is line 108. Archive 32 holds; line 33 is local comparison, not Lau. DYDX2 line 182 holds.

**14-day gap lasts.** 0.82 € assumes it. Page says so. CEQ2 line 113: trailing mean R² 0.0875. Five names picked on that gap.

**May 0.82 € lead?** No. Not a net, ignores price, assumes persistence. STATUS En bref line 14 already leads with it. Owner number: cash 0.24 € and R510 0.79 € (0.68 € close charged).

## Other

dYdX table “20 markets”; JSON has 19 paired. RUNE ~70 bp, k-unit −9990 bp, Ichikawa figures, venue fee pages: not in the named files. Unchecked.

## Verdict

No recomputed Kraken–HL money figure is wrong. Faults that change the owner’s reading: **0.82 € must not lead**; **FINDINGS line 45 is pre-fee**; **dYdX 20 vs 19**. Stake (cash) stands.
