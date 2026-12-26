# Miser selon la confiance : ce que le labo a essayé, ce qui marche, et les pistes (2026-12-26)

## Résumé pour le propriétaire
- **Ta règle est la bonne en principe :** miser plus quand on est plus sûr, moins quand on l'est moins, et changer la
  mise quand une information arrive. Un x3 fixe ne l'est pas.
- **Ce qui a marché :** réduire la mise quand le marché s'agite (la plus grosse baisse recule, par exemple de 47 % à
  27 %), miser plus quand des signaux indépendants sont d'accord (gain plus net, mais sous la barre fixée et avec plus
  de concentration ; lecture en avant vers mi-janvier 2027), miser plus sur les grands écarts du week-end (sur le
  passé ; lecture en 2027).
- **Ce qui a perdu :** miser plus après avoir gagné, ou passer sur la stratégie qui vient de gagner (perte maximale
  de 55 % contre 8 % en gardant tout).
- **La nouveauté :** les probabilités que le labo écrit avant ses résultats tombent juste (392 résolues : dit 13 %,
  arrivé 16 % ; dit 71 %, arrivé 71 %). Elles n'avaient jamais servi à fixer une mise. Presque toutes portaient sur des
  données déjà là : on ne sait pas encore si elles valent pour l'avenir. Le test est figé ([R945](../../experiments/x_conviction_v1/PREREG.md)).
- **Sur la durée :** avec les paris actuels, des montants petits : d'après les probabilités écrites, en moyenne 1,3 des
  cinq paris principaux confirme sa prochaine lecture. La mise multiplie un avantage, elle n'en crée pas : ce qui
  décide, c'est de trouver de nouveaux paris plus vite qu'ils ne s'usent.

## 1. Les phrases du propriétaire en termes techniques
| Ce qui a été dit | Termes techniques | Ce que ça veut dire pour le labo |
|---|---|---|
| des traders ont gagné énormément | queue droite d'une loi asymétrique ; biais du survivant ; talent contre chance (taux de fausses découvertes) ; persistance ; levier | pas de preuve que les meilleurs d'une année le restent ([R930](../../experiments/x_revtop_v1/FINDINGS.md), [R931](../../experiments/x_revhl_v1/FINDINGS.md)) ; 49 % des montées finissent en liquidation ou en perte de plus de la moitié ([R932](../../experiments/x_revclimb_v1/FINDINGS.md)) |
| bien ou mal sur la durée | croissance géométrique ; érosion par la volatilité ; ergodicité ; probabilité de ruine ; critère de Kelly (espérance du logarithme) | un levier trop fort détruit la croissance même avec un avantage positif |
| un taux de risque dynamique | taille de position variable ; fraction de Kelly à paramètres mobiles ; ciblage de volatilité ; contrôle du repli (CPPI) ; budget de risque ; CVaR | la volatilité se prévoit (elle vient par grappes), pas la direction |
| miser quand la confiance est au plus haut | taille pondérée par la conviction ; méta-étiquetage ; Kelly bayésien (mise proportionnelle à la probabilité) ; coefficient d'information (Grinold) ; calibration (score de Brier) | n'a de sens que si la confiance prévoit vraiment le résultat : à mesurer |
| des informations pour et contre | agrégation de preuves ; mise à jour bayésienne (log-cotes) ; facteur de Bayes ; e-valeurs ; mise en commun d'opinions ; empilement de modèles | chaque information déplace la probabilité écrite |
| un multiplicateur dynamique | apprentissage en ligne (experts, Hedge, Fixed-Share) ; bandits (échantillonnage de Thompson) | ce qui apprend sur les prix récents a surtout suivi le bruit ([R414](../../experiments/famswitch_v1/FINDINGS.md)) |
| un x3 fixe n'a aucun sens | levier constant = hypothèse de stabilité ; risque d'estimation ; mise nulle sous un seuil de confiance | avec des coûts, une confiance basse donne une mise nulle, pas petite |

