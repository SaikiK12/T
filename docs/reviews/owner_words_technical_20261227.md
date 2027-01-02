# Des mots du propriétaire aux formules (2026-12-27)

Note technique. Aucun ordre. Aucun journal papier ouvert. Les chiffres de marché viennent des bougies journalières
Kraken `XBTUSD`, closes du 2026-01-01 au 2026-12-27, lues le 2026-12-27 : 360 rendements logarithmiques. La bougie
du 27 décembre peut encore bouger.

## 1. Les mots, et ce qu'ils demandent

| Les mots | La demande technique |
|---|---|
| « on va trop dans la complexité » | le coût de la preuve (gel, critique, fenêtre non lue, coûts 1x/2x/3x) a pris la place de l'écriture des règles. La preuve reste obligatoire. Elle ne remplace pas la formule |
| « des équations, des formules, des méthodes que nous-même on aurait pu créer » | une règle écrite par nous : position = f(données ; thèse), avec les unités, avant tout essai. Une réplication d'un papier n'est pas cette règle |
| « par rapport à nos thèses » | la thèse dit qui doit payer, quand, et par quelle contrainte. La formule transforme cette contrainte en un nombre comparable au coût |
| « on a pas mal de données dans le repo, on peut en avoir encore plus » | 164 fiches de provenance sous `docs/provenance/`. Dans cette copie de travail, les dossiers `data/` nommés par le tableau de bord sont absents : 156. Les branches de données existent (`origin/claude/*-data`, relevé du 2026-12-27). Une donnée publique de plus se télécharge. Un gros téléchargement attend le oui du propriétaire |
| « de nouvelles méthodes jamais vues » | une règle dont l'entrée n'est pas déjà le prix, ou un marché que `registry/methods.csv` ne porte pas. Avant de l'appeler neuve : `scripts/seen_rounds.py --pages` avec les deux noms de la chose |
| « plus on a d'informations, mieux la confiance, mieux les trades » | plus d'observations indépendantes réduit l'erreur de l'avantage estimé. Plus de colonnes sur les mêmes jours augmente surtout le nombre d'essais |
| « je ne comprends pas pourquoi ça ne marcherait pas » | une information publique peut déjà être dans le prix d'entrée. Un avantage plus petit que le coût ne se trade pas. Un avantage vu sur les jours qui ont servi à choisir la règle n'est pas encore un avantage |

## 2. Ce que le labo a déjà écrit lui-même

Le dépôt n'est pas vide de formules. `registry/methods.csv` porte 734 méthodes : 372 testées, 121 bloquées, 96 partielles, 74 non testées, 29 en file, 28 enregistrées, 14 marquées N/A.

Formules déjà dérivées ici, avec leur page :

- **Apprentissage.** La part de l'avantage mobile qu'on peut connaître est c(L) = 1 − (√(1 + 2L) − 1)/L, avec L = B · H · (τ/s)² / ln 2. B est le nombre de résultats par jour, H la demi-vie, τ l'écart de l'avantage, s le bruit d'un résultat ([dossier](../methods/adaptive_policy.md), lignes 15-18). L petit : seul le niveau moyen paie, donc la thèse. L grand : apprendre paie. Dans les deux cas, le trade exige que ce qui est connu dépasse le coût.
- **Carry.** Le paiement est la formule de la plateforme, pas un papier. Hyperliquid : taux horaire = (P + clamp(0,01 % − P, ±c)) / 8 ([carry](../methods/carry.md), lignes 168-170). Les 28 derniers jours du livre prédisent les 28 suivants : pente 0,47, t 4,9, R² hors échantillon 0,38 depuis 2024. La part short des fonds à effet de levier sur le bitcoin CME n'ajoute rien : R² 0,367 avec elle, 0,379 sans ([CAP1](open_questions.md), ligne 122).
- **Option vendue.** Le rythme de la couverture a sa formule, et la durée qui maximise le net d'une semaine est T\* = 7 × (2F ÷ (G − h))² jours ([volatilité](../methods/volatility_sale.md), lignes 46 et 64).
- **Deux prix jumeaux.** Le gain d'un acheteur cash est κ × écart − coût, où κ est la part de l'écart que le côté bon marché referme ([règles](../methods/decision_rules.md), ligne 26).

Ce qui a déjà échoué quand on a ajouté de l'information sans ajouter de thèse :

- DYN1, 862 contrats Binance, lecture depuis 2022 ([dossier adaptatif](../methods/adaptive_policy.md), lignes 56-60 et 71-76). Ce sont les nets historiques de ce livre, pas un livre vivant. À l'heure, sur le prix, la règle qui réapprend fait +24,7 pb par jour brut si l'ordre est rempli au dernier prix de l'heure, et **−71,9 pb** après 5 pb par côté. Au prix moyen de l'heure suivante, l'écart entre réapprendre et apprendre une fois tombe à +1,5 pb, t 0,6. Plus d'information horaire a surtout augmenté le nombre d'ordres.
- La même page : les règles fixes n'ont gardé que 4,0 des 15,1 pb par jour des jours où leurs pentes avaient été apprises. Une partie est l'ajustement, une partie est la baisse de l'avantage. Ce test ne sépare pas les deux.
- Les familles, part des tests décidés qui passent (`scripts/base_rates.py`, 2026-12-27) : carry 18 sur 41, soit 44 % ; graphiques 2 sur 23, soit 9 % ; toutes familles 35 sur 187, soit 19 %.

## 3. Pourquoi plus d'information ne suffit pas

