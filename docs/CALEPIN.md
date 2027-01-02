# Le calepin : les méthodes qui ont gagné

Aujourd'hui, rien n'est misé : aucune méthode n'a encore passé la règle d'argent. Voici celles qui ont gagné sur le passé, et comment elles vont. Sur 2 000 €, l'argent qui dort donne 0,24 € par jour.

Aucun de ces chiffres n'est encore ramené à levier 1. Le week-end, règle figée de R1425, place 30 % du capital par fill, isolé, à 5 fois, jusqu'à 14 fills (`experiments/resting_fwd/PREREG.md:13`, `scripts/run_resting_fwd.py:25`). Le rejeu à 700 dollars compte 244 fills sur 49 week-ends (`experiments/far_still_v1/results/served.txt:4`), soit environ 149 % du capital en notionnel cumulé par week-end, pas une exposition simultanée. Le compte préparé passe chaque ligne à 8x (`experiments/account_v1/PREREG.md:22`).

| Méthode | € par jour, passé | Sans son meilleur mois | Mois rouges | État | Prochain contrôle | Chances de le réussir |
|---|---|---|---|---|---|---|
| [Attendre le week-end](../experiments/far_still_v1/FINDINGS.md) | 4,32 | 3,28 € | 1 sur 12 | En forme | 8 juin 2027 | 43 sur 100 |
| [L'ordre réservé aux humains](../experiments/people_patient_v1/FINDINGS.md) | 1,91 $ | 1,19 $ | 1 sur 6 | En forme | 16 février 2027 | 30 sur 100 |
| [Le loyer entre deux plateformes](../experiments/xfund_eea_v1/FINDINGS.md) | 1,10 | 0,95 € | 1 sur 13 | S'essouffle | 17 février 2027 | 19 sur 100 |
| [Attraper la secousse](../experiments/catch_push_v1/FINDINGS.md) | 1,91 | −0,83 € | 1 sur 4 | Par à-coups | 2 avril 2027 | 27 sur 100 |
| [Suivre la grande tendance](../experiments/big_trend_v1/FINDINGS.md) | 0,44–0,55 | 0,10 € | — | Par à-coups | 2 avril 2027 | 5 sur 100 |
| [Vendre l'assurance d'une semaine](../experiments/vol_sale_v1/FINDINGS.md) | 1,07 | 0,81 € | 1 sur 10 | En forme | 5 juillet 2027 | 24 sur 100 |
| [Acheter la peur du week-end](../experiments/vol_weekend_v1/PREREG.md) | 0,80 | −1,09 € | 5 sur 10 | Par à-coups | 5 juillet 2027 | 25 sur 100 |
| [Reprendre les positions liquidées](../experiments/assignee_fwd/PREREG.md) | 2,31 | 1,34 € | 0 sur 3 | En forme | 2 avril 2027 | 24 sur 100 |

**Comment lire.** Ce sont des calculs sur d'anciens prix, frais comptés, sans ordre réel. Presque tous ces mois ont servi à choisir les règles : attends-toi à moins. Le week-end compte comme le rejeu : euros d'un week-end × 45/365. *En forme* : les trois derniers mois connus gagnent au moins la moitié de l'habitude ; *s'essouffle* : moins que ça ; *par à-coups* : beaucoup de mois rouges, ou un seul mois fait tout. *Chances* : l'estimation, écrite d'avance, que le prochain contrôle, sur des jours que personne n'a encore vus, dise oui.

## Mois par mois, en euros sur 2 000 €

| Mois | Attendre le week-end | L'ordre réservé aux humains | Le loyer entre deux plateformes | Attraper la secousse | Suivre la grande tendance | Vendre l'assurance d'une semaine | Acheter la peur du week-end | Reprendre les positions liquidées |
|---|---|---|---|---|---|---|---|---|
| 2025-12 | 39 | 52 | 40 | 91 | −5 | 48 | −23 |  |
| 2026-01 | 56 | 40 | 87 | 426 | −8 | 56 | 522 |  |
| 2026-02 | 134 | 24 | 50 | 276 | 127 | 90 | −108 |  |
| 2026-03 | 29 | −14 | 44 | 115 | −44 | 50 | 21 |  |
| 2026-04 | 124 | 76 | 31 | 81 | −14 | 99 | −157 |  |
| 2026-05 | −39 | 9 | 29 | −6 | 17 | 5 | −102 |  |
| 2026-06 | 519 | 7 | 47 | 219 | 223 | −88 | −205 |  |
| 2026-07 | 209 | 2 | 19 | 113 | −81 | 49 | 31 |  |
| 2026-08 | 191 | 115 | 25 | 58 | 127 | 0 | 40 |  |
| 2026-09 | 102 |  | 19 | 21 | −16 | 5 | 216 |  |
| 2026-10 | 329 | 134 | 11 | 3 |  |  |  | 38 |
| 2026-11 | 24 | 179 | −4 | 200 |  |  |  | 125 |
| 2026-12 |  | 173 | 20 | −53 |  |  |  | 40 |

## Ce que fait chacune

- **Attendre le week-end.** Quand la Bourse est fermée, des gens pressés paient cher. On laisse des ordres loin du prix et on attend. Le rejeu servi à 700 dollars imprime 4,32 € par jour sur 45 week-ends l'an (served.txt) ; 5,05 venait de diviser les mêmes euros par les jours civils des mois coupés. Ce qui l'arrête : la plateforme se ferme aux Français, ou la Bourse ouvre pour de bon le week-end.
- **L'ordre réservé aux humains.** Sur Paradex, certains ordres ne peuvent être pris que par des gens, pas par des robots. On laisse un ordre pour eux ; dès qu'ils le prennent, on fait l'inverse sur une autre plateforme pour ne rien risquer sur le prix. La lecture figée de R1439 donne 1,91 $ par jour, t 3,02 (prix vieux de 0 à 1 s) ; sans octobre 2025, 1,19 $. Décembre 2025 à mars 2026 viennent de cette lecture (mars −14). D'avril à décembre 2026, faute de lecture figée des deux monnaies, les mois restent le rejeu à 300 ms. Ce qui l'arrête : notre robot met plus d'une demi-seconde, ou la plateforme se vide.
- **Le loyer entre deux plateformes.** Une même monnaie, achetée d'un côté et vendue de l'autre : on encaisse la différence de loyer entre Kraken et Hyperliquid. Ce qui l'arrête : le loyer passe sous 0,35 € par jour, ou une plateforme tombe.
- **Attraper la secousse.** Sur Hyperliquid, une petite monnaie bouge de 3 % dans l'heure. Un robot pose alors un ordre plus loin, à 8 %, et ressort quatre heures après. Du 30 septembre au 20 décembre 2026, 82 jours jamais regardés : encore 1,91 € par jour, t 0,73, sortie comptée dans les vrais carnets d'ordres. Les mois de ces 82 jours sont +7, +3, +200, −53 : sans novembre, −0,83 € par jour. Sans les cinq meilleurs jours, −0,39. La même règle sur Binance de 2021 à 2025 : +2,79 € par jour en moyenne, mais −1,90 € sur la dernière année. Ce qui l'arrête : les secousses ne reviennent plus, ou la plateforme se ferme aux Français.
- **Suivre la grande tendance.** Bitcoin et Ether : on suit doucement le mouvement des dernières semaines. Petites pertes, rares gros gains. Depuis 2025 la page des résultats dit 0,44 à 0,55 € par jour, et 0,5 bp (0,10 €) sans juin 2026. 1,11 est la moyenne des seuls mois dessinés ici. Ce qui l'arrête : le papier de 2027 finit sous zéro ; un mauvais mois ne suffit pas.
- **Vendre l'assurance d'une semaine.** Des gens paient pour être protégés d'un gros mouvement des cryptos. On leur vend cette protection quand elle est trop chère. Les mois viennent du livre à quatre monnaies de R592/R593, pas de vrpsell_v2 (NULL). Demande environ 4 000 € pour tenir avec les autres. Les 25 dernières semaines lues : presque rien. Ce qui l'arrête : un krach, ou une protection qui coûte trop cher à tenir.
- **Acheter la peur du week-end.** Un contrat qui monte quand le marché s'agite, acheté samedi et revendu lundi. Un seul gros mois a fait tout le gain. Ce qui l'arrête : l'aller-retour coûte presque 1 %, ou le contrat est retiré.
- **Reprendre les positions liquidées.** Chez Kraken, des volontaires reçoivent avec un rabais les positions des clients qui n'ont plus assez d'argent pour les tenir. On les revend en quelques secondes. Ce qui l'arrête : moins de 25 grosses positions de ce genre dans le mois : elle dort.

## Comment choisir

- Garde-en plusieurs à la fois. Sur des dizaines d'années de stratégies publiées, quatre tenues ensemble finissent devant la meilleure du passé 63 fois sur 100.
- Ne saute pas chaque mois sur celle qui vient de gagner : sur les mêmes années, ça fait un peu moins bien que de tout garder.
- Un mois rouge ne ferme rien. Une méthode sort quand celui qui la payait n'est plus là, quand elle touche sa limite de perte, ou quand son contrôle dit non.
- L'argent réel entre après un contrôle réussi sur des jours jamais vus, et par petites sommes.

## En réserve

- Les ordres du week-end sur les indices, les métaux et les monnaies : 1,18 € par jour sur 20 week-ends jamais lus, 0,38 € sans les trois meilleurs. Contrôle le 8 juin 2027.
- Les ordres du week-end sur huit actions d'Asie : la page figée sert un ordre après 1 000 dollars ; ce rejeu donne 0,85 € par jour, t 0,94, sous la barre. 1,38 € est le seuil de 700 dollars choisi après la lecture. On n'y revient que si les actions américaines paient en juin.
- Le pari du dimanche soir sur les actions : 0,8 à 1,9 € par jour sur le passé, presque rien depuis mi-septembre. Contrôle le 23 avril 2027. Mêmes week-ends que la première méthode, donc il n'amortit rien.
- Le cuivre le dimanche : environ 1 € par jour sur le passé, indécis sur des semaines neuves. Contrôle vers mars 2027.
- Vendre une monnaie juste avant que ses créateurs en reçoivent un gros paquet : 0,6 à 1,2 € par jour sur le passé, par grands coups. Contrôle au printemps 2027 au plus tôt.
- Un fonds qui double les mouvements d'une action, contre cette action, le week-end : 0,35 € par jour sur le passé. Contrôle le 9 février 2027.

## Déjà essayées, à ne pas refaire

- Suivre les gros ordres annoncés sur Hyperliquid : gagnait, puis plus rien depuis juillet 2026.
- Les mêmes ordres en attente sur les actions d'Asie la nuit : perdants.
- Les figures des chartistes : 2 idées sur 23 ont passé un contrôle.
- Les ventes publiques de jetons, l'or contre l'or numérique, les actions numériques de Robinhood le week-end : rien à gagner.

Gains recalculés sur d'anciens prix, frais comptés, sans ordre réel ; euros et dollars comptés pareil. Presque tous ces mois ont servi à choisir les règles, donc attends-toi à moins. En forme : les trois derniers mois connus gagnent au moins la moitié de l'habitude. S'essouffle : moins que ça. Par à-coups : quatre mois rouges sur dix, ou tout le gain dans un seul mois. En panne : pas mieux que l'argent qui dort. Réussir un contrôle demande plus qu'être en gain : le gain doit être trop grand pour venir du hasard. Page générée par `python scripts/calepin.py` ; la version à cocher est `docs/calepin.html`.
