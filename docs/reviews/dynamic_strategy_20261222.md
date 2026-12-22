# Stratégie statique, stratégie dynamique : l'idée du propriétaire, reformulée en langage technique (2026-12-22)

Le propriétaire a demandé que son idée soit reprise avec tout le vocabulaire technique, pour vérifier qu'elle est
comprise. Les chiffres viennent des revues du labo citées entre parenthèses. Les rares sources externes sont en lien.

## 1. L'idée, en une phrase
On ne gagne pas en ayant une machine qui « prédit l'avenir » à partir des motifs du passé. On gagne en **comprenant le
mécanisme qui produit le résultat** : qui paie, pourquoi, sous quelles contraintes, et ce qui l'arrêtera. Comme les
marchés s'adaptent, la règle de trading, elle, ne peut pas rester figée. La vraie stratégie est le **processus** qui
trouve les gains, les vérifie, leur donne du capital et les retire quand ils s'épuisent.

## 2. Les mots justes

| Ce que tu dis | Le terme technique | Ce que ça veut dire ici |
|---|---|---|
| « Une stratégie, c'est statique » | **règle stationnaire** : une position `w_t = f_θ(x_t)` avec des paramètres θ fixés une fois pour toutes | R275, la règle des livres de carry, a un seuil d'entrée de 5 % et une sortie à 2,5 % fixés en 2026-10 |
| « Aucune stratégie statique ne marche » | **non-stationnarité** : la loi jointe `P_t(x, y)` change avec t. Le gain d'une règle fixe s'érode (**alpha decay**), parce que d'autres l'exploitent (**arbitrage** puis **compression**) | La part de Kraken dans l'écart est passée de 12,2 à 2,9 pb/jour entre janvier et septembre 2026 ([kraken_who_pays](kraken_who_pays_20261222.md)). Cela fait une **demi-vie d'environ 4 mois** : ln 2 / (ln(12,2/2,9)/8 mois) ≈ 3,9 mois |
| « Il faut comprendre de quoi l'avenir est fait, pas le deviner » | **modèle structurel** contre **modèle réduit** : on modélise le mécanisme générateur, le *data-generating process*, au lieu d'ajuster une corrélation passée. C'est aussi **causal** contre **corrélationnel** | Le funding d'Hyperliquid vaut `F = P + clamp(r − P, ±c)`. Le plancher de 3 pb/jour se prédit **par la règle**, sans prévoir aucun prix ([funding_math](funding_math_20261222.md)) |
| « Les motifs du passé ne marchent pas » | **surapprentissage** et **multiplicité des tests** (*data snooping*) : chercher beaucoup de motifs dans le même passé en fait sortir par hasard | Les tests sur des mécanismes réussissent 16 % du temps, les motifs 3,8 %. Un résultat de carry ne garde qu'environ **18 %** de son niveau historique sur des données nouvelles (β 0,18, IC 0,05-0,30, [truth_math](truth_math_20261222.md)) |
| « Une stratégie dynamique » | **stratégie adaptative**, **apprentissage en ligne** (*online learning*), **allocation dynamique entre stratégies** ou **méta-stratégie**, **contrôle adaptatif**, **stratégie dépendante du régime** (*regime-switching*) | Voir la section 4 |
| « Les gros acteurs, c'est des algorithmes » | **trading algorithmique** et **tenue de marché** (*market making*). L'avantage vient de la **structure** (coûts, vitesse, échelle, information sur les flux) plus que de la prévision | Voir la section 3 |
| « Eux n'ont peut-être pas de frais » | **barèmes par volume** et **remises maker** (*maker rebates*) : des frais négatifs pour qui apporte de la liquidité | Sur Hyperliquid, un particulier paie 4,5 pb en taker et 1,5 pb en maker. Les plus gros makers *reçoivent* jusqu'à 0,3 pb ([docs Hyperliquid](https://hyperliquid.gitbook.io/hyperliquid-docs/trading/fees)) |

## 3. Comment gagnent Jane Street et ses pareils (ce qui est public)

Leur code n'est pas public, mais leur métier et ses lois le sont.
- **Tenue de marché.** Ils cotent un prix d'achat et un prix de vente en permanence et gagnent l'écart entre les deux
  (*spread*), plus les remises. Le risque principal est la **sélection adverse** : se faire exécuter par quelqu'un de
  mieux informé, juste avant que le prix bouge contre eux.
  - La théorie : Glosten et Milgrom (1985), Kyle (1985). Le spread rémunère ce risque.
  - Le labo l'a mesuré depuis une place de particulier : nos ordres au meilleur prix sont exécutés juste avant un
    mouvement contraire de 1,4 à 2,6 pb, contre 0,2 à 1,3 pb de demi-spread gagné (R700, R702 : NULL,
    [micro_results](micro_results_20261222.md)).
  - Eux survivent grâce à la **vitesse** (annuler avant d'être exécutés), au **netting d'inventaire** sur des milliers
    de produits, à l'**information sur les flux** vus sur toutes les plateformes, et aux **remises**.
  - Le quoting optimal avec risque d'inventaire est formalisé par Avellaneda et Stoikov (2008), et l'exécution
    optimale par Almgren et Chriss (2000).
- **Arbitrage et couverture.** ETF contre panier, options contre sous-jacent couvert en delta. Ils prélèvent une
  petite marge sur un volume énorme, grâce à un **capital et un financement bon marché**.
- **Largeur.** La loi fondamentale de la gestion active (Grinold) donne `IR ≈ IC × √N` : des milliers de petits
  paris presque indépendants, chacun à peine meilleur que le hasard, font un ratio d'information élevé, à condition
  de coûts très bas.
- **Un cas public qui illustre l'idée « structure plutôt que prévision ».** En juillet 2025, le régulateur indien
  (SEBI) a accusé Jane Street d'avoir poussé l'indice Bank Nifty certains jours d'échéance, en achetant ses
  composants le matin et en revendant en fin de séance, au profit d'une position d'options bien plus grosse. Il a
  bloqué environ 4 843 crores de roupies. Jane Street conteste ([Oxford Business Law Blog](https://blogs.law.ox.ac.uk/oblb/blog-post/2025/07/jane-street-and-expiry-day-trap-unpacking-sebis-crackdown-algorithmic)).
  La leçon : les très gros gains viennent souvent d'une asymétrie de structure (taille contre règle de règlement),
  pas d'une prévision. Certaines de ces asymétries sont illégales. Le labo reste du côté légal.

**Conclusion pour nous.** Nous sommes petits et lents, et nous payons les frais d'un particulier : la vitesse et les
remises nous sont fermées. Il nous reste les gains où la taille et la vitesse ne comptent pas :
- les **écarts de règles** (formules de funding : Kraken, l'écart de clamp sur Orderly en test sous R620) ;
- les **primes de risque**, comme une assurance (vaults, avec leur risque de vidage mesuré) ;
- les **flux forcés**, quand on est la partie patiente ;
- les **incitations** (rendement de la marge).

Et surtout **arriver tôt**, avant la compression : c'est le rôle du radar.

## 4. À quoi ressemble une stratégie dynamique, formellement

1. **Une population de stratégies** `k = 1..K`, chacune avec son mécanisme écrit, son gain attendu `α_k`, son coût
   `c_k`, sa demi-vie `τ_k` et sa condition d'invalidation (ce qui tuerait le mécanisme).
2. **Un a priori honnête**, mesuré et non supposé : `α_k ~ β × α_k^historique` avec β ≈ 0,18 pour le carry.
3. **Une mise à jour bayésienne** avec les données en papier ou réelles : `p(α_k | données_≤t)`. Les lectures gelées
   (R509, R620) sont les observations.
4. **Une allocation dynamique** : les poids `π_{t,k}` suivent la croissance attendue sous contrainte de perte extrême.
   - Concrètement, un Kelly fractionnaire sur les moyennes a posteriori, plafonné par les scénarios de crash
     (10-10-2025) et par plateforme (au plus 20 % par vault).
   - Les variantes en ligne connues sont les poids multiplicatifs (*Hedge*, `π_{t+1,k} ∝ π_{t,k} · e^{η r_{t,k}}`)
     ou l'échantillonnage de Thompson.
5. **Une règle d'arrêt** : un e-processus, déjà dans `lab/anytime_v2.py`, valide à tout instant. Il retire une
   stratégie dès que « gain ≤ 0 » devient probable, et une alarme surveille sa condition d'invalidation (par exemple,
   la part de Kraken proche de zéro sur 30 jours).
6. **Un générateur** : le radar hebdomadaire propose de nouveaux mécanismes, qui entrent par un test gelé avant de
   recevoir du capital.

Les briques 2, 3, 5 et 6 existent maintenant dans le labo. **Il manque la brique 4, l'allocateur,** qui ferait de
l'ensemble une seule stratégie dynamique au lieu d'une collection de règles fixes.

## 5. Ce que cette lecture ne dit pas
- Elle ne garantit aucun gain. La compression du gain Kraken montre que même un mécanisme compris s'épuise.
- La demi-vie de 4 mois est une estimation sur une seule série, de janvier à septembre 2026.
- Ce qu'on sait des gros acteurs vient de sources publiques (théorie, barèmes, une décision de régulateur). Leur
  code reste inconnu.
