# R1424: the same waiting orders on seven long week-ends never read. PAYS

[Page](PREREG.md) frozen on 2026-12-28 after [R1422](../resting_weekend_v1/FINDINGS.md) and [R1423](../resting_lighter_v1/FINDINGS.md), read once the same day ([output](results/read.txt)).

## Résumé pour le propriétaire
- **La question.** Les week-ends de jour férié américain (trois jours fermés au lieu de deux) avaient toujours été laissés de côté. Si des ordres en attente sont payés parce que personne ne peut se couvrir quand New York est fermé, ils doivent l'être là aussi.
- **La réponse :** oui, sur six des sept. Sur 2 000 € : environ 4,5 € par jour après frais (cash 0,24 €), le pire de ces week-ends −19 €. Sept week-ends seulement, et le dernier, début septembre, a perdu.
- **Pas de mise.** Mêmes réserves que R1422 : prix passés, aucun ordre à nous.

## Numbers
| | mean | t | deviation | worst |
|---|---|---|---|---|
| **a fill, ideal hedge, after 11.85 bp** (decides) | **+98 bp** | **4.1** | 63 | −10 |
| the same without its five best contracts | +93 | 2.9 | 84 | −53 |
| account without a hedge, bp of capital a week-end | +182 | 3.4 | 144 | −94 |
| the same without the best week-end | +148 | | | |

157 fills, 75% above zero, worst −671. From +155 a fill in January to −10 in September: 155, 138, 154, 62, 132, 54, −10.
Forecasts: PAYS 0.55, yes; LOSES 0.10, no.

## What is weak
1. Seven numbers. The word is on the hedged mean a fill, which nobody can hold; the account says the same with a larger error.
2. The gain a fill goes down as the year goes, as in R1422. Contracts also grow from 17 to 67, so the mix changes: a reading, not a test.
3. Same program, same candles, same platform as R1422: a fault in them would be here too. A second program and made-up markets were run on R1422, not here.
4. The first four hours of three of these closures were inside an average of R1422's and R1423's controls (written on the page before the freeze).

## What it changes
The forward page ([R1425](../resting_fwd/PREREG.md)) takes the long week-ends in: 5 of its 23 closures.
