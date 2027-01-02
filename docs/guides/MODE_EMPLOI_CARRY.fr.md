# Mode d'emploi du carry Kraken + Hyperliquid (CARRY_KHL)

*Pour le propriétaire : résident français, mise de 2 000 à 50 000 €, pas professionnel du trading. Écrit le 2026-12-23
(unité MANUEL) à partir des fichiers cités. Ni conseil fiscal, ni avis juridique.*

**Information, pas des ordres.** Ce guide ne passe aucun ordre, ne touche à aucune clé et ne te demande pas de bouger de
l'argent maintenant. L'argent réel reste à 100 % en cash (Livret A puis LDDS) tant que les contrôles de la section 2 ne
sont pas faits ([owner_checks](../reviews/owner_checks_20261223.md), résumé).

**Comment le lire.** Chaque section dit quoi faire, pourquoi (un chiffre et son fichier) et ce qui l'arrêterait. Un
chiffre que l'allocateur recalcule n'est pas recopié : le guide écrit « à jour dans la sortie de l'allocateur » et renvoie
à [research/allocator/2026-12-23.md](../../research/allocator/2026-12-23.md). 1 pb (point de base) = 0,01 % ; 1 pb/jour
sur 10 000 € = 1 € par jour, soit 365 € par an.

## 1. En une page

**Ce que c'est.** Un portage de funding entre deux plateformes de contrats perpétuels (« perps »), neutre au prix (en
jargon : *cross-venue funding carry*, delta-neutre). Sur une vingtaine de cryptos, le livre est long sur la plateforme
dont le funding des 14 derniers jours a été le plus bas, short sur l'autre : les prix s'annulent, il reste l'écart de
funding. Les comptes : Kraken Pro (dérivés EEE) et Hyperliquid (plateforme décentralisée). Le livre prend les deux sens
(92 trades clos dans chaque sens avant le 1er octobre 2026) ; presque tout le gain vient de l'écart de niveau du funding
de Kraken (+7,51 pb/jour), la règle de funding d'Hyperliquid n'apporte que +0,14 net ([sizing](../reviews/sizing_20261223.md) §2.1).

**Ce que ça peut rapporter, en euros après impôt, contre le Livret A.**
- Le seuil : Livret A 1,70 % net d'impôt jusqu'à 22 950 € (34 €/an sur 2 000 €) ; LEP 2,5 % jusqu'à 10 000 € si tu y as
  droit ; à 50 000 €, l'échelle Livret A + LDDS + fonds monétaire rapporte 836 €/an ([eur_base](../reviews/eur_base_20261223.md) §2).
- L'ordre de grandeur : après la flat tax de 31,4 %, +0,54 à +0,69 pb/jour au-dessus du Livret A sur l'argent confié au
  carry, à 1x, avant les coûts de taille et de virement (eur_base, résumé), soit 20 à 25 € par an pour 1 000 € à 1x
  (× 365 jours : 1,97 % et 2,52 %).
- Pour ta mise : la part, le levier, le gain au-dessus de l'échelle, la perte d'une année sur 20 et la probabilité de
  battre l'échelle sont dans le tableau « Owner table », cas a (à jour dans la sortie de l'allocateur).
- En avant : R510, même paire de plateformes, +3,97 pb/jour net après coûts mesurés sur 30 jours (t 2,96 ; +2,91 et
  t 1,75 avec les coûts doublés) ([xfund_eea_fast](../../experiments/xfund_eea_fast/FINDINGS.md) lignes 18-20). Trente
  jours ne décident rien : la lecture qui compte est celle de R509, vers le 17 février 2027 (§5).

**Ce que ça peut perdre.**
- Une mauvaise année : la perte d'une année sur 20, même tableau (à jour dans la sortie de l'allocateur).
- Un krach : la mèche de −43,8 % du 10 octobre 2025 n'aurait liquidé aucun compte du vrai livre à 2x, quel que soit le
  jour de départ ; à 3x, un compte sur 19 % des jours (sizing §2.5, calcul fait après coup).
