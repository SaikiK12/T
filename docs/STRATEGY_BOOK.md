# Le livre des stratégies (précis, vérifié ; mis à jour le 2026-12-23)

- **Pourquoi ce livre.** Le propriétaire, 2026-11-25 : « sois plus précise dans les stratégies, framework directement
  ou ML ». Chaque stratégie est une fiche : instrument, plateforme, règle d'entrée et de sortie, taille, coût, résultat
  net mesuré, capacité, statut, date de décision, maillon faible.
- **Sources.** Les PREREG et FINDINGS de chaque piste ; brouillon de la salle :
  `docs/reviews/room_20261126/strategy_cards_draft.md`.
- **Revérifiés sur la page :** A1, A4, B et C. A2 et A3 ont été corrigés le 26-11 après le critique
  (`docs/reviews/room_20261126/critic_r531_book.md`).
- **Les journaux scellés des pistes en papier ne sont jamais ouverts avant leur date** : « en cours » veut dire qu'aucun
  résultat n'est lu.

## Le compte que je ferais tourner (décidé le 30-12-2026, corrigé et figé le 31 ; `CLAUDE.md` règle 27)
**Aujourd'hui : 2 000 € en cash, 0,24 € par jour.** Rien n'a encore passé la règle d'argent. Voici le compte entier que je prépare, jugé comme un seul bloc.

| Pièce | Part | Ce qu'elle a donné sur des jours déjà vus | Quand elle sort |
|---|---|---|---|
| **Ordres du week-end** (fiche B8, trade.xyz) | lignes de 600 $, levier 8, sur 2 000 $ | 5,02 $ par jour sur 42 week-ends, pire −66 ; environ un tiers de moins si l'on retranche la file d'attente | R1425 dit LOSES ; la plateforme suit les prix du dehors ; accès français non réglé |
| **Ordres réservés aux gens** (fiche N, Paradex) | **dehors pour l'instant** ; entre par une page neuve si R1440 dit PAYS et si la preuve du tout y gagne | 1,07 $ par jour par lots de 1 000 $, pire semaine −4 | – |
| **Le reste** | cash | 0,24 € | – |

- **La page est figée : [R1444](../experiments/account_v1/PREREG.md).** Regards à partir du 8 juin (après R1425) et du 1er octobre 2027. Chance de passer la règle d'argent d'ici octobre : **26 sur 100 dans des scénarios que j'ai choisis**, 17 dans ma prévision, qui compte la file d'attente et les rivaux.
- **Erreur corrigée le 31-12.** J'avais écrit « les deux ensemble 14 sur 100, le week-end seul 10 » : le week-end seul portait une perte imaginée de 12 % au lieu de ses 7,5 %. À armes égales, dans le même calcul, c'est l'inverse : 14 ensemble, 20 seul (19 et 26 par week-ends comptés un à un). La règle d'argent retranche une perte imaginée par pièce ; celle des ordres réservés aux gens vaut seize semaines de leur gain, celle du week-end quatre.
- **Pourquoi un mélange, et pas la meilleure** ([comparaison](../experiments/companion_v1/results/manage.txt), stratégies publiées, avant frais, jours déjà vus) : quatre tenues ensemble finissent devant la meilleure du passé 63 fois sur 100 après cinq ans, à risque comparable ; 68 si elles ne bougeaient pas ensemble. Mois rouges : 39 sur 100, et 87 à 90 cas sur 100 en gain après cinq ans. Changer chaque mois pour la meilleure des trois derniers fait un peu moins bien ; sortir après un mois rouge, à peu près pareil que ne rien faire.
- **Repère du dehors :** Robert Carver, qui publie ses [vrais comptes](https://qoppac.blogspot.com/2026/04/annual-performance-update-year-12.html) : 13,8 % par an en moyenne sur douze ans, trois années perdantes, la pire autour de −15 %. Sur 2 000 € : 0,76 € par jour. Viser 3 € par jour, c'est viser quatre fois mieux que lui.

## 0. Le cadre : comment les stratégies se combinent
- **Trois moteurs indépendants :**
  - **A. le portage « design gap »** : une plateforme sans plancher de financement contre une plateforme à plancher ;
  - **B. le retour du week-end** sur les perps d'actions 24 h/24 ;
  - **C. une surcouche ML** sur A (R531).
- **Corrélations mesurées :**
  - entre les livres A : −0,04 entre les séries de financement net de R508 et R519 (343 jours, PREREG de R523) ;
    la médiane des corrélations des 12 paires sur les jours communs est de 0,17 (R525). Les paires qui partagent
    une plateforme sans plancher bougent ensemble ;
  - en vrai papier, 30 jours au 22-12 (R523) : −0,05 sur le financement net, mais **0,59 sur le net complet** entre Kraken + HL et
    Deribit + HL. Les prix d'Hyperliquid sont dans les deux : mélanger ces paires réduit peu le risque ;
  - en mois de crise, entre paires A : environ 0,35 en moyenne (Q26) ;
  - A et B n'ont aucun marché en commun.
- **Taille (Thorp) :** au plus la moitié du Kelly, calculée sur l'avantage rétréci (la moitié du niveau mesuré) et sur
  le saut possible, c'est-à-dire la faillite d'une plateforme (`scripts/stake_kelly.py`). Marge croisée par compte,
  jamais isolée par jambe (R280).
- **Bots en parallèle : ce qu'ils diversifient, et ce qu'ils ne diversifient pas** (propriétaire, 2026-12-08, après
  un reel : « faut faire comme lui avoir plusieurs strat et ducoup bot en parallèle » ; critique :
  `docs/reviews/room_20261208/critic_parallel_bots.md`).
  - Le labo fait déjà tourner environ 35 voies papier en parallèle : 16 voies de flux, 12 de portage et 7 autres,
    d'après les commits des bots du 06 au 08-12.
  - Arithmétique : le net moyen d'un ensemble de livres est la moyenne pondérée de leurs nets. Le parallèle lisse la
    courbe et permet plus de levier à risque égal si chaque livre a son propre avantage ; il n'élève pas la moyenne
    à levier égal. Les 12 paires à poids égal (A4) gagnaient 2,13 bp/jour en échantillon, et 0,22 bp/jour hors
    échantillon sur 47 jours (oct.-nov. 2026, deux des 12 paires déjà vues via R508 et R519), sous le cash à
    1,13 bp/jour (`docs/reviews/yields_20261203.md`, lignes A4).
  - Pour Kraken + Hyperliquid, ce qui fixe la taille de la mise est le saut : la faillite d'une plateforme, ni la
    covariance ni l'erreur d'estimation (« The venue failure binds », `docs/archive/reading_chain_20261203.md` §8).
    Or six livres candidats ont au moins une jambe sur Hyperliquid : A1, A2, A4 (en partie), B1, B3 (trade.xyz est
    sur Hyperliquid) et HLP. Une faillite « prend tout le dépôt sur cette plateforme d'un coup » (`yields_20261203.md`,
    ligne A1 à 1,5x) : des bots en parallèle sur une même plateforme ne réduisent pas ce saut.
  - **À trancher avant une deuxième mise :** un plafond par plateforme sur la somme des livres, et non par livre.
    La salle l'avait déjà proposé à 50 %, et Q26 le confirme : « The risk that binds is a shared venue, not a shared
    crash » (`docs/reviews/open_questions.md`, Q26).
    Une mise conjointe ne compte qu'une fois qu'un deuxième livre passe la barre (`reading_chain_20261203.md:187-188`).
- **Filtres de risque à l'entrée (R526, adoptés) :**
  - **agree** : pas d'entrée si les deux jambes diffèrent de plus de 2 % en prix ;
  - **active** : chaque jambe a coté dans au moins 20 des 24 dernières heures.
  - **Le stop horaire est contesté.** La règle figée de R526 l'adopte, et les FINDINGS de R525 le recommandent (fermer
    si le ratio bouge de plus de 10 %). Mais les FINDINGS de R526 le déconseillent sur des prix de dernière transaction
    (il double les pertes maximales, et coupait à tort sur Bitfinex). La mise 1 ne l'utilise pas.
- **Ce qui décide l'argent :** les lectures de décembre, et rien d'autre, fixées d'avance dans
  `docs/archive/december_decision_20261125.md`.

## A. Portage « design gap »

> **Correction du 30-11 (R533, `experiments/mechanism_placebo_v1/FINDINGS.md`).** Le plancher de financement n'est pas
> prouvé comme cause. Face à un placebo, l'écart entre paires « sans plancher × plancher » et paires de même type vient de
> Kraken seul, et le test ne peut pas séparer le plancher de Kraken lui-même. Deux paires entre plateformes à plancher
> (Gate+KuCoin, Binance+KuCoin) paient autant sur dix mois, mais à 7 bp de coût alors que KuCoin coûte 26-30 bp même à
> 1 000 $. Les règles et les lectures de décembre ne changent pas ; l'explication devient « à confirmer ».

