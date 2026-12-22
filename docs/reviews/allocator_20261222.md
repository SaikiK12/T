# L'allocateur bayésien, brique 4 de la méta-stratégie adaptative (2026-12-22)

Unité ALLOCATOR. Information, pas des ordres (`AGENTS.md`, règles 5 et 6). Code : `lab/allocator.py` (fonctions pures,
sans réseau), `scripts/allocate.py`, `tests/test_allocator.py` (25 tests à réponse connue). `research/allocator/population.csv`
cite chaque nombre en fichier:ligne. Sortie : `research/allocator/2026-12-22.md` et `allocation.json` (S = 20 000,
graine 20261222). Aucun identifiant de round : un outil de décision, pas un test.

## Résumé pour le propriétaire
- **Argent réel aujourd'hui : 100 % cash.** Seul CARRY_KHL a passé `lab.gate.go_real()` (R510 ; recalculé ici sur ses
  30 nets publiés : PASS, 67 % de jours positifs, pire jour −0,24 %). Ses contrôles propriétaire sont en attente :
  accès aux dérivés Kraken EEA, plafond de levier, argent dont la perte de moitié d'un coup est acceptable.
- **Le carry vaut, a posteriori, 1,69 ± 0,70 pb/jour pour une vraie mise à 1x.** P(> T-bill 1,22) = 0,75 ;
  P(> barre 1,52) = 0,59.
- **À 1x, la règle du barème, l'allocateur ne met rien dans le carry.** Les queues coûtent environ 0,47 pb/jour
  (faillite d'une plateforme surtout, puis krach et liquidation). Il reste environ 1,22 pb/jour, exactement le T-bill.
- **Ce qui changerait la réponse :** des récompenses Auto Earn de Kraken qui continuent pendant que l'USDC sert de
  marge (+0,58 pb/jour) donnent 50 % de la mise à 1x, +19 €/an sur 2 000 €. Le levier 2x donnerait 40 % (+21 €/an),
  mais SLOT2 et le barème l'interdisent (§6).
- **Vaults (HLP, LLP) et Orderly (R620) : poids 0, même si leurs lectures de 2027 réussissent.** Avec le
  rétrécissement mesuré par le labo (β ≈ 0,18), aucune issue plausible à 90 jours ne les met au-dessus du cash.
- **Le rendez-vous qui compte est R509 à 90 jours, vers le 2027-02-17.** S'il échoue (P 0,04), le carry sort même du
  portefeuille papier. S'il passe (P 0,11), il monte à 2,02 pb/jour.

## 1. Une méta-stratégie adaptative
- **Une population de règles fixes** (carry, vaults, écart de clamp, rendement de marge, cash), chacune avec son
  mécanisme, son payeur, ses plateformes et ses risques de queue écrits dans `population.csv`. L'allocateur en fait une
  seule allocation, qui change à chaque lecture publiée : la brique 4 de `dynamic_strategy_20261222.md` §4.
- **Exploration et exploitation sont séparées.** Les voies papier (R509, R446/R447, R620, le radar) explorent
  gratuitement : elles reçoivent un poids papier et un poids conditionnel calculé d'avance. Le capital (l'exploitation)
  ne va qu'à une ligne qui a passé `go_real()` et dont les contrôles propriétaire sont faits.

## 2. Méthode
1. **A priori bayésien empirique (Efron).** μ_k ~ N(β·IS_k, sd_β²·IS_k² + β²·se_IS² + (τ·IS_k)²), β et
   l'hétérogénéité τ venant de `truth_math_20261222/shrink_fits.csv` (τ sur l'échelle des ratios, d'où (τ·IS)²). Carry :
   « carry without R510 » (β 0,158 [0,049 ; 0,281], τ 0,104), car R510 est l'observation. Autres lignes :
   « carry/structural » (β 0,184 [0,054 ; 0,302], τ 0,118) ; pour Orderly, le brut est rétréci, pas le coût fixe (R620).
2. **Mise à jour normale-normale** par chaque lecture publiée. Aucun journal avancé n'est lu avant sa date.
3. **Prédictive a posteriori sur un an.** Dans chaque scénario, μ_k est tiré de sa loi a posteriori. On ajoute la
   somme d'un bootstrap par blocs de la série quotidienne publiée, centrée et coupée avant les périodes réservées :
   R508 avant 2026-10-01, LLP et HLP en 2026 avant 2026-11-11. Pour Orderly, sans série publiée, c'est un AR(1)
   (sd 0,996, ρ 0,587). On retranche les sauts : arrivées de Poisson à un taux tiré de Gamma(événements + 0,5,
   exposition), sévérités empiriques.
