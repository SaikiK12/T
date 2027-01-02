# Capital time-sharing, venue haircut, and verification shrink (2027-01-02)

## Résumé pour le propriétaire
- **La question.** Chaque piste est comptée comme si elle bloquait les 2 000 € toute la semaine. Un seul compte gagne-t-il plus si les pistes qui ne se croisent pas se passent le même argent ? Et un haircut de plateforme, plus le rétrécissement de vérification de l'auditeur, laisse-t-il encore plus que le cash (0,24 € par jour) ?
- **Le compte honnête.** La seule paire mesurée qui ne se croise pas est le week-end américain et les nuits d'Asie, sur la même plateforme. Les nuits ont perdu **−0,69 € par jour**. Ensemble : **3,63 €**, moins que le week-end seul (**4,32 €**). Avec ou sans le rejet des rotations trop lentes, cette somme ne bouge pas : le passage se fait sur place, sans frais.
- **Les autres pistes se croisent.** Le loyer, l'ordre des humains, la secousse, le volontaire Kraken et l'assurance tiennent de l'argent aussi le week-end. Les additionner donne **14,54 €** sur cinq fois 2 000 €, pas sur un compte.
- **Les chiffres déjà lus ou corrigés ne sont plus rétrécis.** Le week-end à 4,32, après le seul haircut de plateforme, reste à **4,18 € par jour**. Les premiers chiffres du carnet, eux, passent par le rétrécissement : le 5,05 du week-end tombe à **0,26 €**, juste au-dessus du cash.
- Rien n'est misé. Levier 1. Aucun ordre. Aucune fenêtre scellée n'a été ouverte.

`python scripts/capital_share.py` relit les fichiers de résultats déjà écrits et imprime les tables. Les tests sont dans `tests/test_capital_share.py`.