- La liquidation du short Hyperliquid à 2x : 21,6 % du capital du carry ([allocator_v2](../reviews/allocator_v2_20261223.md),
  « Hook 1 first »).
- Une plateforme en faillite ou qui gèle les retraits prend son dépôt, environ la moitié de la mise, d'où le contrôle
  « perdable à moitié » ([page des lectures](../reviews/december_reads/LISEZMOI.md), en tête) ; c'est ce risque, pas le
  marché, qui limite la poche du barbell (sizing §2.6).
- La règle d'arrêt dit STOP à −25 % de la mise ([lab/allocator.py:425-440](../../lab/allocator.py#L425)), sauf saut
  brutal ou faillite.

**Trois dosages dans le labo.** Le plus strict est le mapping de décembre ; ses arrêts restent valables (§5).

| Document | Part de la mise | Levier | Logique |
|---|---|---|---|
| [Mapping de décembre](../archive/december_decision_20261125.md) §1, §3 | 1re mise : au plus le plus petit de 2 000 $ (plafond des PREREG) et 2 000 € (page des lectures, ligne R510) ; 10 000 € seulement avec un avantage mesuré en avant d'au moins 5 %/an après décroissance | 1x sur les deux comptes (resserré le 2026-12-22) | une calibration, pas un revenu |
| Allocateur v2 | à jour dans la sortie de l'allocateur | à jour dans la sortie de l'allocateur | « gains plus gros » : Kelly sous une limite de perte (sizing §3) |
| Barbell de SIZING | 3 à 4 % (à jour dans la sortie de l'allocateur, [barbell.json](../../research/allocator/barbell.json)) | 1x pour la mise ([fiche A1](../STRATEGY_BOOK.md), SLOT2). Le demi-Kelly de SIZING reste 1,5x comme calcul ; sur l'été 2026 seul, environ 1,1x ([sizing_v2](../reviews/sizing_v2_20261223.md), T1) | « petites pertes » : la perte d'une année sur 100 de la poche ne dépasse pas les intérêts du reste |

**Les deux contrôles qui débloquent le carry** : ton accès aux dérivés Kraken depuis la France
(`kraken_eea_derivatives_access`) et le montant dont tu acceptes de perdre la moitié d'un coup
(`money_losable_half_at_once`), les deux seuls que l'allocateur exige pour CARRY_KHL (owner_checks, résumé, lignes 1 et
3). Avant eux, en deux minutes : ton droit au LEP ; s'il est ouvert, ses 10 000 € à 2,5 % passent avant tout le reste
(owner_checks §2, point 1). **Ce qui l'arrêterait** : une alarme KILL ou ALARM, la règle d'arrêt, un FAIL ou le kill
switch de R509, ou la baisse continue de la part Kraken (section 5).

## 2. Avant de commencer : les contrôles, dans l'ordre

**Quoi.** Les contrôles du tableau, dans cet ordre ; aucun ordre réel avant le n° 4. **Pourquoi.** Les moins chers qui
débloquent le plus passent d'abord ; les trois premiers prennent moins d'une heure et ne coûtent rien (owner_checks §2).
Kraken Pro, jamais l'appli simple : l'appli facture 0,25 % à l'entrée et 0,25 % à la sortie, Kraken Pro 0,02 % (maker)
et 0,05 % (taker) ; l'écart, 20 pb par ordre, dépasse le coût mesuré d'un ordre Kraken du carry, 18 pb par jambe et par
sens (owner_checks, résumé). **Ce qui arrêterait tout.** Un « non » au n° 2 ou au n° 3, un frais de 0,25 % au n° 4, ou
un aller-retour de 10 USDC qui n'arrive pas (n° 5) : sans virement entre les deux comptes, pas de carry.

