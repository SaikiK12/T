# Carry Kraken + Hyperliquid, levier, et ce que la table laisse dehors (2026-12-27)

Mesure de cause, pas une lecture de livre. Les journaux scellés (R509, R1416 et les autres) n'ont pas été ouverts.
Aucun ordre. Les chiffres viennent de [`live_carry_cause_20261227/summary.json`](live_carry_cause_20261227/summary.json),
relevé public du 2026-12-27 17:03 UTC : financement horaire Kraken (`relativeFundingRate`) et Hyperliquid, 14 jours,
336 heures de chaque côté quand la pièce est mesurée. Le rendement annualisé est la moyenne horaire × 24 × 365.
L'écart en points de base par jour du capital des deux jambes est cet écart annualisé / 365 × 10 000 / 2.
Ce n'est pas un net : ni prix, ni carnet, ni frais.

Cash : 1,21 pb par jour, 0,24 € sur 2 000 € ([yields](yields_20261203.md), bon du Trésor à 3 mois, 2026-12-18).

## Résumé pour le propriétaire

- **Argent réel : toujours cash.** Rien ici ne change la mise.
- **Le carry vit encore dans les petites pièces, pas dans les grandes.** Sur les 20 pièces à plus de 1 M$ de volume
  Kraken en 24 h, l'écart médian de financement vaut **0,27 pb par jour** du capital des deux jambes, soit **0,05 €**
  sur 2 000 €, sous le cash. Sur les 55 pièces sous 100 k$, la médiane vaut **1,85 pb** (**0,37 €**), avant frais.
  Les 20 plus grands écarts de la table font **4,37 pb** (**0,87 €**) avant frais ; 19 de ces 20 pièces sont sous
  100 k$. R508 l'avait déjà écrit : 97 % du rendement venait des pièces sous 100 k$
  ([FINDINGS](../../experiments/xfund_eea_v1/FINDINGS.md), lignes 13-14 et 66-71). Aujourd'hui la même coupure est
  encore là. Le dernier net mesuré reste R510 : 3,97 pb par jour, 0,79 €, du 20-11 au 19-12
  ([fiche A1](../STRATEGY_BOOK.md)). La lecture qui décide reste R509, vers le 17-02-2027.
- **Le levier 10 autorisé par une règle ne paie pas plus.** La mise 1 est à levier 1
  ([fiche A1](../STRATEGY_BOOK.md), SLOT2). Monter le levier multiplie aussi la jambe qui saute. Les pages de sizing,
  d'allocateur et le guide portent maintenant cette règle en tête : voir plus bas.
- **Deux cryptos cotées des deux côtés ne sont pas dans la table de 111 :** MNT et PONS. Ce n'est pas nouveau
  ([R877 PREREG](../../experiments/x_shortsel_v1/PREREG.md), ligne 37). PONS est dans la liste `NOT_CRYPTO` du
  runner gelé, à côté d'actions, alors que Kraken le classe aujourd'hui `tradfi: false`, catégorie DeFi. Un nom
  n'est pas un livre. Rien n'est rouvert.
- **Samsung et l'euro :** l'écart de financement sur 14 jours est à nouveau large. R1409 et KGAP1 ont déjà lu ces
  noms. Pas de nouveau test.

## Chiffres

| Mesure | Valeur | Unité |
|---|---|---|
| Table R508 | 111 | pièces |
| Mesurées, 336 h des deux côtés | 106 | pièces |
| Sans historique Kraken, contrat absent de la liste live | 5 | ACE, PEOPLE, PIXEL, PNUT, USUAL |
| Écart médian, 106 pièces | 8,29 | %/an |
| Écart ≥ 5 %/an | 70 / 106 | pièces |
| Long Kraken, sur les 106 mesurées | 66 / 106 | pièces |
| Hyperliquid entre 8 et 14 %/an | 31 / 106 | pièces |
| Hyperliquid négatif | 34 / 106 | pièces |
| Kraken négatif | 58 / 106 | pièces |
| BTC, écart | 4,47 | %/an ; sous le seuil de 5 % |
| ETH, écart | 3,30 | %/an ; sous le seuil de 5 % |
| Médiane, volume Kraken > 1 M$ (20 pièces) | 0,27 pb/j ; 0,05 € | capital deux jambes, financement seul |
| Médiane, volume Kraken < 100 k$ (55 pièces) | 1,85 pb/j ; 0,37 € | idem, avant frais |
| Moyenne des 20 plus grands écarts | 4,37 pb/j ; 0,87 € | idem, avant frais ; 19/20 sous 100 k$ |
| MNT, hors table | 260 %/an ; 35,6 pb/j | financement seul ; volume Kraken 26 k$ |
| PONS, hors table | 14,6 %/an ; 2,00 pb/j | financement seul ; volume Kraken 209 k$ |
| PAXG, hors table (`NOT_CRYPTO`, jeton or) | 0,38 %/an | pas d'écart |

