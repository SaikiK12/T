# Ce qui reste à faire pour de meilleurs points de base (2026-12-27)

Note de cause. Aucun ordre. Les journaux de R596 et de R597 restent fermés. Le carnet `mkts:BVIV` n'est pas relu :
son coût est la question de R596, jusqu'au 25 janvier 2027.

Cash : 1,21 pb par jour, 0,24 € sur 2 000 € ([yields](yields_20261203.md), ligne 11).
Une semaine de cash vaut 8,5 pb. Sur 2 000 €, 1 pb par jour vaut 0,20 €.

Le propriétaire, 2026-12-27 : « Tu peux pas me dire qu'on a rien à faire ». L'argent reste cash. Le travail, lui,
continue : trouver un coût plus bas, ou un payeur dont le brut bat le cash après ce coût.

## 1. Le choix

Familles, part des tests décidés qui passent (`scripts/base_rates.py`, 2026-12-27) : calendar 14 %, events 7 %,
carry 44 %.

| Piste | Si c'est vrai, €/jour sur 2 000 € | P | Heures | Pourquoi |
|---|---|---|---|---|
| Coût de BVIV sur Orderly / Raydium, et état de BVIV sur gTrade | la semaine R595 en 2026 a fait 1,29 € après 55 pb ([FINDINGS](../../experiments/vol_week_v1/FINDINGS.md), ligne 13). Chaque baisse de 10 pb par côté, quatre côtés, rend 40 pb par semaine, soit 1,14 € par jour, si le même brut tient sur l'autre contrat | 0,14, celle de la famille calendar : un carnet moins cher ne dit pas encore que le contrat laisse la semaine dans son prix | 1 | le frein déjà écrit est le coût ([better_bp](better_bp_20261227.md)) |
| Dividende de l'indice coréen, RECIPE1, le 29 décembre | 93 à 124 pb une fois, estimation de presse, pas encore le montant Samsung. Sur 2 000 € : 19 à 25 € une fois, soit 0,05 à 0,07 € par jour sur l'année | 0,07, famille events | 2 | sous 1 € par jour. La date est lue. Le carnet KR200 n'est pas ouvert |
| Attendre R596 | le même 1,29 € de 2026, si le coût d'attente passe sous 35 pb | déjà écrit, lecture le 25 janvier | 0 | le journal reste fermé |

La piste retenue est le coût sur les autres contrats. Elle peut changer le chiffre de 2026 dès aujourd'hui.
Le dividende coréen est daté et trop petit pour ouvrir une voie.

## 2. La règle du coût, écrite avant le regard

Un regard, maintenant. Ce n'est pas une voie, et ce n'est pas un net.

