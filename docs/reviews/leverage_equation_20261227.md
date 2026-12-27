# Le levier multiplie un net déjà petit (2026-12-27)

Note de cause. Aucun ordre. Aucun journal papier ouvert. Les dossiers `data/` sont absents de cette copie : aucun
rejeu de marge n'a été relancé. Chaque chiffre est recopié d'une page, avec le chemin et la ligne.

Cash : 1,21 pb par jour, 0,24 € sur 2 000 € ([yields](yields_20261203.md), ligne 11).
Sur 2 000 €, 1 pb par jour vaut 0,20 €.

## 1. Les deux formules

Le levier L multiplie le net déjà mesuré. Il ne crée pas de points de base.

**€/jour(L) = L × net_pb(1x) × 0,20**

Le plafond de levier sans liquidation, déjà écrit pour SLOT2
([registre](open_questions.md), ligne 109 ; [script](../../scripts/measure_slot_margin.py), lignes 3-6) :

**L = 1 / max(m · N − résultats réalisés − perte ouverte)**

m est la marge de maintenance, N le notionnel au pire prix de l'heure. Chaque jambe est prise à son pire prix
dans la même heure. Un pic sur une seule plateforme n'est pas vu : les prix sont ceux de Binance.

Le trade n'existe que si les deux tiennent : le net à 1x bat le cash, et L reste sous le plafond mesuré.

## 2. Ce que le levier donnerait, si le net tenait

| Base | 1x | 1,5x | 2x | Fenêtre |
|---|---|---|---|---|
| R510, net mesuré 3,97 pb/jour ([FINDINGS](../../experiments/xfund_eea_fast/FINDINGS.md), ligne 19) | 0,79 € | 1,19 € | 1,59 € | 30 jours, 20-11 au 19-12-2026, lecture non aveugle |
| R510, coût de sortie compté, 3,38 pb ([FINDINGS](../../experiments/xfund_eea_fast/FINDINGS.md), ligne 26) | 0,68 € | 1,01 € | 1,35 € | même fenêtre |
| Gain attendu de l'allocateur, 1,33 pb ([allocateur v4](allocator_v4_20261223.md), ligne 14) | 0,27 € | 0,40 € | 0,53 € | mélange « ça fond / ça ne fond pas » |
| Attente de la fiche A1 après R510, 1,8 pb ([STRATEGY_BOOK](../STRATEGY_BOOK.md), ligne 78 ; [FINDINGS](../../experiments/xfund_eea_fast/FINDINGS.md), ligne 87) | 0,36 € | 0,54 € | 0,72 € | avant impôt et avant la panne d'une plateforme |
| Cash | 0,24 € | — | — | bon du Trésor, 2026-12-18 |

Les colonnes 1,5x et 2x sont l'arithmétique de la formule, pas un net mesuré à ce levier.
Même à 2x, le gain attendu de 1,33 pb fait 0,53 € par jour, et l'attente de 1,8 pb fait 0,72 €.
Le levier ne transforme pas un carry attendu près du cash en un gros rendement.

R943 écrit « 3,2 pb par jour à 2x » ([FINDINGS](../../experiments/x_carrylife_v1/FINDINGS.md), ligne 108).
Dans cette voie, 2x veut dire le coût, 14 pb par jambe et par côté, pas le levier
([PREREG](../../experiments/x_carrylife_v1/PREREG.md), ligne 48). Ce 3,2 n'est pas un levier.

## 3. Le plafond déjà mesuré

| Livre | Plus grand L sans liquidation | Page |
|---|---|---|
| Kraken + Hyperliquid, 5 cases, virement tous les 3 jours, 274 jours | 2,3 sur les deux comptes | [SLOT2](open_questions.md), ligne 109 |
| Binance + Hyperliquid, 5 cases, même règle, 1 225 jours | 1,06 et 1,32 | même ligne |
| Binance + Hyperliquid, 20 cases, virement tous les 3 jours | 0,90 et 0,93 | même ligne |
| Mise 1, lecture stricte | levier 1 | [STATUS](../STATUS.md), lignes 216-218 ; [fiche A1](../STRATEGY_BOOK.md), ligne 80 |