Volume : `volumeQuote` du ticker Kraken. Sur PF_XBTUSD, `vol24h` × `markPrice` redonne l'ordre de grandeur de
`volumeQuote` (environ 313 M$ contre 312 M$ au relevé de 17:13 UTC). `vol24h` seul est en pièces, pas en dollars.

### Par volume Kraken des dernières 24 h

| Volume Kraken | Pièces | Écart ≥ 5 %/an | Médiane de l'écart | Médiane, pb/j deux jambes |
|---|---|---|---|---|
| sous 10 k$ | 19 | 16 | 16,0 %/an | 2,19 |
| 10-100 k$ | 36 | 33 | 12,8 %/an | 1,75 |
| 100 k$-1 M$ | 31 | 18 | 5,4 %/an | 0,74 |
| plus de 1 M$ | 20 | 3 | 2,0 %/an | 0,27 |

Les trois pièces liquides au-dessus de 5 %/an : TAO 13,0 %/an (1,78 pb/j, 8,8 M$), UNI 6,3 %/an (0,87 pb/j),
LTC 5,8 %/an (0,79 pb/j).

### Les 20 plus grands écarts de la table

| Pièce | Écart | pb/j deux jambes | Volume Kraken 24 h |
|---|---|---|---|
| POPCAT | 59,5 %/an | 8,15 | 72 k$ |
| NOT | 51,0 %/an | 6,99 | 34 k$ |
| SAGA | 49,1 %/an | 6,72 | 18 k$ |
| MOODENG | 48,6 %/an | 6,66 | 10 k$ |
| BRETT | 46,9 %/an | 6,43 | 6 k$ |
| GALA | 45,4 %/an | 6,22 | 77 k$ |
| GOAT | 30,5 %/an | 4,18 | 30 k$ |
| TURBO | 29,4 %/an | 4,03 | 0,4 k$ |
| APE | 28,8 %/an | 3,94 | 16 k$ |
| CHILLGUY | 28,2 %/an | 3,86 | 13 k$ |
| EIGEN | 26,7 %/an | 3,66 | 8 k$ |
| AXS | 25,2 %/an | 3,45 | 34 k$ |
| GRASS | 24,0 %/an | 3,28 | 38 k$ |
| BONK | 22,8 %/an | 3,13 | 9 k$ |
| COMP | 22,0 %/an | 3,01 | 23 k$ |
| ZEN | 20,4 %/an | 2,79 | 0,3 k$ |
| ENS | 20,2 %/an | 2,77 | 7 k$ |
| STX | 19,8 %/an | 2,72 | 9 k$ |
| ETHFI | 19,5 %/an | 2,67 | 11 k$ |
| DASH | 19,5 %/an | 2,67 | 435 k$ |

ZEN et TURBO, sous 500 $ de volume Kraken en 24 h, ne portent pas une jambe de 1 000 $.

## Ce que ça dit du mécanisme

La fiche R508 lisait l'écart médian comme le plancher de Hyperliquid, Kraken n'ayant pas de terme d'intérêt
([FINDINGS](../../experiments/xfund_eea_v1/FINDINGS.md), lignes 48-50). Sur ces 14 jours, 31 pièces seulement ont
un financement Hyperliquid entre 8 et 14 %/an, et 34 sont négatives. Le plancher n'est plus l'histoire de la
plupart des pièces. Ce qui reste large est la dispersion, surtout là où Kraken traite peu.

CARRYLIFE (R943) : les naissances éligibles s'étaient arrêtées (une, MON, du 2025-12-22 au 2026-09-25), et le livre
est une population fermée ([FINDINGS](../../experiments/x_carrylife_v1/FINDINGS.md), lignes 16-20). Les cinq contrats
sans ligne de traitement dans R877 sont aujourd'hui absents de la liste d'instruments Kraken. USUAL était le
deuxième contributeur de R508 (+0,84 pb/j du livre). La population ne se remplit pas par ces cinq-là.

