# Le portefeuille vivant : les paris, leurs gains, quand les changer

[Accueil](../../README.md) · [Fiches](../STRATEGY_BOOK.md) · [Statut](../STATUS.md) · [Découverte](DECOUVERTE.fr.md)

Page générée par `python scripts/portfolio_board.py` depuis [board.csv](../../research/portfolio/board.csv). On la
met à jour aux dates de lecture prévues, pas tous les jours : regarder chaque jour pousse à courir après la chance.
Les gains sont par jour sur 2 000 €, sur papier. Le cash rapporte environ 0,24 € par jour (bons du Trésor américain).
**Confiance :** la chance écrite que la prochaine lecture du pari dise oui. Les barres diffèrent : pour la tendance,
« oui » veut seulement dire au-dessus de zéro.
Pour le carry et la nuit de Séoul, elle est recalculée chaque lundi à partir des données publiées
([règle](../../scripts/update_conviction.py)) ; les autres paris attendent encore leurs premières données.

## En bref
- **Argent réel : rien sur les paris.** Aucun n'a assez de preuve en avant.
- **Le seul gain sans hasard :** les primes de bienvenue, la première année.
- **Les deux meilleurs en lice, le carry et le retour du week-end, faiblissent tous les deux.** C'est pour ça
  que la recherche continue à en chercher d'autres.

## Les paris en lice

| Pari | € par jour sur 2 000 € | Confiance | Preuve | Tendance | Ce qui le tue | Prochaine lecture | Voir |
|---|---|---|---|---|---|---|---|
| **Carry Kraken + Hyperliquid** (financement) | 0,79 sur 30 jours neufs ; 0,17 sur les 10 derniers ; 0,27 attendu | 19 % | confirmé sur 30 jours neufs | en baisse | les écarts fondent (alerte sous 2,26 pb/jour projetés, arrêt sous 1,13 deux mois de suite) ; changement de formule ; panne d'une plateforme | 17/02/2027 | [1](../../docs/STATUS.md) [2](../../experiments/x_carrylife_v1/FINDINGS.md) |
| **Retour du week-end sur les contrats d'actions** (week-end) | 0,82 à 1,87 sur le passé, à compter pour moitié | 33 % | passé seulement | en baisse depuis mi-septembre | actions cotées le week-end par des bourses privées | 23/04/2027 | [1](../../docs/STRATEGY_BOOK.md) [2](../../docs/STATUS.md) |
| **Cuivre seul le week-end** (week-end) | 1,04 sur 11 semaines jamais lues (erreur aussi grande) | 38 % | indécis sur du neuf | en test | deux paris font tout le gain | mars 2027 | [1](../../docs/STATUS.md) [2](../../experiments/copper_weekend_v1/FINDINGS.md) |
| **Vendre une semaine d'assurance sur SOL et XRP** (assurance) | 1,64 sur des cryptos jamais lues ; presque 0 depuis avril 2026 | 24 % | positif sur des cryptos jamais lues | en baisse | la prime disparaît ; un krach | 05/07/2027 | [1](../../docs/STRATEGY_BOOK.md) [2](../../experiments/vol_sale_v1/FINDINGS.md) |
| **Vendre avant un gros déblocage de jetons** (offre) | 0,58 si la moitié du passé tient | 8 % | passé seulement | en attente | les cas se raréfient ; un squeeze (pire cas vu -147 €) | 20e gros cas (2027) | [1](../../docs/STRATEGY_BOOK.md) [2](../../experiments/unlock_large_v1/PREREG.md) |
| **Tendance longue sur Bitcoin et Ether** (tendance) | 0 à 0,51 | 50 % | passé seulement | affaibli | trop de suiveurs | 02/04/2027 | [1](../../docs/STRATEGY_BOOK.md) |

## Gagner sans hasard

| Pari | € par jour sur 2 000 € | Confiance | Preuve | Tendance | Ce qui le tue | Prochaine lecture | Voir |
|---|---|---|---|---|---|---|---|
| **Primes de bienvenue (banques et plateformes)** (prime) | 0,69 à 1,29 la première année seulement (252 à 471 €) | - | lu à la source | disponible | offres retirées ; une fois par établissement | maintenant | [1](../../docs/STRATEGY_BOOK.md) |

## Détenir, sans trader

| Pari | € par jour sur 2 000 € | Confiance | Preuve | Tendance | Ce qui le tue | Prochaine lecture | Voir |
|---|---|---|---|---|---|---|---|
| **Fonds d'actions du monde dans un PEA** (actions) | +0,25 au-dessus du Livret A en moyenne attendue ; sous lui 30 % du temps | - | mesuré 1999-2026 | détention longue | un krach (1 fois sur 20 sur 5 ans : -421 € ou pire) | aucune | [1](../../docs/STRATEGY_BOOK.md) |