Un trade ne paie que si l'espérance du gain, sachant l'information I, dépasse le coût c de l'aller-retour :

**E[gain | I] > c**, où le gain et le coût c sont en pb du capital sur la durée du trade.

Pour un signal z de moyenne 0 et d'écart 1, corrélé ρ au prochain rendement d'écart σ :

**E[rendement | z] ≈ ρ · σ · z.**

À |z| = 1, il faut **|ρ| > c / σ**.

Sur le bitcoin Kraken en 2026, σ = 264 bp par jour (écart type d'échantillon, 360 rendements). Il faut donc |ρ| > 0,038 si l'aller-retour coûte 10 pb, |ρ| > 0,076 à 20 pb, |ρ| > 0,152 à 40 pb. L'erreur d'une corrélation sur ces 360 jours est d'environ 1/√360 = 0,053. Une corrélation vraie de 0,04, qui battrait un coût de 10 pb, ne se distingue pas de zéro sur une seule année.

La confiance monte avec le nombre d'observations **indépendantes** n, comme 1/√n. Elle ne monte pas avec le nombre de colonnes lues sur les mêmes jours. Chaque colonne de plus est un essai de plus. Le meilleur d'un grand nombre d'essais paraît bon même quand aucun ne l'est.

Deux autres pertes, déjà mesurées ici :

- **Le prix a déjà bougé.** Si l'information est publique, une partie de E[rendement | I] est dans le prix auquel on entre. Le gain restant est plus petit que le gain brut.
- **Le coût grandit avec la fréquence.** DYN1 l'a montré : le même signal, lu plus souvent, trade plus, et le net passe sous zéro.

Donc « plus d'information » aide seulement si les trois tiennent ensemble : l'information n'est pas déjà dans le prix, l'avantage restant dépasse le coût, et l'avantage a été lu sur des jours qui n'ont pas servi à choisir la règle.

## 4. Trois formules tirées de nos thèses, pas encore des résultats

Aucune n'est un test. Chacune dit la thèse, la formule, la donnée, et ce qui la tue. Un essai viendrait après un gel.

### A. Le carry ne s'ouvre que si le paiement rembourse le carnet

Thèse : une plateforme sans terme d'intérêt et une plateforme à plancher ne paient pas le même financement, et l'écart dure assez pour rembourser l'entrée.

Formule, en pb du capital des deux jambes :

**g · H > C_rt**

g est l'écart de financement des 14 derniers jours, H le nombre de jours où l'on compte tenir, C_rt le coût d'aller-retour mesuré dans les carnets à la taille de la jambe.

Donnée : historiques publics de financement Kraken et Hyperliquid, carnets publics. Le relevé du 27 décembre a déjà mesuré C_rt, sur une autre branche. Cette note ne le reprend pas comme un net.

Tue la règle : sur des jours non lus, le livre qui applique g · H > C_rt ne bat pas le cash après coûts.

### B. Seul le choc de financement, pas le niveau déjà connu

Thèse : le niveau du paiement persiste (pente 0,47). Ce qui peut encore servir est ce que le niveau n'annonçait pas.

Formule :

**u_t = g_t − (a + 0,47 · ḡ_{t−28})**

g_t, ḡ et u_t sont en pb par jour du capital des deux jambes. ḡ_{t−28} est la moyenne des 28 jours précédents. a est en pb par jour. On ne trade que si la prévision de u sur les jours suivants dépasse C_rt / H, C_rt étant l'aller-retour en pb du même capital.

Donnée : les mêmes séries de financement. La pente 0,47 est déjà lue (CAP1). Le résidu u n'est pas encore une règle gelée.

Tue la règle : la pente du rendement suivant sur u_t, sur des jours non lus, a |t| < 2, ou le net après C_rt est sous le cash.

### C. Une donnée nouvelle doit ajouter au paiement déjà connu

Thèse : une information de plus ne sert que si elle prédit le gain **après** le paiement que le livre encaisse déjà. CAP1 a posé cette question pour la position des fonds CME, et la réponse a été non.

Formule :

**gain_{t+1} = a + b · ḡ_t + d · x_t + e_t**

gain et ḡ sont en pb par jour du capital des deux jambes. x_t est la donnée nouvelle, dans son unité propre, écrite avant la lecture. d a donc l'unité pb par jour et par unité de x. On garde x seulement si d a le signe écrit d'avance, |t| ≥ 2 sur des jours non lus, et si le livre qui l'utilise bat le livre qui ne lit que ḡ, après coûts.

Donnée : x doit être nommée avant la lecture. Une colonne choisie après avoir vu le gain ne compte pas.

Tue la règle : d disparaît une fois ḡ connu, comme la part CME dans CAP1.

## 5. Ce qui bloque, et ce qui ne bloque pas

Ce qui ne bloque pas : écrire la formule, nommer la donnée, télécharger une série publique courte.

Ce qui bloque un trade : le coût, la fenêtre non lue, et le fait qu'une formule ajustée sur les jours déjà vus surestime son avantage. Les dossiers `data/` absents de cette copie bloquent un recalcul historique ici. Ils ne bloquent pas une lecture publique du jour.

La complexité utile est courte : une thèse, une formule avec ses unités, un coût, une fenêtre qui n'a pas choisi la règle. Le reste est de la preuve.

## 6. Suite

Rien à mettre. Argent réel : cash. La prochaine formule à geler, si on en gèle une, est B ou C, parce que A est déjà la règle du carry. Avant ce gel : `seen_rounds.py --pages` sur « funding innovation » et « résidu de financement », puis le coût du carnet à la taille de la jambe.
