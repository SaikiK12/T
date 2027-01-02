# Capital time-sharing, venue haircut, and verification shrink (2027-01-02)

## Résumé pour le propriétaire
- **Le titre.** Le week-end américain a donné **4,32 € par jour** brut, **4,18 €** après le seul haircut de plateforme. Les deux faiblesses du titre : **en échantillon**, et **pas à levier 1**. young venue (trade.xyz): out of the real-money ranking under rule 8. At leverage 1 (gross capped at 2,000 EUR, time order) the figure is 2.23 EUR/day in-sample, pending verification (PR #226), not a new lane. Verified/announced shrink for young venues: median 0.08 (docs/reviews/shrink_20270102/). Les mêmes 49 clôtures ont servi à choisir la règle des 200 bp (`experiments/resting_fwd/PREREG.md:24`). Le 4,32 est le rejeu servi au seuil de **700 dollars**, 244 fills sur 265 (`experiments/far_still_v1/results/served.txt:4`). Ce rejeu passe par R1425 (`experiments/far_still_v1/results/served.py:7` et `:25`, `run_resting_fwd`). La taille est celle de R1425 : 30 % du capital par ligne, isolé, à 5 fois, au plus 14 lignes (`experiments/resting_fwd/PREREG.md:13`, `scripts/run_resting_fwd.py:25`). Chaque ligne bloque 6 % du capital et risque au plus 6 %. Le notionnel brut monte jusqu'à 14 × 30 % = **4,2 fois** le capital. Sur 244 fills et 49 week-ends, 244/49 × 30 % fait environ **149 %** en notionnel cumulé, pas une exposition simultanée. Le seuil de 700 dollars est gelé : `experiments/resting_served/PREREG.md:11`, commit `4e89fda33` du 28 décembre 2026, avant le rejeu `1fe886ac1` du 31 décembre. La règle à 15 % par fill, 19 fills au plus, est celle de R1422 (`experiments/resting_weekend_v1/PREREG.md:20`) et de R1428 (`experiments/resting_ns_v1/PREREG.md:17` sur la branche de la PR #216). Ce n'est pas la règle du 4,32.
- **Le compte partagé.** Règle d'allocation : seulement une piste dont l'espérance après haircut est positive. Les nuits d'Asie ont perdu **−0,69 €** : elles sortent. Les autres pistes croisent le week-end. Le total partagé reste donc le week-end seul : **4,32 brut, 4,18 après haircut**, en échantillon, pas à levier 1. young venue (trade.xyz): out of the real-money ranking under rule 8. At leverage 1 (gross capped at 2,000 EUR, time order) the figure is 2.23 EUR/day in-sample, pending verification (PR #226), not a new lane. Verified/announced shrink for young venues: median 0.08 (docs/reviews/shrink_20270102/). The honest real-money shared total on established venues is currently not established: no lane on an established venue passes.
- **Trois sommes, trois listes.** 14,54 additionne sept pistes qui se croisent, sans frais. 11,09 additionne le week-end, les nuits, le volontaire, les humains, la secousse et le loyer, moins les frais de toutes les rotations listées. 5,40 garde le week-end, les nuits et la secousse après rejet des rotations trop lentes. Aucune de ces trois sommes n'est un compte de 2 000 €, sauf le titre 4,32 / 4,18. young venue (trade.xyz): out of the real-money ranking under rule 8. At leverage 1 (gross capped at 2,000 EUR, time order) the figure is 2.23 EUR/day in-sample, pending verification (PR #226), not a new lane. Verified/announced shrink for young venues: median 0.08 (docs/reviews/shrink_20270102/).
- **Le classement publié ici est rétrospectif.** Il a été écrit après la lecture des chiffres. La règle pour les pistes futures est à part, dans [`capital_rank_fwd_20270102.md`](capital_rank_fwd_20270102.md).
- Rien n'est misé. Aucun ordre. Aucun fichier gelé n'a été modifié. La PR #218 est fusionnée : le carnet dit maintenant 4,32 pour le week-end et 0,85 pour R1454. young venue (trade.xyz): out of the real-money ranking under rule 8. At leverage 1 (gross capped at 2,000 EUR, time order) the figure is 2.23 EUR/day in-sample, pending verification (PR #226), not a new lane. Verified/announced shrink for young venues: median 0.08 (docs/reviews/shrink_20270102/).

`python scripts/capital_share.py` imprime les tables. Les tests sont dans `tests/test_capital_share.py`.

## Chiffres retenus
| Piste | € par jour | Levier | Pic brut | Brut moyen | Fichier |
|---|---|---|---|---|---|
| Week-end servi, R1425, seuil 700 $, en échantillon | **4,32** brut, **4,18** après haircut. young venue (trade.xyz): out of the real-money ranking under rule 8. At leverage 1 (gross capped at 2,000 EUR, time order) the figure is 2.23 EUR/day in-sample, pending verification (PR #226), not a new lane. Verified/announced shrink for young venues: median 0.08 (docs/reviews/shrink_20270102/). | pas levier 1 : 30 % a ligne, 5x, 14 lignes ; 6 % bloqué et risqué par ligne | 420 % si les 14 lignes sont ouvertes ensemble | ~149 % notionnel cumulé (244/49 × 30 %), pas simultané | `far_still_v1/results/served.txt:4` |
| R1454, barre 1 000 $ | 0,85, t 0,94 | pas levier 1 : 30 % a fill, 8 fills | 240 % | la lecture figée dit 3,49 fills ; le rejeu à 1 000 $ ne redonne pas le compte | `resting_asia_weekend_v1/results/replay.txt:3` |
| Humains, lecture gelée | 1,91, t 3,02 | pas levier 1 : lot = 2 fois l'argent d'un côté | 200 % | inconnu | `people_patient_v1/results/read.txt:2` |
| Secousse, sortie au carnet | 1,91, t 0,73 | 40 lignes de 50 | 100 % | inconnu | `push_exit_v1/results/first.txt:17` |
| R1452 | 1,18 | pas levier 1 : 50 % a fill, 8 fills | 400 % | 2,00 fills × 50 % = 100 % du capital par week-end, simultané inconnu | `resting_futures_v1/results/read.txt:2` |
| Loyer R509/R510 | 1,10 | 1x du capital des deux jambes | 100 % | 100 % | `docs/STATUS.md` |
| Volontaire R1434 | 3,27 | pas levier 1 : 4 000 $ tenus | 200 % | inconnu | `assignee_v1/results/read.txt:2` |
| Tendance, depuis 2025 | **0,44 à 0,55** | les positions prennent un sixième du capital | inconnu | ~17 % | `big_trend_v1/FINDINGS.md:18` |
| Kraken week-end R1427 | 0,29 | 15 % a fill | inconnu | inconnu | `resting_kraken_v1/results/read.txt:4` |
| Nuits d'Asie R1426 | −0,69 | 15 % a fill | inconnu | inconnu | exclue : espérance négative |

On ne divise pas 4,32 par 5 pour en faire un résultat à levier 1. young venue (trade.xyz): out of the real-money ranking under rule 8. At leverage 1 (gross capped at 2,000 EUR, time order) the figure is 2.23 EUR/day in-sample, pending verification (PR #226), not a new lane. Verified/announced shrink for young venues: median 0.08 (docs/reviews/shrink_20270102/). Cette page ne recalcule pas ce 2,23.

Depuis la PR #224, le carnet porte 1,91 pour les humains et pour la secousse, et 0,44 à 0,55 pour la tendance. Disputé encore : mars 2026 des humains −14 ; secousse, sans les cinq meilleurs jours −0,39 ; volontaire, le critique dit 0 à 3 ; R1454, t 0,94 sous la barre 1,69.

## 1. Quand chaque piste tient le capital
| Piste | Fenêtre | Heures / 168 |
|---|---|---|
| Week-end américain | sam. 00:00 → lun. 04:00 UTC | 52 |
| R1452 | ven. 17:00 → dim. 20:00 New York | 51 |
| R1454 | sam. 00:00 → lun. 03:00 UTC | 51 |
| Nuits d'Asie | lun.–jeu. après la clôture | 80, sans croiser le week-end américain |
| Humains, secousse, loyer, volontaire, assurance | toute la semaine, ou présents dès qu'un lot peut venir | 168 |

## 2. Un compte de 2 000 €
**Allocation.** Une piste entre seulement si son espérance après haircut est positive. Une piste perdante ou arrêtée est exclue. Deux pistes qui se croisent ne s'additionnent pas. Les frais de transfert ne sont comptés que pour les pistes de la somme. Un frais inconnu reste inconnu.

| Somme | Pistes | Frais | Chiffre | Un compte ? |
|---|---|---|---|---|
| Titre | week-end seul | 0 | **4,32** brut, **4,18** après haircut, en échantillon, pas levier 1. young venue (trade.xyz): out of the real-money ranking under rule 8. At leverage 1 (gross capped at 2,000 EUR, time order) the figure is 2.23 EUR/day in-sample, pending verification (PR #226), not a new lane. Verified/announced shrink for young venues: median 0.08 (docs/reviews/shrink_20270102/). | non pour l'argent réel : règle 8 |
| 14,54 | week-end, humains, loyer, secousse, volontaire, R1452, R1454 | aucun | 14,54 | non, sept comptes |
| 11,09 | week-end, nuits, volontaire, humains, secousse, loyer | frais de toutes les rotations listées, 0,73 €/jour | 11,09 sans rejet | non, chevauchement |
| 5,40 | week-end, nuits, secousse | frais des rotations gardées, 0,14 €/jour | 5,40 avec rejet | non, la secousse croise le samedi |

Avec ou sans rejet, le titre ne bouge pas : la seule piste ajoutable sans croisement était perdante, donc exclue.

Frais connus : Hyperliquid 1 $ et environ 5 min ; Kraken USDC Arbitrum 1 USDC ; Paradex jusqu'à 8 h, sans frais de plateforme. **Inconnus, pas zéro :** frais du retrait rapide Lighter ; frais variable Deribit ; délai de crédit Deribit. Le gaz Ethereum de 0,02 $ est une hypothèse, pas une mesure.

Week-end puis cash Kraken les jours creux : 4,20, sous 4,32, parce que deux transferts coûtent 0,29 € par jour et le cash des jours creux rapporte 0,17. Pas levier 1. young venue (trade.xyz): out of the real-money ranking under rule 8. At leverage 1 (gross capped at 2,000 EUR, time order) the figure is 2.23 EUR/day in-sample, pending verification (PR #226), not a new lane. Verified/announced shrink for young venues: median 0.08 (docs/reviews/shrink_20270102/).

Pire week-end servi : −656 bp, −131 € sur 2 000, au levier de la règle, pas à levier 1.

## 3. Haircut, et rétrécissement seulement sur un premier papier
Haircut d'un jour = gain − (probabilité annuelle × part perdue × 2 000) / 365. Kraken 0,97 % et 0,25. Plateformes jeunes 5,2 % et 0,49, classe C4 du labo.

Les médianes de rétrécissement viennent de [`docs/reviews/shrink_20270102/`](shrink_20270102/README.md), fusionné par la PR #223. Médianes : 0,26, 0,08 jeune, 0,22 établie, 41 % à zéro ou pire. Échantillon choisi à la main.

Un chiffre déjà lu ou corrigé ne reprend que le haircut. Un premier papier du carnet reprend le rétrécissement puis le haircut. Le 4,32 du carnet, depuis la fusion de #218, est le chiffre corrigé : il ne se rétrécit plus. young venue (trade.xyz): out of the real-money ranking under rule 8. At leverage 1 (gross capped at 2,000 EUR, time order) the figure is 2.23 EUR/day in-sample, pending verification (PR #226), not a new lane. Verified/announced shrink for young venues: median 0.08 (docs/reviews/shrink_20270102/).

| Rang rétrospectif | Chiffre | Stade | Net | Au-dessus du cash ? |
|---|---|---|---|---|
| 1 | Week-end 4,32 | corrigé, en échantillon | 4,18 | oui au-dessus du cash, pas levier 1. young venue (trade.xyz): out of the real-money ranking under rule 8. At leverage 1 (gross capped at 2,000 EUR, time order) the figure is 2.23 EUR/day in-sample, pending verification (PR #226), not a new lane. Verified/announced shrink for young venues: median 0.08 (docs/reviews/shrink_20270102/). |
| 2 | Volontaire 3,27 | lecture de 3 mois, haircut seul | 3,26 | oui, pas levier 1 |
| 3 | Humains 1,91 | gelé | 1,77 | oui, pas levier 1 |
| 4 | Secousse 1,91 | corrigé | 1,77 | oui |
| 5 | R1452 1,18 | gelé | 1,04 | oui, pas levier 1 |
| 6 | Loyer 1,10 | papier lu | 0,96 | oui |
| 7 | Assurance 0,98 | gelé | 0,84 | oui, marge non comptée |
| 8 | R1454 0,85 | corrigé | 0,71 | oui, pas levier 1 |
| 9 | Carnet volontaire 2,31 | premier papier, × 0,22 | 0,49 | oui |
| 10 | Tendance 0,44 | vérifié, bas de fourchette | 0,43 | oui |
| 11 | Kraken week-end 0,29 | gelé | 0,28 | oui, de peu |
| | Carnet assurance 1,07 | premier papier, × 0,08 | −0,05 | non |
| | Nuits −0,69 | gelé | −0,83 | non, exclue |

Ce rang a vu les chiffres avant d'être écrit. Il ne prouve rien pour une piste future.

## 4. Ce qui est en cours ailleurs
Cette page ne calcule pas le couple week-end et liquidations Kraken, et ne rejoue pas le week-end à levier 1.

- Le compagnon R1435 à levier 1, et la fréquence de chevauchement avec le week-end, sont à l'agent `bc-e44bc9c8`.
- Le rejeu du week-end à levier 1 est dans la PR #226, R1457. Le chiffre cité ici, 2.23 EUR/day in-sample, pending verification (PR #226), n'est pas un chiffre vérifié.

Tant que la lecture R1435 n'est pas revenue, le titre reste 4,32 brut et 4,18 après haircut, les deux en échantillon et pas à levier 1. young venue (trade.xyz): out of the real-money ranking under rule 8. At leverage 1 (gross capped at 2,000 EUR, time order) the figure is 2.23 EUR/day in-sample, pending verification (PR #226), not a new lane. Verified/announced shrink for young venues: median 0.08 (docs/reviews/shrink_20270102/).

## Ce qui n'a pas été vérifié
- La lecture R1435, encore à l'agent `bc-e44bc9c8`.
- Le 2.23 EUR/day in-sample, pending verification (PR #226).
- Frais Deribit et retrait rapide Lighter.
- Droit d'un résident français d'utiliser trade.xyz.

## Proposition non demandée
Ne pas additionner le volontaire au week-end sur un seul compte tant que le transfert prend plus longtemps que la tenue du lot. Coût : on laisse le volontaire de côté. Arrêt : un moyen de garder 2 000 $ sur Kraken sans retirer l'argent du week-end, ce qui demande 4 000 €, pas 2 000. Chance d'arriver à l'argent réel : faible. Le 4,32 est en échantillon et pas à levier 1, et trade.xyz n'a pas de licence en France. young venue (trade.xyz): out of the real-money ranking under rule 8. At leverage 1 (gross capped at 2,000 EUR, time order) the figure is 2.23 EUR/day in-sample, pending verification (PR #226), not a new lane. Verified/announced shrink for young venues: median 0.08 (docs/reviews/shrink_20270102/). The honest real-money shared total on established venues is currently not established: no lane on an established venue passes. Le chevauchement chiffré du couple attend l'agent `bc-e44bc9c8`.