| # | Contrôle | Écran exact (owner_checks, ligne du tableau) | Coût |
|---|---|---|---|
| 1 | Livret A, LDDS, LEP | Appli de ta banque : soldes du Livret A et du LDDS. Avis d'impôt 2026 (ou 2025) : « revenu fiscal de référence » et nombre de parts ; LEP si 23 028 € ou moins pour une part (ligne 9) | 2 min |
| 2 | Montant « perdable à moitié » | Aucun écran : écris le montant en euros dont tu pourrais perdre la moitié en un jour sans changer tes projets ; la mise réelle ne le dépasse pas (ligne 3) | une décision |
| 3 | Accès aux dérivés Kraken | Kraken Pro : compte « Fully verified » ; choisir le produit Dérivés, remplir le questionnaire d'adéquation et ton numéro fiscal (sur l'avis d'impôt). Fait quand le ticket d'ordre d'un perp BTC s'ouvre sans blocage. Ne passe aucun ordre (ligne 1) | 30 min |
| 4 | Kraken Pro, jamais l'appli | Après un premier petit ordre : History > « Derivatives ledger » montre 0,05 % du notionnel pour un ordre taker ; 0,25 % voudrait dire le barème de l'appli (lignes 10-11) | 0 € |
| 5 | USDC sur Arbitrum One | Kraken > Déposer > USDC : le réseau « Arbitrum One (USDC) » avec une adresse. Retirer > USDC : Arbitrum One, frais 1 USDC, minimum 4. Puis l'aller-retour de 10 USDC (§3.6) (lignes 12-13) | environ 2 $ |
| 6 | Frais EUR → USDC | Kraken Pro, marché USDC/EUR : les frais estimés sur le ticket avant de confirmer, 0,20 % attendu (ligne 14) | 0 € |
| 7 | Intérêt sur pertes non couvertes | Rien à faire avec le coussin USDC ; après quelques semaines, History > « Derivatives ledger » ne montre aucune ligne d'intérêt horaire (ligne 15) | 0 € |
| 8 | Auto Earn sur l'USDC en marge (facultatif) | Unified Wallet activé, Auto Earn sur l'USDC, une petite position ouverte : la marge disponible compte-t-elle l'USDC, le ledger montre-t-il la récompense de la semaine ? Gain : cas b moins cas a (à jour dans la sortie de l'allocateur) (ligne 4) | petite position |
| 9 | Portfolio margin Hyperliquid (facultatif) | Seulement au-delà de 10 000 $ sur Hyperliquid : page Portfolio, à activer avant d'ouvrir les shorts (ligne 5) | 0 € |
| 10 | Levier 10x | À laisser à « non » : le carry de la mise reste à 1x ([fiche A1](../STRATEGY_BOOK.md), SLOT2) | — |
| 11 | HLP, LLP, Orderly/Extended | Rien aujourd'hui ; à revoir seulement si R446/R447 (8 février 2027) ou R620 (23 mars 2027) passent (lignes 6-8) | — |
| 12 | Impôts | En parallèle, avant la déclaration de 2027 (section 6 ; ligne 16) | — |

## 3. Mettre en place

Le jour où tu décides de commencer, pas avant que les contrôles 1 à 5 soient faits, et pour un montant qui ne dépasse pas
celui du contrôle 2.

**3.1 Les comptes et la marge.** *Quoi.* Kraken Pro avec les dérivés EEE ; Hyperliquid, ouvert avec ton propre
portefeuille. Marge croisée (*cross margin*) sur les deux comptes, jamais isolée ; un panier d'une vingtaine de cryptos,
jamais une seule paire. *Pourquoi.* En marge isolée, 2x donne 1,06 liquidation par paire et par an même avec un virement
par jour, et un net sous le cash ([tail_evt](../reviews/tail_evt_20261222.md), « Is 2x defensible? ») ; une seule crypto
n'est pas sûre à 1,5-2x, quelle que soit la règle de virement ([rebalance](../reviews/rebalance_20261223.md) §6).
*Stop.* Une crypto du livre qui n'existe qu'en marge isolée sur Hyperliquid (aucune au 2026-11-25, mapping §3).

