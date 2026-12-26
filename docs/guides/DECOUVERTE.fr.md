# Découverte : trouver un nouvel edge en six questions

[Accueil](../../README.md) · [Tableau des edges](../reviews/edge_table_20261223.md) · [Carte du projet](CARTE.fr.md)

Une page pour toi. Elle vient du tableau du 2026-12-23 : les 595 idées et les 388 expériences du labo rangées par
« qui paie » et « où ». Les familles qui ont un payeur nommé (financement, segmentation, règles, staking, temps
d'attente) réussissent environ 30 % du temps ; celles qui essaient de prédire le prix, environ 12 %. Aucun gain du
labo ne vient d'une prédiction. Tous viennent de quelqu'un qui paie pour une raison qui ne disparaît pas.

## La trame : ce que les résultats positifs ont en commun (26 décembre 2026)

267 paris testés par le labo, codés à partir de leur question puis rapprochés de leur résultat
(`python scripts/trame.py`, [codes](../../research/portfolio/trame_codes.csv)) :

| Les paris... | Nombre | Positifs sur des données neuves |
|---|---|---|
| qui cochent les trois cases ci-dessous | 87 | **22 %** |
| qui prédisent le sens du prix | 115 | 1 % |
| tradés chaque jour ou plus souvent | 87 | 0 % |
| sur de grands marchés | 139 | 1 % |

**Les trois cases :**
1. **On est payé, on ne devine pas :** un paiement écrit dans une formule (financement, prime d'assurance), ou un
   écart que quelque chose refermera (réouverture d'une bourse, remboursement).
2. **Un marché petit, neuf ou mal relié,** où les gros ne vont pas.
3. **Au plus un aller-retour par semaine,** pour que les frais ne mangent pas le gain.

Les 22 réussites sur du neuf ne viennent que de 8 idées : 7 encaissent un paiement ou un écart, une seule (la
tendance) prédit. La recherche publiée dit la même chose : une anomalie boursière moyenne rapporte 0,04 % par mois
après les frais et sa publication ([Chen et Velikov, 2022](https://www.cambridge.org/core/services/aop-cambridge-core/content/view/945133D5A3ECEEAF466AEE91551FD225/S0022109022000874a.pdf)),
et 97 % des day traders qui ont persévéré perdent ([Chague et al.](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=3423101)).

**Le revers :** ces 8 idées faiblissent ou restent fragiles. La règle : guetter les **naissances** (une plateforme
ou un contrat nouveau, avec une clientèle captive), noter chacune avec les trois cases, et ne tester que celles qui les
cochent, ou dire pourquoi.

**Limites :** les codes viennent de moi et j'avais déjà vu une partie des résultats ; plusieurs tests du portage se
répètent, d'où le compte par idée.

## Les six questions, dans l'ordre

1. **Qui paie ?** Donne-lui un nom : un acheteur à levier, un trader liquidé, un vendeur pressé, un protocole, un
   couvreur qui a l'obligation de rester couvert. Si tu ne trouves personne, il n'y a pas d'edge : il y a un pari.
2. **Pourquoi continue-t-il de payer ?** Une obligation, une règle, l'impatience, une loi, un programme de points.
   « Il se trompe » ne dure pas.
3. **Quelle règle pousse le prix hors de sa juste valeur ?** Une formule de financement, un plancher, une file de
   retrait, un délai de déblocage, une heure d'enchère fixe, un prix de référence figé le week-end, une date limite.
4. **Quel frottement éloigne les concurrents ?** Les vérifications d'identité, la réglementation, l'argent bloqué, le
   risque de la plateforme, le fait de devoir tenir deux comptes dans deux mondes. Sans frottement, l'écart est déjà
   refermé.
5. **Est-ce que tu atteins les deux côtés ?** Toi, résident français, tu as accès aux plateformes réglementées de l'UE
   (Kraken) et à la finance décentralisée. Les grands fonds européens ne vont presque pas en DeFi, et les habitués de
   la DeFi évitent les plateformes avec vérification d'identité. Ta place entre les deux est un avantage.
6. **Où est la prochaine copie de la même case ?** Un nouveau jeton de staking, une nouvelle plateforme, un nouveau
   contrat, une nouvelle saison de points, une nouvelle règle. Le même payeur réapparaît ailleurs.

Puis deux vérifications du labo : **l'idée est-elle déjà dans le registre ?** (`python -m lab find MOT`) et **le
test le moins cher peut-il trancher ?** (si l'effet attendu est plus petit que ce que le test peut voir, ce n'est
qu'une surveillance).

## Comment le labo aurait pu trouver ses propres gains

| Gain | Qui paie | La question qui y mène |
|---|---|---|
| Portage Kraken + Hyperliquid | Les traders des petits contrats de Kraken, dont le prix reste sous le prix mondial | 5 : « mêmes contrats, clientèles qui ne se croisent pas » |
| Coffres HLP / LLP | Les traders liquidés | 1 : « qui absorbe les liquidations, et puis-je en posséder une part ? » |
| BNSOL sous sa valeur | Les vendeurs qui ne veulent pas attendre le retrait | 3 : « un droit remboursable à prix connu, mais après une attente » |
| Staking couvert | Le protocole (et les acheteurs à levier quand le financement est positif) | 1 et 2 : « un revenu versé quel que soit le prix ; je couvre le prix » |
| Nouveaux contrats (épuisé) | La demande d'un seul côté, avant l'arrivée des arbitragistes | 4 : le frottement a disparu, l'écart aussi |
| Tendance (affaibli) | Des investisseurs lents | Une idée publiée et connue de tous : peu de chances pour un petit acteur |

## Ce que le tableau propose ensuite (rien n'est testé)

1. Staking de HYPE couvert par une vente du perpétuel HYPE (M1209).
2. Staking chez Kraken de petites cryptos, couvert par une vente sur Hyperliquid (M1210).
3. Financement des perpétuels d'actions de Hyperliquid le week-end, quand le prix de référence est figé (M1211).
4. Taille du portage selon la volatilité passée (M1212).
5. Rabais des jetons de restaking quand une saison de points se termine (M1213).

## Ce que la journée du 23 décembre a appris

Sept expériences ont été jugées ce jour-là ([tableau, deuxième tour](../reviews/edge_table_round2_20261223.md)). Une
seule réussit nettement : le staking couvert sur ETH et SOL (R884), et seulement sur l'historique. HYPE staké et
couvert réussit, mais faiblement en 2026 (R872). Cinq autres échouent.

1. **Un payeur qu'on sait nommer ne suffit pas : il faut aussi qu'il ait peu de concurrents en face.**
   - Le vendeur pressé de stETH existe. Mais des millions de détenteurs d'ETH, qui stakent de toute façon, rachètent
     son stETH sans rien attendre. Le marché ne paie donc que 0,12 pb par jour d'attente (R885).
   - Le rendement du staking des petites cryptos chez Kraken existe. Mais les couvreurs se bousculent sur
     Hyperliquid, où le financement est déjà 2,26 pb par jour plus bas (R872).
   - Les traders obligés de sortir avant la fermeture d'un marché dYdX existent en théorie. Mais il n'y a plus
     personne dans le carnet d'ordres (R876).
   - Ce qui marche a peu de concurrents. Le portage Kraken + Hyperliquid demande un compte réglementé dans l'UE et
     l'accès à la DeFi, et peu de gens ont les deux. HYPE se couvre sur sa propre plateforme.

   Ajoute donc une septième question : **combien d'autres peuvent prendre la même place que moi, et à quel coût ?**
2. **Chaque résultat nul rétrécit la recherche.** Un échec élimine une explication et désigne la suivante :
   - l'interdiction de vendre à découvert n'explique pas l'écart de Kraken (R895). L'écart va dans les deux sens :
     c'est l'isolement de la clientèle de Kraken ;
   - les couvreurs des cryptos stakées ne vont pas sur Kraken (R893, avec le mauvais signe). Ils vont sur
     Hyperliquid ;
   - attendre ne rapporte presque rien là où il y a beaucoup de détenteurs naturels (R885). Il faut chercher là où
     ils sont rares ;
   - une date limite ne paie que si le marché est encore vivant (R876).

   Le tableau le montre aussi en chiffres : les familles jugées sur une ou trois expériences sont retombées vers la
   moyenne (staking 67 % -> 50 %, temps d'attente 100 % -> 50 %). Une famille n'est sûre qu'après une dizaine
   d'expériences.

Des cinq pistes de la section précédente, trois ont été testées le jour même : M1209 (HYPE, réussite faible), M1210
(petites cryptos, échec) et M1213 (seulement décrit). Les six pistes suivantes sont M1260 à M1265.

## Ce que la vague 12 a appris (fin du 23 décembre)

Les six meilleures pistes du tableau ont été testées, plus neuf tests de suivi
([état de la campagne, section 1h](../reviews/campaign_state_20261222.md)). Aucune ne bat le portage Kraken +
Hyperliquid. Mais la façon dont elles échouent apprend quatre choses sur la méthode.

1. **Demander qui est en face quand un test échoue.**
   - Poser des ordres en attente sur les petits marchés de Kraken perd 0,25 à 0,33 % par exécution (R865). Près de
     la moitié des exécutions arrivent quand le prix mondial vient de bouger : un trader plus rapide prend l'ordre
     périmé.
   - Donc l'argent va à celui qui garde une position, pas à celui qui affiche des prix. Le portage est payé pour
     tenir un écart pendant des jours.
2. **Chercher la même forme ailleurs, puis chercher ce qui la fait durer.**
   - Kraken est un petit marché européen régulé accroché au marché mondial. One Trading et Bitstamp ont la même
     forme, et leur écart avec Hyperliquid existait aussi (R878). Il s'est refermé à l'automne 2026 (R566).
   - Le portage entre deux plateformes européennes régulées garde une partie du gain avec un pire cas bien plus
     petit : perte une année sur 100 de 4,4 % au lieu de 15,6 % (R924).
   - Ce qui fixe le sens de l'écart est une règle de calcul : Hyperliquid ajoute un intérêt fixe de 10,95 % par an à
     son financement, et les plateformes européennes non. Ce qui fixe sa taille, ce sont les ordres des clients, et
     ça peut se refermer en un trimestre.
3. **Vérifier hors de la période où l'idée est née, et dire franchement quand on ne peut pas.**
   - Le portage a été reconstruit pour 2024-2025 (R920). Sur les cryptos assez échangées, il payait déjà, mais moins
     que le placement sans risque, et sans s'user.
   - Sur les petites cryptos, d'où vient 97 % du gain, ni les prix horaires (R925) ni les ordres publics (R927) ne
     permettent de reconstruire le passé : Kraken calcule son taux avec une liquidité qui n'apparaît pas dans les
     données publiques. La partie qui paie n'a de preuve que sur 2026 et sur le suivi papier en temps réel.
4. **Distinguer une marche d'une fonte.**
   - Kraken a changé sa formule le 2 juin 2026 : son taux réagit trois fois plus fort à l'écart de prix (R920). Ce
     changement a bien fait bouger les prix, mais pas l'écart que le portage encaisse. Celui-ci fond depuis le
     printemps, de moitié en 5 à 6 mois (R923).
   - L'allocation papier tient maintenant compte de cette fonte. À 10 000 €, le gain au-delà du Livret A et du LDDS
     passe de +218 à +114 € par an ([allocation v4](../reviews/allocator_v4_20261223.md)).

Ajoute donc une huitième question : **quand cet écart est-il né, et qu'est-ce qui le fera mourir ?** Les écarts
naissent quand une clientèle captive arrive sur un nouveau marché, et meurent quand les arbitragistes la suivent ou
qu'une plateforme change sa règle. Le radar du lundi guette ces naissances.

Les pistes suivantes : les traders du haut des classements, étudiés sur leurs trades publics (chantier REVERSE, en
cours), et les tests sur données neuves déjà enregistrés (lectures à partir du 30 juin 2027).

## Ce que les traders du haut, la stratégie dynamique et les jetons remboursables ont appris (24-25 décembre)

Trois chantiers ont répondu à tes questions ([état de la campagne, section 1j](../reviews/campaign_state_20261222.md)).
Aucun ne bat le portage Kraken + Hyperliquid. Ils apprennent trois choses sur la méthode.

1. **Un motif de prix meurt hors de sa période ; une cause tient, mais elle peut être petite.**
   - Les 100 meilleurs traders d'une année ne restent pas meilleurs l'année suivante, ni sur GMX (R930) ni sur
     Hyperliquid (R931). Le classement en dollars de GMX choisit même des perdants. La moitié des montées vers le
     top 1 % finissent, dans les 13 semaines, par une liquidation ou la perte de plus de la moitié du capital (R932).
   - La règle qui suivait chaque semaine le style des comptes en train de monter (TID13) brillait sur les années déjà
     vues : Sharpe 1,0. Sur un historique plus ancien que personne n'avait lu (GMX v1, 2021-2023), elle perd 51 % par
     an (R941).
   - Racheter patiemment les jetons de staking vendus sous leur valeur de remboursement repose sur une vraie cause :
     des vendeurs qui ne veulent pas attendre la file de retrait, et peu d'acheteurs patients sur les petits pools.
     Ça paie, mais peu : 0,44 % par an après impôt, dont 70 % sur une seule saison, de mars à juillet 2024 (R942).
2. **Chercher d'abord un passé plus ancien que personne n'a lu.** La version précédente du même mécanisme (l'ancienne
   version d'une plateforme, un ancien contrat, une autre chaîne) donne souvent un test sur données neuves tout de
   suite, au lieu d'attendre six mois. C'est GMX v1 qui a tranché TID13 en une journée.
3. **Une stratégie « dynamique » utile, c'est une règle fixe posée sur une cause, plus une règle d'arrêt liée à cette
   cause.** Changer de stratégie selon les prix récents a perdu contre une règle fixe dans cinq tests du labo, frais
   compris. Mieux exécuter (compenser les ordres, viser une volatilité, ne pas trader les petits écarts) divise les
   pertes maximales par trois environ, mais ne crée pas de gain (R941). Ce qui reste utile, c'est de savoir quand une
   cause s'éteint ([retour aux bases](../reviews/back_to_basics_20261224.md), section 3).

Ajoute donc une neuvième question : **existe-t-il une version plus ancienne du même mécanisme, que personne n'a
lue ?**

La piste suivante : une règle d'arrêt du portage Kraken + Hyperliquid écrite sur ses causes (la demande de levier chez
Kraken, l'arrivée d'arbitragistes, la formule de Kraken), figée avant la lecture de R509 vers le 17 février 2027.

## Trois garde-fous

- **Pas d'argent réel** tant que les vérifications du propriétaire et la porte du labo (`lab.gate.go_real`) ne sont pas
  passées.
- **Ne jamais chercher à déplacer un prix** avec ses propres ordres pour toucher un financement : c'est de la
  manipulation de marché.
- **Une idée connue de tous** (guides, vidéos, coffres tout faits) a déjà ses concurrents : demande-toi quel frottement
  te reste.