### A1. Kraken + Hyperliquid (R508 historique ; R509 papier ; lectures rapides R510, R523, R527)
| Champ | Valeur |
|---|---|
| Instruments | perps linéaires Kraken PF_* (offerts aux clients EEA) et perps Hyperliquid ; 111 pièces |
| Signal | financement des 14 derniers jours sur chaque plateforme ; écart = (court − long) × 365/14 |
| Entrée | écart ≥ 5 %/an, du plus large au plus étroit, dans 20 cases ; garde : corrélation des rendements ≥ 0,9 sur 30 jours (20 observations au moins) |
| Position | long sur la plateforme qui paie le moins, court sur l'autre ; une case = 5 % du capital, 2,5 % par jambe ; à levier 1 les deux jambes de toutes les cases font ensemble 100 % du capital |
| Sortie | écart < 2,5 %/an, jambe sans cotation 3 jours, ou contrat retiré |
| Coûts | historique : 7/14/21 bp par jambe et par côté ; papier : coût mesuré du carnet à 1 000 $ + frais preneur (Kraken 5 bp, HL 4,5 bp) |
| Preuve (en échantillon, 2025-12..2026-11, 343 jours) | **+24,28 %/an à 1x, t 7,39** ; chaque mois positif (`experiments/xfund_eea_v1/FINDINGS.md:41-46`) ; sur le moteur v2 (R533, `docs/archive/recost_20261130.md`) : +21,96 %/an |
| Oct.-nov. 2026 (R535, déjà vu via R508) | Kraken + HL **+7,5 %/an à 1x (t NW 2,44 ; t iid 1,20)**, +3,5 % à 3x ; manche Kraken (4 paires) +10,9 %/an, t NW 2,88 (iid 2,04) (`experiments/gap_breadth_ext_v1/FINDINGS.md`) |
| Coûts réels | 2 à 3 fois l'hypothèse 1x (R510, mesuré sur 30 jours : Kraken 23 pb par côté frais compris, Hyperliquid 12). Tient jusqu'à environ 79 bp par côté avant de passer sous le placement sans risque en dollars à 4,13 % (un T-bill, pas le livret : le Livret A rapporte 1,5 %, 1,7 % proposé pour août 2026 par la Banque de France ; breadth sweep du 09-12) (`docs/archive/recost_20261130.md`) |
| Capacité | 97 % du rendement vient de pièces à moins de 100 k$ de volume par jour sur Kraken ; 20 cases ≈ 40-100 k$ de capital |
| Lecture en avant (R510, 20-11 au 19-12-2026) | **PASS** : 3,97 pb par jour net à 1x (0,79 € sur 2 000 €), 3,38 pb fermeture comptée ; 20 jours sur 30 positifs, asymétrie −0,2, pire jour −24 pb, meilleur +28 (24 % du total) ; aucun mois plein, donc pas de pire mois mesuré ; les dix derniers jours font 2,6 pb contre 6,6 les dix d'avant ; lecture pas aveugle. Le calcul remet les deux jambes à égalité chaque jour ; un vrai compte garde ses quantités, ce qui ôte 0,45 pb par jour sur janvier-septembre 2026, et décide à 01:18, 0,07 de moins (audit de Kiro, 22-12, moteur refait à part au même chiffre). **À attendre ensuite environ 1,8 pb (0,36 €), et rien au-dessus du cash une fois le risque de faillite d'une plateforme compté (0,5 pb)** (`experiments/xfund_eea_fast/FINDINGS.md`) |
| Décision | R510 : fait, PASS le 19-12 ; R523 : fait, PASS le 22-12, tout vient de cette paire et 27 jours sur 30 sont ceux de R510 ; R527 : PASS au premier regard et à trente jours (25-12 : 3,45 pb par jour pour cette paire, 0,84 sur les dix derniers jours) ; R509 vers le 17-02 et le 18-05-2027 |
| Si réussite | mise 1 : au plus 2 000 $, soit 1 869 € au cours du 22-12 (Kraken + Hyperliquid), **levier 1** (1,5 avant le 22-12), chaque jambe ramenée à sa taille une fois par semaine, marge déplacée sous 3 jours (SLOT2 : à 1,5x, l'historique Binance + Hyperliquid liquide un compte, à cause d'une pièce vendue qui triple en une heure ou grossit pendant des mois ; Kraken + Hyperliquid seul passerait, mais sur neuf mois) ; euros en collatéral sur Kraken |
| Durée minimale | Formule : **T = (ouverture + fermeture) / (financement − échanges − cash)**, en pb par jour du capital des deux jambes. Mesuré sur R510 : ouverture 17,5, échanges 0,49 par jour ; fermeture supposée égale à l'ouverture ; cash 1,21 (bon du Trésor américain, 18-12). Pour battre le cash : 12 jours si le financement reste à 4,72 (la moyenne des 30 jours lus), 27 jours à 3,0, 44 à 2,5, 117 à 2,0, jamais sous 1,70. **Le 4,72 est une moyenne de 30 jours, à une erreur près de 9,5 points par an : au niveau prudent ci-dessus, les frais ne sont pas remboursés avant des centaines de jours.** Avec 0,5 pb par jour pour la faillite d'une plateforme, le plancher passe de 1,70 à 2,20. Si l'écart se ferme au jour D, la perte est de 35 pb moins D fois le gain du jour : 7 € au plus sur 2 000 €, hors mouvements de prix. Une fois ouvert, l'entrée est déjà payée : on garde tant que le financement attendu dépasse ce plancher. Relu par un critique le 22-12 |
| Maillon faible | un an de données Kraken ; l'usure : −34 % du niveau par an en médiane (de −22 à −109 % selon la paire), mesurée le 14-12 sur les 8 paires Bitfinex et Deribit (4 à 6 ans, dans l'échantillon), pas mesurable sur Kraken (un an). Prouvés le 14-12 (`docs/reviews/proofs_20261214/card_A1_axes.md`) : la formule de financement Kraken (page EEA : moyenne des primes, « no dampening »), la marge de maintien de 5 % sur la page EEA (les 111 contrats en classes A-E ; l'API ne la montre pas pour 23 d'entre eux, dont 11 des 20 pièces tenues : à lire sur l'écran d'ordre), les frais (5 et 4,5 pb), l'euro en collatéral (décote 0 %). Risques ajoutés le 14-12 : Kraken peut régler d'office n'importe quel contrat et Hyperliquid fermer une jambe gagnante par ADL, ce qui laisse l'autre jambe seule ; 5 des 111 contrats ne sont plus cotés le 14-12. Ce qui fait le rendement mois par mois : la dispersion entre plateformes, dans les deux sens (corrélation 0,91 avec le \|écart\| moyen des 20 plus grands du même mois ; cet écart a été divisé par environ 3 en 2026 ; `docs/archive/reflection_20261125_decay.md` §4) |

### A2. Deribit + Hyperliquid (R520 papier ; R521 rapide)
| Champ | Valeur |
|---|---|
| Règle | celle de A1 (14 jours, 5 %, sortie sous la moitié, 20 cases) ; 89 pièces |
| Coûts | carnets mesurés à 1 000 / 2 500 $ + Deribit 3,5 bp, HL 4,5 bp |
| Preuve (historique) | **+4,4 %/an à 1x, t 6,69** (2023-05..2026-09, moteur actuel, R525) ; +4,52 %, t 7,02 sur R519 cité par le PREREG de R520. Net de janvier à septembre 2026 : 1,10 pb par jour (R525), à peu près le cash ; la carte disait « environ 0 », corrigé le 22-12 |
| Oct.-nov. 2026 (R535, déjà vu via R519) | Deribit + HL **+7,1 %/an à 1x (t NW 3,28 ; t iid 1,34)** ; manche Deribit +5,05 %/an, t NW 2,70 (iid 1,13) (`experiments/gap_breadth_ext_v1/FINDINGS.md`) |
| À l'aveugle (30 jours, au 22-12-2026) | **R521 : ÉCHEC.** Net −0,11 pb par jour ; financement seul 0,99, sous le cash (1,21). L'échec tient aux frais d'ouverture comptés par défaut (`experiments/xfund_dhl_fast/FINDINGS.md`) |
| Décision | R520 à 90 et 180 jours notés ; coupe-circuit à −3 % |
| Si réussite | pas de mise avant la lecture à 180 jours : au niveau historique, la paire paie à peu près le cash |

### A3. Bitfinex + Binance (R524 papier)
| Champ | Valeur |
|---|---|
| Règle | celle de A1 ; 69 pièces ; Binance 5 bp, Bitfinex 6,5 bp + carnets mesurés |
| Preuve (historique) | **+3,5 %/an à 1x, t 2,95** (2021-01..2026-09, moteur actuel, R525). R507 donnait +5,2 % sur l'ancien moteur, et le t 11,94 que j'avais écrit d'abord ne correspond à aucune paire : erreur corrigée. Environ +3,1 %/an en 2025-26 **Sous le placement sans risque en dollars (4,13 %/an) dès 7 bp de coût** : ce livre ne bat pas le cash (`docs/archive/recost_20261130.md`) ; sur les dix derniers mois, −5,5 %/an (R533) |
| Oct.-nov. 2026 (R535, paire non vue) | Bitfinex + Binance **−15,4 %/an à 1x (t NW −1,64 ; t iid −0,75)** ; les 4 paires Bitfinex perdent (manche −13,5 %/an, t NW −1,73, iid −0,71) (`experiments/gap_breadth_ext_v1/FINDINGS.md`) |
| Décision | 90 et 180 jours notés, à partir du 25-11-2026 |
| Maillon faible | les données Bitfinex sont les moins fiables des trois plateformes sans plancher ; t 2,95 est sous le seuil t > 3,0 de Harvey, Liu et Zhu (2016) pour une découverte faite parmi beaucoup de tests (NBER w20592 ; `docs/archive/reflection_20261126_maps.md` §6). Repère seulement. Aucune règle ne change : la piste R524 est déjà bloquée à sa première lecture par le plancher de Harvey (54 %, addendum b de la décision de décembre) |

### A0. Robustesse du paramètre (S1, mesuré le 26-11)
- Entrer à 10 %/an (sortie 5 %) au lieu de 5 % (sortie 2,5 %) ne change rien sur 2024-2026 : +0,06 %/an à 3x (t 0,41),
  −0,06 % à 2x.
- La règle n'est donc pas fragile à son seuil, et monter le seuil n'économise pas les coûts.