## En perte sur du neuf

| Pari | € par jour sur 2 000 € | Confiance | Preuve | Tendance | Ce qui le tue | Prochaine lecture | Voir |
|---|---|---|---|---|---|---|---|
| **La nuit de Séoul (fonds Corée contre actions)** (week-end) | -0,27 sur 13 nuits neuves (1,98 avant) | 5 % | perdant sur du neuf | en perte | l'écart se ferme | 09/02/2027 | [1](../../docs/STRATEGY_BOOK.md) [2](../../experiments/two_clocks_fwd/FINDINGS.md) |

## Sortis du portefeuille

| Pari | € par jour sur 2 000 € | Confiance | Preuve | Tendance | Ce qui le tue | Prochaine lecture | Voir |
|---|---|---|---|---|---|---|---|
| **Poussée de clôture des fonds à levier à Séoul** (flux forcés) | -2,51 depuis août (14,19 avant) | - | disparu | mort | les gérants ont changé leur règle le 3 août | aucune | [1](../../experiments/letf_close_v1/FINDINGS.md) |
| **Trier les perpétuels par leur financement** (financement) | négatif sur Hyperliquid (-11,5 % par an) | - | testé aujourd'hui | nul | le prix reprend le financement | aucune | [1](../../experiments/x_carryrank_v1/FINDINGS.md) |
| **Copier les meilleurs traders** (aucune) | rien de fiable | - | testé | nul | les meilleurs ne le restent pas | aucune | [1](../../experiments/x_revtop_v1/FINDINGS.md) [2](../../experiments/x_revhl_v1/FINDINGS.md) |
| **Racheter des jetons de staking sous leur valeur** (remboursement) | 0,44 % par an après impôt (environ 0,02) | - | testé | trop petit | 70 % du gain sur une seule saison | 30/06/2027 | [1](../../experiments/x_redeem_v1/FINDINGS.md) |

## Qui paie chaque pari

- **Carry Kraken + Hyperliquid :** Traders à levier sur les petits contrats de Kraken.
- **Retour du week-end sur les contrats d'actions :** Ceux qui achètent ou vendent quand la bourse est fermée.
- **Cuivre seul le week-end :** Même payeur que le week-end des actions.
- **Vendre une semaine d'assurance sur SOL et XRP :** Les acheteurs d'options.
- **Vendre avant un gros déblocage de jetons :** Les porteurs qui vendent les jetons débloqués.
- **Tendance longue sur Bitcoin et Ether :** Les investisseurs lents.
- **Primes de bienvenue (banques et plateformes) :** Le budget publicité des banques.
- **Fonds d'actions du monde dans un PEA :** Les profits des entreprises.

## Les règles du portefeuille
1. **Entrer :** un pari reçoit de l'argent seulement après une lecture en avant réussie et la
   [règle d'argent](../../lab/money.py) (moyenne à 2 erreurs types au-dessus de zéro, pire perte imaginée
   ajoutée), au montant que dit l'allocateur.
2. **Cumuler** les familles différentes : leurs mauvais mois ne tombent pas ensemble.
3. **Échanger** seulement dans la même famille, et lentement : passer à la meilleure des 3 derniers mois si son avance
   paie le changement. Sur les mois passés du carry : 0,59 € par jour contre 0,39 à parts égales ; courir après la
   meilleure semaine, 0,21 ([règle mesurée](../methods/decision_rules.md), ligne 8).
4. **Changer en quatre fois,** une tranche par semaine : le jour choisi peut à lui seul faire paraître un pari
   meilleur qu'un autre ([« timing luck »](https://www.thinknewfound.com/rebalance-timing-luck)).
5. **Miser selon la confiance :** la mise est la part de la mise maximale de la fiche égale à la confiance écrite
   (la chance que la prochaine lecture dise oui), mise à jour à chaque information ; jamais de x3 fixe, et zéro si les
   coûts mangent l'espérance. Sur papier, comparé à des mises égales
   ([R945](../../experiments/x_conviction_v1/PREREG.md)).
6. **Sortir sur la cause,** pas sur un mauvais mois : la règle qui paie a changé, le payeur est parti, ou la règle
   d'arrêt écrite d'avance se déclenche.
7. **Ne pas courir après ce qui vient de marcher.** En vrai, le gain de la technique « acheter les gagnants » est
   presque nul ([Arnott et al.](https://quantpedia.com/autumn-readings-about-factor-investing/)), et choisir les paris
   les moins suivis n'a pas fait mieux ([Lee 2025](https://arxiv.org/html/2512.11913v1)).