4. **Chocs communs.** Un krach touche tous les livres exposés ; une seule faillite d'Hyperliquid touche HLP et la
   jambe courte du carry. La queue jointe grossit par rapport à des chocs indépendants (test dédié).
5. **Liquidation compte par compte, en marge croisée** (`lab.margin.liq_move`). Maintenance 5 % chez Kraken, 16,7 %
   chez Hyperliquid (`lab.liquidation.hl_maintenance_rate(3)`). Le pire mouvement annuel du panier suit une queue de
   Pareto, ancrée sur le pire jour (−24,2 % / +20,9 % sur 1 268 jours, `docs/archive/stake_dhl_20261123.md:16-19`),
   d'indice α = 2,99 ajusté sur les fréquences de liquidation de R602 (`a_levbook_v1/results/leverage.csv`). Une année
   de krach contient le creux du mark Kraken du 2025-10-10, −43,8 % (`stake_dhl_20261123.md:205-206`).
6. **Croissance de Kelly sous contrainte de CVaR.** Maximiser E[log(1 + R_p)] sur w_k ≥ 0, Σw ≤ 1 (reste en T-bill),
   avec CVaR₉₅ de la perte annuelle ≤ 10 % (variable auxiliaire de Rockafellar-Uryasev, moyenne d'échantillon, SLSQP),
   au plus 20 % par plateforme de vault, 50 % sur Hyperliquid, et un levier sous le plafond légal (2x, 10x en PCCA).
   P(perte ≥ 20 %) ≤ 5 % découle de CVaR₉₅ ≤ c pour c ≤ 20 % (vérifiée : 0,26 %). **Kelly fractionnaire** (MacLean,
   Thorp et Ziemba) : ½ et ¼. **Contrôle croisé** de Busseti, Ryu et Boyd (λ = 13,4) : 46 % contre 40 %.
7. **Calendrier de décision précommis** (analyse préposterieure) : pour chaque lecture gelée, la probabilité prédictive
   de chaque issue sous sa règle, la moyenne attendue de la lecture (normale tronquée), la loi a posteriori et
   l'allocation qui suivent.
8. **Règle d'arrêt d'une mise réelle.** L'e-processus de `lab.anytime_v2` tourne sur le manque à gagner quotidien
   (cash − P&L/mise, en pb), au seuil E ≥ 40, avec l'arrêt du barème à −25 %. Le registre du propriétaire est lu hors
   du dépôt (`--ledger`) ; seuls le mot CONTINUE/STOP et l'e-valeur sont écrits.

## 3. Entrées (sources dans `population.csv`)
| Ligne | In-sample | Lecture publiée | A priori → a posteriori, pb/jour à 1x |
|---|---|---|---|
| CARRY_KHL | R508 6,65 ± 0,97 | R510 30 j : 3,97, soit 3,46 ± 1,35 pour une vraie mise (fixed-qty −0,446, décisions à 01:18 −0,067 ; `carry_audit_20261222.md:68-69`) | 1,05 ± 0,81 → **1,69 ± 0,70** |
| VAULT_LLP | 3,01 (2026, `vaults_repro_20261222/summary.csv:10`) | aucune avant le 2027-02-08 | 0,56 ± 0,42 |
| VAULT_HLP | 2,88 (2026, pas de 14 jours, `summary.csv:3`) | aucune | 0,53 ± 0,54 |
| ORDERLY_CLAMP | brut 2,086 par unité de jambe, aller-retour 42 pb | aucune avant le 2027-03-23 | 0,13 ± 0,14 (capital, net × L/2) |
| MARGIN_YIELD | Kraken 4,25 % sur la moitié Kraken (+0,58) ; HL 2,707 % sur la moitié HL au-delà de 10 k$ (+0,37) | conditions contractuelles | rattaché au carry |
| Cash | T-bill 1,219 (`lab/tbill.py:11`, escompte 4,34 %) ; Livret A 1,7 % (0,466) ; €STR 2,445 %, soit 1,677 % après la flat tax de 31,4 % | — | — |

- **Sauts.** Faillite d'une plateforme DEX : 4 sur 86,8 plateformes-années, sévérités {0 ; 0 ; 0,95 ; 1}
  (`vault_hazard_20261222/hazard.csv:8`, `severity.csv:4`). Kraken : 1,5 % par plateforme-année, 75 % récupérés
  (`december_decision_20261125.md:218-219`). Vidage d'un vault : 7 sur 58,2 pool-années (`hazard.csv:2`,
  `severity.csv:2`). Krach : 1 en 3,47 ans ; carry −22,7 pb, LLP −535 pb (`crash_days.csv:4`) ; HLP +9,7 % sur ce pas
  (`hlp_steps.csv:73`), donc aucune perte.