### A4. Les 12 paires en portefeuille (R525, historique)
| Champ | Valeur |
|---|---|
| Construction | Kraken, Bitfinex, Deribit × Binance, Gate, Hyperliquid, KuCoin ; chaque jour, moyenne à poids égal des paires vivantes |
| Preuve (en échantillon, 2021-01..2026-09) | **+7,77 %/an à 1x, Sharpe 5,5, t 11,96, perte max −0,73 %** (`experiments/gap_breadth_v1/FINDINGS.md:14-15`) |
| Oct.-nov. 2026 (R535, 47 jours) | **+0,82 %/an à 1x, t 0,25 : WEAK**, porté par les deux paires déjà vues ; sans elles −0,46 %/an (+6,86 % l'année d'avant pour ces dix). L'année d'avant : +7,47 %/an ; intervalle à 95 % de la fenêtre −5,7 à +7,4. À 2x −0,53 %, à 3x −1,88 % (`experiments/gap_breadth_ext_v1/FINDINGS.md`) |
| Par année (1x) | 2021 +13,7 · 2022 +4,1 · 2023 +9,4 · 2024 +8,6 · 2025 +2,2 · 2026 (à sept.) +9,5 |
| Risque | avec un jour de retard de décision, Bitfinex+Gate tombe à −11,4 %/an ; LUNA (mai 2022) : −85,9 % du capital du livre en un jour, sans les filtres R526 |
| Filtres d'entrée R526 (adoptés) | avec le filtre « agree » : +7,80 %/an (sans retard), +7,17 %/an avec un jour de retard, pire jour −0,41 %, contre +4,57 % et −14,33 % sans filtre avec retard (`experiments/risk_limits_v1/FINDINGS.md:20-24`) |
| Statut | historique uniquement ; seules les pistes papier A1-A3 confirmeront |

## B. Retour du week-end sur les perps d'actions 24 h/24

**Les quatre paris du dimanche sur un seul compte de 2 000 €** (B3 actions, B4 jumeaux, B6 fonds, B7 cuivre ; relu par un critique le 25-12-2026 ; cash 0,24 € par jour) :
- **Sur les semaines passées de leur lecture unique :** environ 1,8 € par jour (erreur 0,7) ; environ 1,3 (erreur 0,6) en ne comptant pour les actions que les week-ends jamais lus sur une autre plateforme ([calcul](../experiments/weekend_pool_v1/results/fresh_sum.txt)). Une partie n'est pas accessible de France (fonds lus sur MEXC), et ces paris ont été gardés après l'échec d'autres idées de week-end.
- **Sur les semaines qui ont servi à écrire les règles** (juin à novembre 2026) : 2,32, pire week-end −39 €, 86 % de week-ends gagnants, asymétrie −0,9 ; depuis septembre 0,70 ([calcul](../experiments/weekend_pool_v1/results/one_account.txt)). Rejoué avec la moitié du gain avant coûts : 0,72 ; avec le quart, rien.
- **Rien n'est encore prouvé vers l'avant :** R1416 (juin, août 2027), R1404, R1408, R1418, et leur somme R1411.

### B1. trade.xyz, directionnel (R463 papier) ; B2. Lighter (R467 papier)
| Champ | Valeur |
|---|---|
| Instruments | perps d'actions US : trade.xyz sur Hyperliquid (76 marchés) ; Lighter (50 marchés, 0 frais) |
| Signal | W = mouvement du vendredi 20:00 au dimanche 19:00 (heure de New York) |
| Entrée | \|W\| ≥ 50 bp : vente si W > 0, achat si W < 0, le dimanche 19:00 |
| Sortie | dimanche 22:00 (New York), après la réouverture |
| Coûts | frais preneur + coût enregistré du carnet à 1 000 $ (10 bp par défaut, compté) |
| Preuve (en échantillon) | trade.xyz **+42,4 bp par marché et par week-end** avant coûts (R462) ; Lighter +45,3 bp (A), mais **−1,3 bp** sur l'échantillon C jamais vu (fév.-avr. 2026) |
| Décision | arrêt pour futilité à 15 week-ends tradés ; réussite possible à 20 ou 30 week-ends |
| Maillon faible | prix de dernière transaction (rebond acheteur-vendeur) ; l'effet peut disparaître des mois entiers (C) |

### B3. trade.xyz, version équilibrée (R1416 papier, suite de R530)
| Champ | Valeur |
|---|---|
| **Par jour, sur 2 000 €** (45 week-ends par an, une action au plus 15 % du capital, prix du premier échange après l'heure, coûts de 7,85 pb) | **1,87 €** de mai à septembre 2026, les semaines qui ont servi à choisir la règle ; **0,82 €** l'hiver dernier. À attendre : environ la moitié du premier chiffre. Retirer jusqu'à 0,24 € si l'argent dort sur la plateforme. Pire week-end −39 € |
| L'hiver dernier ([R1400](../experiments/xyzwinter_v1/FINDINGS.md), lu une fois le 25-12) | **l'effet y est aussi (HOLDS)** : +51,0 pb par week-end après coûts, t 4,5, 15 week-ends sur 16 positifs ; +35,8 au premier échange suivant. **Fragile** : le choix fait quatre heures plus tôt ne laisse plus rien l'hiver (il laisse tout l'été) |
| Signal | rel W = W − la médiane des W du week-end (au moins 5 marchés) |
| Entrée | acheter tout marché avec rel W ≤ −50 bp, vendre tout marché avec rel W ≥ +50 bp, montants égaux de chaque côté, dimanche 19:00 → 22:00 |
| Preuve (en échantillon) | **+52,0 bp par week-end, écart-type 27,7** (A) ; +22,2 bp (B) |
| Décision | **R1416 ([page](../experiments/xyzbal_fwd2/PREREG.md))**, la même règle comptée depuis le week-end du 11-12, parce que la plateforme a changé les heures de sept contrats ce jour-là ; arrêt possible à 15 week-ends (23 avril 2027) ; réussite à 20 (4 juin) ou 30 (27 août) |
| Ce qui peut le tuer | depuis le 11-12, une bourse privée (Bruce ATS) cote les actions américaines tout le week-end ; Robinhood veut l'ouvrir à ses clients en janvier. Une garde lit à part les week-ends d'après cette ouverture : sans gain sur ceux-là, pas de mise |
| Combien d'argent il peut porter | les coûts relevés n'auraient pas arrêté une mise bien plus grosse que 2 000 (8,7 pb du capital par jour à 2 000 dollars, 6,5 à 100 000, sur 40 week-ends déjà lus ; la moitié si la moitié du gain est vraie), à condition que nos ordres n'aient pas bougé les prix, ce qu'aucun historique ne montre |
| Prévision écrite | P(réussite) 0,36, revue à 0,23 après correction des coûts, puis à 0,40 après R1400 ; 0,33 depuis l'ouverture de Bruce ATS |
| Montants (R1416, seconde question) | la même règle avec des montants en proportion de \|rel W\| : +11,8 pb par week-end de plus sur 40 week-ends déjà vus (écart-type 18). Lu avec la réponse de R1416 ; à parts égales d'ici là |
| Kraken | écarté pour l'instant : 26 pb aller et retour depuis août 2026, contre 5 à 8 mesurés sur trade.xyz et Lighter |
| Taille pour toi | avec 2 000 € : environ 30 positions de 90 à 300 €, 2,6 fois le capital en tout, tenues trois à quatre heures le dimanche soir. Marge séparée pour chaque position : levier 5 et non 10 (52 % de l'argent pendant ces heures), car une position sur 491 a perdu 19 % en quatre heures |
| Des actions hors de la liste ([R1419](../experiments/late_hours_v1/FINDINGS.md), lu une fois le 25-12) | dix contrats jamais ouverts, mai à octobre 2026 : +56 pb par week-end avant coûts (t 2,7), +20 après (non établi), surtout sur les achats |
| Sans l'Asie ([R1420](../experiments/home_shut_fwd/PREREG.md), papier) | dix contrats dont le marché ouvre pendant le pari, plus LYTE et TWST, laissés de côté : même gain sur 39 week-ends déjà vus, pire week-end −28 au lieu de −44 par 2 000 ; lu avec le dernier mot de R1416 |
| **S'essouffle-t-il ?** ([par mois](../experiments/late_hours_v1/results/by_month.txt)) | la règle de ce test, après coûts : +29 pb par week-end de mai au 11 septembre, +2 sur les huit suivants (écart −27, erreur 17 ; relu par un critique). Pas tranché : février était aussi pauvre, et la date de coupure a été choisie après avoir vu les chiffres |
| Dossier | [le retour du week-end](methods/calendar_weekend.md) |

### B8. trade.xyz, ordres en attente pendant que New York est fermé (R1422, R1423, R1424 historiques ; R1425 papier)
- **Par jour, sur 2 000 €, prix passés, après frais :** 4,2 € sur 26 week-ends que la règle n'avait jamais vus (cash 0,24 €) ; 2,4 € l'hiver dernier, 8,1 € depuis la mi-septembre ; 4,5 € sur sept week-ends de jours fériés jamais lus ; 2,9 € avec la même règle sur Lighter. Pire week-end −50 €, 85 % au-dessus de zéro, asymétrie +0,9, meilleur mois 27 % du total. **Pas de mise :** aucun ordre à nous n'a jamais attendu dans cette file.
- **Épreuve du 29 décembre :** ces chiffres viennent de bougies. Chez Kraken, où chaque transaction est publique, une partie des ordres que la bougie dit servis ne l'ont pas été tout de suite, et ce sont ceux qui semblaient gagner le plus ([mesure](methods/calendar_weekend.md)). Si les ordres de trade.xyz étaient servis comme chez Kraken, à argent échangé et profondeur égaux, la règle gardée ci-dessous passerait de 4,8 € à environ 3 € par jour (2,7 à 3,3 selon la façon d'écrire la formule, erreur 0,8). C'est une épreuve et non une mesure de trade.xyz ; d'autres hypothèses donnent 1,3 à 3,5 €.
- **Règle lue :** du samedi 0 h au lundi 0 h (heure universelle), un achat 2 % sous le prix juste et une vente 2 % au-dessus sur chaque contrat ; prix juste = le prix de vendredi déplacé comme le contrat du milieu ; ordres replacés toutes les quatre heures ; tout fermé avant lundi 4 h.
- **Règle gardée pour la suite ([R1425](../experiments/resting_fwd/PREREG.md)) :** un seul achat et une seule vente en attente à la fois, sur les deux contrats les plus proches d'être servis, comptés en pas habituels de quatre heures et non en pour cent. 30 % du capital par ligne, levier 5, donc 6 % perdus au plus par ligne. Jamais plus d'une ligne d'un même côté.
- **Pourquoi cela paierait :** quelqu'un de pressé un samedi trouve peu de monde en face, parce que personne ne peut se couvrir. Il paie celui qui attend. Le même ordre perd quand New York est ouvert (non établi : t −1,7 au plus).
- **Maillon faible :** la place dans la file, que des bougies ne montrent pas ; Bruce ATS qui cote les actions tout le week-end depuis le 11 décembre ; un gain par ordre qui baisse depuis l'hiver.
- **Réponse :** une seule lecture le 8 juin 2027, sur 23 fermetures à venir. Chance écrite : 43 % (le critique dit 38 %). Mais ce jour-là la règle d'argent ne dirait oui que 4 fois sur 100 (19 en septembre). **Ce que je ferais en trader :** pas de mise, et ouvrir sans argent un compte OKX Europe, qui a une licence ([dossier](methods/calendar_weekend.md), partie 4) ; trade.xyz peut se fermer aux Français depuis la décision de l'AMF publiée le 3 décembre.
- **La file d'attente, mesurée le 31 décembre** sur une copie gratuite de tous les vrais échanges : 244 de nos 265 ordres passés auraient trouvé 700 dollars au-delà de leur prix. Avec ceux-là seuls, 4,32 € par jour au lieu de 4,8 (t 4,4, pire fermeture −131 €), sur les week-ends qui ont servi à choisir la règle. Trois week-ends de novembre jamais lus : +133 pb par ordre servi, deux sur trois au-dessus de zéro ([R1447](../experiments/far_still_v1/FINDINGS.md)).
- **Les mêmes ordres sur les indices, les métaux et les monnaies ([R1452](../experiments/resting_futures_v1/FINDINGS.md)), 1 % autour du dernier prix, pendant que Chicago est fermé :** 1,18 € par jour sur 20 week-ends d'hiver jamais lus pour cela (+41 pb du capital par week-end, t 2,2, pire −20 €, 55 % au-dessus de zéro). Trois week-ends en font près des trois quarts : 0,38 € sans eux. 38 des 40 ordres auraient été servis d'après les vraies transactions. Gain peu lié à celui des actions (corrélation 0,14, sur des semaines déjà lues). **Pas de mise.** Suite figée : [R1453](../experiments/resting_futures_fwd/PREREG.md), 23 week-ends de 2027, lecture à partir du 8 juin, 38 chances sur 100.
- **Les mêmes ordres sur huit actions d'Asie, le week-end ([R1454](../experiments/resting_asia_weekend_v1/FINDINGS.md)), 2 % autour du dernier prix :** 1,69 € par jour sur 37 week-ends dont le lab connaissait déjà les mouvements en gros ; 1,38 € quand chaque ordre doit être servi par de vraies transactions (t 1,8, pire −99 €) ; 0,49 € sans deux titres de Hong Kong peu échangés. **Pas de mise, pas de page ouverte :** la règle sera figée le 8 juin 2027 si les actions américaines paient, abandonnée sinon.
- **La file d'attente, à revérifier en juin :** depuis le 31 décembre un robot garde chaque vraie transaction du week-end (`claude/xyz-trades-data`). Le même jour de juin, [R1430](../experiments/resting_served/PREREG.md) refait le compte en ne gardant que les ordres que ces transactions auraient vraiment servis. Sans ce deuxième oui, pas de mise.
- **Dossier :** [le retour du week-end](methods/calendar_weekend.md).

