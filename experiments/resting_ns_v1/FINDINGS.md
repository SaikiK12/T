# Waiting orders on the 14 index, commodity and FX contracts. UNDECIDED

The page was frozen as R1426 on 2026-12-28. While this read was running, the working branch assigned R1426 to the Asian weekday nights. The frozen page is left as written. The register keeps R1426 for Asia and records this read as R1428, method M650.

[Page](PREREG.md) frozen on 2026-12-28, read once the same day ([output](results/read.txt)). Week-ends from 13 November 2026 were not opened.

## Résumé pour le propriétaire
- **Par jour, sur 2 000 €, après frais :** 0,31 € (not leverage 1) sur 24 week-ends déjà ouverts par R464 (cash 0,24 €). Erreur trop grande : ce n'est pas établi. Sans le meilleur week-end, 0,12 € (not leverage 1), sous le cash.
- **Ce qui s'est passé :** l'euro, la livre, le yen, le S&P 500 et le Nasdaq n'ont jamais été servis à 2 %. Les 70 remplissages sont tous sur le pétrole, le gaz, les métaux. Le pétrole brut et le Brent perdent.
- **Pas de mise.** La règle qui attend reste celle des actions (R1422, 4,16 € par jour sur ses 26 week-ends, not leverage 1).

## Numbers (2,000 euros, after 7.85 bp a fill; € a day figures are not leverage 1)
| | bp of capital a week-end | t | € a day (not leverage 1) |
|---|---|---|---|
| **24 week-ends R464 had opened** | **+12.5** | **0.76** | **0.31** |
| without the best week-end | +5.0 | | 0.12 |
| costs twice | +9.0 | 0.55 | 0.22 |
| filled only 20 bp beyond | +9.4 | 0.59 | 0.23 |
| orders at 50 bp | −9.1 | −0.50 | −0.23 |
| orders at 100 bp | +3.9 | 0.19 | 0.10 |
| without GOLD | +11.6 | 0.71 | 0.29 |

70 fills, 59% above zero, middle +41 bp, worst −706, best +574. Three week-ends had no fill. Forecasts: PAYS 0.12, no; LOSES 0.40, no.

By contract, fills and mean bp before costs: CL 17 −43, BRENTOIL 15 −30, HO 6 +180, NATGAS 15 +87, COPPER 3 +144, SILVER 6 +66, PALLADIUM 4 +79, GOLD 2 +79, PLATINUM 2 +23. EUR, GBP, JPY, SP500, XYZ100: 0 fills.

## What is weak
1. These week-ends were already opened for the Sunday fade. The read is gate 0.
2. 24 week-ends cannot tell 12 bp from 0.
3. Copper's +144 rests on 3 fills.
4. The 7.85 bp charge is the share book's; these books were not walked here.
5. A 2% wait never fills on FX or the two indices: the distance copied from the share book is the wrong size there. Trying 50 bp after the read lost money.

## What it changes
The waiting order stays a share-book rule at 200 bp. The 14 markets stay closed at that distance. Costs of the share book are measured beside this read: [cost](../../docs/reviews/better_bp_resting_20261228/cost.txt), [own cost](../../experiments/resting_weekend_v1/results/own_cost.txt). A later page asked 1% on indices, metals and currencies over an unread winter and said PAYS narrowly ([R1452](../resting_futures_v1/FINDINGS.md)); that is a different distance, a different window, and a different id. This read stays R1428, UNDECIDED.