## 2. Ce qui a déjà été testé
| Idée | Résultat | Où |
|---|---|---|
| Plus de mise quand trois signaux de flux sont d'accord | Sharpe +0,15 / +0,29 / +0,45 (barre 0,3) : pas passé ; suivi en avant à 90 jours notés | [R217](../../experiments/sizing_v1/FINDINGS.md), [R218](../../experiments/mexc_fwd_sq/PREREG.md) |
| Plus de mise après de bons résultats, ou Kelly sur le passé récent | perd dans toutes les fenêtres | [R217](../../experiments/sizing_v1/FINDINGS.md) |
| Cible de volatilité (moins de mise quand ça secoue) | même Sharpe ; plus grosse baisse de 47 % à 27 % (R217), divisée par 3 avec un gain réduit aussi (R941) | [R217](../../experiments/sizing_v1/FINDINGS.md), [R941](../../experiments/x_dyn2_v1/FINDINGS.md) |
| Portage pondéré par la largeur et la durée de l'écart | NUL (30 essais) | [R281](../../experiments/sizecarry_v1/FINDINGS.md) |
| Filtre d'apprentissage automatique : ne miser que quand c'est « sûr » | échec | [R531](../../experiments/carry_meta_v1/FINDINGS.md) |
| Passer sur la stratégie qui gagne (pondération exponentielle, meneur) | plus de rendement, repli de 55 % et 49 % contre 8 % | [R414](../../experiments/famswitch_v1/FINDINGS.md) |
| Règles de portage adaptatives (ruptures, Thompson...) | NULLES | [R630](../../experiments/x_dynscreen_v1/FINDINGS.md) |
| Rechoisir chaque année le portage sur son passé | gagne (+8,3 % par an, t 3,1), univers choisi après coup | [R541](../../experiments/carry_reselect_v1/FINDINGS.md) |
| Plus de mise sur les grands écarts du week-end | 2,42 € contre 2,04 € par jour sur le passé ; lecture 2027 | [R1415](../../experiments/weekend_size_fwd/PREREG.md) |
| Alarme valable à tout instant (e-processus) | en place pour la règle d'arrêt | [lab/anytime.py](../../lab/anytime.py) |

## 3. La conclusion qui tient avec tout le reste
1. **Chercher** des paris où l'on est payé, sur des marchés petits ou neufs, avec peu de trades
   ([la trame](../guides/DECOUVERTE.fr.md)).
2. **Donner à chacun une probabilité écrite,** partie du taux de base de sa famille, déplacée par chaque information.
3. **Miser** selon cette probabilité et le gain en jeu (Kelly), jamais au-dessus du maximum que le pire cas permet ;
   zéro sous le seuil où les coûts mangent l'espérance. Ce qui paie est l'écart entre ta probabilité et celle que le
   prix contient déjà : une certitude partagée par tous est déjà dans le prix.
4. **Réduire** quand la volatilité monte ; **sortir** quand la cause disparaît.
5. **Ne pas** augmenter parce qu'on vient de gagner.

**Pourquoi un x3 fixe est dangereux.** Avec un levier L, la croissance du capital vaut environ L × gain − L² × σ² / 2
(σ : agitation annuelle). À 60 % d'agitation, un x3 ne fait croître l'argent que si l'idée rapporte plus de 54 % par an
en moyenne. Pour une idée à 10 % par an, Kelly dit 0,3 fois, pas 3.

## 4. Les pistes, de la plus solide à la plus folle
1. **R945** (figé) : les mises selon la probabilité écrite, mise à jour ou non, contre des mises égales.
2. **Cible de volatilité sur chaque livre en papier :** mesurer la baisse évitée.
3. **Accord de signaux indépendants** (R218, vers mi-janvier 2027), puis le même principe au week-end : taille de
   l'écart, volume, nouvelles.
4. **Confiance au jour le jour sans se tromper soi-même :** la e-valeur d'une nouvelle voie (parier contre « aucun
   avantage », Shafer 2021 ; Waudby-Smith et Ramdas) multiplie les cotes de départ ; la mise suit. Valable à chaque
   regard, à condition de l'écrire dans le protocole de la voie avant la première donnée.