## Chiffres retenus, et ceux qui restent disputés
Les quatre corrections de [la PR #218](https://github.com/SaikiK12/T/pull/218) sont relues dans les fichiers, pas dans le carnet. La PR n'est pas fusionnée : le carnet de cette branche dit encore 5,05, 2,43 et 3,44.

| Piste | € par jour retenus | Fichier | Encore disputé |
|---|---|---|---|
| Week-end, ordres servis à 700 $ | **4,32** | `experiments/far_still_v1/results/served.txt:4` | Le carnet dit 5,05. R1422 dit 4,16 sur des bougies de 4 h. R1427 : un ordre sur quatre n'était pas servi à 1 000 $ sur Kraken. |
| R1454, barre gelée 1 000 $ | **0,85**, t 0,94 | `experiments/resting_asia_weekend_v1/results/replay.txt:3` | 1,38 est la coupe à 700 $ après la lecture. t 0,94 sous la barre 1,69. |
| Humains, lecture gelée | **1,91**, t 3,02 | `experiments/people_patient_v1/results/read.txt:2` | Le carnet dit 2,43 (rejeu à 300 ms choisi après). Mars 2026 : **−14**. |
| Secousse, sortie au carnet | **1,91**, t 0,73 | `experiments/push_exit_v1/results/first.txt:17` | Le carnet dit 3,44. Sans les cinq meilleurs jours : **−0,39**. |
| R1452, indices et métaux | 1,18 | `experiments/resting_futures_v1/results/read.txt:3` | 0,38 sans les trois meilleurs week-ends. |
| Loyer R509/R510 | 1,10 sur l'année | `docs/STATUS.md:12-13` | 0,36 d'octobre à décembre. |
| Volontaire R1434 | 3,27, t 2,09 | `experiments/assignee_v1/results/read.txt:2` | Le critique : 0 à 3, milieu 1. Frais deux fois : −0,45. |
| Kraken week-end R1427 | 0,29, t 1,05 | `experiments/resting_kraken_v1/results/read.txt:4` | UNDECIDED, à peine au-dessus du cash. |
| Assurance, quatre monnaies | 0,98 | `experiments/vol_sale_v1/FINDINGS.md:11` | Les 25 dernières semaines : 0,02. La page demande environ 4 000 €. |
| Nuits d'Asie R1426 | −0,69 | `experiments/resting_asia_v1/results/read.txt:3` | LOSES. |

Dollars et euros sont comptés pareil, comme dans le carnet. Le cash de cette note est 0,24 € par jour sur 2 000 €.

## 1. Quand chaque piste tient le capital
Heures d'une semaine, lundi 00:00 UTC = 0. Horloge d'hiver pour New York.

| Piste | Plateforme | Fenêtre | Heures / 168 | Ce qui bloque l'argent |
|---|---|---|---|---|
| R1422/R1425 | trade.xyz | sam. 00:00 → lun. 04:00 UTC | 52 | ordres en attente, sortie lundi 04:00 |
| R1452/R1453 | trade.xyz | ven. 17:00 → dim. 20:00 New York | 51 | même compte trade.xyz |
| R1454 | trade.xyz | sam. 00:00 → lun. 03:00 UTC | 51 | même compte, mêmes jours |
| R1426 | trade.xyz | lun.–jeu., après la clôture d'Asie | 80 | ne croise pas le week-end américain |
| R1439/R1440 | Paradex + Lighter | 00:10–23:20 chaque jour | 168 | la moitié du capital sur chaque plateforme |
| R1449/R1450 | Hyperliquid | toute heure ; un fill tient ~4 h | 168 | le réveil peut tomber un samedi |
| R509/R510 | Kraken + Hyperliquid | les deux jambes, toute la semaine | 168 | le week-end ne peut pas prendre ce capital |
| R1434/R1435 | Kraken | présent dès qu'un lot peut arriver | 168 | le lot dure quelques secondes ; le capital doit être là |
| R592/R593 | Deribit + Lighter | vendredi → vendredi | 168 | la page dit ~4 000 € pour tenir avec les autres |
| R1427 | Kraken | même horloge que le week-end | 52 | établi, mais UNDECIDED |

Le week-end américain croise R1452 (49 h), R1454 (51 h), et toute piste ouverte 24 h sur 24 (52 h). Il ne croise pas R1426.

Les 4,32 € du week-end sont déjà une moyenne sur tous les jours de l'année, jours où l'argent dort compris. Ajouter une piste de semaine n'est juste que si cette piste ne tient pas d'argent pendant ces 52 heures.

## 2. Un compte de 2 000 €
### Rotations, frais et délais
Faits lus le 2027-01-02, ou déjà dans `docs/reviews/rebalance_20261223/facts.json`.

| Paire | Frais d'un aller | Délai retenu | Preuve |
|---|---|---|---|
| trade.xyz ↔ trade.xyz | 0 | 0 | même compte Hyperliquid |
| trade.xyz → Kraken | 1 $ + 0,0033 $ de gaz | ~25 min | docs Hyperliquid : « $1 fee… approximately 5 minutes » ; Kraken Arbitrum ~20 min |
| Kraken → trade.xyz | 1 USDC | ~25 min | Kraken, USDC Arbitrum One, 1 USDC, minimum 4, page du 2 décembre 2026 |
| trade.xyz → Paradex | 1 $ + un saut Ethereum | ~20 min | Paradex ne dépose en natif que depuis Ethereum |
| Paradex → trade.xyz | pas de frais Paradex ; gaz Ethereum | **jusqu'à 8 h** | docs Paradex : « Pending - L2 » peut prendre 8 h |
| Lighter → ailleurs | frais du retrait rapide non publiés | **1 396 s** | `GET /api/v1/withdrawalDelay` le 2027-01-02 |
| Deribit → ailleurs | frais variables, non chiffrés | non lu | page Deribit du 26 décembre 2026 : USDC seulement sur Ethereum |

Une rotation est rejetée quand le délai dépasse l'écart avant l'ouverture suivante, ou quand la paire n'a pas de prix.

| Rotation | Écart | Délai | Sort |
|---|---|---|---|
| week-end → nuits d'Asie, lun. 04:00 → 07:00 | 3 h | 0 | gardée |
| nuits d'Asie → week-end, ven. 03:00 → sam. 00:00 | 21 h | 0 | gardée |
| week-end → volontaire Kraken, lun. 04:00 | 0 | 25 min | **rejetée** |
| week-end → humains | 0 | 20 min | **rejetée** |
| humains → week-end, ven. 23:20 → sam. 00:00 | 0,67 h | 8,08 h | **rejetée** |
| week-end → loyer | 0 | 25 min (jambe Kraken) | **rejetée** |
| week-end → secousse | 0 | 0, même HyperCore | gardée sur le délai, **mais 52 h de chevauchement** |
| assurance → week-end | 16 h | jambe Deribit sans prix | **rejetée** |

### Les deux sommes
| Compte | Sans rejet | Avec rejet |
|---|---|---|
| **Honnête, un seul 2 000 €, pistes sans croisement** | **3,63** | **3,63** |
| Mécanique : on ajoute quand même les pistes dont la rotation est gardée, chevauchement compris | 11,09 | 5,40 |
| Somme naïve des pistes qui se croisent | 14,54 | 14,54 |
| Week-end, puis cash Kraken les jours creux, deux transferts par semaine | 4,20 | 4,20 |
| Week-end seul, argent laissé sur place | 4,32 | 4,32 |
| Cash | 0,24 | 0,24 |

Le rejet change la somme mécanique (11,09 → 5,40) et ne change pas la somme honnête. La somme mécanique n'est pas un compte : la secousse tient encore de l'argent le samedi.

Le cash des jours creux rapporte 0,166 € par jour. Les deux transferts coûtent 0,287 € par jour. Laisser l'argent sur trade.xyz bat ce va-et-vient.

### Pire baisse
Sur un seul compte, la baisse qui compte est celle de la piste qui tient l'argent. Le week-end servi a un pire week-end de **−656 bp**, soit **−131 €** sur 2 000 (`served.txt:4`). La secousse a une baisse de **−189 €** sur les 82 jours. Les humains : pire jour **−12,9**.

Les mois du carnet, additionnés comme si chaque piste avait ses 2 000 €, ont leur pire mois en mai 2026 : week-end −39, humains +9, loyer +29, secousse −6, somme **−7**. Cette somme décrit quatre comptes, pas un. Les mois du carnet restent ceux d'avant la PR #218.

## 3. Haircut de plateforme, et rétrécissement seulement sur un premier chiffre papier
**Règle de classement, figée avant toute lecture nouvelle.**
1. Un chiffre déjà issu d'une lecture gelée ou d'une correction a déjà pris son rétrécissement. On lui retire seulement le haircut de plateforme. Jamais les deux.
2. Un premier chiffre papier, pas encore lu ni corrigé, est multiplié par 0,08 (plateforme jeune) ou 0,22 (établie), puis on retire le haircut.
3. On classe par net décroissant. À égalité : le chiffre gelé avant le premier papier, puis le nom.
4. Survit : net au-dessus du cash, 0,24 €.

Haircut d'un jour = gain − (probabilité annuelle de faillite × part finale perdue × 2 000) / 365.

| Plateforme | Âge, taille, licence | p annuelle | Part perdue | Source |
|---|---|---|---|---|
| Kraken | depuis 2013, MiCA | 0,97 % | 0,25 | `venue_hazard_20261223.md:49` |
| Hyperliquid, Lighter | C4 | 5,2 % | 0,49 | même page, lignes 54 et 121 |
| trade.xyz / HIP-3 | premier marché xyz le 13 octobre 2025 ; pas de licence ; R1452 : « trade.xyz has no licence in France » | 5,2 %, plus le gel d'accès | 0,49 | C4 du labo ; FINDINGS R1452 |
| Paradex | France absente de la liste des personnes refusées, lue le 2027-01-02 ; aucune autorisation | 5,2 % **supposé** | 0,49 | pas de ligne Paradex dans les revues de danger |
| Deribit | hors C1 ; accès France non lu | 2,0 % **supposé** | 0,25 | classe C2 |

Le gel d'accès n'est pas une faillite. Il est montré à part, avec une probabilité **supposée** : 0, 5, 20 et 50 % par an, capital bloqué en entier.

L'auditeur a lu 70 paires « premier gain annoncé / gain vérifié », en lecture seule sur `b0eaaa5`. `shrink.csv` n'était pas encore dans ce dépôt. Chiffres donnés :
- médiane vérifié / annoncé = **0,26** (0,17 sur 28 familles) ;
- **41 %** finissent à zéro, en négatif, ou ARTIFACT ;
- plateformes jeunes : médiane **0,08** ; établies : **0,22**.

**Réserves.** Échantillon choisi à la main. Biais de sélection : une piste jamais relue n'entre pas. La médiane n'est pas le sort d'une piste. 0,26 et 0,08 ne s'additionnent pas : 0,08 est le cas jeune, déjà plus dur. Les 41 % ne sont pas un second facteur à multiplier après la médiane.

Les chiffres 4,32, 0,85, 1,91 et 1,91 sont dans la première ligne : lecture gelée ou correction. Le 5,05, le 2,43 et le 3,44 du carnet sont des premiers papiers.

| Rang | Chiffre | Stade | Facteur | Net €/jour | Au-dessus du cash ? |
|---|---|---|---|---|---|
| 1 | Week-end 4,32 | gelé / corrigé | 1 | **4,18** | oui |
| 2 | Volontaire 3,27 | gelé | 1 | 3,26 | oui, sur ce chiffre d'automne ; le critique dit 0 à 3 |
| 3 | Humains 1,91 | gelé | 1 | 1,77 | oui |
| 4 | Secousse 1,91 | corrigé, carnet | 1 | 1,77 | oui |
| 5 | R1452 1,18 | gelé | 1 | 1,04 | oui |
| 6 | Loyer 1,10 | papier déjà lu | 1 | 0,96 | oui |
| 7 | Assurance 0,98 | gelé | 1 | 0,84 | oui, mais la page demande ~4 000 € |
| 8 | R1454 0,85 | corrigé, barre 1 000 $ | 1 | 0,71 | oui, t 0,94 sous sa barre |
| 9 | Carnet volontaire 2,31 | premier papier | 0,22 | 0,49 | oui |
| 10 | Kraken week-end 0,29 | gelé, UNDECIDED | 1 | 0,28 | oui, de peu |
| 11 | Carnet week-end 5,05 | premier papier | 0,08 | 0,26 | oui, de peu |
| 12 | Carnet tendance 1,11 | premier papier | 0,22 | 0,23 | non |
| 13 | Carnet secousse 3,44 | premier papier | 0,08 | 0,14 | non |
| 14 | Carnet humains 2,43 | premier papier | 0,08 | 0,05 | non |
| 15 | Carnet assurance 1,07 | premier papier | 0,08 | −0,05 | non |
| 16 | Carnet peur 0,80 | premier papier | 0,08 | −0,08 | non |
| 17 | Nuits d'Asie −0,69 | gelé, LOSES | 1 | −0,83 | non |

Le haircut de faillite, à 5,2 % et 49 %, coûte 0,14 € par jour sur 2 000 €. Sur Kraken il coûte 0,013 €. Il ne remplace pas le rétrécissement d'un premier papier, et il ne se rajoute pas une seconde fois à un chiffre déjà lu.

Gel d'accès **supposé** à 20 % par an, sur les chiffres gelés, sans second rétrécissement : le week-end reste à 3,08 ; R1452 tombe à −0,06 ; R1454 à −0,39. À 50 %, les humains et la secousse passent sous zéro.

## Ce qui survit
- **Chiffres gelés ou corrigés, haircut seul :** le week-end, le volontaire, les humains, la secousse, R1452, le loyer, l'assurance, R1454, le week-end Kraken.
- **Premiers papiers du carnet, rétrécis puis haircut :** le volontaire à 0,49 et le week-end à 0,26 restent au-dessus du cash. Tendance, secousse, humains, assurance et peur non.
- **Partage du capital :** il ne relève aucun de ces chiffres. La seule piste libre en semaine a perdu. Le compte honnête reste 4,32 sur le week-end seul, 4,18 après haircut.

## Ce qui n'a pas été vérifié
- `shrink.csv` lui-même : l'auditeur ne l'avait pas encore poussé. Les médianes sont prises telles quelles.
- Le droit d'un résident français d'utiliser trade.xyz, Paradex, Lighter, Hyperliquid. Deribit n'a pas été lu.
- Le frais réel d'un retrait Deribit, et le frais du retrait rapide Lighter.
- Un découpage semaine / week-end des gains des humains, de la secousse et du volontaire : les fichiers de résultats ne le donnent pas, et les bandes de prix n'ont pas été rouvertes.
- La marge des ordres en attente sur trade.xyz.
- Le change EUR/USD.

## Proposition non demandée
Laisser les 2 000 € sur trade.xyz entre deux week-ends, plutôt que de les ramener chez Kraken pour le cash. Coût : environ 0,17 € par jour de cash non gagné. Arrêt : une piste de semaine, sur le même compte, qui batte ce cash après frais. Pourquoi maintenant : le va-et-vient coûte plus que le cash qu'il rapporte, et la seule piste de semaine déjà mesurée a perdu. Chance que ce compte arrive un jour à l'argent réel : faible. La lecture du week-end est en juin, et la plateforme n'a pas de licence en France. Le 4,32 déjà corrigé reste à 4,18 après le seul haircut ; ce n'est pas encore une mise.