**Orderly, `PERP_BVIV_USDC`.** Carnet public : `POST https://api.orderly.org/v1/public/query` avec
`{"type":"orderbook","symbol":"PERP_BVIV_USDC","max_level":100}`. Pour 1 000 dollars de chaque côté :
prix moyen en traversant le carnet, écart au milieu, en pb. Le coût d'un côté est la moyenne de l'achat et de la
vente, plus le frais preneur de Raydium au premier palier, 4,5 pb
([frais](https://docs.raydium.io/products/perps/fees), lus le 2026-12-27 : « starting at 4.5 bps »).
Si un côté du carnet ne tient pas 1 000 dollars, le regard s'arrête : le contrat est trop mince.

**gTrade.** La liste des paires lue le 2026-12-27 marque BVIV/USD et EVIV/USD inactifs
([liste](https://docs.gains.trade/gains-leveraged-trading/pair-list)). Le backend
`https://backend-arbitrum.gains.trade/trading-variables/pairs,groups,pairInfos` tranche : une paire se traite
quand son levier maximal atteint le minimum du groupe
([règle](https://docs.gains.trade/developer/integrators/guides/listed-assets)). Inactive : pas de coût à lire.
Active : le spread fixe et les frais d'ouverture et de fermeture, 3,5 pb chacun pour une crypto
([frais](https://docs.gains.trade/gains-leveraged-trading/fees-and-spread)).

**Les barres, déjà écrites :**
- semaine entière, brut d'environ 300 pb, quatre côtés : un côté sous 72,9 pb laisse le cash
  ([better_bp](better_bp_20261227.md), ligne 25) ;
- week-end seul, 26 dernières semaines, brut 76 pb, deux côtés : un côté sous 33,8 pb
  ([better_bp](better_bp_20261227.md), ligne 27).

**Ce que le regard peut dire.** CHEAP_WEEK si le coût d'un côté est sous 72,9 pb et que le carnet tient 1 000 dollars.
CHEAP_WEEKEND s'il est aussi sous 33,8 pb. DEAR sinon. Un regard ne prouve pas que le contrat suit l'indice, ni
qu'on peut y laisser un ordre. L'accès d'un résident français se lit sur les pages des venues, pas sur ce carnet.

## 3. Le dividende coréen, taille et date

- Date : la bourse de Corée écrit que le jour de détachement des sociétés dont la date de référence est fin décembre
  est le 29 décembre 2026, et qu'il faut acheter jusqu'au 28
  ([KRX](https://kind.krx.co.kr/external/2026/12/17/000119/20261216003059/99303.htm)).
- L'indice : KOSPI 200 = valeur de marché actuelle / valeur de base × 100
  ([méthode](https://pdfs.indexmethodhub.com/krx/kospi-200/KOSPI-200-Index-Methodology_v2024.11_en.pdf), section 9.1).
  Le niveau suit les prix. KRX calcule à part un KOSPI 200 TR, où le dividende est réinvesti
  ([page](https://index.krx.co.kr/contents/MKD/03/0306/03060600/MKD03060600.jsp)).
- trade.xyz : « Perpetual holders do not receive dividends directly. »
  ([corporate actions](https://docs.trade.xyz/perpetuals/corporate-actions)). KR200 suit le niveau en wons, sans
  conversion ([page Corée](https://docs.trade.xyz/perpetuals/markets/equity-indices/korea)).
- Taille : le registre disait « size not known » ([registre](open_questions.md), ligne 393). La presse du 25-27
  décembre cite 1,24 % pour le KOSPI 200 et 0,93 % pour le consensus. Ce n'est pas le montant déclaré : Samsung
  n'a pas encore fixé son dividende. Fourchette retenue, assumée : 93 à 124 pb.
- Euros : 0,93 % de 2 000 € = 18,6 € ; 1,24 % = 24,8 €. Sur 365 jours : 0,05 à 0,07 € par jour. Sous le cash,
  et sous 1 € par jour. Le carnet de KR200 n'est pas lu.

## 4. Résultat du regard

Lu une fois, le 2026-12-27 à 19:34 UTC. Fichiers :
[liste](room_20261227_open/books_20261227.json),
[carnet](room_20261227_open/orderly_bviv_book_20261227.json),
[calcul](room_20261227_open/cost_20261227.txt).

| Fait | Valeur |
|---|---|
| Ticker écrit, `PERP_BVIV_USDC` | absent : « symbol PERP_BVIV_USDC not found » |
| Correction, après ce refus | la liste publique compte 11 437 marchés et un seul nom de volatilité, `PERP_BVIV_USDC_mythos` ([liste](room_20261227_open/orderly_symbols_20261227.json)). Son carnet a été lu une fois. La phrase de repli n'était pas dans la règle écrite avant le premier appel |
| Volume des 24 h | 0 |
| Intérêt ouvert | 214,256 contrats ; marque 66,217 ; indice 66,635 |
| Meilleure vente / meilleur achat | 66,494 × 24,074 (1 600,78 $) ; 65,94 × 25,373 (1 673,10 $) |
| 1 000 $ à l'achat, prix moyen | 66,494 ; écart au milieu 41,83 pb |
| 1 000 $ à la vente, prix moyen | 65,940 ; écart au milieu 41,83 pb |
| Frais preneur Raydium, premier palier | 4,5 pb |
| **Coût d'un côté** | **46,33 pb** |
| Barre de la semaine entière | 72,9 pb : **CHEAP_WEEK** |
| Barre du week-end récent | 33,8 pb : au-dessus |
| Quatre côtés | 185,33 pb |
| Deux côtés | 92,66 pb |
| gTrade, Arbitrum et Base, BVIV et EVIV | levier max 0,001, sous le minimum 1,1 : inactifs |

**Par jour, sur 2 000 €.** Cash 0,24 €. Ce regard n'est pas un net.
Si le brut de 2026 de R595 (+45 pb par semaine après 55 pb, [FINDINGS](../../experiments/vol_week_v1/FINDINGS.md), ligne 13)
tenait sur ce contrat, l'écart de coût 55 − 46,33 = 8,67 pb par côté rendrait 34,7 pb par semaine de plus,
soit environ 0,99 € par jour de plus. Avec le 1,29 € de 2026, le total serait environ 2,28 € par jour.
C'est un transfert assumé : le prix de ce contrat n'a pas été lu.
Sur les 26 dernières semaines du week-end déjà lues, brut 76 pb, deux côtés à 46,33 pb font 92,66 pb :
le net serait encore sous zéro.

**Ce qui affaiblit le mot CHEAP_WEEK.**
- Un seul regard, et aucun échange dans les 24 h. Le carnet tenait 1 000 $ ; personne n'a traité.
- Le contrat est listé par mythos (« Perp Anything ») : le lister choisit les prix et tient le carnet.
- La semaine de l'indice n'est pas mesurée sur ce contrat.
- Le financement court toutes les 4 h. Il n'entre pas dans les 46,33 pb.
- Raydium Perps ne nomme pas la France dans ses juridictions refusées
  ([page](https://docs.raydium.io/products/perps)). La liste Orderly lue le même jour non plus.
  L'accès d'un résident français reste à lire sur le droit des contrats, pas sur ce carnet.

## 5. Ce qui reste ouvert

- La semaine sur `PERP_BVIV_USDC_mythos` : une page gelée, puis les prix. Pas avant.
- R596, le 25 janvier 2027 : le coût d'attente sur Hyperliquid. Journal fermé.
- R597, le 5 juillet 2027. Journal fermé.
- Le dividende KR200 du 29 décembre : daté, sous 1 € par jour. Carnet non lu.
- Carry Kraken + Hyperliquid : R509 vers le 17 février 2027. Mise : cash, levier 1.