5. **Plusieurs prévisionnistes** (les deux sessions, d'autres modèles, le propriétaire) : chacun écrit sa probabilité
   avant, on combine les log-cotes, et ceux qui visent juste pèsent plus.
6. **Vérifier la façon de changer d'avis** ([Augenblick et Rabin 2021](https://faculty.haas.berkeley.edu/ned/AugenblickRabin_MovementUncertainty.pdf)) :
   chez un bon réviseur, la somme des carrés des changements de probabilité égale en moyenne l'incertitude levée.
   Au-dessus, il sur-réagit ; en dessous, il traîne.
7. **Poids des nouvelles écrits d'avance :** pour chaque pari, les nouvelles attendues et de combien chacune déplace
   les cotes. La mise bouge sans humeur.
8. **La confiance qui s'use :** sans nouvelle preuve, la probabilité revient vers le taux de base de la famille, à une
   vitesse calée sur l'usure mesurée (demi-vie de 5,6 mois sur le carry en 2026, [R943](../../experiments/x_carrylife_v1/FINDINGS.md)).
9. **Le prix comme avis à battre :** comparer nos probabilités à celles que donnent les options et les marchés oui/non
   (en lecture seule), et ne miser que sur l'écart.
10. **Vendre la calibration :** les concours de prévision payés sans mise ([fiche H](../STRATEGY_BOOK.md) : Metaculus,
    attendu 530 à 1 860 $ par an pour un robot, prix en baisse, accès au paiement non vérifié).
11. **Haltère :** l'essentiel sans risque, une petite part en paris à gains rares et grands (tendance pyramidée,
    options avant un événement daté). La pyramide a payé en 2013-2019, plus depuis ([R881](../../experiments/x_convex_v1/FINDINGS.md)).
12. **Bandit :** répartir entre les paris par échantillonnage de Thompson, pour continuer d'explorer les naissances.
13. **Compter les copieurs :** quand une méthode se répand (dépôts de code, articles, positions ouvertes), baisser la
    confiance avant que le gain baisse.
14. **Marché de prédiction maison :** plusieurs agents qui parient entre eux ; son prix sert de confiance (non testé,
    risque de s'auto-convaincre).

## 5. La confiance qui bouge toute seule
[`scripts/update_conviction.py`](../../scripts/update_conviction.py) recalcule la chance de réussite d'un pari à partir
de ce que sa voie a publié. La radar le lance chaque lundi. La règle est la même pour tous :
- **départ :** la moitié du gain sur lequel la voie a été construite, avec une incertitude aussi large ;
- **bruit :** celui du parent, comme dans le calcul de puissance de la voie ;
- **usure :** la demi-vie mesurée quand il y en a une (carry : 5,6 mois, [R943](../../experiments/x_carrylife_v1/FINDINGS.md)) ;
- **décision :** la règle figée de la voie, appliquée à chaque scénario simulé. La part des réussites est la probabilité
  (« probabilité prédictive de succès », Spiegelhalter, Freedman et Blackburn 1986).

| Pari | Écrit à la main | Calculé le 26/12 | Données lues | Avec d'autres départs et bruits |
|---|---|---|---|---|
| Carry (R509), premier examen le 17/02/2027 | 25 % | 48 % | 37 jours, +3,4 pb par jour | 33 à 88 % |
| Nuit de Séoul (R1406) | 40 % | 16 % | examen 1 : 13 nuits, −4,3 pb | 4 à 35 % |

- **Le 25 % du carry, écrit à la main, correspondait au scénario le plus pessimiste du labo** (départ à 1,8 pb par jour,
  [truth_math](truth_math_20261222.md), avec le bruit le plus fort : 24 %). La règle commune donne 48 %.
- **Le 40 % de Séoul datait d'avant le premier examen,** qui est négatif. La page l'affichait encore le 26.
- **Limite :** la règle a été écrite après que ces variantes ont été vues ; le départ à moitié est l'habitude du labo.
- Les quatorze autres paris n'ont encore rien publié de lisible : leur confiance ne bouge que sur une nouvelle écrite.
