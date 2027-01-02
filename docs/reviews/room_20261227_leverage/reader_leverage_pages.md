# Reader: leverage numbers on Kraken + Hyperliquid carry pages (2026-12-27)

**Task:** extract only; no decision. **seen_rounds:** `leverage` / `levier` hits include STATUS, STRATEGY_BOOK, open_questions SLOT2, sizing/rebalance/allocator reviews, MODE_EMPLOI, live_carry_cause, levcarry_v1, x_carrylife_v1.

## Extraction table

| Page | Leverage stated | Window | Net / bp·day assumed | path:line | Quote |
|------|-----------------|--------|----------------------|-----------|-------|
| STATUS (stake) | **1** (mise 1) | En bref 27-12 | R510 net 0,79 €/j (3,97 pb @1x cited nearby) | `docs/STATUS.md:16` | « Levier de la mise : toujours 1. » |
| STATUS (archive) | Mise **1**, not **1,5** | Binance+HL ~3,5 a ; K+HL **9 mois** @1,5x « aurait tenu » | Mois par mois **règle fixe, 2x** (pb/j) fév–sep | `docs/STATUS.md:202-209` | « Levier de la mise 1 : 1, et non 1,5 » ; « Kraken + Hyperliquid seul aurait tenu à 1,5x, mais sur neuf mois seulement » |
| STRATEGY_BOOK A1 | **levier 1** (was 1,5 before 22-12) | IS 2025-12..2026-11 @1x ; R510 20-11–19-12 | R510 **3,97 pb/j @1x** | `docs/STRATEGY_BOOK.md:80` | « **levier 1** (1,5 avant le 22-12) » |
| open_questions SLOT2 | Strict: **1**; max L **2,3** K+HL @5 slots, 3d | K+HL **274 j** ; Binance+HL **1225 j** | F550: net stake up to **1,5×** (forecast) | `docs/reviews/open_questions.md:109` | « strict reading: leverage 1 » ; « Largest leverage … **2.3** on both accounts of Kraken + Hyperliquid (one year) » |
| sizing_v2 (R928) | Demi-Kelly **1,5x**; « **2x** reste raisonnable » | **297 j** 2025-12-08..2026-09-30 | T1 posterior **1,69 bp/j** @1x | `docs/reviews/sizing_v2_20261223.md:12-24` | « demi-Kelly reste à **1,5x** » ; « **2x** reste un levier raisonnable » |
| sizing (R871) | Half-Kelly **1,5x**; barbell **1,5x**; v2 **41% @2x** | R508 book ; Oct-2025 crash test | +4,35 / +2,08 pb/j directions @**2x costs** ; log growth **1,59/2,35/3,07/4,13** @1/1,5/2/3x | `docs/reviews/sizing_20261223.md:18-95` | « Le demi-Kelly donne donc **1,5x** » |
| rebalance | Band rule **1x / 1,5x / 2x** | 20 coins **juin 2022–sep 2026** | Excess @2k€: **+1,13 / +2,00 / +2,87** pb/j @1/1,5/2x (allocator level assumed) | `docs/reviews/rebalance_20261223.md:15-30` | « **8,9 à 2x**, aucune liquidation » |
| MODE_EMPLOI | Mapping **1x** ; barbell **1,5x** ; carry **≤2x** | 297 j (sizing_v2) ; été → **~1,1x** | — | `docs/guides/MODE_EMPLOI_CARRY.fr.md:52-117` | « **1x** sur les deux comptes » ; « levier fixe, **2x au plus** » ; « demi-Kelly à **1,5x** » |
| allocator_v4 | CARRY sleeve **36–42% @2x**; barbell **3,6% @1,5x** | IS 343 j ; posterior **1,33±0,86** bp/j @1x | +114 €/yr @10k default | `docs/reviews/allocator_v4_20261223.md:25-316` | « **37% @2x**, +114 € » ; half-Kelly **1,50x** ; allocator « picks **2x** » |
| levcarry_v1 R280 | Forward **1x**; cross safe **1** or **2** by book | Per-book days 507–2078 | Net %/yr at safe L (e.g. +21,59 @1x / +18,72 @2x R279 B) | `experiments/levcarry_v1/FINDINGS.md:4-29` | « forward lanes stay at **1x** » ; R279 B `cross_daily` **2** |
| live_carry_cause §Levier | Maps disagreements (no new number) | — | — | `docs/reviews/live_carry_cause_20261227.md:112-131` | « STATUS : levier 1 » vs « sizing_v2 : **2x** raisonnable » vs « allocateur : **2x** » |
| x_carrylife_v1 R943 | **1x / 2x / 3x** scales on book capital | Gate0 **2025-12-31..2026-09-29** ; 273 book days | **6,21 / 5,75 / 5,29** bp/j book @1/2/3x | `experiments/x_carrylife_v1/FINDINGS.md:10-12` | « Net **6.21 / 5.75 / 5.29 bp/day** … at **1x / 2x / 3x** » |
| xfund_eea_fast R510 | Measured @**1x** | **30 j** 20-11–19-12-2026 | **net_book 3,97** pb/j ; pire **−23,7** pb | `experiments/xfund_eea_fast/FINDINGS.md:15-19` | « **3.97** … **Worst** … **−23.7** » |
| yields_20261203 | Stake scaling **1,5×** ; cash hurdle | Refreshed 22-12 | Cash **1,21 bp/j** (4,42% bill) ; old **1,13** | `docs/reviews/yields_20261203.md:10-24` | « cash is now **1.21 bp a day** » ; table **1.13 bp** @`run_carryhurdle.py:9` |

## Disagreements (extracted)

1. **Stake account leverage:** STATUS / A1 / SLOT2 strict reading = **1x** vs MODE (**1x** mapping vs **≤2x** operate vs **1,5x** barbell) vs sizing_v2 (**1,5x** half-Kelly, **2x** « reasonable »).
2. **1,5x history:** A1 and yields still reference **1,5x** (stake limit or scaling); STATUS 22-12 says **not 1,5** for mise 1, while noting K+HL alone « aurait tenu » **1,5x** on **9 months** only.
3. **SLOT2 vs STATUS:** margin simulation gives **L≥2,3** on K+HL (5 pairs, 274d) but strict stake rule **1** because Binance+HL fails **1,5**.
4. **Allocator @2x vs stake 1x:** v4 allocates **~37–42%** of wealth to carry at **2x** account leverage; STATUS stake leverage remains **1** (different objects; both written).
5. **R280:** cross-margin **2x** safe on some non–K+HL books; pre-commit still **1x** forward.
6. **Summer regime:** sizing_v2 / allocator: f*/2 **~1,1x** on 122 summer days vs **1,5x** HOLD on 297 days.

## Not found / unclear on these pages

- **levcarry_v1:** no row labeled Kraken+Hyperliquid; R278 A is Gate+HL (**1x** safe cross).
- **allocator_v4 @2x:** portfolio weight × account leverage, not « levier de la mise 1 ».
- **x_carrylife 2x:** scales **book capital** returns, not liquidation-safe account leverage.
- **STATUS « mois par mois … 2x »:** reporting axis (cost/leverage scenario), not stake lever.

*Reader lane; no new stats; sealed journals not opened.*