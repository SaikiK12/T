# Pourquoi le carry ne fait pas plus de points de base, et où un écart reste (2026-12-27)

Mesure de cause, pas une lecture de livre. Les journaux scellés (R509, R569, R1416 et les autres) n'ont pas été ouverts.
Aucun ordre. Les carnets et les prix de cette page sont le relevé public du 2026-12-27 17:50 UTC
([`summary.json`](gap_cost_latest_20261227/summary.json)). L'écart de financement sur 14 jours est celui du relevé de
17:03 UTC ([mesure](live_carry_cause_20261227.md), [`summary.json`](live_carry_cause_20261227/summary.json)).

Le coût d'un côté de jambe est la moyenne de l'achat et de la vente de 50 $ (puis 250 $) dans le carnet affiché, depuis
le milieu, plus le frais preneur. L'aller-retour du capital des deux jambes est la somme des deux côtés : chaque jambe
est la moitié du capital, et l'entrée plus la sortie font deux fois cette moitié. Ce n'est pas un net : le prix des
deux jambes n'est pas dans le chiffre.

Cash : 1,21 pb par jour, 0,24 € sur 2 000 € ([yields](yields_20261203.md)).

Frais lus aujourd'hui : Kraken Futures preneur 0,05 % au palier 1 ([kraken.com/pro/fees](https://www.kraken.com/pro/fees)) ;
Hyperliquid preneur 0,045 % au palier 0 ([docs](https://hyperliquid.gitbook.io/hyperliquid-docs/trading/fees)) ;
dYdX preneur 5,0 pb au palier 1 ([docs](https://docs.dydx.xyz/concepts/trading/rewards/)).

## Résumé pour le propriétaire

- **Argent réel : toujours cash.** Rien ici ne change la mise. Levier de la mise : toujours 1.
- **On ne fait pas plus de points de base parce que l'écart qui reste est dans des carnets chers, et parce que le livre
  à 20 cases dilue les plus larges.** Sur les pièces à plus de 1 M$ de volume Kraken, l'écart de financement des
  14 jours vaut **0,26 pb par jour** en médiane, et l'aller-retour à 50 $ vaut **12,4 pb** : un livre ouvert
  14 jours y perd. Sur les 5 plus larges écarts qui traitent au moins 10 k$ sur Kraken, le financement vaut
  **6,95 pb par jour**. Après un aller-retour à 50 $ étalé sur 14 jours, il reste **4,10 pb** (**0,82 €** sur
  2 000 €), avant le mouvement des prix. Sur 20 cases du même filtre : **1,56 pb** (**0,31 €**). Ce n'est pas un net.
- **Le dernier net mesuré reste R510 : 3,97 pb par jour, 0,79 €**, du 20-11 au 19-12
  ([FINDINGS](../../experiments/xfund_eea_fast/FINDINGS.md), lignes 19 et 24). Ce livre était déjà ouvert : il ne
  repayait pas l'entrée chaque quinzaine. Un compte neuf, lui, paie le carnet.
- **Cinq cases au lieu de vingt** a déjà été mesuré sur des données vues (SLOT1) : sur Kraken + Hyperliquid,
  **8,92 contre 4,39** pb par jour, et l'écart-type quotidien double
  ([registre](open_questions.md), ligne 138). La lecture qui décide sur des mois non lus est R569, début juillet 2027
  ([STATUS](../STATUS.md), ligne 76). Aujourd'hui ne rouvre pas ce test.
- **Être le dernier arrivé ne donne rien de neuf.** Depuis le 1er septembre 2026, Kraken n'a ouvert qu'un contrat
  crypto encore traité des deux côtés : PONS, le 25 septembre, déjà nommé hier. Les écarts de prix, une fois l'unité
  des contrats `k` corrigée, ont une médiane de **6,6 pb**. Un seul nom dépasse 50 pb : RUNE, et le carnet Kraken
  y est déjà large.
- **dYdX** n'a que 20 marchés actifs, dont PAXG, laissé hors crypto. L'écart médian contre Hyperliquid, sur l'heure du relevé, vaut 10,95 %/an,
  le plancher de Hyperliquid. Les 19 carnets appariés portent 50 $, mais le coût médian d'un côté dYdX est **34 pb** :
  ADA 116, LINK 147, TRX 180. DYDX2 l'avait déjà mis derrière le coût.

## Chiffres

| Mesure | Valeur | Unité |
|---|---|---|
| Paires Kraken + Hyperliquid, carnet des deux côtés | 105 | pièces crypto |
| Coût médian d'un côté, 50 $, Kraken | 12,29 | pb de la jambe, frais compris |
| Coût médian d'un côté, 50 $, Hyperliquid | 6,61 | pb de la jambe, frais compris |
| Aller-retour médian, capital des deux jambes, 50 $ | 19,78 | pb |
| Même aller-retour, 250 $ | 19,78 | pb ; le carnet ne baisse presque pas entre 50 et 250 |
| R510, jambe de 1 000 $, frais compris | Kraken 23 ; Hyperliquid 12 | pb ([FINDINGS](../../experiments/xfund_eea_fast/FINDINGS.md), ligne 46 ; la ligne 45 est avant frais) |
| Volume Kraken > 1 M$, n | 20 | pièces |
| Volume Kraken > 1 M$, financement 14 j médian | 0,26 | pb/j du capital des deux jambes |
| Volume Kraken > 1 M$, aller-retour 50 $ médian | 12,37 | pb |
| Écart 14 j ≥ 5 %/an et volume Kraken ≥ 10 k$ | 51 | pièces |
| Ces 51, jours de financement pour rembourser l'aller-retour, médiane | 14,1 | jours ; 26 en demandent plus de 14 |
| 5 plus larges de ces 51, financement 14 j | 6,95 | pb/j |
| 5 plus larges, aller-retour 50 $ | 39,86 | pb |
| 5 plus larges, financement moins l'aller-retour sur 14 j | 4,10 pb/j ; 0,82 € | avant prix ; pas un net |
| 5 plus larges, même calcul sur 30 j | 5,62 pb/j ; 1,12 € | avant prix ; pas un net |
| 20 plus larges de ces 51, même calcul sur 14 j | 1,56 pb/j ; 0,31 € | avant prix ; pas un net |
| 20 plus larges, même calcul sur 30 j | 2,73 pb/j ; 0,55 € | avant prix ; pas un net |
| Écart de prix médian, Kraken mark contre Hyperliquid mid | 6,6 | pb, unité corrigée |
| Écart de prix ≥ 50 pb | 1 | RUNE |
| Marchés dYdX actifs, dont PAXG laissé hors crypto | 20, dont 19 appariés | |
| Coût médian d'un côté dYdX, 50 $, 19 noms appariés | 34,04 | pb de la jambe, frais 5 pb compris |
| Contrats crypto Kraken ouverts depuis le 2026-09-01 et encore appariés | 1 | PONS |

Les 5 noms : POPCAT, NOT, SAGA, MOODENG, GALA. GALA coûte 56 pb d'aller-retour à 50 $.

### RUNE, le seul écart de prix au-dessus de 50 pb

Carnets relus après le relevé de 17:50 UTC : Kraken achat 0,493, vente 0,4961 ; Hyperliquid achat 0,49958, vente 0,49977.
Acheter Kraken et vendre Hyperliquid laisse environ 70 pb avant frais. Le volume Kraken des 24 h était d'environ
21 k$. Un relevé n'est pas une règle. R567 a déjà montré que les écarts de prix qui durent sont souvent deux jetons
ou un contrat qu'on ferme ([archive STATUS](../archive/status_entries_202612.md), ligne 873).

### Unité des contrats `k`

Kraken cote SHIB, PEPE, BONK, FLOKI et NEIRO à l'unité. Hyperliquid cote `kSHIB` et les autres en milliers.
Sans multiplier le prix Kraken par 1 000, l'écart de prix sort à −9 990 pb. Après la correction, ces cinq noms
sont entre −7 et +15 pb. Ce n'est pas un écart à trader.

## Ce que le champ a déjà écrit

- **Tony Lau**, York University, 2026 : le financement Hyperliquid dépasse Binance et Bybit d'environ 7 %/an sur
  BTC, ETH, SOL et DOGE ; la moyenne annuelle tombe de 14,7 % en 2024 à 4,6 % en 2025 et environ 2,0 % en 2026
  jusqu'au 17 juin ([archive du labo](../archive/crypto-strategy-evidence-2026-11-06.md), ligne 32). Lau compte
  le notionnel, pas le capital des deux jambes. Binance ne sert plus un résident français en dérivés
  ([accès](venue_access_fr_20261110.md)).
- **Yoshihiko Ichikawa et Kei Nakagawa**, SIG-FIN-037, 2026 : sur 28 contrats Hyperliquid, février 2024 à août 2026,
  le carry de financement pur, avant frais, rend **−2,9 %/an** en moyenne-variance. La décomposition donne
  **+11,7 %** de financement et **−14,6 %** de prix relatif
  ([PDF](https://www.jstage.jst.go.jp/article/jsaisigtwo/2026/FIN-037/2026_168/_pdf/-char/ja), tableau 1 et §5.3).
  C'est un livre long-short sur une seule plateforme, pas Kraken contre Hyperliquid.
- **humarb Research**, « Measuring Executable Net Carry in Cross-Venue Perpetual Funding-Rate Arbitrage »,
  novembre 2026 : au relevé du 1er novembre 2026, 19:19 UTC, 462 des 509 routes estimées (90,8 %) ont un revenu
  net négatif après frais et carnet, à 5 000 $ par côté, sur sept jours
  ([PDF](https://humarb.kimi.page/assets/downloads/executable-net-carry.pdf), résumé, et le paragraphe du constat central).
  Ce sont des estimations de modèle, pas des exécutions. Le nom de personne n'est pas sur la page lue.
- Un billet de Going Stellar du 1er décembre 2026 n'est pas une source. Il sert d'index : leur test Hyperliquid +
  dYdX passe sur le papier et ne tient pas la taille. Les carnets dYdX d'aujourd'hui vont dans le même sens.

## Ce qui n'a pas été vérifié

- Le net d'un livre, les journaux papier, la corrélation des prix sur 14 jours.
- Le carnet à 1 000 $ aujourd'hui : R510 l'a mesuré en novembre-décembre, pas ce relevé.
- L'accès dYdX pour un résident français : les conditions du 12 mars 2026 bloquent les États-Unis, le Canada et le
  Royaume-Uni, et disent que le site n'est pas destiné à l'Union européenne
  ([dydx.trade/terms](https://dydx.trade/terms)). Ce n'est pas une autorisation.
- Lighter, faute d'avoir relu ses carnets dans ce relevé.
- Les frais dYdX de palier : le palier 1 a été lu ; un compte neuf y reste.

## Suite

Rien à mettre. La contrainte qui tient est le coût du carnet sur les pièces qui paient encore, et la forme de la
mise (5 cases contre 20), déjà écrite. Prochaine lecture qui décide pour le carry : R509, vers le 17-02-2027.
R569 lit les 5 cases sur des mois non lus, début juillet 2027. Pas de nouvelle voie : le chiffre de 0,82 € suppose
que l'écart des 14 jours dure, et il ignore le prix.