**3.2 Le collatéral.** *Quoi.* Sur Kraken, la marge en euros plus un coussin d'USDC d'environ 30 % du compte Kraken ; sur
Hyperliquid, de l'USDC seulement ; pas de couverture de change. *Pourquoi.* Kraken compte l'euro à 100 % comme marge
(décote 0 %, conversion 0 %) ; une perte Kraken non couverte par des dollars paie 0,0025 % par heure, soit 0,13 à
0,21 pb/jour tout en euros et 0,001 avec ce coussin (rebalance §7). Couvrir la moitié Hyperliquid contre le dollar
coûterait 1,66 %/an (parité couverte) ou 2,93 %/an (perp xyz:EUR) sans baisser la perte d'une année sur 20 (eur_base,
résumé et §6). Changer des euros en USDC coûte 0,20 % sur Kraken Pro (owner_checks, ligne 14). *À revoir* si des lignes
d'intérêt horaires apparaissent dans le « Derivatives ledger » (contrôle 7).

**3.3 La répartition 47 / 53.** *Quoi.* Au départ, 47 % du capital du carry sur Kraken, 53 % sur Hyperliquid.
*Pourquoi.* Ce partage égalise la distance à la liquidation des deux comptes à 1x, 1,5x et 2x (rebalance §8, point 1).
*Limite.* Il vient d'un livre à sens unique ; le vrai livre se compense en partie dans chaque compte et n'a demandé
qu'environ un virement par an à 2x sur les 297 jours avec de vrais prix ([sizing_v2](../reviews/sizing_v2_20261223.md),
T2 ; sizing §2.2 en comptait 0 sur des jours sans prix) : 47 / 53 est prudent.

**3.4 Le levier, choisi une fois.** *Quoi.* Un levier fixe, **1x**, celui de la mise 1
([fiche A1](../STRATEGY_BOOK.md), SLOT2). *Pourquoi.* Sur trois ans et demi de Binance +
Hyperliquid, un compte à 1,5x aurait été liquidé : une pièce vendue triple en une heure (ACE, 14 août 2026) ou
grossit pendant des mois. Kraken + Hyperliquid seul aurait tenu à 1,5x, mais sur neuf mois seulement. À 3x, la mèche
du 10 octobre 2025 liquide un compte sur 19 % des jours de départ, contre 0 % à 2x (sizing §2.5) ; ce jour-là, à 2x,
le compte Kraken d'un panier large est passé à 1 point du seuil sur les plus bas des transactions, environ 5 sur le
prix « mark » (tail_evt, « Is 2x defensible? »). Le Kelly exact bute sur le plafond de 3x, d'où le demi-Kelly à 1,5x
de SIZING (sizing §2.5) : c'est un calcul, pas la mise. SIZING2 (R928) le garde sur les 297 jours avec de vrais prix,
mais sur l'été 2026 seul (juin à septembre), le même calcul donne environ 1,1x
([sizing_v2](../reviews/sizing_v2_20261223.md), T1). *Pas de bascule au jour le jour.* Sur des paires
isolées, un plafond 2x/1x piloté par la part des liquidations Kraken (G3, t 6,00 pour prédire les jours dangereux)
perd 3,96 pb/jour aux coûts doublés, contre −0,29 en 2x fixe et +1,38 en 1x fixe ; les bascules coûtent à elles seules
4,18 pb/jour ([x_cascade_v1](../../experiments/x_cascade_v1/FINDINGS.md), « Dynamic 2x/1x book »).

**3.5 La taille d'une jambe.** *Quoi.* Une jambe = capital du carry × levier ÷ 40 (deux comptes, 20 emplacements) :
2 000 € de carry à 1x donnent 50 € par jambe. *Pourquoi.* C'est la taille que CAPACITY a mesurée, et la taille ne limite
pas ce carry : passer de 2 000 à 50 000 € coûte 0,12 pb/jour à 1x et 0,43 à 2x ; ce qui décide, c'est le niveau du
funding ([kraken_capacity](../reviews/kraken_capacity_20261223.md), résumé et « Size costs little »). Au-delà de
100 000 €, ses chiffres sont extrapolés.