### B4. trade.xyz, deux marchés presque jumeaux (R1402 historique ; R1404 papier)
- **Par jour, sur 2 000 € :** 0,54 € (erreur 0,80) avec des paires pour 5 fois la somme, sur 26 week-ends jamais lus ; cash 0,24 €. Pire week-end −95 €, avril 2026 fait 62 % du total, asymétrie −1,7. **Indécis, pas de mise.** La fiche ne garde que les quatre paires dont les marchés ferment encore, un choix fait après la lecture.
- **Règle :** S&P 500 contre Nasdaq, pétrole américain contre Brent, platine contre palladium, euro contre yen. Le dimanche à 16 h de New York, si l'écart depuis vendredi vaut deux fois les frais : acheter celui qui a pris du retard, vendre celui qui a pris de l'avance ; tout fermer à 20 h. La réouverture est à 18 h (17 h pour les monnaies).
- **Pourquoi cela paierait :** une nouvelle bouge les deux ; un ordre pressé n'en bouge qu'un, et personne ne peut le couvrir avant dimanche soir.
- **Coût aller et retour vu en novembre et décembre 2026, pour 5 000 dollars par jambe :** 2,1 à 3,0 pb pour les indices et le pétrole, 4,3 à 8,1 pour les monnaies, 7 à 12 pour le platine.
- **Lectures sur des semaines neuves, aux vrais prix des carnets :** 9 février, 11 mai et 10 août 2027 ([protocole](../experiments/twin_weekend_fwd2/PREREG.md)). Chance écrite : 0,34. À vérifier avant toute mise : la garantie demandée et l'accès depuis la France.

### B5. trade.xyz, la nuit de Séoul : le fonds Corée contre ses deux grandes actions (R1405 historique ; R1406 papier)
- **Par jour, sur 2 000 € :** 3,27 € sur 92 nuits de mars à septembre 2026, 1,98 € depuis juin (fonds choisi après la lecture) ; **−0,27 € sur 13 nuits neuves d'octobre et novembre** ; cash 0,24 €. Pire nuit −20 €, 70 % de nuits gagnées (58 % depuis juin, 6 sur 13 cet automne), asymétrie +0,3. **Pas de mise.**
- **Règle :** à 20 h UTC, si le fonds Corée (`EWY`) s'est écarté de 0,15 % ou plus de Samsung et SK hynix (`SMSN`, `SKHX`) depuis 8 h UTC : vendre celui qui a pris de l'avance, acheter l'autre ; tout fermer à 4 h UTC, une fois Séoul ouverte. Un dollar en tout par dollar de capital.
- **Pourquoi cela paierait :** Séoul dort pendant la journée de New York ; ceux qui traitent les actions coréennes la nuit les poussent trop ou pas assez, et l'ouverture corrige.
- **Coût aller et retour vu depuis le 17 novembre, pour 5 000 dollars par jambe :** 3,8 pb au milieu, 4,5 au plus.
- **Maillon faible :** le gain a fondu de mars (+90 pb par nuit) à l'été (+20), puis rien en automne ; aucun ordre réel ne prouve ces prix.
- **Lectures à venir :** 9 février et 11 mai 2027 ([protocole](../experiments/two_clocks_fwd/PREREG.md)). Chance écrite avant la première lecture : 0,40 ; environ 0,15 maintenant.

### B6. Week-end : un fonds à levier contre son action (R1407 historique ; R1408 papier)
- **Par jour, sur 2 000 € :** 0,35 € avec des positions de 2 000 € en tout, 0,53 € avec 4 000 €, sur 22 week-ends jamais regardés (12 juin au 6 novembre 2026, MEXC) ; environ moitié moins depuis août ; cash 0,24 €. 86 % de week-ends gagnés, asymétrie +2,3, pire week-end −1,4 € et −2,8 €. **Pas de mise.**
- **Règle :** le dimanche à 16 h de New York, si un fonds qui vaut deux ou trois fois une action s'est écarté de ce multiple depuis vendredi 20 h, d'au moins deux fois les frais : parier contre l'écart, fermer à minuit.
- **Pourquoi cela paierait :** la juste valeur est une multiplication ; quand New York est fermé, personne ne peut créer le fonds, et un ordre pressé le bouge seul.
- **Coût aller et retour, vu sans regarder les prix :** 2,5 à 9 pb sur les contrats ouverts aux Français (trade.xyz, Lighter), 14 pour le fonds Corée sur Lighter.
- **Maillon faible :** les prix de MEXC étaient souvent de tout petits échanges, et MEXC refuse les résidents français.
- **Lectures à venir :** 9 février, 11 mai et 10 août 2027 ([protocole](../experiments/fund_weekend_fwd/PREREG.md)). Chance écrite : 0,25.