Le critique de SLOT2 l'a écrit : Kraken + Hyperliquid passe la barre à 5 cases, sur 274 jours. Le levier 1
vient de la règle qui exige les deux paires, pas d'un échec de Kraken + Hyperliquid
([critique](room_20261222/morning_room.md), ligne 332). La paire longue est celle qui dit non : une pièce
vendue à découvert peut tripler dans l'heure (ACE, 14 août 2026).

D'autres pages disent encore 1,5x ou 2x : demi-Kelly 1,5x et « 2x reste raisonnable » sur 297 jours
([sizing_v2](sizing_v2_20261223.md), lignes 13 et 24) ; l'allocateur v4 est encore écrit à 2x
([ligne 25](allocator_v4_20261223.md)) ; le guide laisse le carry à 2x au plus
([MODE_EMPLOI](../guides/MODE_EMPLOI_CARRY.fr.md), ligne 83). Tant que ces pages divergent, la règle d'argent
reste celle de STATUS : levier 1, et cash.

Le rebalance, lui, suppose le rendement de l'allocateur : à 2 000 €, +1,13 / +2,00 / +2,87 pb par jour
au-dessus du Livret A, à 1x / 1,5x / 2x, « une hypothèse, pas un fait »
([rebalance](rebalance_20261223.md), lignes 29-31).

## 4. Où le euro par jour déjà écrit est plus haut, sans monter le levier du carry

Ces lignes sont des lectures déjà faites. Aucune n'est une mise.

| Livre | € par jour sur 2 000 € | Ce que la page dit | Page |
|---|---|---|---|
| Semaine de la volatilité, R595 | **3,51** après frais | indécis : t 1,99 pour une barre à 2 ; 2026 : 1,29 ; frais doublés : −2,77 ; pire semaine −416 € | [STATUS](../STATUS.md), ligne 103 ; [FINDINGS](../../experiments/vol_week_v1/FINDINGS.md), ligne 8 |
| Quatre livres ensemble, POOL4 | **2,17** sur des semaines déjà lues ; **0,72** avec couverture à 5 pb et portage à coût double | pas une preuve ; attendre la moitié ou moins | [STRATEGY_BOOK](../STRATEGY_BOOK.md), lignes 350 et 353 |
| Quatre paris du dimanche | **1,85** (erreur 0,68) | semaines passées des lectures uniques ; rien de prouvé vers l'avant | [fresh_sum](../../experiments/weekend_pool_v1/results/fresh_sum.txt), ligne 6 |
| Les mêmes, depuis septembre | **0,70** | semaines qui ont écrit les règles | [one_account](../../experiments/weekend_pool_v1/results/one_account.txt), ligne 13 |
| Vente d'assurance, R592 | **1,64** pour 2 000 € de monnaies | SOL et XRP, 94 semaines ; papier R593 figé | [STRATEGY_BOOK](../STRATEGY_BOOK.md), ligne 333 |
| Carry R510 | **0,79** | 30 jours, lecture non aveugle | [FINDINGS](../../experiments/xfund_eea_fast/FINDINGS.md), ligne 19 |

Le frein de la semaine de volatilité est le coût du carnet, pas le levier
([STATUS](../STATUS.md), ligne 104). La fiche B3 tient déjà environ 2,6 fois le capital, levier 5 en marge
séparée ([STRATEGY_BOOK](../STRATEGY_BOOK.md), ligne 153). La lecture qui décide les dimanches est R1416, en 2027.
Le coût de R595 sur Hyperliquid est R596, rien de regardé avant le 25 janvier 2027.

## 5. Ce qui n'a pas été vérifié

- Le script SLOT2 n'a pas été relancé : `data/` est absent.
- Le PDF de l'AMF sur le levier 10 n'a pas été relu aujourd'hui.
- Les journaux scellés (R509, R569, R1416) n'ont pas été ouverts.
- Aucun chiffre de cette page n'autorise une mise. Argent réel : cash. Levier de la mise : 1.

## 6. Pistes ouvertes

- R509, carry à 90 jours, vers le 17-02-2027.
- R1416 et la somme R1411, paris du dimanche, lectures en 2027.
- Le carry attendu reste près du cash : le levier ne le change pas d'échelle. La piste au euro par jour le plus
  haut déjà écrit reste les paris du dimanche, encore sans lecture vers l'avant.