**3.6 Le premier aller-retour de 10 USDC.** *Quoi.* (a) Kraken Pro : acheter un peu plus de 10 USDC contre des euros.
(b) Kraken > Retirer > USDC, réseau « Arbitrum One (USDC) » ; la page des frais de Kraken liste aussi une ligne « Arbitrum
One (USDC.e) », à ne pas prendre ([facts.json](../reviews/rebalance_20261223/facts.json)). Envoyer vers l'adresse de dépôt
que Hyperliquid affiche pour ton compte : 10 USDC, frais 1 USDC, 9 arrivent. (c) Hyperliquid : vérifier le crédit. (d) Hyperliquid > Withdraw : renvoyer les 9 USDC
vers ton adresse de dépôt USDC Arbitrum One de Kraken (frais 1 $, environ 5 minutes). (e) Kraken > History > dépôts,
environ 25 minutes plus tard : 8 USDC. *Pourquoi.* La règle de bande (§4.2) a besoin des deux sens ; sans aucun virement,
le panier a eu 3 liquidations à 1x et 7 à 2x en 4,3 ans (rebalance, résumé). Coût : environ 2 $ (owner_checks, ligne
13). *Stop.* Un sens qui n'arrive pas. Fais arriver plus de 5 USDC à chaque dépôt sur Hyperliquid : l'ancien minimum de
5 USDC de son pont n'est plus sur la page, sans preuve qu'il a disparu (facts.json, `hyperliquid_usdc_bridge`).

**3.7 Ouvrir le livre.** *Quoi.* Prendre les paires que le livre papier R509 tient ce jour-là (§4.1), à la taille du
§3.5, les deux jambes ensemble. *Pourquoi.* R509 a commencé ainsi le 2026-11-19 (tickets `inherit`)
([PREREG R509](../../experiments/xfund_eea_fwd/PREREG.md), « Warm-up and the first live day »).

## 4. Chaque jour, en 5 minutes

À heure fixe, après 01:30 UTC (02:30 à Paris en hiver, 03:30 en été) : R509 décide vers 01:18 UTC
([DEVIATIONS](../../experiments/xfund_eea_fwd/DEVIATIONS.md), 2026-11-21), et son workflow tourne à la minute 29 des
heures 0 à 7 UTC ([claude-carry-paper.yml](../../.github/workflows/claude-carry-paper.yml) ligne 10).

**4.1 Le livre papier (2 minutes).** *Quoi.* Sur GitHub, branche par défaut,
[experiments/xfund_eea_fwd/journal/tickets.csv](../../experiments/xfund_eea_fwd/journal/tickets.csv), lignes du jour
(`day`), livre `A`. `enter` : ouvrir la paire `coin`, long sur la plateforme de la colonne `long`, short sur celle de
`short` ; `exit` : fermer les deux jambes ; `drop` : ignorer ; `forced` : sortie forcée ; `kind` = `late` : décidé en
retard. Pas de ligne pour le jour : rien ne change. *La règle, en mots* (R509 = le livre A de R508, gelé ; en jargon
L14d, th5%, K20). Chaque jour à 00:00 UTC, pour chacune des 111 cryptos de la liste gelée, on additionne le funding des
14 derniers jours sur chaque plateforme ; la différence, × 365/14, donne l'écart annualisé (`spread_ann`). On entre quand
l'écart atteint 5 %/an, les plus larges d'abord, tant qu'il reste un des 20 emplacements : long là où le funding payé a
été le plus bas, short sur l'autre, même taille. On sort quand l'écart tombe sous 2,5 %/an, quand une jambe n'a plus de
prix depuis 3 jours, ou quand un contrat quitte la liste de sa plateforme. Une garde vérifie que les deux contrats
suivent la même crypto (rendements corrélés à 0,9 ou plus sur 30 jours) (PREREG R509, « Rule »). *Pourquoi.* C'est la
règle gelée que le labo mesure en avant, avec des coûts mesurés ; ce guide n'en invente pas d'autre.