### B7. trade.xyz, le cuivre seul (R1417 lu, R1418 papier)
| Champ | Valeur |
|---|---|
| **Par jour, sur 2 000 dollars, une fois le capital** (cash 0,24) | 1,27 sur les 30 week-ends déjà vus, d'avril à novembre 2026 ; 1,04 (erreur 1,1) sur les 13 jamais lus, de janvier à avril ; moitié si la moitié du gain est vraie |
| Signal | mouvement du contrat du vendredi 16:00 au dimanche 16:00 (New York), 20 pb ou plus |
| Entrée, sortie | vendre après une hausse, acheter après une baisse, dimanche 16:00 → 20:00 |
| Preuve | +58 pb par pari après coûts, 21 gagnés sur 23 (les semaines qui l'ont fait choisir parmi 14 contrats) ; +43 (erreur 47), 7 sur 11, sur les semaines jamais lues : **indécis**, deux paris font tout le gain |
| Forme du gain | pire pari −1,4 % de la mise, meilleur +3,4 % ; environ trois week-ends sur quatre ont un pari |
| Chance d'être devant le cash ([tirages](../experiments/copper_weekend_fwd/results/odds.txt), relus) | si le gain vu est vrai : 80 % après un mois, presque 100 % après un an ; avec la moitié du gain après coûts : 60 % et 85 % (56 % et 78 % si on coupe le gain avant coûts) ; si rien n'est vrai : 33 % et 23 % |
| Décision | [R1418](../experiments/copper_weekend_fwd/PREREG.md), sur les vrais carnets depuis le 13-11 : au 12e pari (vers mars 2027), puis au 24e (vers fin juin). Chance écrite 0,38. Pas de mise avant |
| Ce qui peut le tuer | l'ouverture du cuivre le week-end à la bourse de Chicago (faite pour l'or et l'argent cet été) |

## C. Surcouche ML (R531, historique)
| Champ | Valeur |
|---|---|
| Idée | méta-labeling (López de Prado) : la règle de A choisit les candidats, un second modèle apprend lesquels ne paieront pas |
| Modèle | régression logistique (L2) sur 7 variables calculées au jour d'entrée, sans futur : écart 14 j, sa variation sur 14 j, volatilité de l'écart de financement, base entre les deux jambes, part de jours cotés, plateforme sans plancher |
| Validation | walk-forward trimestriel purgé, embargo de 14 jours ; test 2024-01..2026-09 (11 trimestres utilisés, environ 4 700 entrées) |
| Filtre | un candidat sous p = 0,5 est sauté, sa case reste libre |
| Décision | réussite si le gain (ML − règle figée) à 2x a un t ≥ 2,5, est positif chaque année, et que le livre ML est positif à 2x |
| Prévision écrite | P(réussite) 0,07 : une surcouche sur une règle déjà sélective rapporte rarement |
| **Résultat (26-11, lu une fois)** | **ÉCHEC.** À 2x : −0,35 %/an face à la règle figée (t −0,97) ; à 1x −1,17 (t −3,4) ; à 3x +0,48 (t 1,27, non significatif). **Diagnostic, corrigé après le critique :** le modèle classe à peine les trades (AUC 0,53 dans ma reconstruction, 0,59 dans celle du critique ; relation en U par quintile). Les trades qu'il fait sauter gagnent encore +77 bp en moyenne à 2x, donc les sauter coûte du portage. Le modèle n'est pas « aveugle à la queue » ; il est trop faible pour qu'un filtre rapporte. Tout reste en échantillon pour la règle principale. Ce qui décide l'argent reste les lectures de décembre. (`experiments/carry_meta_v1/FINDINGS.md`) |

## E. Tendance longue sur Bitcoin et Ether (R573 historique ; R574 papier)
Petites pertes, rares gros gains : la première carte du livre de cette forme.

| Champ | Valeur |
|---|---|
| Instruments | perps Bitcoin et Ether (Kraken `PF_XBTUSD`, `PF_ETHUSD` pour le papier) ; sans vente à découvert, les pièces elles-mêmes |
| Signal | chaque jour à 00:00 UTC, par pièce : moyenne, sur 7, 14, 28 et 56 jours, de (variation du logarithme du prix ÷ (volatilité par jour × √jours)), chaque terme coupé à ±2. Volatilité : écart type des 30 derniers jours |
| Position | signal × 10 % par an ÷ volatilité annuelle de la pièce ÷ √2 ; en moyenne 17 % du capital, au plus 80 % depuis 2020 ; long si positif, court si négatif. Pour de l'argent réel, plafonner à la moitié du capital (peu de différence sur le passé) |
| Entrée, sortie | la position est refaite chaque jour une heure après le signal ; pas de stop : elle fond quand le mouvement s'arrête |
| Coûts | 7 pb par ordre (5 de frais preneur, 2 d'écart et de taille, supposés) et le financement ; 19 fois le capital tourné par an |
| Preuve sur 2011-2019 (R573) | **10,3 pb par jour**, 1,66 % par mois de plus que détenir les pièces au même risque (t 2,54) (`experiments/big_trend_v1/FINDINGS.md`). Pas une preuve neuve : Kiro avait déjà validé une règle voisine sur 2013-2019 (R800) |
| Contre-preuve récente (R800, Kiro) | de mai 2021 à septembre 2026, le choix du moment n'ajoute que 0,6 à 0,9 pb par jour (t 0,4 à 0,5) : rien qu'on puisse distinguer de zéro |
| Déjà vu (2020-09/2026, M590) | 3,6 pb par jour (Sharpe 0,94) ; **2,6 depuis 2022**, 2,2 depuis 2025 |
| À attendre maintenant | de presque rien à 2,6 pb par jour, soit 0 à 0,51 € sur 2 000 €, en plus du placement du capital libre |
| Forme (2020-09/2026) | 49 % de jours positifs, asymétrie des mois +1,4, pire mois −4,1 %, meilleur +16,1 % (19 % du total) ; juin 2026 fait 80 % du gain depuis 2025 ; pire chute −13,9 % (mars 2024 à janvier 2026) ; jusqu'à 815 jours sans nouveau sommet |
| Fragilité | depuis 2022, un jour de retard ramène 2,6 à 1,7 et une seule mise à jour par semaine à 1,2 : il faut le faire chaque jour |
| Capacité | aucune limite à la taille du propriétaire |
| État | papier du 2026-12-24 (R574), lectures le 2027-04-02 et le 2027-12-17 ; aucune mise |
| Prochain test | dans une prop firm (PROP4, `docs/archive/PROP_FIRMS.md`) ; accord du propriétaire sur le critère « 55 % de jours gagnants », que cette forme ne peut presque jamais remplir |

## F. Primes de bienvenue : banques, assurances-vie, plateformes crypto (BONUS1 et BONUS2, lus à la source le 22-12-2026)
**Ce n'est pas du trading.** Une prime est un montant fixe par personne. Elle compte pour 2 000 €, elle ne grandit pas avec le capital, et ne se touche qu'une fois par établissement.

| Le plan pour 2 000 €, la première année | Net |
|---|---|
| Tout est accepté, sans impôt | **471 €, soit 1,29 € par jour (6,5 pb)** |
| Prudent : 31,4 % d'impôt sur les primes des banques, Bitpanda refuse la sienne, et les 30 € de Fortuneo sautent | **252 €, soit 0,69 € par jour (3,4 pb)** |
| Le cash, pour comparer | 0,24 € par jour (1,21 pb) |

**Compte du plan :** 100 (BoursoBank) + 80 (Hello bank!) + 80 (BforBank) + 80 (Monabanq) + 30 (Fortuneo) + 100 (Fortuneo Vie) = 470 €, moins 36 € de cartes (BforBank 20, Monabanq 16), plus 51 € de Bitpanda (3 % de 1 700 €), moins 14 € de frais sur ces 1 700 €.
**Ordre :** décembre, 1 700 € chez Bitpanda, et 300 € qui passent d'une banque à l'autre ; février, l'argent revient de Bitpanda et 1 000 € vont dans Fortuneo Vie, où ils restent un an.
**Ce qui peut faire rater décembre :** il faut un compte Kraken déjà ouvert (un virement SEPA y est libre tout de suite ; un achat par carte bloque les retraits 72 h), et Bitpanda doit vérifier l'identité puis créditer le transfert avant le 31 à 23 h 59. Sans cela, on perd les 51 €, pas le reste.

| Offre, page de l'établissement | Versé en argent | À faire | Frais et durée | Fin de l'offre |
|---|---|---|---|---|
| BoursoBank, compte (`boursobank.com`, code BBKOPE180) | 100 € (20 + 40 + 40) | 300 € versés dans les 7 jours, puis une opération par carte par mois pendant 3 mois ; chaque prime est payée à part, une étape manquée n'annule pas les autres | carte sans frais annoncée ; compte à garder **24 mois**, sinon reprise | pas de date lue |
| Hello bank!, Hello One (`hellobank.fr`) | 80 € | ouvrir, garder 3 mois | 0 € avec un usage de la carte par mois, sinon 6 € | demande avant le 11-01-2027 |
| BforBank, BforZEN (`bforbank.com`) | 80 € | 15 paiements par carte, 150 € au total, en 90 jours | premier mois offert, puis 5 € par mois (4 mois comptés) ; payé 2 mois au plus après | 04-01-2027 |
| Monabanq, Pratiq+ (`monabanq.com`) | 80 € (20 + 60) | 300 € versés dans le mois | 3,90 € par mois (4 comptés) ; payé en 2 mois au plus | pas de date lue |
| Fortuneo, carte Fosfo (`fortuneo.fr`, code BIENVENUEFTO) | 30 € | 5 paiements en 90 jours | 0 € avec un paiement par mois ; garder un an, sinon reprise | pas de date lue |
| Fortuneo Vie (code 100AVECFTO) | 100 € | 1 000 € au départ, 100 % en fonds en euros possible aujourd'hui en gestion libre, et un compte Fortuneo | payé en 3 mois ; **prime reprise** en cas de rachat total avant 12 mois | pas de date lue |
| **Bitpanda** (`bitpanda.com/en/campaigns/bya-november`, code BYAPANDA26) | **3 % du premier transfert**, plafond 1 000 €, en euros stables (EURCV) | nouveau client de France, Italie, Pologne ou Espagne ; verser 10 € ; entrer le code ; puis **un seul** transfert de crypto depuis une autre plateforme à son nom ; ne rien sortir pendant 30 jours | payé le 05-02-2027 | **31-12-2026**, ou dès 1 000 inscrits |

- **Bitpanda, sans pari sur les prix :** acheter un euro stable (EURCV ou EURC, tous deux dans la liste des dépôts de Bitpanda, sans frais) sur Kraken, le transférer, attendre, le ramener. Frais supposés : 0,40 % à l'achat et à la revente (le tarif de Kraken pour les cryptos ; celui des euros stables n'a pas été lu), 0,58 et 0,20 EURCV de
  retrait. Sur 2 000 € : 60 − 17 = 43 € en 38 jours environ, soit 1,1 € par jour (5,7 pb). Au plafond (33 333 €) : 1 000 − 267 = 733 €. Le règlement dit « crypto-assets » et n'exclut pas les euros stables ; il ne les nomme pas non plus. Bitpanda peut changer ou finir l'offre à tout moment, sans recours.
- **OKX** (2 % des dépôts en crypto, jusqu'au 11-01-2027, payés en dollars stables, en 7 fois du 18-01 à la mi-avril ; il faut s'inscrire à l'offre avant de déposer) : 40 € pour 2 000 €, environ 22 € après les mêmes frais, en plus de trois mois. Pas mieux que le cash à cette taille.
- **En plus, si l'argent est là :** 60 € chez Monabanq (30 paiements par carte en 2 mois) ; 50 € chez Assurance vie Hello! (1 000 €, avant le 27-01-2027 ; mais les 80 € du compte sont « non cumulables avec toute offre commerciale ») ; 50 € chez MER Horizon +
  (1 000 € encaissés avant le 31-12-2026, sans retrait pendant un an, fonds en euros seul, 3,70 % en 2025).
- **Laissé de côté :** les primes qui demandent de déplacer ses prélèvements (80 € chez BoursoBank et Monabanq, 100 € chez Fortuneo, des bons d'achat ailleurs), Linxea (30 % de supports risqués obligatoires), Coinhouse (bons d'achat, à partir de 2 500 €) et Crypto.com (offre finie le 22-07-2026).
- **Qui paie :** l'établissement, pour recruter. **La barrière :** une fois par personne, et il faut être un nouveau client.
- **Supposé :** personne majeure, résidente en France, cliente d'aucun de ces établissements, avec une trentaine de paiements courants à répartir sur quatre mois.
- **Pas vérifié :** l'impôt (aucune page officielle ne parle de ces primes ; 31,4 % est le taux plein des placements en 2026, pris au plus prudent), l'acceptation des dossiers, le nombre de places restantes chez Bitpanda, et si la clause de Fortuneo contre le cumul touche ses propres 30 €.
- **Risque :** pendant 30 jours, l'argent est chez Bitpanda (plateforme agréée) et dans un euro stable (émis par Société Générale-Forge pour EURCV, par Circle pour EURC), sans garantie des dépôts. Oublier de fermer une carte payante, ou fermer trop tôt un compte à garder, mange la prime.
- **Ce qui dépend du propriétaire :** ouvrir les comptes et déplacer l'argent. Rien à faire côté labo.

## G. Un fonds d'actions du monde entier, dans un PEA (EURO1, mesuré le 23-12-2026)
**Qui paie :** les entreprises paient ceux qui portent le risque de les voir chuter. N'importe qui peut le toucher ; aucune plateforme à surveiller, aucune règle à suivre.

| Sur 2 000 €, après frais du fonds et impôt retenu sur les dividendes | Mesuré, 1999 à septembre 2026 |
|---|---|
| Au-dessus du cash en euros, avant l'impôt sur le gain | **1,48 pb par jour (erreur 0,91), soit 0,30 € par jour** |
| Mois au-dessus de zéro ; pire mois ; meilleur mois | 62 % ; −13,4 % ; +11,6 % |
| Chute la plus profonde | 57 % (2000 à 2003), retour au sommet en 2013 |
| Gardé cinq ans, impôt du PEA payé (18,6 % du gain) | sous le Livret A dans 30 % des départs passés ; 1 fois sur 20, −421 € ou pire ; au milieu +905 € |
| À partir de maintenant, si la prime est de 3 % par an (supposé) | en moyenne +0,25 € par jour de plus que le Livret A ; sous lui 30 % du temps |

- **Instrument :** un fonds coté « Monde » éligible au PEA, par exemple Amundi PEA Monde (DCAM, FR001400U5Q4, 0,20 % par an).
- **Entrée :** tout d'un coup bat douze parts mensuelles dans 67 % des départs (+59 € en moyenne) ; les parts adoucissent la pire première année (−303 € au lieu de −545 €).
- **Sortie :** aucune règle d'entrée et de sortie n'a fait mieux de façon prouvée (R577). On garde.
- **Taille :** par la chute qu'on supporte. Part dans le fonds, le reste en cash : 20 % → chute 8 % ; 35 % → 17 % ; 50 % → 27 % ; 100 % → 53 % (par mois).
- **Maillon faible :** une seule histoire de 27 ans, cinq périodes de cinq ans qui ne se recouvrent pas ; la prime à venir n'est pas connue. Il faut cinq ans au moins, ou l'impôt passe à 31,4 %.
- **Ce qui dépend du propriétaire :** ouvrir le PEA, choisir la somme. Ce n'est pas un conseil : c'est une mesure.

## H. Un robot dans les concours de prévision (CONTEST1, mesuré le 23-12-2026)
**Qui paie :** Metaculus distribue 50 000 $ par saison (trois par an) et 1 000 $ toutes les deux semaines aux robots qui prévoient le mieux. Pas de mise. L'IA est offerte pour le concours de la saison, sur demande.

| Saison | Rivaux sérieux (au moins la moitié des questions) | Prix d'un robot à 15 points par question |
|---|---:|---:|
| automne 2025 | 48 | 3 825 $ |
| printemps 2026 | 50 | 3 041 $ |
| été 2026 | 58 | 2 301 $ |
| automne 2026, menée à son terme par le calcul | 233 | 486 $ |

- **La formule :** part du prix = score² ÷ somme des carrés des scores payés. Entrer ne coûte rien à personne : rien n'arrête la foule. Le prix d'un même score a baissé de 79 % en une saison ; les 36 robots du site présents aux deux saisons auraient touché 6 369 $ puis 2 167, et neuf des douze payés en été ne gagnent plus rien.
- **Attendu en 2027, un robot simple sur Claude, trois saisons, avant impôt :** 1 860 $ par an face à la foule d'aujourd'hui, **980 si elle double, 530 si elle quadruple** (supposé ; mesuré sur les robots du site, pas sur le nôtre). Les rangs durent : corrélation de 0,55 à 0,80 d'une saison à l'autre.
- **Pas vérifié :** que le prix arrive en argent à un particulier français (les règles générales permettent des cartes prépayées et demandent des formulaires fiscaux américains) ; l'impôt.
- **État :** rien n'est lancé. Prochaine saison en janvier 2027 (celle de 2026 avait commencé le 5 janvier).
- **Ce qui dépend du propriétaire :** créer le compte et le robot, garder la clé secrète hors de la discussion, remplir les formulaires. **Ce que je ferais :** le programme, les prévisions, le suivi.

## I. Des parts de fonds immobilier vendues loin sous leur valeur (SCPI1, lu le 23-12-2026 ; piste sur papier, relue par un critique)
**Qui paie :** un associé pressé, dans un fonds qui ne rembourse plus. Il vend une fois par mois, sur un petit marché (252 parts, 177 000 € le 30 novembre). Le prix bas ne suffit pas : il faut une force qui le ramène vers la valeur, avec une date.

| Novapierre Résidentiel (appartements, surtout à Paris), par part | |
|---|---|
| Payé par l'acheteur le 30-11-2026, frais compris (4,8 % de commission, 5 % de droits) | 770,01 € |
| Valeur des immeubles moins les dettes, au 30-06-2026 | 1 248,84 € : le prix est 38 % en dessous |
| La force | vote du 08-12-2026 : le fonds de rachat peut monter de 8 à 40 M€ (95,9 % des voix, 33 % des parts ayant voté). Le vote autorise à le remplir, il ne promet rien : il contenait 1,3 M€ fin 2025. Prix annoncé : entre la valeur et 10 % de moins, avec un maximum de parts par personne ; prix et nombre « précisés ultérieurement » |
| Le précédent | fin 2024 : 1 757 parts rachetées à 1 227,42 €, 10 % sous la valeur, 16 au plus par personne ; 46 757 attendaient encore, et leur liste a été annulée en avril 2025 |
| Achat minimum d'un nouvel associé | **5 parts, soit 3 850 € : presque deux fois les 2 000 € du propriétaire** |

| Ce qui peut arriver, après impôt (36,2 % de la plus-value), si les 5 parts passent d'un coup | Par an | Sur 5 parts, en tout |
|---|---:|---:|
| Racheté dans un an à 1 124 € | +29 % | +1 129 € |
| Racheté dans deux ans, immeubles en baisse de 5 % | +11 % | +921 € |
| Racheté dans trois ans, immeubles en baisse de 10 % | +6 % | +713 € |
| Jamais racheté, revendu dans trois ans au prix d'aujourd'hui | −3 % | −344 € |
| Revendu dans trois ans 30 % moins cher | −14 % | −1 396 € |
| Revendu dans trois ans 50 % moins cher | −23 % | −2 097 € |

- **Ce fonds ne verse pas de loyers.** Il a versé une part de ses plus-values, 25 € bruts en 2025, 20 en 2024, rien en 2023. Si cela continue, 99 € net de plus par an sur 5 parts ; le tableau n'en compte pas.
- **Forme du pari :** un gain limité si le plan tient, une perte de 9 % si rien ne bouge, une grosse perte si le prix décroche. Les immeubles peuvent perdre 27 % avant qu'un rachat à −10 % rende moins que le prix payé.
- **La file d'attente :** à la réouverture, tout le monde s'inscrit en même temps, et chacun est servi dans l'ordre d'arrivée, par morceaux. 40 M€ paieraient 17 % des parts ; en 2024, 22 % des parts attendaient. Être servi dans l'année n'est donc pas le cas le plus probable.
- **Ce que les cas passés disent :** dix fonds fiscaux français achetés pendant leur liquidation, six d'entre eux 14 à 26 % sous leur valeur : +15 % en tout (3,5 % par an) si le reste vaut ce que dit le gérant et arrive mi-2028 ; +1 % si l'on revend au prix d'aujourd'hui, pour les sept qui ont un prix. En Allemagne, rien à gagner sous 30 % de décote. Ici la décote est plus grande, et la force est un rachat, pas une liquidation.
- **Ce qui peut tout arrêter :** la réouverture (« environ six mois », dit le gérant) peut glisser ou ne jamais venir ; l'argent des ventes sert aussi à la dette (10 M€ dus d'ici septembre 2027) ; la valeur est réexpertisée ; une perte ne se déduit d'aucun impôt.
- **Maillon faible :** aucun cas passé d'achat avant un rachat de ce type n'a été mesuré. C'est la prochaine mesure.
- **État :** papier. Trois prévisions écrites avant la première campagne (F638 à F640) ; la page du fonds est relue une fois par mois. Les autres fonds et les noms : [fund_discounts.md](methods/fund_discounts.md).
- **Ce qui dépend du propriétaire :** rien pour l'instant. Ce n'est pas un conseil d'achat, et l'achat minimum dépasse le capital prévu.

## J. Vendre l'assurance d'une semaine sur les cryptos (R592 historique ; R593 papier)
Petits gains fréquents, rares grosses pertes : l'inverse de la fiche E.

| Champ | Valeur |
|---|---|
| Instruments | options d'une semaine de Deribit réglées en dollars (Bitcoin, Ether, Solana, XRP) ; couverture sur les perps de Lighter (sans frais) |
| Entrée | chaque vendredi, à la première heure avec un échange à partir de 08:00 UTC : vendre l'option d'achat et l'option de vente au prix d'exercice le plus proche du cours, échéance du vendredi suivant |
| Couverture et sortie | position en perps refaite chaque heure pour ne pas dépendre du sens du marché ; tout finit le vendredi suivant à 08:00 UTC |
| Taille | au plus 1 € de monnaies pour 1 € de capital, toutes ensemble ; ordre minimum : 10 SOL (environ 1 180 $) ou 1 000 XRP (environ 1 490 $), donc trop gros pour quatre monnaies avec 2 000 € |
| Coûts comptés | vente 6 pb sous le prix de référence, 3 pb de frais par option, 1,5 à la fin, couverture au coût mesuré : environ 24 pb des monnaies par semaine |
| Preuve (R592 : SOL et XRP jamais lus avant, 94 semaines, 12/2024 à 09/2026) | **8,2 pb des monnaies par jour après coûts, 1,64 € pour 2 000 € de monnaies** (t 2,97) ; frais doublés 0,96 € ; cash 0,24 € |
| Avec Bitcoin et Ether, déjà vus | 4,9 pb par jour, 0,98 € (t 2,47) : le chiffre à suivre |
| Par an (SOL et XRP) | 2024 (4 semaines) +192 pb par semaine, 2025 +62, 2026 +37 ; **depuis avril 2026 : +0,8** |
| Forme | 64 % de semaines gagnantes, 73 % des mois ; asymétrie des semaines −0,4 ; pire semaine −5,9 % des monnaies, pire mois −6,0 %, meilleur mois 15 % du total |
| Pire cas calculé (volatilité vendue supposée) | −19 % sur Solana dans la semaine du 4 novembre 2022, −12 % sur XRP en août 2024 |
| Maillon faible | XRP fait 88 % du gain ; peu d'échanges sur XRP ; garantie à déposer sur deux plateformes, non comptée |
| Ce qui n'aide pas | ne vendre que lorsque la volatilité semble chère (−28 pb par semaine) ; acheter une protection lointaine (38 à 73 pb par semaine) |
| État | papier figé le 24-12-2026 (R593) ; aucune mise |
| Prochain test | lectures du 5 juillet 2027 et du 5 avril 2028 |

## K. Les quatre livres ensemble, sur le même argent (R599, papier)
Quatre petits gains payés par des gens différents. Leurs semaines n'ont presque pas de lien, donc leurs hasards s'annulent en partie.

| Champ | Valeur |
|---|---|
| Ce que l'on tient | le portage Kraken + Hyperliquid (fiche A1), l'achat du contrat de volatilité du samedi au lundi (R597), la tendance lente (fiche E), la vente d'assurance d'une semaine (fiche J) |
| Parts du capital | 50 % / 23 % / 52 % / 69 %, soit 1,94 fois le capital ; les trois dernières bougent chacune d'environ 1 % du capital par semaine |
| Après coûts, semaines déjà lues | **10,8 pb par jour, 2,17 € sur 2 000 €** (12/2025 à 09/2026, avec Kraken + Hyperliquid) ; 9,0 pb, 1,80 € (12/2024 à 09/2026, portage de quatre plateformes) ; cash 1,21 pb, 0,24 € |
| Sans le meilleur mois de chaque livre (04/2024 à 09/2026) | 5,6 pb, 1,12 € ; pire mois −93 € |
| Forme (12/2024 à 09/2026) | 86 % des mois positifs, pire mois −35 €, meilleur mois 18 % du total, pire semaine −89 €, asymétrie des semaines +1,8 |
| Relu par un critique, les mêmes parts sur Bitcoin et Ether depuis 2021 ([sortie](../experiments/four_books_v1/results/long_past.txt)) | depuis avril 2024, quand les contrats de volatilité existent : 1,59 € par jour, pire mois −60 €, 77 % des mois positifs ; **avec la couverture de la vente à 5 pb par côté et le portage à coût double : 0,72 €** (t 1,1 au-delà du cash). Depuis avril 2021 avec les mêmes duretés : 0,52 € (t 1,0) |
| La chance d'être gagnant, sur les 129 semaines déjà vues aux frais ordinaires ([sortie](../experiments/four_books_v1/results/odds.txt), refaite par un second programme) | 55 % des semaines gagnées, +26 € contre −20 € ; après un an, au-dessus de zéro dans 87 % des tirages si l'avantage vu est vrai, 71 % s'il est de moitié, 49 % s'il est nul. À l'avantage de moitié, tripler la mise passe la chance de battre le cash de 54 à 59 % et celle de perdre 30 % en route de 0 à 32 %. Clôtures de semaine seulement, marges non vérifiées ; une panne de plateforme (10 % par an, une place médiane) aggrave tout |
| Ce qui fait tenir le total | les trois autres livres. **La vente d'assurance ne vaut sa place que couverte sur une plateforme sans frais** (Lighter). À 5 pb par côté depuis 2021, avec les mêmes duretés : sans elle 0,77 € par jour et un pire mois de −57 € ; avec elle, couverte seulement quand l'écart dépasse 0,10 pièce (choisi après coup), 0,90 € et −131 € ; couverte chaque heure, 0,52 € et −136 € ([sortie](../experiments/four_books_v1/results/slow_hedge.txt), refaite par un critique) |
| Ce que ce n'est pas | une preuve : chaque livre a été choisi sur une partie de ces semaines. Attendre la moitié ou moins |
| Argent à déposer | environ 0,99 du capital sur cinq plateformes, en partie supposé ; à lire sur la page de chaque plateforme avant toute mise |
| Taille minimum | environ 4 000 € pour vendre les options des quatre monnaies ; avec 2 000 €, Bitcoin et Ether seulement (0,01 et 0,1 pièce, soit 491 et 156 $ le 24-12-2026) |
| État | papier figé le 24-12-2026 ; aucune mise |
| Prochain test | lectures du 5 juillet 2027 et du 5 avril 2028 |

## L. Vendre une monnaie avant un gros déblocage (R265 historique ; R1412 papier)
- **Par jour, sur 2 000 € :** 0,58 € si la moitié du gain déjà vu est vraie, 1,15 € s'il est vrai en entier, avec 17 cas par an ouverts depuis la France et 400 € vendus et 400 € achetés à chaque cas ; cash 0,24 €, gagné à côté.
  Un cas bouge de 49 € en temps normal ; le pire des 131 cas vus aurait perdu 147 €. Gain par grands coups des deux côtés : ce n'est pas un livre régulier.
  **Chance d'être devant le zéro**, si la moitié du gain est vraie : 62 % après un mois, 85 % après un an ; s'il est vrai en entier : 73 % et 98 %.
- **La règle :** sept jours avant que l'équipe ou les premiers investisseurs reçoivent des jetons valant au moins 0,82 jour du volume du contrat, vendre la monnaie et acheter la même somme de bitcoin ; tout refermer le jour du déblocage.
- **Preuve, en échantillon :** +6,19 % par cas sur 131 cas (2021 à septembre 2026), coûts comptés. **Contre :** seuil et durée choisis sur ces mêmes années ; la même vente sur tous les déblocages a échoué sur 57 cas réservés (−3,45 %, [R286](../experiments/reserved_batch1/FINDINGS.md)) ;
  les monnaies ouvertes depuis la France donnaient 5,1 %, et une monnaie qui débloque pour la quatrième fois ou plus 3,3 %.
- **Coûts :** 0,40 % les deux jambes. Relevés en décembre pour la monnaie seule, aller et retour, 1 000 dollars : 13 à 28 pb sur Hyperliquid, 45 et 70 sur les deux plus minces.
- **Décision :** au 20e puis au 45e gros cas depuis le 3 novembre 2026 (3 au 23 décembre) : entre le printemps et l'automne 2027, puis entre fin 2027 et fin 2028. Chance écrite de réussite : 8 % puis 20 %. Pas de mise avant.
- **Commandes :** `python scripts/run_unlock_large.py count` (tailles seulement), puis `look 1`, `look 2`. [Page](../experiments/unlock_large_v1/PREREG.md).

## M. Volontaire chez Kraken : recevoir les positions fermées de force (R1434, lu ; suite sur papier à figer)
- **Par jour, sur 2 000 € :** environ 3 € (16 pb, t 2,1) refaits sur les 88 jours du 1er octobre au 27 décembre 2026, après frais ; 7 € en septembre, à la répétition (t 1,95). **Fourchette prudente du critique : 0 à 3 €, au milieu 1 €** ; cash 0,24 €. 24 jours gagnants, 16 perdants, 48 sans rien ; pire jour −37, asymétrie +1,9 ; novembre fait 60 % du total. **Pas de mise.**
- **Règle :** s'inscrire comme volontaire en demandant au moins 0,23 % de rabais sur Bitcoin et Ether, 0,30 % ailleurs, 2 000 dollars au plus par lot. Présent seulement quand les cinq dernières ventes sont à moins de 0,25 % du prix de référence. Revendre tout cinq secondes après.
- **Qui paie, et pourquoi il y est obligé :** le compte vidé, puis la réserve de Kraken (25 millions de dollars). Le carnet n'a pas pu tout prendre.
- **Pourquoi un petit compte :** on est servi du moins cher au plus cher, à parts égales entre ceux qui demandent pareil. Les gros robots demandent 0,13 à 0,24 % et débordent pendant les ruées ; nous prenons ce qui reste.
- **La piste vit de la casse des autres :** 77 grosses positions données en dix mois, puis 172 en cinq mois. Estimation d'après les volumes, au gain moyen de l'automne : environ 2,80 dollars par jour au rythme de décembre, 0,40 à celui d'octobre, 0,30 ou moins à celui de l'hiver dernier ; deux à quatre mois sur quinze au-dessus de 1 ([compte](../experiments/assignee_v1/results/supply.txt)).
- **Maillon faible :** aucun compte français n'a été vu avec ce programme ; il faut un robot jour et nuit ; un rival peut demander moins que nous à tout moment ; toujours présent, on aurait perdu 648 dollars en un jour. Avec des frais doublés, plus rien.
- **D'où vient le gain :** presque tout de Bitcoin et d'Ether. Vu après la lecture : à vérifier sur des jours neufs. Sur les 80 pires heures de l'année d'avant, la même revente n'aurait rien laissé de mesurable (un seul jour, le 19 août, décide), et rien de connu avant un lot n'annonce ces mauvaises heures.
- **Suite ([R1435](../experiments/assignee_fwd/PREREG.md)) :** Bitcoin et Ether seuls, avec un rabais choisi chaque lundi d'après les quatre semaines d'avant, pour suivre les rivaux. Une lecture en avril 2027 sur 92 jours qui n'existent pas encore.
- **Dossier :** [résultat](../experiments/assignee_v1/FINDINGS.md).

## N. L'ordre que seuls les gens peuvent prendre, protégé tout de suite (R1439, lu ; répétition de janvier à mars 2027)
- **Par jour, sur 2 000 € :** 1,90 € (9,6 pb, t 3,0) refaits sur 121 jours jamais ouverts, octobre 2025 à mars 2026, après frais ; cash 0,24 €. **Fourchette prudente du critique : 0,50 à 2 €.** 32 % de jours gagnants, asymétrie +3,2, pire jour −13 dollars, meilleur +44. Par mois, en dollars : +112, +18, +52, +40, +24, −14 ; octobre fait la moitié. Ether seul d'avril à décembre 2026 : +1,24 dollar par jour. **Pas de mise.**
- **Règle :** sur Paradex, Bitcoin et Ether, un ordre d'achat 0,20 % sous le juste prix et un de vente 0,20 % au-dessus, 2 000 dollars, que seuls les gens peuvent prendre. Servi : prendre aussitôt la position contraire sur Lighter, sans frais. Sortir par un second ordre qui attend à 0,02 % du juste prix. Rien ne reste après 23 h 20 UTC.
- **Qui paie, et pourquoi :** des gens pressés, dont l'ordre passe à travers le carnet. La plateforme les fait attendre 0,3 seconde pour que les ordres comme le nôtre puissent bouger.
- **Des mois à vide :** de mai à juillet 2026, la règle n'aurait presque rien rendu (18 dollars en trois mois, sans grosse perte) ; d'avril à août, 1,37 dollar par jour en tout ([calcul](../experiments/people_patient_v1/results/spring.txt), jours déjà ouverts). Elle gagne quand le carnet de Paradex est mince, pas quand il y a plus de monde.
- **Maillon faible : la vitesse.** Le gain tient tant que notre prix a moins d'une demi-seconde (environ 2,65 € par jour à 0,3 seconde fixe, vu après coup sur les mêmes jours) ; à une seconde il n'y a plus rien. Le trajet Binance → nous → Paradex, chronométré le 29 décembre sans compte ni ordre, prend 0,14 à 0,16 seconde depuis les États-Unis ([mesure](../experiments/people_patient_v1/results/loop.txt)) : la moitié du délai supposé. Le temps passé à l'intérieur de Paradex reste inconnu. Il faut un petit serveur allumé jour et nuit, près de Tokyo si possible (quelques euros par mois, à compter en plus).
- **Autres risques :** la plateforme se vide (les achats et ventes des gens sur Bitcoin y sont passés de 285 à 2,5 millions de dollars par jour en un an) ; la couverture n'a jamais été passée pour de vrai (aux prix de Lighter à la minute, même résultat) ; peu de jours font presque tout ; ni Paradex ni Lighter n'ont d'agrément en France.
- **Suite figée ([R1440](../experiments/people_patient_fwd/PREREG.md)) :** répétition sur les jours de janvier à fin mars 2027, prix vieux de 0,3 seconde exactement, prix de Lighter relevés chaque seconde ; regards le 16 février et le 2 avril, 30 % de chances. Réussie, elle doit encore tenir 28 jours de plus. Puis seulement de tout petits ordres réels, à la main du propriétaire.
- **Six autres monnaies (R1441, [résultat](../experiments/people_coins_v1/FINDINGS.md)) :** 3,28 dollars par jour d'octobre à décembre 2026 (t 4,6), mais 195 en octobre, 85 en novembre et 8 en décembre. Attendu en janvier d'après le critique : environ 0,50 dollar par jour.
- **Conditions de Paradex :** elles refusent la récolte de données par robot, leur guide invite les programmes. Le propriétaire permet de lire et de calculer sans garder de copie (30 décembre) : les fichiers bruts sont effacés après chaque lecture.
- **Sa contraire :** aucune trouvée. Ce qui gagne un peu ses mauvais jours (mouvement de la journée suivi +9 dollars, options d'un jour +5) gagne bien plus ses bons jours (+46, +52) ([calcul](../experiments/companion_v1/results/contrary.txt)). Elle se tient à côté des ordres du week-end, presque sans lien avec eux.
- **Dossier :** [résultat](../experiments/people_patient_v1/FINDINGS.md) ; la version sans protection : [R1436](../experiments/people_only_v1/FINDINGS.md), [R1438](../experiments/people_norun_v1/FINDINGS.md).

## D. Candidates (pas encore des pistes ; les questions sont dans `docs/reviews/open_questions.md`)
| Id | Stratégie précise | État | Pourquoi pas encore |
|---|---|---|---|
| O7d | vendre le straddle BTC à 1 jour du dimanche 08:00 UTC (Deribit) quand son prix dépasse le mouvement attendu | 2026 : trop cher de 35 à 49 bp (constat après coup) | à confirmer en 2027 hors échantillon ; queues de distribution du dimanche soir |
| Q01 | écart entre l'indice gelé de Variational et xyz pendant le week-end | enregistrement depuis le 25-11 | première lecture le 29-11, règle écrite d'avance |
| TWIN2 | être dans l'action la plus échangée d'une société à deux actions ; passer dans l'action rare quand elle est 800 bp ou plus sous son écart habituel (moyenne sur 125, 250 et 500 clôtures) et que la moitié de l'écart paie l'aller et le retour, aux deux prix lus juste avant de passer les ordres ; revenir à zéro ; part de la place = 300 ÷ mouvement habituel de l'écart ; cinq places de 400 €. **Version « deux fois moins chère » (TWIN8) :** seulement si l'action rare est aussi moins chère que l'autre ; cinq places entières, achetées et vendues contre du cash | Version TWIN8, une lecture sur des actions brésiliennes neuves : **+1,92 bp par jour depuis 1995 (0,81), 97 € par an sur 2 000 €, avant 53 ou 211 € de garde** ; pour qui achète avec du cash, au-dessus du marché : +2,39 (1,17), 120 € ; 2023-2026 : −1,62 (1,74) ([R586](../experiments/twin_twice_v1/FINDINGS.md)). Version TWIN2 : Brésil, 27 années lues : **+0,80 bp par jour de bourse sur 2 000 € (erreur 0,35), 2,0 % par an en plus des actions** ; tes 56 paires, années déjà vues : +0,69 (0,24), 1,7 % par an ; Corée, une lecture : +0,23 (1,15), 0,6 % par an, indécis | au Brésil, surtout dans des actions peu échangées, et 53 ou 211 € de frais fixes par an ; sur les 56 paires, 6 occasions par an depuis 2020. **Fermé pour 2 000 € le 24-12** : le papier ne peut pas le prouver à temps (4 à 28 ans en Corée) ([R582](../experiments/twin_brazil_v1/FINDINGS.md), [R583](../experiments/twin_memory_v1/FINDINGS.md), [R585](../experiments/twin_korea_v1/FINDINGS.md), [dossier](methods/twin_prices.md)) |
| K1 | vendre le perp mondial d'une pièce délistée par Upbit/Bithumb pendant les 30 jours de liquidation | idée, P ≈ 0,2 | historique des notices à constituer ; la même famille (R267) a donné un résultat nul |
