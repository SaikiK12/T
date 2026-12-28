# R1423: the same waiting orders in Lighter's book. PAYS

[Page](PREREG.md) frozen on 2026-12-28 before [R1422](../resting_weekend_v1/FINDINGS.md) was read, read once just after it ([output](results/read.txt)).

## Résumé pour le propriétaire
- **La question.** Le gain vu sur trade.xyz vient-il de cette plateforme seulement, ou du fait que New York est fermé ? La même règle, sans rien changer, sur une autre plateforme qui ne prend pas de frais.
- **La réponse :** il y est aussi. Sur 2 000 € : environ 2,9 € par jour après frais sur les mêmes 26 week-ends (cash 0,24 €), 1,8 € sans le meilleur. Un seul week-end, le 16 octobre, en fait 40 %.
- **Ce n'est pas une deuxième preuve :** ce sont les mêmes jours et les mêmes actions, et les deux comptes bougent ensemble (0,73).

## Numbers (2,000 euros, after 7.85 bp a fill)
| | bp of capital a week-end | t | worst | € a day |
|---|---|---|---|---|
| **26 week-ends** | **+119** | **2.3** | −182 | **2.94** |
| without the best | +73 | | | 1.81 |
| without its three best | +54 | 2.6 | −182 | 1.33 |
| with an ideal hedge | +87 | 3.3 | −61 | 2.15 |
| last winter, 18 | +63 | 2.4 | −182 | 1.55 |
| since 18 September, 8 | +246 | 1.6 | −112 | 6.06 |
| without its five best contracts | +73 | 1.8 | −124 | 1.81 |
| the Sunday order on the same week-ends | +15 | 1.5 | −67 | 0.36 |
| *New York open, two windows of the week* | *−173; −198* | *−1.6; −1.7* | | |

65% of the week-ends above zero; six of the 26 had no fill. Forecasts: PAYS 0.24, yes; LOSES 0.24, no.

## What is weak
1. **One week-end is 41% of the total** (16 October, 48 fills). Without it the account is +73 with t 3.1: the word stands.
2. Few contracts last winter (10 to 18), 78 fills.
3. The money traded in the bar of each fill was not checked here. The same rule with one order a side, which asks for 3,000 dollars in the bar, gives +72 bp on 49 closures (t 2.8) against +202 on trade.xyz ([design of R1425](../resting_fwd/results/design.txt)).
4. The rule loses when New York is open, on both platforms: not proven (t about −1.7), but it is the sign the reading asks for.

## What it changes
Lighter is read beside trade.xyz on the forward page, and does not decide: half of the money there would lower the past gain and raise nothing.