**4.2 La répartition (2 minutes).** *Quoi.* Lire la valeur de chaque compte en dollars (Hyperliquid : page Portfolio) ;
part Kraken = Kraken ÷ (Kraken + Hyperliquid). Si Kraken passe sous 30 % du total, ou Hyperliquid sous 33 % (la mise est à 1x),
envoyer des USDC du compte riche vers le compte pauvre pour revenir à 47 / 53, soit environ 17 à 20 % du capital.
Regarder aussi la distance à la liquidation qu'affiche chaque plateforme (mapping §3, « Daily checks »). *Pourquoi.*
Cette bande a demandé 2,6 / 5,9 / 8,9 virements par an à 1x / 1,5x / 2x sur un panier de 20 cryptos, de juin 2022 à
septembre 2026, sans liquidation ; un virement par jour coûterait 4,2 à 4,4 pb/jour à 2 000 €, plus que tout le carry à
1x (1,84 pb/jour) (rebalance, résumé et §4). *À ne pas faire.* Resserrer la bande : à s 0,3, le livre à 2x avait 0,25
liquidation par an dans le modèle, pour environ 6 $ d'économie par an (rebalance §8, point 5).

**4.3 Les alarmes (30 secondes).** *Quoi.* [alarms.json](../../research/discovery/radar/alarms.json), entrée `CARRY_KHL` :
`level` (OK, REVIEW, ALARM ou KILL) et la date `generated_utc`. *Pourquoi.* Un changement de règle de funding agit dès le
premier règlement, et les plateformes l'ont annoncé 5 à 11 jours avant ([radar README](../../research/discovery/radar/README.md),
« Announcements and alarms »). Le radar tourne le lundi à 06:23 UTC ([kiro-radar.yml](../../.github/workflows/kiro-radar.yml)
ligne 13) ; un fichier de plus de 10 jours ne compte plus pour l'allocateur ([lab/allocator.py:519-531](../../lab/allocator.py#L519)) :
vérifie la date.

**4.4 Le journal de P&L (30 secondes).** *Quoi.* Une ligne par jour dans un fichier CSV à toi, hors du dépôt, colonnes
`date,pnl` : la variation du jour de la valeur des deux comptes réunis, en euros, hors apports et retraits depuis ta
banque. *Pourquoi.* C'est l'entrée de la règle d'arrêt ([scripts/allocate.py](../../scripts/allocate.py) lignes 951-952) ;
le script refuse un fichier placé dans le dépôt, parce que ce sont des données personnelles (lignes 147-151).

## 5. Quand s'arrêter

| Signal | Où le lire | Ce qu'il veut dire | Quoi faire |
|---|---|---|---|
| KILL | alarms.json | une règle d'arrêt gelée est remplie | fermer le livre |
| ALARM | alarms.json | une annonce fait tomber de moitié ou plus l'écart que prévoit la formule, ou une page ne décrit plus le mécanisme | lire l'annonce ; sa date d'effet dit combien de jours il reste pour sortir. L'allocateur met CARRY_KHL à 0 tant que l'alarme dure (allocator_v2, hook 5) |
| REVIEW | alarms.json | une annonce touche une jambe sans chiffre que la formule sait lire | la lire |
| STOP | la règle d'arrêt, ci-dessous | l'e-process ou la perte de 25 % | fermer le livre |
| Kill switch de R509 | [page des lectures](../reviews/december_reads/LISEZMOI.md), ligne R509 | le cumul du livre papier est passé sous −3 % | fin de toute mise Kraken (mapping §2) |
| FAIL de R509 | même page, vers le 17 février 2027 | moyenne du livre papier ≤ 0 sur 90 jours | fin de toute mise Kraken (mapping §2) |
| Deux mois sous +0,5 % | ton journal | la décroissance devient visible | fermer le livre (mapping §3, « Stops ») |