- **Change.** EUR/USD 0,46 %/jour, soit 7,4 %/an (Yahoo EURUSD=X par `lab.markets`, 2021-01..2026-09).
- **Cash en euros, vérifié ce jour.** service-public.gouv.fr F2365 (vérifié le 01/08/2026) donne le Livret A à
  **1,7 % du 1er août 2026 au 31 janvier 2027**. Le 1,5 % de `room_20261222/scout_small_capital.md` valait de février à
  juillet 2026 : le 1,7 % du labo est de nouveau à jour. €STR : ECB Data Portal, 2026-12-21. Tout est dans
  `research/allocator/external_rates.json`.

## 4. Première sortie
| Mise | Type | Poids | pb/jour | €/an (sur le T-bill) | CVaR₉₅ | Perte 1 an sur 20 | Base EUR : €/an, CVaR₉₅ |
|---|---|---|---|---|---|---|---|
| 2 000 € | réel | cash 100 % | 1,22 | 89 (0) | −4,4 % | −4,4 % | 34, −1,7 % |
| 2 000 € | papier, Kelly | carry 40 % à 2x | 1,50 | 110 (+21) | 10,0 % | 4,8 % | 77, 12,3 % |
| 2 000 € | papier, ½ / ¼ Kelly | carry 20 % / 10 % à 2x | 1,36 / 1,29 | 99 / 94 (+10 / +5) | 2,8 % / −0,8 % | 0,2 % / −2,1 % | 55 / 45 |
| 50 000 € | réel | cash 100 % | 1,22 | 2 225 (0) | −4,4 % | −4,4 % | 850, −1,7 % |
| 50 000 € | papier, Kelly | carry 40 % à 2x | 1,50 | 2 744 (+520) | 10,0 % | 4,8 % | 1 922, 12,3 % |
| 50 000 € | papier, ½ / ¼ Kelly | carry 20 % / 10 % à 2x | 1,36 / 1,29 | 2 484 / 2 354 (+260 / +130) | 2,8 % / −0,8 % | 0,2 % / −2,1 % | 1 386 / 1 118 |

Une perte négative est un gain dans la mauvaise queue. En base euro, le change porte la CVaR du Kelly plein à
12,3 %, au-dessus de la borne de 10 % : il faut couvrir le change ou réduire la mise.

## 5. Calendrier de décision et sensibilités (allocation papier sur 2 000 €)
| Date | Lecture | Issues | P | A posteriori | Allocation après |
|---|---|---|---|---|---|
| 2027-02-08 | R446, LLP (90 j) | NULL / CONTINUE / EARNED | 0,72 / 0,27 / 0,01 | 0,47 / 0,77 / 1,05 | vault 0 dans les trois cas |
| 2027-02-08 | R446, HLP (90 j) | NULL / CONTINUE / EARNED | 0,55 / 0,43 / 0,02 | 0,48 / 0,59 / 0,70 | vault 0 dans les trois cas |
| 2027-02-17 | R509 look 1 (90 j) | FAIL / NOT YET / PASS | 0,04 / 0,84 / 0,11 | 1,26 / 1,66 / 2,02 | cash 100 % / carry 40 % / 43 % (2x) |
| 2027-03-23 | R620 look 90 | NULL / PASS | 0,89 / 0,11 | 0,11 / 0,33 | Orderly 0 dans les deux cas |

- **Règles appliquées.** R509 : seuls les 60 nouveaux jours comptent (les 30 de R510, +119 pb, sont déjà dedans) ;
  la règle gelée t ≥ 2,5 avec sd 18 donne 4,74 pb/jour sur 90 jours. R446 : son seuil EARNED (+3 points sur l'obstacle
  de 4 %, t ≥ 2) est appliqué à la moyenne seule. R527-30 relit le même livre sur des jours qui se recouvrent : aucune
  mise à jour (barème 12-15, point 4).
- **β.** À β 0,18, 0,30 et 0,50, le carry vaut 1,80, 2,41 et 3,37 pb/jour et reçoit 41 %, 47 % et 60 % (2x). Les
  vaults restent à 0 même à 0,5 : environ 1,5 pb/jour, moins environ 1,0 de vidage attendu, reste sous le cash.