PONS a été ouvert sur Kraken le 2026-09-25 (`openingDate` de l'API instruments). MNT l'a été le 2024-07-11.
Ni l'un ni l'autre n'est une naissance d'aujourd'hui.

## Levier

| Page | Ce qu'elle dit |
|---|---|
| [fiche A1](../STRATEGY_BOOK.md), ligne 94 | Mise 1, levier 1. |
| [SLOT2](open_questions.md), ligne 139 | Lecture stricte : levier 1. Kraken + Hyperliquid seul aurait tenu à 1,5x, sur neuf mois. |
| [sizing_v2](sizing_v2_20261223.md), lignes 3-4 et 17-19 | Mise 1x ; le demi-Kelly 1,5x est le calcul de R928, pas la mise. |
| [MODE_EMPLOI_CARRY](../guides/MODE_EMPLOI_CARRY.fr.md), lignes 54, 83 et 113 | Mise 1x ; levier 10x à laisser à non. |
| [allocateur v4](allocator_v4_20261223.md), lignes 3-4 et 28 | Mise 1x ; le tableau `@2x` est la sortie de l'allocateur du 23-12. |
| R602 | LEVER_NONE sur d'autres livres de carry, fenêtre scellée. |

Le plafond légal et le levier de la mise ne sont pas la même chose. La décision AMF du 19 novembre 2026 fixe
10 % de marge initiale sur une plateforme de CPCA, 50 % sinon ([venue_access](venue_access_fr_20261110.md),
lignes 162-163). Le PDF de l'AMF a répondu 503 aujourd'hui ; le texte n'a pas été relu sur la page. Que le chemin
d'exécution de Kraken pour un client EEE compte comme cette plateforme reste non prouvé
([owner_checks](owner_checks_20261223.md)). Même si 10x était ouvert, SLOT2 et la fiche gardent la mise à 1x :
une pièce vendue à découvert peut tripler en une heure.

La règle de mise est celle de la fiche A1 et de SLOT2 : levier 1. STATUS dit qu'aucun argent n'est misé. Les pages
sizing_v2, MODE_EMPLOI et allocateur v4 portent maintenant cette règle en tête ; leurs 1,5x et 2x restent les
sorties datées du 23-12.

## Actions, matières, euro : déjà lus

Écart de financement sur 14 jours, capital des deux jambes, avant frais. Ce n'est pas le net de R1409.

| Nom | Écart | pb/j deux jambes | Volume Kraken | Déjà lu |
|---|---|---|---|---|
| SAMSUNG / xyz:SMSN | 63,5 %/an | 8,70 | 205 k$ | R1409 UNDECIDED ; l'écart de novembre était retombé |
| EUR / xyz:EUR | 77,9 %/an | 10,67 | 21 k$ | KGAP1 : laissé, intérêt ouvert 9 000 $ |
| NVDA | 13,1 %/an | 1,80 | 634 k$ | R547 FAIL sans règle |
| SILVER | 11,8 %/an | 1,61 | 57 k$ | KGAP1 |
| AMZN | 10,3 %/an | 1,41 | 23 k$ | R547 |
| TSLA | 6,3 %/an | 0,86 | 115 k$ | R547 |
| GOLD | 2,0 %/an | 0,27 | 75 k$ | sous le seuil |

Les noms réservés de KGAP1 (SPYX, QQQX, US100, MSTRX et les autres de cette liste) ont été vus au relevé et ne
sont pas utilisés ici.

Un écart de financement large aujourd'hui ne rouvre pas un test déjà jugé. KGAP1 reste la suite écrite, lue après
R479, vers mai 2027 ([registre](open_questions.md), ligne 222).

## Ce qui n'a pas été vérifié

- Le net d'aujourd'hui, les carnets, les frais, la corrélation des prix.
- Les journaux papier scellés.
- L'accès du compte Kraken EEE, et le PDF AMF (503).
- Pourquoi MNT manquait à la table au gel de novembre : les dossiers `data/` sont absents de cette copie.
- L'identité de prix MNT et PONS entre les deux plateformes.
- Les actions dont le week-end est déjà en lecture papier.

## Suite

Rien à mettre. La contrainte qui tient est le niveau du carry après coûts, sur des pièces minces, et l'accès.
Prochaine lecture qui décide : R509. KGAP1 ensuite. Pas de nouvelle voie : sous 1 € par jour une fois les frais
retirés, ou déjà dans le registre.