**La règle d'arrêt** ([lab/allocator.py:425-440](../../lab/allocator.py#L425)). Depuis le dépôt :
`python scripts/allocate.py run --ledger ~/carry/pnl.csv --ledger-stake 4000 --out-dir ~/carry/allocateur`
(`--ledger-stake` : l'argent posé sur les deux comptes, en euros) ; la ligne « Owner ledger: CONTINUE » ou « STOP »
s'écrit dans le fichier .md de `--out-dir` (scripts/allocate.py lignes 831-832). Deux tests : (1) un e-process (test
séquentiel valable à tout moment) sur le manque à gagner du jour, 0,47 pb/jour (Livret A, 1,70 % ÷ 365) moins P&L ÷
mise, qui accumule des preuves quand le carry fait moins bien que le Livret A : pas de verdict avant 30 jours, STOP quand
l'e-valeur atteint 40 ([lab/anytime.py](../../lab/anytime.py) ligne 29). En simulation (bruit quotidien de 18 pb), il
s'est déclenché à tort sur 2,2 à 4,2 % des chemins de 720 jours quand le carry égale le Livret A, et il repère un manque
de 3,3 pb/jour vers le 179e jour (médiane), de 6,6 pb/jour vers le 47e (lab/anytime.py lignes 17-20). (2) Un arrêt sur
perte : STOP dès que la perte cumulée atteint 25 % de la mise. L'e-process est lent ; les règles du mapping, plus
rapides, restent valables : l'allocateur les complète sans en remplacer aucune (scripts/allocate.py lignes 466-468).