- **Taux de saut** (bornes de Garwood à 90 %) : bas, 69 % à 1,5x ; haut, 31 % à 2x.
- **Contrôles propriétaire faits** (allocation réelle, €/an sur le T-bill) : 1x sans rendement de marge, cash 100 % ;
  1x avec Auto Earn confirmé, carry 50 % (+19) ; plafond 2x, 40 % à 2x (+21) ; plafond 10x, toujours 40 % à 2x (3x et
  5x perdent) ; 2x avec Auto Earn, 47 % à 1,5x (+40) ; les deux rendements sur 50 000 €, 49 % à 1,5x (+1 373).

## 6. Face au barème (`docs/archive/december_decision_20261125.md`, qui fait foi)
- **D'accord.** Pas d'argent réel avant l'accès Kraken EEA (§2, ligne R510 ; 12-09, point 4) ; Kraken + Hyperliquid
  seulement ; aucun argent pour les vaults ni pour R620 sur leurs seules lectures. Le barème fait de la mise 1 une
  calibration, pas un revenu (§1, 11-26c). L'allocateur trouve la même chose par une autre voie : à 1x, le gain attendu
  sur le T-bill est nul une fois les queues payées.
- **DÉSACCORD sur le levier.** L'optimum du modèle est 2x ; le barème impose 1x sur les deux comptes (§3, resserré le
  2026-12-22). La prudence du barème est fondée. SLOT2 (`docs/reviews/open_questions.md:107`) rejoue chaque jambe à son
  pire prix de l'heure : le compte long Binance + HL ne tient que jusqu'à 1,48x (20 paires redimensionnées chaque
  semaine, 3,5 ans). La queue de Pareto de l'allocateur, environ 20 % de liquidation par an à 2x, est moins
  pessimiste que ce rejeu.
- **DÉSACCORD sur la taille.** Sur 50 000 €, le Kelly papier met 40 % (20 060 €) dans le carry. Le barème plafonne la
  mise 1 à min(2 000 $, 2 000 €) (12-15, point 3) et demande au moins 5 %/an mesurés après décroissance pour monter
  (§1).
- **Ajout, sans rien remplacer.** L'e-processus s'ajoute aux trois arrêts du barème : −25 % de la mise, le kill switch
  de R509 à −3 %, et moins de +0,5 % par mois deux mois de suite.
- **Réconciliation avec `truth_math`** (1,81 ± 0,68, `r509_r510.csv:8`). Sans β²·se_IS² et avec la lecture brute,
  l'allocateur retrouve 1,81 ± 0,685 (`test_reproduces_truth_math_without_se_is`). L'ajustement de la vraie mise
  (−0,513), pondéré par le poids de la donnée (environ 0,26), retire 0,13 ; β²·se_IS² élargit un peu l'a priori. Avec
  β 0,18 (l'ensemble qui contient R510), on obtient 1,80.

## 7. Ce qui n'a pas été vérifié
- **La queue de liquidation.** Le panier de stake_dhl a 15 pièces liquides, celui de R509 20 pièces plus minces ; α
  vient de pièces isolées (R602) ; après une faillite, aucune jambe ne reste découverte dans le modèle.
- **Dépendances et données.** Les bruits sont indépendants (corrélation LLP/carry −0,03, `comove.csv:2`), seuls les
  chocs sont communs. Orderly n'a pas de série quotidienne ; son krach est celui du carry et sa maintenance (5 %) n'a
  pas été lue. La sévérité Kraken (25 %) est nominale.
- **Fonctionnement.** `population.csv` est mis à jour à la main après chaque lecture ; le workflow relance le calcul.
  La demi-vie de 3,9 mois n'entre pas dans μ (observation récente).

## Références
- Kelly (1956), A new interpretation of information rate, *Bell System Technical Journal* 35(4).
- MacLean, Thorp et Ziemba (2010), Good and bad properties of the Kelly criterion, *The Kelly Capital Growth Investment Criterion*.
- Busseti, Ryu et Boyd (2016), Risk-constrained Kelly gambling, *Journal of Investing* 25(3).
- Rockafellar et Uryasev (2000), Optimization of conditional value-at-risk, *Journal of Risk* 2(3).
- Ramdas, Grünwald, Vovk et Shafer (2023), Game-theoretic statistics and safe anytime-valid inference, *Statistical Science* 38(4).
- Efron (2010), *Large-Scale Inference: Empirical Bayes Methods for Estimation, Testing, and Prediction*, Cambridge.