**La lecture de R509** (PREREG R509, « Decision »). Vers le 17 février 2027, à 90 jours notés : PASS si le t de
Newey-West atteint 2,5, si la somme avec coûts doublés est positive et si le pire repli reste au-dessus de −3 % ; FAIL si
la moyenne est ≤ 0 ; sinon CONTINUE, et deuxième lecture à 180 jours, vers le 18 mai 2027. Le verdict s'affiche sur la
page des lectures, réécrite chaque jour à 09:47 UTC. L'allocateur recalcule la part après chaque issue, et les lectures
R446/R447 (8 février 2027) et R620 (23 mars 2027) ne changeaient pas le carry dans la sortie du 2026-12-23 (calendrier,
à jour dans la sortie de l'allocateur).

**La décroissance de la part Kraken.** Elle est passée de 12,2 à 2,9 pb/jour entre janvier et septembre 2026, une
demi-vie d'environ 3,9 mois ([dynamic_strategy](../reviews/dynamic_strategy_20261222.md) ligne 17). À ce rythme, il
resterait en moyenne 41 % du niveau d'aujourd'hui sur un an (sizing §3) et l'allocateur repasserait à 100 % cash (ligne
« decays » de la sensibilité, à jour dans la sortie de l'allocateur). Tu la vois dans ton réalisé mensuel et dans R509.
Depuis l'allocateur v4 (2026-12-23), le calcul par défaut mélange « pas de déclin » et « demi-vie de 5,6 mois », pesés par
la lecture R510 ([allocator_v4](../reviews/allocator_v4_20261223.md) §2).

**Une limite de l'alarme.** Sa formule suit la partie « design » de l'écart (3,0 pb/jour à prime nulle dans alarms.json,
paire décrite long Kraken / short Hyperliquid), alors que le vrai livre gagne surtout par l'écart de niveau, dans les deux
sens (sizing §2.1) : un « OK » ne prouve pas que le carry paie encore ; R509, la règle d'arrêt et ton journal le disent.

## 6. Impôts et déclarations

**Ce qui est su** (owner_checks, ligne 16 et §4).
- Le taux : PFU de 31,4 % (12,8 % d'impôt + 18,6 % de prélèvements sociaux) sur les plus-values de cryptos d'un
  particulier (impots.gouv, 17/07/2026). Livret A, LDDS et LEP sont exonérés (eur_base §2). Le labo compte le pire cas :
  31,4 % sur chaque gain annuel, aucune perte récupérée (owner_checks, résumé). Le compte Kraken (Irlande, Chypre) se
  déclare sur le formulaire 3916-bis.
- Pour les perps, aucun texte lu ne tranche entre deux régimes :

| | Art. 150 VH bis (actifs numériques) | Art. 150 ter (instruments financiers à terme) |
|---|---|---|
| Pertes | la même année seulement | même nature, la même année ou les 10 suivantes |
| Formulaire | 2086 (cases 3AN/3BN) ; exonéré si le total des cessions ne dépasse pas 305 € par an | 2074, résultat reporté sur la 2042 |
| Funding | non traité | compte dans le résultat de chaque contrat (lecture du labo) |

- Vers 150 ter penchent l'ESMA (24 février 2026), qui voit les perps comme des CFD probables, et la décision AMF du
  19 novembre 2026, qui les encadre comme un produit de type CFD : lecture du labo, pas décision de l'administration.
  Sous 150 ter, une perte d'une année sur 20 d'environ 3 % de la mise rendrait jusqu'à 0,94 % de la mise plus tard
  (3 % × 31,4 %), s'il y a des gains. Les BNC visent les opérations « habituelles » ; un livre tenu à la main avec
  quelques virements par an est entre les deux.

**À demander par écrit à ton service des impôts, avant la déclaration de 2027.**
1. Un perp Kraken EEE, vendu par PEDSL-CY et encadré par la décision AMF, relève-t-il de l'article 150 VH bis ou 150 ter ?
2. Le funding reçu et payé entre-t-il dans le résultat de chaque contrat, et sur quel formulaire (2086 ou 2074) ?
3. Un compte Hyperliquid, ouvert avec un portefeuille que je garde moi-même, doit-il figurer sur le 3916-bis ? (Non lu
   par le labo, owner_checks §5.)
4. À partir de quand un livre tenu à la main devient-il une activité habituelle (BNC) ?

Garde chaque mois l'export du « Derivatives ledger » de Kraken, l'historique d'Hyperliquid et ton journal de P&L.

## 7. Ce que le labo ne sait pas

- **Si l'avantage dure.** R509 n'a pas de lecture avant février ; R510 n'a que 30 jours. Sur des données nouvelles, un
  résultat de carry ne garde qu'environ 18 % de son niveau historique (dynamic_strategy ligne 19).
- **Notre propre effet sur le funding de Kraken**, payé par quelques gros shorts : pas mesuré, et sans doute la vraie
  limite de capacité (kraken_capacity, « What was not checked »).
- **Le droit.** Aucune page de régulateur lue ne dit si un résident français peut trader des perps sur un DEX comme
  Hyperliquid ; un seul avis de cabinet est au dossier (owner_checks §5).
- **Trois contrôles sans réponse** : le levier 10x, l'Auto Earn sur l'USDC en marge (pages Kraken contradictoires) et le
  rendement de l'USDC Hyperliquid en portfolio margin (owner_checks, lignes 2, 4 et 5). L'impôt : section 6.
- **Les virements.** 47 / 53 et les seuils viennent d'un modèle à sens unique sur 20 grandes cryptos, avec les prix
  « mark » de Kraken pour les deux jambes avant juin 2026 (rebalance §1 et §10) ; le modèle du vrai livre utilise des
  clôtures horaires et ses 297 jours ne contiennent aucun krach (sizing §5). Que Kraken crédite un envoi venu
  d'Hyperliquid n'est pas prouvé : c'est l'objet du test de 10 USDC (owner_checks, ligne 13).
- **L'exécution à la main.** Le livre papier remplit au prix du milieu au moment de la décision (PREREG R509,
  « Accounting ») ; aucune source lue ici ne mesure l'écart quand on passe les ordres plus tard dans la journée, ni la
  taille minimale d'ordre sur les petites cryptos, à 50-200 € par jambe.
- **Les plateformes.** Le risque de faillite ou de gel dimensionne le barbell (sizing §3) ; l'allocateur le revoit (à
  jour dans la sortie de l'allocateur). Kraken peut retirer un perp peu liquide et forcer une sortie (PREREG R509,
  « Not checked before the freeze »).
- **Deux chiffres flous.** EURBASE écrit un coussin USDC « ≈ 20 % du notionnel Kraken » dans son résumé mais simule 30 %
  du compte Kraken (cas B2, §6) ; ce guide suit B2, comme REBALANCE (§7). La règle « +0,5 % par mois » du mapping ne dit
  pas si elle porte sur la mise ou sur le capital du carry.

## Sources et vérification

Chaque affirmation cite son fichier. Aucune ligne de funding, de prix ou de journal postérieure au 2026-10-01 n'a été
lue, seulement les en-têtes de colonnes du journal de R509. Vérification : `python -m unittest tests.test_doc_indexes`
et `python scripts/check_doc_links.py`.
