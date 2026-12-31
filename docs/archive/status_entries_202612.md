# Status entries of 2026-11-17 to 2026-12-18, as they were written

[Archive](README.md) · [Status today](../STATUS.md)

Moved on 2026-12-23 from the "En bref" part of `docs/STATUS.md`, word for word (only the paths of the links changed): the page had grown to 969 lines. Each entry keeps the judgment of its date; the registry and each FINDINGS are the record.

- **07-12-2026, la recherche d'un edge au-dessus de 1,5 pb par jour :**
  - Les coffres « maison » sont les seuls payeurs mesurés au-dessus de la barre en 2026 : LLP 2,99 pb par jour,
    HLP + LLP moitié-moitié 2,97 (3,34 sur 12 mois crash compris), GM couvert 1,78 sur 12 mois. Tout est dans
    l'échantillon. La plupart suivent le funding du marché ; HLP gagne pendant les crashs, LLP y perd
    ([page](../reviews/approach_yield_20261203.md) §6). R548, qui devait tester la paire, a été retiré faute de
    puissance (aucune ligne au registre) ; la paire HLP + LLP sera décrite, sans verdict, à la lecture de R446 le 08-02-2027.
  - Le « Book B » cité par Gemini : 17,6 pb par jour à 3x sur les pièces de Binance (fenêtre de test), mais LAB et
    BEAT en portent 42 %, et sur les pièces d'Hyperliquid il fait −0,72 pb (R448, arrêté). Sa version sur les perps
    d'actions de trade.xyz (R451) tourne en papier.
  - R547 (écart de conception sur les perps d'actions, Kraken contre trade.xyz, échantillon réservé de Kraken lu une
    fois le 07-12) : **ÉCHEC**, 0,41 pb par jour à 1x (0,08 € par jour sur 2 000 €), sous le cash ; TSLA en porte
    0,38. L'écart a changé de signe en juillet 2026 ([FINDINGS](../../experiments/stockperp_gap_v1/FINDINGS.md)).
- **08-12-2026, audit complet du dépôt :** [plan](repo_audit_plan_20261208.md). Les urgences avant la
  lecture du 13-12 : deux agents sur une branche (239 lignes effacées des fichiers en ajout seul), des fenêtres
  scellées téléchargées par les scripts de Gemini, une CI qui ne tourne jamais sur la branche de travail, le
  moteur gelé modifié, et des lectures de décembre sans exécution planifiée.
- **08-12-2026 (soir), les deux pistes tirées du travail de Gemini et la sauvegarde des lectures :**
  - Décote des LST sur Binance (GE1, pilote non enregistré, historique jusqu'au 18-11) : en complément d'un capital
    au repos, +0,16 à +0,48 pb par jour avant frais (0,03-0,10 € par jour sur 2 000 €), entre −0,78 et +0,11 pb aux
    frais normaux de Binance. **Plutôt fermé aux frais de détail** (corrigé le 09-12 par R553, plus bas) : le barème lu sur Binance (0,075-0,10 % par
    côté, sans promotion) laisse au mieux +0,27 pb même en ordres passifs, sous les 0,39 nécessaires. Depuis le
    11-10-2025, Binance Margin évalue WBETH et BNSOL au taux de conversion, ce qui supprime les ventes forcées du
    10-10 sur Margin. Le backtest de Gemini, rempli à la clôture horaire, compte 48-60 % d'écart achat-vente
    ([page](lst_discount_count_20261208.md)). Le seul gros gain, le 10-10-2025 (−80 % dans l'heure), relève de M073.
  - PT Pendle tenus à l'échéance (GE2) : un relevé quotidien de tous les marchés tourne depuis le 08-12 (branche
    `claude/pendle-data`). L'API ne sert pas l'historique des marchés marqués « market is unsafe ». Les journaux des
    usines de Pendle les listent tous (699 marchés sur Ethereum), et un nœud d'archive gratuit sert leur état passé :
    on peut donc les reconstruire ([dossier](../methods/pendle_pt.md)). Le recensement du 09-12 compte 405 marchés de
    stablecoins, dont 74 marqués. La marque « unsafe » n'est pas un verdict de faillite : elle couvre aussi des
    marchés sur sUSDe ou USDS, actifs encore vivants (doublons ou marchés jamais validés), et des marchés de test. Le test gelé valorisera chaque marché marqué au prix de son actif à l'échéance, sans
    supposer de faillite.
    - **R549 est un ARTEFACT** ([FINDINGS](../../experiments/pendle_pt_v1/FINDINGS.md)) : sur 53 marchés l'indice
      de Pendle était lu dans une autre unité, et le rendement affiché ne veut rien dire. R551 le refait avec la
      seule correction d'unité, mesurée à l'entrée de chaque position. Ma première correction, par les décimales,
      était fausse sur deux contrats (L103).
    - **R551 (09-12) : OUVERT** ([FINDINGS](../../experiments/pendle_pt_fix_v1/FINDINGS.md), relu par un critique).
      - Promis 2,76 pb par jour ; la lecture 2 garde 0,84 pb (0,17 € par jour sur 2 000 €). Son intervalle à 90 %
        va de −1,88 à +2,71, ce qui ne se distingue ni du cash (1,13) ni de la barre (1,52).
      - Les marchés avec historique gardent +2,03, ceux que l'API ne liste plus −2,55 : le signe dépend d'eux.
      - Pas de lane papier R552 (réservée à un « prometteur »).
    - Le test R549 est gelé le 09-12 après deux critiques (PREREG, sha 09bbd60d) et tourne le même jour
      ([PREREG](../../experiments/pendle_pt_v1/PREREG.md)). Le second critique a trouvé cinq erreurs de plus, toutes en
      faveur de l'edge (L102). Le remboursement suit le code de Pendle : un PT se
      rembourse à l'indice le plus haut jamais atteint, donc une baisse du taux du SY est une perte pour le détenteur.
      Le premier brouillon l'aurait cachée.
    - Le test bootstrap habituel disait « prometteur » 41 % du temps quand le vrai rendement est juste au seuil : les
      faillites rares ne se voient pas dans un échantillon qui n'en a pas. La règle utilise donc un nul simulé.
    - C'est un tri de futilité : il faudrait environ 100 émetteurs et un rendement proche de 3 pb par jour pour 80 %
      de puissance. Le test mesure quand même, pour la première fois, ce que le filtre de l'agent aurait gagné à
      travers les faillites.
- **09-12-2026, Kraken relu par un critique :** aucun blocage au niveau d'intérêt de Binance (1,25e-5 par heure),
  mais d'autres concentrations ne sont pas examinées (OPN). Les plafonds sont propres à chaque contrat : la plupart
  passent de ±0,25 % à ±0,5 % par heure à partir du 02-06, et DEXE atteint 2 % par heure en juillet
  ([page](kraken_funding_check_20261208.md)).
  - Lectures de décembre : une sauvegarde sur GitHub les lance à leur date si cette session tombe. R514 n'a que
    8 jours sur 30 : sa lecture glisse en janvier.
- **09-12-2026 (soir), R550, R553 et le rangement du dépôt :**
  - R550, le taux de faillite des stablecoins en dollars (une mesure, sans verdict) : 2,7 % par an sur les pièces de
    base du livre PT, 12,6 % sur toutes ([FINDINGS](../../experiments/stable_failure_v1/FINDINGS.md)). La classe mesurée ne
    contient qu'un des quatre émetteurs qui ont coûté de l'argent à R551 : le risque du livre PT reste à mesurer sur ce
    que Pendle liste (PT1).
  - R553, la décote des LST sur Binance en ordres passifs (une session parallèle) : réussi dans l'échantillon, +0,92 pb
    par jour en complément (0,18 € sur 2 000 €) ; +0,47 si l'on ne compte que les remplissages sûrement complets. Seul
    BNSOL tient ; cela gagne une lane papier, pas d'argent ([FINDINGS](../../experiments/lst_discount_v1/FINDINGS.md)).
    Le « plutôt fermé » du 08-12 est corrigé.
  - Le dépôt : un arbre en tête du README, 39 fichiers rangés, un vérificateur de liens (12 liens cassés → 3).
- **10-12-2026, R554 (une session parallèle) :** un second prix de sortie, par des cotations sur les DEX, pour les 29
  sorties de PT Pendle que R551 n'avait pas pu valoriser. Il en valorise 7. **R551 reste OUVERT** : la lecture 2
  passe de +0,84 à −0,12 pb par jour (−0,02 € sur 2 000 €), mais 98 % de la baisse vient de trois cotations sur un
  seul pool mince ; avec les anciennes valeurs pour ces trois, +0,81 (calcul après coup)
  ([FINDINGS](../../experiments/pendle_exit2_v1/FINDINGS.md)).
- **10-12-2026, R555 (une session parallèle) :** la règle BNSOL de R553 est gelée comme piste papier sur des données
  futures (dès le 11-12). Point d'étape le 13-06-2027, lecture finale le 13-12-2027, par un workflow GitHub qui se
  lance seul ([PREREG](../../experiments/lst_fwd_v1/PREREG.md)).
- **14-12-2026, preuves axe par axe et ce qui restait à finir :**
  - **R523 (lecture rapide de décembre) :** premier regard le 14-12 à 01:22 par le workflow de sauvegarde : « PAS
    ENCORE », 21 jours communs notés. Prochain regard à 30 jours communs, vers le 23-12.
  - **Carte A1 (Kraken + Hyperliquid) prouvée axe par axe** ([table](../reviews/proofs_20261214/card_A1_axes.md), relue
    par un critique : 7 points bloquants corrigés). Pages lues en entier dans le navigateur, données relues :
    - prouvés : la formule de financement de Kraken (page EEA : moyenne des primes, sans terme d'intérêt, « no
      dampening »), le plancher d'Hyperliquid (51,8 % des relevés exactement à 1,25e-5), les frais (5 et 4,5 pb), la
      marge de maintien de 5 % (les 111 contrats en classes A-E sur la page EEA), l'euro en collatéral (décote 0 %),
      l'accès EEA (aucun contrat interdit à la France), Hyperliquid absent de la liste noire de l'AMF ;
    - contredits par les relevés : le plafond unique de ±0,5 %/h, chez Kraken (quelques contrats) comme chez
      Hyperliquid ; aucune règle de A1 ne le lit ;
    - risques ajoutés : Kraken peut régler d'office n'importe quel contrat, Hyperliquid peut fermer une jambe
      gagnante par ADL (l'autre jambe reste alors seule), et 5 des 111 contrats ne sont plus cotés le 14-12 ;
    - l'usure, jamais mesurée jusqu'ici : −34 % du niveau par an en médiane (−22 à −109 % selon la paire) sur les 8
      paires Bitfinex et Deribit de 4 à 6 ans ; pas mesurable sur Kraken (un an) ;
    - supposés : le taux d'impôt de 31,4 % (Légifrance demande une vérification humaine) et le caractère
      « occasionnel » des gains.
  - **R556 (taux de faillite des jetons des PT stables de Pendle), finie le 10-12 et intégrée le 14-12 :** 12,3 % par
    an-pièce, 15,0 % pendant la vie des marchés ([FINDINGS](../../experiments/pendle_hazard_v1/FINDINGS.md)). En pertes :
    2,1 à 4,0 pb par jour au taux « vivant », autour de la promesse de R551 (2,76 pb). Les PT stables de Pendle sont
    payés à peu près leur risque de faillite : pas d'edge net prouvé.
  - **Repo trié (demande du 14-12 20:25, « il est nested ») :** 67 pages déplacées dans un seul dossier plat,
    [docs/archive](README.md), avec la table de chaque ancien chemin. Dossiers sous docs : 11 → 5 ; fichiers
    au sommet de docs : 45 → 26 ; dossiers à la racine : 14 → 13 (`reports/` replié). Aucun script supprimé : les
    « 128 orphelins » du 09-12 ne comptaient que le code ; chacun est cité par une page. La recherche « déjà vu »
    du début de cycle ne voyait plus 27 pages depuis le 09-12 : corrigé (L113).
  - **Reels du 12 et du 13-12, regardés (voix transcrite, images une par seconde), relus par un critique :**
    - Dg3BPTrIBK9 (portage Hyperliquid + boucle Aave) : le financement d'Hyperliquid a fondu (ETH 22,05 → 8,53 →
      5,87 %/an de 2024 à 2026). Le portage simple tenu tout le temps fait environ 1,4 pb par jour avant frais en
      2026 (marge de 10 % supposée ; cash 1,13) ; la boucle à 3x environ 2,3 pb brut, avec des entrées supposées et deux bords de
      liquidation. « 15-30 % » demande un financement au-dessus d'environ 10,2 % par an (2025 : 8,53 %). Questions AL1 et AL2 ouvertes.
    - Dg4REiGqt8T (LSTM, R² 0,998) : sans voix ; son point se vérifie sur le BTC (copier la veille donne aussi
      0,9965).
  - **Arbitrages par emprunt (question du 14-12, AL2) :** jamais mesurés faute d'une série de taux d'emprunt. Avec
    un short à 3x, chaque dollar emprunté finance spot et marge ; il ajoute au rendement des fonds propres le
    financement/1,33 moins le taux d'emprunt. Le taux de dépôt Aave en donne une borne haute : 0,95 point par an sur
    ETH en 2026 (9,37 en 2024). Au taux d'emprunt probable (4,3 à 4,8 %, selon l'utilisation supposée), de −0,39 à
    +0,14 point en 2026 : presque rien. La série d'emprunt (API publique d'Aave) attend l'accord pour le
    téléchargement.
  - **R527, premier regard le 15-12 : PASS à 20 jours, pas d'argent sur ce regard**
    ([FINDINGS](../../experiments/gap_combo3_fast/FINDINGS.md)). Les trois paires sans plancher combinées ont payé 1,71 pb
    par jour en financement (t 5,18 ; 0,34 € par jour sur 2 000 €, cash 0,23 €), net +0,41 % en 20 jours. Le net
    seul (2,03 pb par jour, t 1,66) ne se distingue pas encore de zéro. Tout vient de Kraken + Hyperliquid (4,64 pb
    par jour) ; Deribit a payé 1,8 % par an en financement, Bitfinex rien. La règle du 26-11 (Harvey) bloque un PASS
    à 20 jours : il achète une seconde période. La mise 1 (au plus le plus petit de 2 000 $, plafond des PREREG, et
    2 000 €) peut venir de R510 vers le 19-12 (je penche vers un PASS ; sa lecture n'est plus aveugle), ou du regard à 30 jours de R527 vers le 25-12, dont le code est
    écrit et figé aujourd'hui, avant le jour 21 (addendum du 15-12).
  - **La meilleure structure du dépôt, mesurée (demande du 15-12) :** 18 navigateurs Haiku « à froid » ont cherché les
    mêmes faits (39 posés, 37 notés) dans trois arbres : l'arbre actuel, le même avec un index généré, et le même avec
    190 rapports déplacés dans l'archive plate. Un fait coûte environ 2 appels bruts dans les trois (2,03 ; 2,05 ; 1,97 ;
    3,2 à 3,8 en comptant 15 par échec), aucun
    arbre ne passe la règle fixée avant les runs, et la mesure est trop petite pour voir moins d'un tiers d'écart :
    **l'arbre reste tel quel, sans index**. Un défaut de mesure a d'abord donné un faux −52 %, et la règle qui l'écarte
    a été écrite après ce premier regard ; seule la seconde réplique a tourné sous des règles fixées, et aucun des deux
    candidats n'y gagne (L115). Ce que la mesure ne voit pas : un humain, ou un agent sans grep
    ([page](../reviews/repo_structure_20261209.md), section du 15-12).
  - **Emprunter pour porter (AL2, R557, données vues, demande du 14-12) :**
    - **La boucle :** ETH acheté et déposé sur Aave, perp vendu à 3x sur Hyperliquid, USDC emprunté sur Aave. Sans
      emprunt, 5,60 % par an en 2026, soit 1,53 pb par jour (0,31 € par jour sur 2 000 €), contre 1,13 pour le cash.
      Avec 0,82 $ empruntés par euro, 6,68 %, soit 1,83 pb (0,37 €).
    - **L'emprunt seul ajoute 0,30 pb par jour (0,06 €).** Il passe la barre gelée par dollar emprunté (1,32 point
      par an contre 0,71) : **ALIVE sur ETH**.
    - **Ce que la réussite cache :** tout vient du rendement de dépôt de WETH sur Aave (sans lui, 0,06). Elle vient
      aussi de juillet-septembre : sans ces trois mois, 0,17, sous la barre. Et l'écart fond (8,80 en 2024, 1,82 en
      2025, 1,32 en 2026).
    - **BTC et Binance sont négatifs.** Pour atteindre 0,39 pb par jour, il faudrait un LTV de 0,69, qu'une baisse
      d'ETH de 17 % fait liquider (seuil 0,83 supposé). **Voie papier classée basse.**
    - **L'inverse** (emprunter le coin quand le funding est négatif) est **fermé** sur BTC et ETH sur ces deux
      plateformes : 0 à 1 occasion par an.
    - [FINDINGS](../../experiments/borrow_carry_v1/FINDINGS.md), relu par un critique.
  - **L'absorption sur le NQ (reel 26, R558, une semaine achetée 5,97 $ avec votre accord du 15-12) : FAIBLE.**
    - **La règle :** gros volume agressif à un prix qui tient, puis on joue le retour (MNQ, 1 seconde de retard). Elle
      a été gelée avant de regarder le moindre rendement.
    - **À 1 minute : rien** (−0,22 pb).
    - **À 15 minutes : +3,70 pb nets par trade, sous la barre** (t 2,12 contre 2,24).
      - Tout le gain vient des achats après des vendeurs absorbés.
      - Une seule journée (le 04-12, −2,6 %) fait 75 % du total.
      - Groupé par jour, le t tombe à 1,51.
    - **Les « niveaux clés » ne sont pas mesurés :** 7 événements sur 72 seulement.
    - **Le chiffre de la semaine ne se trade pas :** environ +320 $ par jour sur 1 MNQ, avec un levier d'environ 24x
      sur 2 000 € et des journées entre −240 $ et +1 078 $. Il demande une confirmation sur des semaines non vues,
      avec la même barre (8 semaines : 47,22 $, la seule taille qui peut trancher ; à décider par vous).
    - [FINDINGS](../../experiments/nq_absorb_v1/FINDINGS.md), relu deux fois par un critique.
  - **La confirmation sur neuf semaines non vues de 2026 (R559, 38,34 $ avec votre accord du 16-12) : NUL.**
    - **Le rendement :** −0,69 pb net par trade à 15 minutes (698 trades, t par jour −1,46), soit −60 $ par jour sur
      1 MNQ (environ −131 pb par jour d'environ 4 600 $ de marge), contre +1,13 pb pour le cash. 44 % de jours
      positifs ; pire jour −891 $.
    - **Même le brut est nul** (−0,22 pb ; au plus +0,71 à 95 %) : en preneur, c'est fermé ; en ordres passifs, ce
      n'est pas exclu par cet échantillon mais pas testé.
      Les achats font −0,33 pb ; aux nœuds de volume, +0,22 pb (76 trades).
    - **« Optimiser » :** le meilleur des 54 réglages choisi sur 5 semaines (fenêtre 60 s, 5 minutes, achats seuls,
      t 1,38 à l'apprentissage) fait +1,73 pb sur les 4 semaines suivantes, t 0,68 : **échec**.
    - Le code reproduit exactement R558 sur sa propre semaine : le NUL ne vient pas d'une erreur de programme.
    - [FINDINGS](../../experiments/nq_absorb_conf_v1/FINDINGS.md), relu par un critique (4 corrections bloquantes appliquées).
- **16-12-2026, qui gagne sur Hyperliquid (R560, une description, pas une stratégie ; aucun rendement à comparer au
  cash) :**
  - Les 79 plus gros gagnants du 06-11 tenaient surtout des positions **nettes vendeuses** (net −0,90 en médiane),
    environ 5x sur leur compte perp (environ 1x sur tout leur capital), gardées d'un relevé à l'autre, pendant que
    le BTC perdait 7,7 %.
  - Ils ont gagné moins d'un jour sur deux (0,44). Le funding n'a fait que 2,9 % de leurs gains.
  - **Deux comptes font 29 % des gains.** Sans eux, la règle « surtout des preneurs de position » ne tient plus
    (40 % au lieu de 57 %).
  - Les comptes qui avaient gagné le mois d'avant ont plus souvent regagné, mais cette partie de l'étude porte son
    propre drapeau « peu fiable », et la direction commune du marché n'est pas retirée.
  - [FINDINGS](../../experiments/hl_winners_v1/FINDINGS.md), relu par un critique (5 corrections bloquantes appliquées).
- **16-12-2026, les lead traders OKX (R561, une description, pas une stratégie) :** sur les 50 jours du 26-10 au
  15-12, le BTC perp a perdu 43 %.
  - Ceux que le classement OKX mettait en tête (ratio sur 90 jours) ont **le plus perdu** : Spearman −0,395 (n 224),
    top 20 au ratio à −0,70 de ratio en médiane contre −0,11 pour tous les vivants. Ce n'est pas le côté long ou court
    qu'ils tenaient (vérifié après coup), mais une fenêtre unique de krach : un ratio élevé allait avec plus de risque.
  - Aucun style mesuré (taux de gain, payoff, moyenne à la baisse, take-profit fixe, levier) ne prédit après
    correction Holm. 94 % des leads actifs renforcent une position perdante ; 2 sur 76 ont un profil tendance.
  - Les quatre prévisions (F184-F187) sont fausses ; Brier 0,179 sur 78.
  - [FINDINGS](../../experiments/okx_leads_v1/FINDINGS.md), relu par un critique (6 corrections bloquantes appliquées).
- **17-12-2026, les chiffres ronds du NQ (R562, NULL) :** sur dix semaines de ticks NQ 2026 (déjà lues pour un autre
  signal), un niveau multiple de 50 points ne se retourne pas plus qu'un niveau témoin décalé de 25.
  - Fade ±20 points : −0,41 bp net par trade (t −5,4) ; écart rond − témoin −0,12 bp (t −0,71), soit un avantage de
    probabilité δ entre −0,028 et +0,013 (l'analogie d'Osler en FX, 0,045, est exclue).
  - Les touches d'un niveau rond le traversent de 5 points un peu plus souvent (0,810 contre 0,79-0,80), mais ni le
    fade ni le suivi après la cassure ne paient ni ne battent le témoin ; les deux cellules convexes ne dépassent pas
    le taux d'un chemin sans dérive.
  - Restent ouverts : la version maker (M232, il faut la profondeur du carnet), d'autres barrières, d'autres places.
  - [FINDINGS](../../experiments/nq_round_v1/FINDINGS.md), relu par un critique (6 corrections bloquantes appliquées).
- **17-12-2026, je trade moi-même à l'aveugle (R563, NULL) :** 81 jours de juillet à septembre 2026 sur des perps
  Binance masqués, une décision par jour, comme en direct.
  - **Rendement :** −0,54 pb par jour à 1x (−0,11 € par jour sur 2 000 €), contre +1,13 pb pour le cash ; −0,46 % du
    capital en 86 jours. Une semaine (+4,71 %) ou un seul trade (+3,14 %) pèse plus que le total ; sans l'un ou
    l'autre, la perte va de 3,6 à 5,2 %.
  - **Prédiction :** mes appels ne prédisent pas la direction (+0,009 R par appel, p 0,39), alors que « toujours
    long » faisait +0,23 R.
    - Une relecture après le score, sans valeur de test, retire le mouvement commun du jour : +0,056 R par appel.
    - Un simple momentum 7 jours fait +0,034 R sur les mêmes cartes, et l'écart n'est pas significatif (p 0,19).
    - La sélection de mes trades, elle, est négative (−0,071 R).
  - **Le reste :**
    - Mes appels confiants n'ont pas fait mieux.
    - Les 16 shorts ont perdu (−0,20 R en moyenne).
    - Le skew est de +1,55, mais de +0,90 sans le meilleur trade. Rien ne paie cette forme.
  - Reste ouvert : RPLAY2 (moi contre le momentum, contraste figé d'avance), pas planifié faute de puissance.
  - [FINDINGS](../../experiments/llm_replay_v1/FINDINGS.md).
- **18-12-2026, l'arbitrage statistique NQ contre ES du reel 27 (R564, brouillon, pas encore lancé) :** la règle du
  reel est codée et testée, et le premier critique (7 points bloquants) est appliqué. Il manque les données : des
  barres d'une minute ES, NQ et ZN (Databento, 3,38 $ pour 2026, 18,59 $ pour 2022-2026). Le changement de machine
  du 18-12 a effacé `data/` et la clé Databento : l'achat attend le oui du propriétaire. Un second critique relit la
  simulation de puissance avant que ses chiffres soient cités ([PREREG](../../experiments/idx_residual_v1/PREREG.md)).
- **Où on en est (30-11-2026 ; ce paragraphe seul a été revu, le reste date du 23-11).**
  - **Le portage entre plateformes :** les 12 paires « sans plancher × plancher » paient sur 2021-2026, dans
    l'échantillon (R525). **Mais le plancher n'est pas prouvé comme cause** (R533) : mois par mois, le gain suit la
    dispersion des financements entre plateformes, dans les deux sens, et cette dispersion a été divisée par environ 3
    en 2026 ([détail](reflection_20261125_decay.md)). Le gain attendu de la mise 1 est petit : environ
    40-50 € par an au-dessus du cash ([détail](december_decision_20261125.md)). C'est une mise de
    calibration, pas un revenu. Bilan de la semaine : [auto-évaluation 5](../reviews/self_review_20261130.md).
  - **Méthode, comparée aux quants (01-12) :**
    - Le lab cherche au bon endroit : le portage, là où les articles disent qu'un petit compte peut gagner.
    - Il juge presque chaque signal seul. Les pros les combinent, car leurs ordres s'annulent entre eux. Le lab l'a
      fait deux fois, en octobre (R186, R187) : le gain brut n'était pas significatif et changeait d'une version à
      l'autre, puis les frais tuaient le reste.
    - Mon propre taux de base surestimait les réussites : 19 %, pas 25 %. Il est corrigé.
  - **« Rien rater » (01-12) :**
    - Sept agents ont repassé les 126 échecs, les 95 cas flous, un catalogue de 177 stratégies et la littérature
      crypto. Sur 18 « ratés » vérifiés : 11 déjà suivis ou réglés, 3 en partie ouverts, 4 ouverts. Les 4 ouverts
      venaient de notre propre file d'attente, pas des échecs (`reviews/miss_audit_20261201.md`).
    - Le premier, testé le jour même (R536) : le portage verrouillé sur BNB, XRP et SOL bat le T-bill de +2 à +5 %/an
      à 2x les frais sur leur historique. Mais la moitié du gain vient d'une seule année par pièce (BNB 2021, XRP 2024),
      et en 2026 l'offre est rare : moins de 1 % des heures. C'est une alerte à construire, pas une position à tenir
      (corrigé après la critique : `experiments/locked_carry_alts_v1/FINDINGS.md`).
    - En parallèle, le soir :
      - N1 est reporté : 15 mois ne suffisent pas à trancher.
      - Le staking liquide est fermé pour le stETH : sur le pool Curve, jamais de décote au-delà des frais depuis 2023.
      - Dividendes (R537) : dans les dernières heures de séance avant le détachement, le perp de trade.xyz ne montre
        qu'environ un huitième du dividende. Mais même au mieux, le gain ferait environ 24 € par an sur une mise de
        2 000 €.
      - Une surveillance quotidienne des offres de portage verrouillé est construite (`scripts/offer_monitor.py`).
  - **Ma propre formule, GEX × net premium (02-12, R538) :**
    - Dérivée du flux de couverture des dealers : le GEX est un multiplicateur sans direction, 1/(1 − κ) ; le net
      premium (le flux d'options signé, en delta) donne le sens. Le bon mélange est un produit, pas une somme
      ([page](feedback_number_20261202.md)).
    - Testée une fois sur 2024-2026 : le mélange ne prédit rien (nul). L'amplification que la formule exige est
      rejetée à sa propre taille sur BTC et ETH : moins de 5 % de ce qu'elle prédit
      ([résultat](../../experiments/kappa_amplify_v1/FINDINGS.md)).
    - Correction (02-12, après la remarque du propriétaire) : ce sont trois versions grossières du GEX (horizon d'une
      heure ou d'un jour, impact mesuré sur Binance seul, gamma au dernier IV, teneurs de marché lus comme dealers).
      La méthode n'est pas fermée. Son dossier liste les versions précises jamais essayées : niveau de bascule du
      gamma, horizon de 5 à 60 minutes, impact en racine carrée, S&P 500 où les options pèsent lourd
      ([dossier](../methods/gex.md)). Une variante lue après coup (sens inverse, portée par 2026 et un peu 2023)
      attend environ six mois de nouvelles données.
  - **Remarque du propriétaire (02-12) : « trop sûr, pas assez ambitieux, pas assez précis ».**
    - Chaque méthode a désormais un dossier (`methods/`). Il contient la source d'origine lue en entier, les
      meilleurs articles, les tests du labo avec leurs choix, et l'échelle des versions, de la plus grossière à la
      plus précise ([dossier GEX](../methods/gex.md), 14 barreaux).
    - Premier barreau précis grimpé (R539) : le GEX d'origine (SqueezeMetrics) sur son marché (S&P 500), avec la
      méthode du meilleur article (Baltussen, JFE 2021).
      - Sur 2011-2020, l'effet publié apparaît, mais seulement sur 25 jours du krach (février-avril 2020).
      - Hors de ces jours, et après publication (dont les 97 jours de GEX négatif de 2022), aucune prolongation
        significative ([résultat](../../experiments/gex_close_v1/FINDINGS.md)).
      - Hypothèse à tester, pas un acquis : le GEX ne compterait que dans les krachs. Un seul épisode ne le prouve pas.
    - Barreau suivant grimpé (R540) : la méthode exacte de Barbon-Buraschi (« Gamma Fragility ») sur BTC et ETH, à
      5 minutes, là où leur effet est le plus fort sur les actions.
      - 2023 penchait dans le sens publié (t 1,9) ; 2024-2026 donne zéro (t 0,17, sans les blocs 0,40)
        ([résultat](../../experiments/gex_autocorr_v1/FINDINGS.md)).
      - Le modèle mécanique du labo (construit sur notre gamma mesuré) est exclu au-delà d'environ 2 % de sa taille.
        Cela borne notre modèle, pas la couverture réelle des dealers. Tests décidés de direction sur Binance : nuls
        à 5 minutes, 1 heure et sur l'autocorrélation horaire du lendemain ; 15 et 30 minutes restent ouverts.
      - Restent ouverts : la volatilité (où un article sur Deribit trouve un effet) et le lieu de couverture (les
        futures de Deribit, pas détenus).
  - **Dossier du portage (02-12, règle 16)** ([dossier](../methods/carry.md)) : la règle de financement de chaque
    plateforme, les trois meilleurs articles (He-Manela-Ross-von Wachter, Ackerer-Hugonnier-Jermann, BIS), les 93
    tests du labo et une échelle de 14 barreaux.
    - Le trade de convergence de He et al. (M047) était « bloqué faute de données » que le labo détient depuis le
      20-10. Découverte 2021-2023, version simplifiée : sur dix pièces liquides, plus aucune entrée après 2021, et le
      gain de 2021 venait du financement, pas de la convergence.
    - Les 119 méthodes « bloquées » ont été revues ; 27 dossiers de données cités comme détenus sont absents de ce
      poste. Le tableau de bord les affiche désormais.
    - Rappel : les décisions des pistes papier tombent en 2027 (R278 en janvier, R390 en février, R509 en février) ;
      les lectures de décembre sont des premiers regards.

    ([détail](reflection_20261201_quants.md))
  - **Les étapes reliées aux lectures (03-12, demande du propriétaire)** ([chaîne](reading_chain_20261203.md)).
    Chaque étape suivante sert une entrée de la mise : gain net, décote, saut, corrélation. Elle a sa source, lue avant
    le test. Cinq lectures faites : López de Prado, Thorp, Brunnermeier-Pedersen, Albers et Guéant, Hastie-Tibshirani-
    Friedman et Efron-Hastie.
    - **Étape 1 testée (R541).** Chaque année, on choisit la meilleure règle de portage sur le passé seul et on la tient
      l'année suivante.
      - Sur 2023-2026, à 2x les frais : +8,3 %/an (t 3,1), contre +1,8 % pour toutes les règles à poids égal.
      - Environ la moitié du niveau passé survit au choix : 0,37 à 0,56 selon le classement. La règle « moitié » de
        Thorp tient, sans marge.
      - Limites :
        - à 3x les frais, t 1,9, sous la barre ;
        - 2026 (neuf mois) fait 43 % du total ;
        - le menu des règles a été choisi après coup ;
        - données déjà vues, donc aucune mise n'en dépend.
      - Les règles choisies tiennent 3 à 5 paires, et leurs pièces n'ont pas été mesurées. Or sur les pièces fines de
        Gate, R498 a mesuré environ 71 pb par côté en ordre au marché, contre 21 pb supposés à 3x. Le coût décidera
        ([résultat](../../experiments/carry_reselect_v1/FINDINGS.md)).
    - **Trouvé en route :** l'historique de MEXC a changé depuis R275, car l'API ne garde qu'une fenêtre glissante. Les
      résultats R275 sur MEXC ne se reproduisent plus. Le tableau de bord signale désormais les 17 dossiers de données
      modifiés depuis leur enregistrement.
    - **Suite :**
      - les pièces que tiennent ces règles, et leur coût mesuré à la taille de la mise ;
      - le modèle de frais en ordres posés (étape 2) ;
      - la mise conjointe des livres, avec la faillite d'une plateforme (étape 4).
  - **Lectures en parallèle, suite (03-12 après-midi)** ([chaîne](reading_chain_20261203.md), §7-8).
    Sept lectures de plus, en parallèle, vérifiées sur la page là où elles changent une décision : Kan-Zhou,
    MacLean-Thorp-Ziemba, Lo-MacKinlay-Zhang, les règles d'ADL des plateformes, Grossman-Zhou (via Cherny-Obłój), les
    faillites des grandes plateformes (surtout des sources de presse), Moallemi-Sağlam (le coût du retard).
    - **Ce qui limite la mise sur Kraken + HL :** ni la covariance ni l'erreur d'estimation, mais la faillite d'une
      plateforme. Une mise ne bat le cash que si le niveau qu'on croit dépasse environ 3 à 8 %/an à 1x et au coût
      réel (5,55 % au centre), selon le taux de faillite supposé et ce que les clients récupèrent.
    - **Une lecture de 30 jours ne peut pas trancher :** son erreur type est d'environ 9,5 points par an. Les
      lectures de décembre montreront un échec net et les coûts réels, pas le niveau. Or le niveau baisse : 22 % en
      échantillon, 8,4 % en octobre, 2,5 % sur la première moitié de novembre. La mise 1 reste une calibration.
    - **Une faillite passe à travers le stop de 25 % :** elle emporte d'un coup le dépôt sur la plateforme, environ
      la moitié des 2 000 €. N'y mettre que de l'argent dont on accepte de perdre la moitié d'un coup.
    - **Les ordres posés sur Kraken (R543) : fragiles.** J'avais d'abord conçu ce test contre un risque de file
      d'attente que la lecture elle-même écartait ; deux critiques l'ont fait refaire avant le gel. Résultat : avec
      cinq minutes de retard après la décision, le gain de R513 tombe de +4,9 à +0,3 pb par jambe. 98 % des ordres
      gagnent toujours environ 4,3 pb, mais 2 % (259 ordres), remplis dans les cinq premières minutes juste avant un
      grand mouvement, coûtent environ 210 pb chacun s'ils sont manqués. Correction (03-12, après R544) : le « premier
      échange » que je lisais pour 196 d'entre eux était l'ouverture de la bougie, c'est-à-dire le dernier échange
      d'avant minuit, pas un échange après l'ordre. Les coûts des livres restent au prix preneur
      ([résultat](../../experiments/maker_latency_v1/FINDINGS.md)).
    - **Une erreur dans notre outil de remplissage (R544, R545, R546).**
      - Chez Kraken, une bougie de 5 minutes s'ouvre au dernier prix de la bougie précédente (477 848 paires sur
        477 848). MEXC fait pareil ; Binance et Hyperliquid non. La règle « l'ordre posé est rempli si la bougie
        dépasse la limite » comptait donc des échanges d'avant l'ordre.
      - Mesuré sur les vrais échanges de Kraken (R545, 1 921 fenêtres) : 94 à 98 % de ces remplissages n'en étaient
        pas. Le gain des ordres posés de R513 (+4,9 pb par jambe, t 3,0) n'est retrouvé dans aucune lecture : −7,8 pb
        à 6 heures si ces ordres ont été manqués, au mieux +2,9 pb (t 1,8) s'ils traversaient le carnet dès minuit.
        Le PASS de R513 est remplacé ([résultat](../../experiments/maker_exec_v1/FINDINGS.md)).
      - À 1 heure, la question reste ouverte : de 0 à +5,5 pb selon le carnet à minuit, que nous n'avons pas. Il
        peut se reconstruire depuis l'historique public des ordres de Kraken.
      - Le test en direct R514, scellé, a le même défaut. Sa réévaluation sur les vrais échanges (R546) est gelée
        avant sa lecture, vers le 21-12 ; R514 ne comptera que si R546 confirme. R514 pose ses ordres au meilleur prix
        affiché, donc la lecture « manqué » s'applique à lui.
      - Pour l'argent, rien ne change : les coûts restent au prix preneur. Le test Gate (R498) lit les vrais échanges
        et n'est pas touché. Leçon L088 : comparer une fois un champ d'une plateforme à ses échanges bruts avant
        qu'une règle le lise.
    - **Le coût réel des pièces choisies par R541 (R542).** Trois relevés de carnets d'ordres Gate et Hyperliquid,
      le 03-12 après-midi.
      - À 250 $ par ordre, un côté de jambe coûte 16,4 pb, frais compris, pour les choix annuels sur Gate +
        Hyperliquid (2024-2025). C'est sous les 23 pb où ils cessent de battre le cash. À 1 000 $, encore sous ce
        niveau ; à 5 000 $, 44 à 48 pb : échec.
      - Si le gain baisse de moitié en direct, comme mesuré par R541, il reste environ 0,4 %/an : moins que le cash.
      - Le meilleur livre de R275 ne bat le cash dans aucune année une fois réduit, et 2025 échoue.
      - Le choix actuel de R541 (2026) est sur Binance + Hyperliquid, dont la jambe Binance n'est pas mesurée.
      - La piste papier R278 (lue le 20-01-2027) tient ce meilleur livre, mais ne compte que 7 pb par côté. Écrit
        avant sa lecture : seule sa série « 3x » (21 pb) compte pour l'argent
        ([résultat](../../experiments/pick_costs_v1/FINDINGS.md)).
  - **Le risque est maîtrisé à l'entrée (R526).** Deux filtres suppriment la seule grosse perte trouvée (LUNA, mai
    2022) sans rien coûter :
    - les deux jambes doivent afficher le même prix à l'entrée ;
    - elles doivent coter régulièrement.

    Le stop horaire est abandonné : sur Bitfinex il coupait à tort (92 % des cas revenus en un jour).
  - **La preuve en papier arrive en décembre.** Une piste tourne par plateforme sans plancher : R509 Kraken, R520
    Deribit, R524 Bitfinex (dès le 25-11). Lectures rapides :
    - R523 (Kraken + Deribit) vers le 13-12 ;
    - R527 (les trois) vers le 15-12 puis le 25-12 ;
    - R510 vers le 20-12 ;
    - R521 vers le 22-12 (lu le 22-12 : échec).
  - **Une réussite permet une petite mise** : 2 000 $ au plus, **sans levier sur les comptes acheteurs d'altcoins** (24-11 : les chutes dans la journée, comme le 10-10-2025, auraient liquidé un compte à levier 1,5 ou 2), placée par toi via
    `lab.gate.go_real()`.
    - Le jour venu, `scripts/stake_ticket.py` donne la liste exacte des ordres par plateforme (quantités, dépôts,
      contrôles).
    - Le levier est descendu de 2,5 à 2. Les règles « retail » publiques de Kraken demandent 50 % de marge initiale
      sur la plupart des pièces.
    - **Combien miser (Thorp, 24-11).** Sans levier, la moitié de l'avantage mesuré ne bat pas le cash. Avec un
      levier de 2, la mise ne paie que si les plateformes font faillite moins de 2,5 à 5 % des années. Il faut donc
      répartir les dépôts : Hyperliquid porte aujourd'hui 38 % des dépôts. Miser au plus la moitié de la taille
      optimale ([détail](stake_dhl_20261123.md)).
    - **Risque de faillite des plateformes, mesuré (24-11).** Les études sur 822 plateformes donnent, pour les
      nôtres, 1,5 à 5,5 % de fermeture par an et la moitié récupérée. Cela coûte environ 2 % par an de la mise. On
      ne mise que si la lecture papier confirme au moins environ 5 %/an d'avantage.
  - **Ce qu'il te faut d'ici là :** des comptes sur les plateformes sans plancher (Kraken, Deribit, Bitfinex) et sur
    une ou deux plateformes à plancher.
  - **Réponses trouvées moi-même (24-11) :**
    - Kraken UE applique 5 % de marge de maintenance sur nos pièces, d'où un levier de 1,5 pour la piste Kraken.
    - Les gains relèvent de l'article 150 ter du CGI, environ 31,4 % sur le net de l'année ; les comptes étrangers se
      déclarent sur le formulaire 3916-bis.
    - L'objectif de « percée » est de 10 000 €/an au-dessus du cash après impôt.
    - Le plan de capital est en trois paliers ([détail](answers_20261124.md)).
  - **Pourquoi le portage a baissé en 2026 (25-11).** Le livre Kraken + Hyperliquid (R508) gagne sur l'écart de
    financement entre les deux plateformes, dans les deux sens.
    - Cet écart était énorme pendant la baisse de l'hiver et a été divisé par environ 3 depuis. Pour une baisse
      comparable (novembre 2025 contre novembre 2026), il a été à peu près divisé par 2 : il y a donc aussi une
      usure de fond.
    - À attendre pour la mise : environ 1 % par mois au niveau de l'automne. Après la décote de prudence, l'impôt et
      le cash en euros, cela fait environ +2,5 %/an de mieux que le cash à levier 1. C'est mince
      ([détail](reflection_20261125_decay.md)).
    - **Correction (25-11, sur 5,7 ans et 12 paires).** La famille paie surtout **après les hausses**, pas dans les
      baisses. Elle s'use d'environ 30 % de son niveau par an. Hors Kraken (Bitfinex, Deribit), elle ne gagne plus
      rien en 2026. Seules les petites pièces de Kraken paient encore, et elles s'useront aussi.
    - **Ce que ça change.** La valeur est dans la découverte rapide des nouveaux écarts (nouvelles plateformes,
      nouvelles cotations), pas dans un seul écart. Mes prévisions écrites pour les lectures de décembre : Kraken
      environ 1 chance sur 2, Deribit et Bitfinex environ 1 sur 10 ([détail](reflection_20261125_trend.md)).
  - **Décisions de décembre fixées d'avance (25-11).** Pour chaque lecture, ce qu'elle déclenche est écrit avant le
    résultat ([détail](december_decision_20261125.md)).
    - Une réussite côté Kraken (R510, R523 ou R527) mène à une **mise 1 de 2 000 €** sur Kraken + Hyperliquid
      uniquement.
    - Une réussite côté Deribit ou Bitfinex ne suffit pas : leur résultat net est d'environ 0 en 2026.
    - Cette mise rapporterait environ 40-50 €/an (corrigé le 25-11 : coûts réels 2-3 fois l'hypothèse). C'est une mesure du réel (exécutions, financement, impôts), pas un
      revenu.
  - **Recensement des règles de financement (25-11).** J'ai lu les documents de 7 nouvelles plateformes : toutes copient
    le plancher (Drift l'a même relevé en 2026). Il n'y aura donc pas de nouvelle plateforme « sans plancher », et la
    faille ne s'agrandira pas. Les nouvelles rentes sont à chercher là où la demande est neuve : actions 24 h/24,
    contrats avant cotation (avant une introduction en bourse ou un lancement de jeton), marchés de paris
    ([détail](reflection_20261125_census.md)).
  - **Seconde famille à suivre (24-11) : le retour du week-end sur les perps d'actions** (xyz et Lighter, R463 et
    R467 en papier depuis le 13-11).
    - Le carnet est le plus mince de la semaine à l'heure d'entrée (dimanche 19 h, heure de New York). La taille utile
      est d'environ 5 000 $ par trade.
    - Cela vaut environ 7 000 $/an si l'avantage réel vaut la moitié de celui mesuré sur le passé, et 23 000 $/an s'il
      le vaut entier.
    - R463 ne pourra sans doute confirmer qu'un avantage entier.
    - **Le livre équilibré** (on achète les actions qui ont le plus baissé par rapport aux autres, on vend celles qui
      ont le plus monté, à montants égaux) **réduit le bruit d'un week-end à l'autre de moitié aux deux tiers** sur
      les week-ends passés (25-11).
      - À la moitié de l'avantage, il serait décidé avec 92 % de chances, contre 32 % pour R463, en 20 week-ends
        environ.
      - **Piste R530, figée le 25-11.** Elle compte dès le week-end du 4-12 ; décision au 20e week-end compté
        (vers fin avril 2027) ou au 30e (vers juillet). Thanksgiving, Noël et le Nouvel An sont exclus
        ([détail](reflection_20261125_power.md)).
      - **Taille pour toi :** sur xyz, la plupart de ces marchés ont une marge isolée par position. Avec 10 000 €,
        c'est environ 1 000 $ par trade, soit environ 2 000 $/an si l'avantage réel vaut la moitié du passé.
  - **Les Greeks (gamma, charm, vanna, vomma), réflexion du 25-11** ([détail](reflection_20261125_greeks.md),
    questions O1-O6 dans [le registre](../reviews/open_questions.md)).
    - **Un seul chiffre décide :** le flux **net** que les dealers doivent trader, divisé par le volume au moment où
      ils doivent le faire.
      - En crypto, ce net vaut 0,13 % du volume perp (mesuré par R292). Le gamma brut des options vaut, lui, environ
        8 %, mais les positions se compensent. C'est pourquoi nos 14 essais sur les options crypto sont nuls, et un
        essai vanna crypto le serait aussi.
      - Pour le charm du S&P avant l'expiration du 3e vendredi : environ 5 bp attendus, 12 fois par an. C'est mis de
        côté, pas tué : l'effet se joue à l'ouverture, et je n'ai pas mesuré ce créneau.
      - **Pour TSLA, le gamma brut vaut environ 18 % du volume de l'action** (13 Md$/jour, mesuré ; open interest à
        0,08 $). C'est environ 2 fois la crypto en brut, mais le net des dealers y est inconnu. Je l'avais d'abord
        comparé, à tort, au net de la crypto ; le critique de la salle Haiku l'a vu.
      - Les études mesurent un effet sur la **volatilité** des actions, pas sur leur direction. Je n'achète pas plus
        de données tant qu'on n'a pas de source pour le côté des dealers.
    - **Le week-end des options crypto : un écart a existé, il s'est refermé** (lecture enregistrée, 2022-2026,
      1 733 jours).
      - L'option BTC à 1 jour du samedi était trop chère d'environ 48 bp par samedi (t −7,3) : −118 bp en 2022,
        puis −57, −22, −40. En 2026, l'écart a disparu (+15).
      - Le dimanche → lundi n'est pas sous-pricé au-delà des frais (+21 bp contre environ 16 de coût).
      - **Rien à trader aujourd'hui.** La suite est de chercher le même écart sur des carnets plus jeunes (autres
        plateformes, nouvelles cryptos) : c'est O7.
      - Mes prédictions écrites d'avance : 1 juste sur 4.
      - **Même chose sur ETH (25-11, soir)** : samedi trop cher (−41 bp, t −3,9), dimanche trop bon marché (+52 bp,
        t 3,0) de 2022 à 2025.
      - **2026, corrigé après le critique** (mesures robustes, sans les deux samedis extrêmes) :
        - samedi BTC refermé ;
        - samedi ETH encore un peu cher, mais sous les coûts ;
        - **dimanche BTC devenu trop cher** (−35 à −49 bp). C'est une question pour 2027 (O7d), pas une piste.
      - **À la monnaie et après frais, le loyer récent du samedi est d'environ −4 bp** : rien à trader.
        - Les makers ont appris lentement (poids du samedi de 0,77 à 0,51), puis le samedi réel s'est agité en 2026.
          C'est une course entre des makers qui s'ajustent lentement et un monde qui saute : l'écart peut se rouvrir, dans un sens
          ou dans l'autre.
        - Un seul modèle de week-end pour Deribit, OKX et Aevo, et seuls BTC et ETH ont des options le week-end. Il
          n'y a donc pas de carnet plus jeune à exploiter.
        - Je surveille chaque mois (O7c) : si l'écart revient au-delà de 30 bp, j'ouvre une piste papier.
  - **Revue de moi-même (26-11).** Sur 7 pages, les critiques Haiku ont relevé 102 erreurs que j'ai acceptées.
    60 des 67 erreurs orientées allaient vers une histoire plus favorable.
    - Les feux verts « Kraken » de décembre dépendaient de ma propre confiance.
    - Désormais, toute montée au-delà de la mise 1 doit tenir sous trois hypothèses de départ, dont une sceptique.
    - La mise 1 (2 000 €) reste possible comme mesure du réel. Elle coûterait au pire environ 60-100 €/an si l'effet
      était nul.
  - **Seuil de preuve avant l'argent (26-11, lecture de Harvey 2017).** Même réussie, une lecture peut rester du bruit.
    J'ai calculé, pour chaque lecture, la probabilité minimale que l'effet soit nul si elle passe juste au seuil.
    - Kraken (R510, R523, R509) : 5 à 7 %. La réussite compte.
    - R527 à 20 jours, R521, Deribit (R520), Bitfinex (R524), week-end xyz (R530) : 11 à 78 %. Une réussite y
      achète une seconde période de papier, pas de l'argent.
    - Écrit avant les lectures ([détail](december_decision_20261125.md)).
  - **Les risques de queue de la mise 1 (26-11)** ([détail](reflection_20261126_tail.md)).
    - **Le risque principal est la faillite d'une plateforme** : environ 2 % de la mise par an (Kraken 2,9 %,
      Hyperliquid 5,5 %), soit à peu près autant que ce que la mise doit rapporter net. Ce coût est déjà déduit des
      40-50 €/an. Règle : ne laisser sur chaque plateforme que la marge nécessaire.
    - **Hyperliquid peut casser une couverture d'un coup**, sans qu'aucune règle journalière ne l'arrête :
      - un règlement forcé à un prix hors marché (JELLY, mars 2025) ;
      - un auto-deleveraging en krach (10-10-2025).
    - **Kraken délise sans préavis garanti**, au prix moyen du spot sur 60 minutes qu'il fixe lui-même.
    - **Outil prêt : `scripts/stake_watch.py`.** Lancé chaque heure pendant la mise, il signale un délistage ou un ADL.
      À la première exécution, il a déjà signalé PF_ACEUSD, délisté le 27-11. Une liste d'actions dit quoi fermer
      dans l'heure ([addendum](december_decision_20261125.md)).
  - **Ma calibration (25-11).** Toutes mes probabilités écrites vont maintenant dans `registry/forecasts.csv` (20
    prévisions, 7 tranchées).
    - Score de Brier 0,249, autant qu'un 50/50 constant : rien n'est établi à 7 cas.
    - Mes chiffres hauts (vers 0,70) ne se sont réalisés qu'une fois sur 4.
    - Règle nouvelle : pas de mot comme « réglé » ou « mort » avant l'observation décisive.
- **Coût réel sur cinq ans d'historique (R500, 17-11, en quelques heures au lieu de mois de papier).**
  - **Méthode.** Chacune des 2 544 entrées et sorties réelles de C14, de 2021-07 à 2026-09, a été facturée au
    prix des carnets d'ordres enregistrés à cette heure-là :
    - Gate par son archive publique horaire, à l'heure exacte ;
    - Binance par le 1er du mois, faute de mieux.
  - **Résultat.** **+7,97 %/an à 1 000 $ par jambe, +8,56 % à 250 $** (la taille d'un livre de 10 k$), contre
    +9,79 % au coût forfaitaire. Le coût moyen est de 14,6 pb par jambe et par côté, deux fois l'hypothèse.
  - **Ce que ça veut dire.** Le coût ne tue pas C14. Ce qui le fragilise, c'est que 2025 porte l'essentiel : sans
    2025, environ +4,5 %/an, à peine au-dessus des bons du Trésor
    ([résultat](../../experiments/carrycost_hist_v2/FINDINGS.md)).
- **Le même portage avec un contrat CME (R502, 17-11, cinq ans d'historique pour 0,25 $ de données).**
  - **Méthode.** Le future bitcoin du CME contre le perpétuel Binance : on parie que l'écart entre le financement du
    perpétuel et la prime du future se referme.
  - **Résultat. Faible :** +2,89 %/an net en micro (MBT), t = 3,2, sous le seuil de 4,13 %. Négatif à coûts doublés.
    L'éther (MET) est négatif.
  - **Pourquoi.** L'écart existe (6,97 %/an brut), mais les frais fixes du micro-contrat en prennent environ 3 points.
    L'écart s'est aussi resserré depuis 2024 : presque rien en 2025. Pas de voie papier méritée
    ([résultat](../../experiments/cmecarry_v2/FINDINGS.md)).
- **Le portage des matières premières au CME (R505 et R506, 18-11, seize ans de cours de règlement pour 2,9 $).**
  - **Méthode.** 13 contrats (énergie, métaux, céréales, bétail) : on achète les courbes les plus en déport et on vend
    les plus en report. R505 teste la règle des manuels. R506 teste 432 variantes (signal, concentration, poids par
    confiance, fréquence, bande, filtre de coût), choisies chaque année sur le seul passé.
  - **Résultat. Nul pour la règle des manuels :** −0,76 %/an net (R505). **Faible pour la grille :** +2,42 %/an hors
    échantillon, t = 0,8 ; le meilleur des 432 ne bat pas zéro une fois la recherche comptée (SPA p = 0,13).
  - **Ce qui compte.** Les coûts ne pèsent que 0,4 %/an : les gérer ne change presque rien. Les pertes viennent de
    l'énergie lors des krachs pétroliers (2014, 2018, 2020). Le seul motif stable est un portage lent et
    désaisonnalisé (3-5 %/an), à tester sur des données jamais lues. Il faut environ 1 M$ pour tenir ce livre : hors
    de portée de toute façon ([R505](../../experiments/cmeterm_v3/FINDINGS.md),
    [R506](../../experiments/cmeterm_grid_v1/FINDINGS.md)).
- **Le portage entre plateformes répliqué sur Bitfinex (R507, 18-11, jamais lu avant, règles figées avant le
  téléchargement).**
  - **Méthode.** Le livre de R275, inchangé, sur Binance + Bitfinex, de 2021 à septembre 2026. Bitfinex ne verse aucun
    financement tant que la prime reste dans ±0,05 % : c'était la vraie question.
  - **Résultat. Réussi :** +5,21 %/an net à 1x, +4,17 % à 2x, +3,13 % à 3x, t = 11,9 sur 2 078 jours. Chaque année est
    positive aux trois niveaux de coûts ; la pire baisse cumulée est de 0,94 %.
  - **D'où vient le gain.** Presque tout vient du financement. Binance verse son plancher de 0,01 % par 8 h ; Bitfinex
    est à zéro la plupart du temps. Le livre achète sur Bitfinex et vend sur Binance.
  - **Les limites.** C'est la moitié du livre Binance + KuCoin (+10,8 %/an). Il tombe à environ +3 %/an en 2025-2026,
    à peu près le rendement du cash. Surtout, **l'accès à Bitfinex depuis la France n'est pas établi** : pas
    d'agrément MiCA selon des sources secondaires. Il n'y a donc pas de voie papier. C'est une preuve de plus que la
    prime se généralise, pas de l'argent ([résultat](../../experiments/xfund_bfx_v1/FINDINGS.md)).
- **La même brèche entre deux plateformes utilisables depuis la France (R508, 18-11, à ta demande).**
  - **Méthode.** Hyperliquid a le même plancher de financement que Binance ; Kraken (offert dans l'EEE) n'en a pas.
    Le livre de R275, inchangé, sur Kraken + Hyperliquid, 111 pièces, sur la seule année que Kraken fournit.
  - **Résultat. Réussi et fort :** +24,3 %/an net à 1x, +22,5 % à 2x, +20,7 % à 3x, t = 7,4 sur 343 jours. Tous les
    mois sont positifs, mais en baisse : +4,5 % en janvier, +0,9 % en octobre.
  - **D'où vient le gain.** 97 % viennent de petites pièces qui échangent moins de 100 000 $ par jour sur Kraken.
    Leur financement y est extrême (par exemple +187 %/an sur NEIRO) et personne ne l'arbitre à grande taille. C'est
    une prime d'illiquidité : elle est réelle sur ces données, mais limitée à environ 40 000-100 000 $ de capital.
  - **Coûts réels.** Mesurés sur les carnets du 18-11 : 2 à 3 fois ce que le test suppose, un niveau encore très
    positif. Les écarts de financement existent toujours aujourd'hui.
  - **Suite : la voie papier R509 démarre le 19-11.** Elle tourne seule sur GitHub et paie à chaque décision les vrais
    coûts des carnets (ordre de 1 000 $ par jambe, frais compris). Lectures vers le 17-02-2027 (90 jours) et le
    18-05-2027 (180 jours) ; arrêt immédiat à −3 %. **Lecture rapide R510** : le financement encaissé moins les
    coûts réels se lit en 30 jours (vers le 19-12, puis le 03-01) ; une réussite permet une petite mise anticipée
    (2 000 $ au plus).
  - **Réplication indépendante (R511, 19-11).** Même règle sur Kraken + Aster (Aster a le plancher ; ses conditions
    ne nomment pas la France), décidée sur 31 petites pièces jamais lues : **+13,5 %/an à 1x, +10,3 % à 3x, t = 4,8**.
    Avec les trois plateformes ensemble : +25 %/an. Le mécanisme se confirme sur des pièces nouvelles ; la capacité
    ajoutée reste petite (pièces encore plus minces), et Aster n'est autorisée nulle part
    ([résultat](../../experiments/xfund_kaster_v1/FINDINGS.md)).
  - **Voie papier à trois plateformes (R512, dès le 20-11), décidée chaque jour.** Après une lecture approfondie de
    la statistique « valide à tout instant », R512 se décide dès que la preuve suffit (au plus tôt au jour 30,
    médiane simulée vers 40-47 jours si l'avantage tient) au lieu d'attendre une date fixe
    ([règles](../../experiments/xfund_eea3_fwd/PREREG.md), [lecture](../../research/intake/anytime_valid_20261119.md)).
  - **Les coûts baissent avec des ordres passifs (R513, 20-11).** Sur les petites pièces Kraken, un ordre passif posé
    à l'heure de décision, avec repli agressif au bout d'1 h, coûte environ 12 bp par côté au lieu de 20 (gain
    8,2 bp, t = 9,5 ; décidé à 6 h : gain 4,9 bp, t = 3,0). Attendre 24 h n'aide plus. C'est le levier principal sur
    les coûts du portage ([résultat](../../experiments/passive_kraken_v1/FINDINGS.md)).
  - **Vérification en direct (R514, dès le 21-11).** Chaque décision Kraken de R509/R512 relève le vrai meilleur prix ;
    6 h plus tard, on vérifie si l'ordre passif aurait été servi et à quel coût. Décision après 30 jours.
  - **Taille des positions ([note](sizing_20261120.md)).** En marge isolée, un pic sur une petite pièce
    liquide une jambe dès 0,6x ; en marge croisée par plateforme, le plafond monte vers 6,5x. Proposition pour la
    première mise : 2 000 $ au plus, marge croisée, levier 2x au plus, arrêt à −3 %.
  - **Lancement à l'heure.** GitHub ne lançait le portage qu'une fois par jour, souvent après 7 h (jour compté « en
    retard ») ; l'horloge le relance désormais à 00:31 et 02:31 UTC.
  - **La version entièrement régulée (R515, 20-11) : Kraken + OKX Europe.** Elle passe le test (t = 2,7 sur 77 jours)
    mais rapporte peu : +5,2 %/an à 1x, +3,0 % à 2x, +0,7 % à 3x, soit la moitié de Kraken + Hyperliquid sur les mêmes
    jours. Avec des entrées passives sur Kraken, on viserait 3-5 %/an : proche du rendement du cash
    ([résultat](../../experiments/xfund_kokx_v1/FINDINGS.md)). Avant tout ordre réel : vérifier ton accès aux dérivés de
    Kraken EEE ([résultat](../../experiments/xfund_eea_v1/FINDINGS.md),
    [règles de la voie](../../experiments/xfund_eea_fwd/PREREG.md)).
  - **Les premières semaines après une cotation (R516, 20-11).** La règle de portage n'entre jamais sur une pièce
    pendant ses ~3 premières semaines sur une plateforme, là où les écarts sont les plus larges. Une règle dédiée sur
    Binance + Hyperliquid (2023-26) passe le test (t = 5,8) : +1,8 % net par transaction en moyenne, environ 16 %/an
    sur le capital engagé. Mais les occasions ont presque disparu (43 en 2023, 6 en 2026, et ces 6 ont perdu). À
    suivre seulement sur les cotations tardives de Kraken ([résultat](../../experiments/xfund_listing_v1/FINDINGS.md)).
  - **Les plateformes HIP-3 d'Hyperliquid (R517, R518, 20-11) : deux échecs.** La règle de R516 entre plateformes
    qui cotent la même action ne trouve pas d'écarts assez grands (18 transactions, t = 1,3). L'écart de conception,
    où chaque plateforme fixe son propre financement (Felix et Dreamcash à zéro, xyz à moitié), existe bien : environ
    7 %/an sur une jambe. Mais la règle tourne trop et les coûts l'avalent : net ≈ 0
    ([R517](../../experiments/hip3list_v1/FINDINGS.md), [R518](../../experiments/hip3gap_v1/FINDINGS.md)).
  - **La faille sur des pièces liquides (R519, 21-11) : Deribit contre Hyperliquid.** Deribit n'a pas de plancher
    d'intérêt (financement nul dans une zone de ±0,025 % par 8 h) ; Hyperliquid fait payer environ 11 %/an. La règle
    de carry habituelle (R275) gagne +4,5 %/an sans levier sur 49 pièces, BTC compris, avec t = 7,0 et des gains chaque
    année (2023-26). Le test décidé a pourtant échoué : ma règle « détention stable » avait figé le mauvais sens en 2023.
    Le prochain pas est une piste en papier, à vérifier aussi : l'accès à Deribit depuis la France
    ([résultat](../../experiments/deribitgap_v1/FINDINGS.md)).
  - **Piste en papier Deribit + Hyperliquid (R520, dès le 22-11).** La règle de carry R275 sur 89 pièces, avec les
    vrais carnets relevés à chaque décision. Deux lectures fixes : 90 jours (t ≥ 2,5) et 180 jours (t ≥ 2,0) ; arrêt
    d'urgence à −3 % ([règles](../../experiments/xfund_dhl_fwd/PREREG.md)).
  - **La faille se généralise (R525, 23-11).** Les 12 paires « plateforme sans plancher (Kraken, Bitfinex, Deribit) ×
    plateforme avec plancher (Binance, Gate, Hyperliquid, KuCoin) » paient toutes après des coûts triplés. Leur
    portefeuille à parts égales : +7,8 %/an sans levier, Sharpe 5,5, perte maximale −0,73 % sur 2021-2026, chaque
    année positive. Les paires Kraken font environ +31 %/an, mais sur seulement 10 mois et avec une petite capacité.
    Ces chiffres sont dans l'échantillon ; les pistes en papier doivent confirmer
    ([résultat](../../experiments/gap_breadth_v1/FINDINGS.md)).
  - **Les limites de risque chiffrées (R526, 23-11).** Deux filtres à l'entrée suppriment la grosse perte de
    l'audit :
    - même prix sur les deux jambes à l'entrée ;
    - cotations régulières.

    Avec un jour de retard sur les décisions, le portefeuille passe de +4,6 à +7,2 %/an et son pire jour de −14,3 % à
    −0,4 %. À l'heure normale, ils ne coûtent rien. Le stop horaire sur les derniers prix coupait à tort et n'est pas
    retenu ([résultat](../../experiments/risk_limits_v1/FINDINGS.md)).

# The state page as it stood on 2026-12-31

Moved here word for word on 2026-12-31, when `docs/STATUS.md` was cut to one screen (owner: "beaucoup trop de choses en désordre"); only the paths of the links and the level of the titles changed.

> **Si les sessions de Claude s'arrêtent :** ce qui continue seul, le calendrier et comment lire : [PASSATION.fr.md](../guides/PASSATION.fr.md). Les verdicts de décembre en français : [LISEZMOI](../reviews/december_reads/LISEZMOI.md).

**Rewritten in place, never appended. Last rewrite: 2026-12-31 by Claude, for "En bref" and the dates; sections 1, 2, 4 and 5 are of 2026-11-18 to 11-23.**
- If this date is more than two weeks old, trust `registry/rounds.csv` and `python scripts/lane_census.py` over this
  page.
- Why this page exists: [reviews/stepback_20261116.md](../reviews/stepback_20261116.md). The plan it follows:
  [reviews/plan_20261117.md](../reviews/plan_20261117.md).
- The owner's reading guide: [START_HERE.fr.md](../guides/START_HERE.fr.md). Every experiment, by family, in French:
  [CARTE.fr.md](../guides/CARTE.fr.md).

### En bref (pour le propriétaire)
- **Où on en est (23-12-2026).**
  - **Argent réel : 100 % cash,** jusqu'à ce que l'accès aux contrats Kraken soit vérifié ([allocateur](../reviews/allocator_v4_20261223.md)).
  - **Le meilleur livre sur papier : le carry Kraken + Hyperliquid.** Trente jours réussis (R510 : 3,97 pb par jour, 3,38 avec le coût de sortie). Attendu maintenant : 1,33 pb par jour (erreur 0,86), parce que ce gain fond peut-être avec les mois ; soit 23 € par an de plus que les livrets sur 2 000 €, après impôt, et 317 € de perte une année sur cent. La lecture qui compte est R509 à 90 jours, vers le 17-02-2027.
  - **Sans plateforme de trading :** primes de bienvenue, fonds d'actions du monde dans un PEA, concours de prévision pour robots ([fiches F, G et H](../STRATEGY_BOOK.md)).
  - **Pour chaque décision, la meilleure règle mesurée :** [le livre des règles](../methods/decision_rules.md). Les questions ouvertes : [le registre](../reviews/open_questions.md).
  - **Les entrées d'avant le 22-12** sont dans [l'archive](status_entries_202612.md).
- **31-12-2026 : « tu recherches mal, avec des mots par défaut ». Vrai sur le fond.** Pas de mise.
  - **Compté :** 1 573 recherches web dans cette session, aucune dans les mots de ceux qui tradent. Deux lecteurs envoyés chez eux (Japon, Chine, Russie) : seize récits de vrais échanges, et une piste rouverte. [Lieux, mots, récits](../METHOD_LIBRARY.md) ; règle 21 de `CLAUDE.md` ; leçon L189.
  - **La page du compte est figée : [R1444](../../experiments/account_v1/PREREG.md).** Les ordres du week-end seuls, lignes au levier 8, pire week-end imaginé 7,5 %. Regards à partir du 8 juin (après R1425) et du 1er octobre 2027. Les ordres réservés aux gens restent dehors : à pertes égales, ils baissent la chance d'une preuve (14 sur 100 contre 20, et non 14 contre 10 comme écrit la veille).
  - **Piste rouverte, essayée et refermée la même nuit : suivre les gros ordres annoncés sur Hyperliquid** ([dossier](../methods/announced_orders.md)). D'octobre 2025 à juin 2026, la règle aurait gagné 28 dollars par jour sur 2 000 ; lue une fois sur juillet à septembre, elle perd ([R1445](../../experiments/announced_v1/FINDINGS.md)). Relue sur les quatre plus grosses monnaies seules, d'octobre à décembre : plus rien non plus ([R1446](../../experiments/announced_big/FINDINGS.md)). Le gain fondait déjà : 14, 8, 4, 4 dollars par jour, trimestre après trimestre. Leçon L190.
  - **« Le faire plus vite ? » Deux raccourcis essayés la même nuit, aucun ne tient :** un vieil historique de week-ends (jetons d'actions de FTX, 2020 à 2022), payant à l'heure ; miser tout petit dès la première réussite, pas prouvé meilleur que d'attendre ([calcul](../../experiments/account_v1/results/early.txt)). 
  - **R1447, lu le 31 décembre : les ordres en attente du week-end étaient encore payés en novembre.** Une copie gratuite de tous les échanges de trade.xyz, avec les deux comptes, répond tout de suite à ce que l'on attendait pour juin : 244 de nos 265 ordres passés auraient été servis (+175 pb par fermeture au lieu de +196). Trois week-ends jamais lus : +133 pb par ordre servi après frais, deux sur trois au-dessus de zéro. Personne à éviter parmi les preneurs (TAKER1). Aucune mise : R1425 et R1444 décident en juin ([page](../../experiments/far_still_v1/FINDINGS.md)).
  - **« Un mini calepin » et « le compute de GitHub à donf » (12 h 15).** Le [calepin](../CALEPIN.md) tient sur une page : huit méthodes, leurs mois, leur état par une règle, leurs chances ; le README tient sur un écran, l'ancien index est dans [docs/README.md](../README.md). Règle 28 de `CLAUDE.md`.
  - **R1448 : tous les échanges de Hyperliquid sur dix mois, lus par les machines de GitHub** ([page](../../experiments/whole_tape_v1/FINDINGS.md)). Attendre à 8 % du prix de l'heure d'avant est payé dans les deux moitiés ; suivre la poussée, pas vu ; aucune des 37 façons de trader des petits comptes ne passe.
  - **R1449 : un robot que 2 000 € peuvent tenir** ([page](../../experiments/catch_push_v1/FINDINGS.md)). Dès qu'une monnaie a bougé de 3 %, un ordre à 8 %, sortie quatre heures après. 4,02 € par jour sur la période qui a choisi la règle ; +2,56 sur 82 jours jamais ouverts (t 0,96, rien sans les cinq meilleurs jours, pire jour −167). « On continue » : second regard après le 31 mars 2027, 27 chances sur 100. Aucune mise.
  - Identifiants libres : R1450, M670, F1232, L193.
- **30-12-2026, dans la nuit : un compte entier, plus une stratégie à la fois.** Le propriétaire demande une méthode qui tienne malgré les mois rouges, et que je la trouve moi-même. Pas de mise.
  - **Décidé :** [le compte que je ferais tourner](../STRATEGY_BOOK.md), jugé en bloc. Une pièce sort quand sa raison disparaît, à sa perte limite ou par sa propre page, jamais après un mois rouge.
  - **Fait le 31 :** la page est figée, avec une seule pièce (ci-dessus).
  - **Lu dehors :** les vrais comptes de Robert Carver, qui gagne vraiment avec un petit compte, et qui prend les ordres en attente (questions TAKER1 et REVFR1 du [registre](../reviews/open_questions.md)).
- **30-12-2026 (soir), « la confiance se construit sur plusieurs bases » et « tu adhères à toutes mes idées ».** Pas de mise.
  - **Plusieurs bases (R1443, [résultat](../../experiments/bases_v1/FINDINGS.md)) : indécis trois fois.** Une stratégie publiée sans base solide gagne encore 60 fois sur 100, avec trois bases 84 ; mais choisir sur la somme n'est pas prouvé meilleur que choisir sur le seul passé de la règle, et sur nos 99 tests le compte n'annonce pas clairement le résultat.
  - **Ma proposition ([dossier](../methods/calendar_weekend.md), partie 4) :** déplacer notre meilleure piste, les ordres du week-end, sur OKX Europe, qui a une licence. Première étape sans argent : le propriétaire ouvre le compte et regarde si les contrats d'actions lui sont proposés. Sur 78 ordres que trade.xyz aurait servis, 60 tombent dans des heures où OKX échangeait 3 000 dollars ou plus ; si son prix a atteint l'ordre, on ne le sait pas. Pas de mise : la règle d'argent dit non sur les week-ends jamais vus, et la lecture du 8 juin n'a que 4 chances sur 100 de la faire dire oui ce jour-là.
  - **La France a changé sa règle le 19 novembre** sur les contrats sans échéance ([page d'accès](../reviews/venue_access_fr_20261110.md)) : trade.xyz, Lighter, Paradex et Hyperliquid peuvent se fermer aux Français ; OKX Europe et Kraken ont une licence.
- **30-12-2026, « toutes les connaître, chacune avec sa contraire » : la carte est refaite et le choix de la deuxième stratégie est testé (R1442, [résultat](../../experiments/companion_v1/FINDINGS.md)). Pas de mise.**
  - **La carte :** [34 familles](../EDGE_MAP.md), avec qui paie, quand elle gagne, quand elle perd, laquelle gagne alors. `python scripts/edge_map.py --ask mots` répond tout de suite sur 1 680 fiches.
  - **Le test (actions hors d'Amérique, 1988 à 2018, sans frais) :** régularité par an de 0,42 pour une stratégie seule, 0,62 avec la plus opposée, 0,76 avec la meilleure paire, 1,28 avec toutes. Il vaut mieux une deuxième qui gagne qu'une simple contraire, et toutes valent mieux que deux.
  - **Nos pistes, sur des jours déjà vus jusqu'au 9 novembre :** ordres du week-end et ordres réservés aux gens sur le même compte, 1,84 à 5,24 dollars par jour selon ce que l'on retranche, pire semaine −66 à −90. Les ordres du week-end ont deux contraires (tendance lente, volatilité du week-end) ; pour l'autre je n'en ai pas trouvé.
  - **Paradex :** le propriétaire permet de lire et de calculer sans garder de copie. R1440 suit son cours, premier regard le 16 février.
- **29-12-2026 (soir), la règle réparée sur six autres monnaies (R1441, [résultat](../../experiments/people_coins_v1/FINDINGS.md)) : oui par sa page, mais le gain s'éteint. Pas de mise.** 3,28 dollars par jour sur 2 000 en moyenne (t 4,6) : 195 en octobre, 85 en novembre, 8 en décembre. Le critique attend environ 0,50 par jour en janvier.
  - **Accès lu à la source :** Hyperliquid ne nomme pas la France parmi les exclus ; trade.xyz non plus, mais il exclut aussi tout pays où il lui faudrait une licence qu'il n'a pas. Ce point reste ouvert avant toute mise sur les contrats d'actions du week-end ([page d'accès](../reviews/venue_access_fr_20261110.md)).
  - **Derive, piste fermée le jour même :** des comptes fermés de force y sont vendus au rabais à qui les prend, mais leurs conditions interdisent de copier leurs données par programme. Les copies faites avant de lire cette page ont été supprimées.
  - **Septième bilan de ma méthode :** [ici](../reviews/self_review_20261229.md). Un gain vu une première fois garde environ un dixième de sa taille sur des jours neufs.
- **29-12-2026 (après-midi), « une règle qui répare les pertes de ta propre méthode » : une réparation tient sur des jours jamais ouverts (R1439, [résultat](../../experiments/people_patient_v1/FINDINGS.md), [fiche N](../STRATEGY_BOOK.md)). Pas de mise.** L'ordre que seuls les gens peuvent prendre, sur Paradex : au lieu de revendre en vitesse, se protéger aussitôt sur Lighter puis sortir par un second ordre qui attend. Environ 1,90 € par jour sur 2 000 € sur 121 jours neufs (critique : 0,50 à 2). Le gain tient tant que notre prix a moins d'une demi-seconde (environ 2,65 € par jour à 0,3 seconde fixe, vu après coup sur les mêmes jours) ; à une seconde il n'y a plus rien.
  - **Essayé avant, pas vu :** s'absenter du côté où le marché court (R1438, −6,55 dollars par jour, surtout le krach du 10 octobre 2025).
  - **La même réparation ailleurs :** chez Kraken elle enlève plus de la moitié du gain (ce qui paie, c'est le retour du prix après la vente forcée) ; sur les ordres du week-end, un contrat d'indice ne change rien. Le tableau complet : [quand chaque règle perd](../methods/decision_rules.md).
  - **Risque à suivre :** Paradex se vide, cent fois moins d'échanges de gens qu'il y a un an.
  - **Suite figée ([R1440](../../experiments/people_patient_fwd/PREREG.md)) :** 90 jours qui n'existent pas encore, prix vieux de 0,3 seconde exactement, couverture aux prix relevés de Lighter. Regards le 16 février et le 2 avril. Chance écrite de réussite : 30 %. Aucune autre plateforme n'ouvre ce genre d'ordre à un compte ordinaire (29 décembre). Le trajet Binance → nous → Paradex, chronométré, prend 0,14 à 0,16 seconde ; reste inconnu le temps passé dans Paradex.
  - **Comment :** répétition de janvier à fin mars 2027, les meilleurs prix de Lighter sont relevés chaque seconde depuis aujourd'hui.
- **30-12-2026, nuit : le propriétaire ne veut pas ouvrir d'autre compte.** Les pistes jouables sur Kraken seul passent devant. La meilleure, les positions fermées de force, dépend du nombre de comptes qui cassent : 77 grosses positions en dix mois, puis 172 en cinq mois. Au rythme de l'hiver dernier elle ne vaut pas plus que le cash, à celui de décembre environ 2,80 $ par jour (estimation, pas un gain ; [compte](../../experiments/assignee_v1/FINDINGS.md)). Lecture toujours le 2 avril.
- **29-12-2026, du nouveau : volontaire chez Kraken pour recevoir les positions fermées de force (R1434, [résultat](../../experiments/assignee_v1/FINDINGS.md), [fiche M](../STRATEGY_BOOK.md)) : oui, de justesse. Pas de mise.** Environ 3 € par jour sur 2 000 € sur l'automne refait (fourchette du critique : 0 à 3, au milieu 1). Un gain sans lien avec le week-end, payé par le compte vidé et la réserve de Kraken. Il manque : savoir si un compte français y a droit, et un robot rapide.
  - **Suite figée ([R1435](../../experiments/assignee_fwd/PREREG.md)) :** Bitcoin et Ether seuls, un rabais choisi chaque lundi d'après les quatre semaines d'avant, lue une fois le 2 avril 2027 sur 92 jours qui n'existent pas encore. Chance écrite de réussite : 24 %. Sur les jours déjà vus elle gagne un peu moins que le rabais fixe (2,2 contre 2,7 dollars par jour), mais supporte mieux les mauvaises ventes.
  - **Abandonné :** un rabais qui monte avec la ruée. Rien de connu avant un lot n'annonce une mauvaise revente. Sur les 80 pires heures de l'année d'avant, aucun gain mesurable, et un seul jour décide.
- **29-12-2026 (matin), des ordres que seuls les gens peuvent prendre (Paradex, R1436 et R1437 lus, [résultat](../../experiments/people_only_v1/FINDINGS.md)) : non. Pas de mise.** Sur septembre, la règle montrait 9 dollars par jour ; sur octobre à décembre, jamais lus, elle perd un peu (−0,93 ; −0,24 selon les mots exacts de la page). Seul, l'ordre très loin du prix n'est servi que dix fois en cinq mois, pour 0,30 dollar par jour ([suite](../../experiments/people_far_v1/FINDINGS.md)).
  - **La protection des ordres qui attendent chez Kraken ([résultat](../../experiments/maker_shield_v1/FINDINGS.md)) :** fermée. L'ordre moyen garde moins que ses frais ; un robot lent perd, même sur les contrats où les autres gagnent.
- **28-12-2026, laisser des ordres attendre pendant que New York est fermé (R1422, R1423, R1424 lus ; [fiche B8](../STRATEGY_BOOK.md)) : le plus fort gain mesuré ici sur des dates que la règle n'avait pas vues. Pas de mise.**
  - **La règle :** tout le week-end, un achat 2 % sous le prix juste, une vente 2 % au-dessus ; tout fermé lundi avant 4 h (heure universelle).
  - **Trois lectures uniques, trois fois oui :** trade.xyz sur 26 week-ends jamais vus par la règle (+1,7 % du capital par week-end après frais), Lighter sur les mêmes (+1,2 %), sept week-ends de jours fériés jamais lus (+1,8 %).
  - **Ce qui n'est pas prouvé :** que nos ordres seraient servis à leur place dans la file, et que le gain survive à Bruce ATS (actions cotées le week-end depuis le 11 décembre).
  - **La suite ([R1425](../../experiments/resting_fwd/PREREG.md)) :** la même idée avec un seul achat et une seule vente à la fois, lue une fois le 8 juin 2027 sur 23 fermetures à venir. Chance écrite : 43 % (le critique dit 38 %).
- **28-12-2026 (soir), les mêmes ordres en attente ailleurs : non en Asie, indécis sur Kraken. Pas de mise.**
  - **Actions d'Asie, la nuit (R1426, [résultat](../../experiments/resting_asia_v1/FINDINGS.md)) : non.** −0,69 € par jour pour 2 000 € sur 41 nuits jamais vues ; l'été qui avait servi à choisir en montrait +8,2.
  - **Actions sur Kraken, le week-end (R1427, [résultat](../../experiments/resting_kraken_v1/FINDINGS.md)) : ni oui ni non.** +0,29 € par jour (cash 0,24 €) sur 33 week-ends, avec les vraies transactions et le vrai carnet. Un seul week-end fait 59 % du total. Trois ordres sur quatre vus « servis » sur un graphique l'auraient vraiment été pour 1 000 $.
  - **La suite :** la règle de R1425 sur OKX Europe, plateforme ouverte aux Français, lue une fois en juin 2027 ([R1429](../../experiments/resting_okx_fwd/PREREG.md)).
- **28-12-2026 (nuit), vendre le week-end des jetons d'actions que personne ne peut fabriquer avant lundi (R1431, [résultat](../../experiments/token_premium_v1/FINDINGS.md)) : non.** Aucune vente possible sur huit week-ends jamais regardés ; un seul week-end, fin août, avait fait croire à l'idée. Pas de suivi.
- **28-12-2026 (nuit), ce que gardent les petits comptes que Lighter paie pour laisser des ordres en attente (R1432, [résultat](../../experiments/prize_quoters_v1/FINDINGS.md)) : ni oui ni non. Pas de mise.** Douze semaines, 117 adresses, toutes suivies même après leur départ. Deux sur trois gagnent, mais cinq adresses font presque tout le gain du groupe, et la prime du compte du milieu vaut six centimes par jour pour 2 000 €. La page avait écrit « ça paie » ; elle oubliait l'argent gardé ailleurs sur la plateforme. La suite en janvier, sur les ordres vraiment servis relevés depuis le 28 décembre.
- **29-12-2026 (nuit), un ordre qu'une bougie dit servi l'a-t-il vraiment été ? Pas toujours, et ceux qui ne l'ont pas été semblaient gagner le plus** ([mesure](../methods/calendar_weekend.md)). Chez Kraken : 29 ordres sur 107 sur de petites monnaies. L'idée testée (attendre loin du prix, un gros ordre vide le carnet) est arrêtée : environ un dollar par jour pour 2 000 sur les deux semaines qui l'avaient choisie, rien sans les cinq meilleures monnaies. Notre meilleure piste (R1425) porte maintenant cette épreuve sur sa fiche. **Erreur de Claude :** quatre monnaies réservées ont été lues sur deux semaines ([registre](../GATES_ADDENDA.md)).
- **29-12-2026 (nuit), Lighter : que vaut un ordre servi cinq minutes plus tard, pour tous les petits qui en laissent ?** Page figée le 30 décembre ([R1433](../../experiments/lighter_quoters_v1/PREREG.md)), une lecture à partir du 19 janvier, 15 % de chances.
- **28-12-2026, le contrat de volatilité d'Hyperliquid (`mkts:BVIV`) a été fermé par sa plateforme vers 5 h 30 (heure universelle).** Sans annonce trouvée ; il l'aurait déjà été une fois, puis rouvert. R596 (son coût réel, lecture le 25 janvier) s'arrête là s'il ne rouvre pas ([note](../../experiments/vol_cost_v1/DEVIATIONS.md)). R597 (l'achat du week-end) n'est pas touché : il suit le contrat de Bitfinex. Leçon pour toute fiche : une plateforme peut fermer un contrat et solder les positions à son propre prix.
- **28-12-2026, notre formule « moins d'argent sur les contrats très échangés » (R1421, [résultat](../../experiments/busy_weekend_v1/FINDINGS.md)) : n'aide pas.** Le nombre d'échanges ne dit pas si un écart est une nouvelle ou une poussée.
- **25-12-2026, dix actions que le test principal du week-end avait laissées de côté (R1419, [résultat](../../experiments/late_hours_v1/FINDINGS.md)) : le retour y est aussi, mais les frais en mangent les deux tiers et il n'a rien donné sur les cinq derniers week-ends.** Pas de mise.
  - **Jamais lues avant, mai à octobre 2026 :** +0,56 % par week-end avant frais, +0,20 % après (non établi). Presque tout vient des achats.
  - **Attention pour le pari principal :** la règle testée a presque tout perdu de son gain depuis la mi-septembre : +0,02 % par week-end après frais sur huit week-ends, contre +0,29 % de mai à début septembre. Huit week-ends, c'est trop peu pour dire si c'est une pause ou la fin ([par mois](../../experiments/late_hours_v1/results/by_month.txt)).
- **25-12-2026, le même pari du week-end sans les contrats liés à l'Asie (R1420, [page](../../experiments/home_shut_fwd/PREREG.md)) : figé, lu le jour où R1416 donne son dernier mot.** Séoul, Tokyo, Taipei et Hong Kong ouvrent pendant que le pari est tenu : ce que ces dix contrats font alors est une nouvelle, pas un retour.
  - **Sur les semaines déjà vues :** le même gain, un quart de secousses en moins (pire week-end −28 au lieu de −44 par 2 000). Ça n'explique pas l'essoufflement depuis septembre.
  - **Chance écrite de réussite :** 30 % ; que lui seul réussisse, 5 %.
- **25-12-2026, les quatre paris du dimanche sur un seul compte de 2 000 € ([fiche B](../STRATEGY_BOOK.md)) :** environ 1,8 € par jour (erreur 0,7) sur les semaines passées de leurs lectures uniques, 1,3 en ne gardant pour les actions que les week-ends vraiment jamais lus. Rien n'est encore prouvé vers l'avant.
- **25-12-2026, le cuivre seul, le week-end (R1417 lu, [résultat](../../experiments/copper_weekend_v1/FINDINGS.md) ; R1418 figé, [page](../../experiments/copper_weekend_fwd/PREREG.md)) : indécis, test sur les vrais carnets en cours.** Pas de mise avant.
  - **La règle :** le dimanche à 16:00 (New York), vendre le contrat s'il a monté de 0,2 % ou plus depuis vendredi, l'acheter s'il a baissé ; sortir à 20:00.
  - **Semaines déjà vues :** 21 paris gagnés sur 23, 1,27 par jour sur 2 000 dollars (cash 0,24). C'était le meilleur de 14 contrats, donc un chiffre flatteur.
  - **Semaines jamais lues :** 7 sur 11, 1,04 par jour avec une erreur aussi grande. Deux paris font tout le gain.
  - **Réponse :** vers mars 2027 (12 paris, déjà 5 enregistrés), sinon fin juin. Chance écrite : 38 %.
- **25-12-2026, le test principal du week-end repart du 11 décembre (R1416, [page](../../experiments/xyzbal_fwd2/PREREG.md)) :** la plateforme a changé ce jour-là les heures de 7 des 76 contrats, et la règle écrite de R530 demandait dans ce cas de recommencer. Un seul week-end perdu, aucun résultat ouvert.
  - **Réponses possibles :** 23 avril (arrêt), 4 juin, 27 août 2027. Chance écrite de réussite : 33 %.
  - **Le danger nouveau :** depuis le 11 décembre une bourse privée (Bruce ATS) cote les actions américaines tout le week-end ; Robinhood veut l'ouvrir à ses clients en janvier. Une garde lit à part les week-ends d'après cette ouverture : sans gain sur ceux-là, pas de mise.
  - **Le précédent ne dit pas que ça tue le pari :** l'or et l'argent ont un marché ouvert le week-end depuis cet été, et le retour n'y a pas disparu (16 paris seulement, donc rien de sûr).
- **25-12-2026, « aller sur celle qui a le meilleur mois, mais quand ? » (ta question ; [livre des règles](../methods/decision_rules.md), ligne 8) : lentement entre paris qui se ressemblent, jamais entre paris différents.** Premiers calculs sur des mois déjà vus.
  - **Entre douze paires payées par la même chose :** aller vers la meilleure des trois derniers mois, si son avance dépasse le coût du changement : 0,59 € par jour sur 2 000 €, contre 0,39 à parts égales (cash 0,24). Courir après la meilleure semaine : 0,21. Cinq ans ne contiennent que 14 changements : un test sur papier mettrait des années à trancher, donc pas de test figé ([calcul](../../experiments/gap_breadth_v1/results/rotation_power.txt)).
  - **Entre quatre paris différents** (carry, week-end, tendance, volatilité) : garder les quatre fait mieux que tout mettre sur le dernier gagnant, à secousses égales.
- **25-12-2026, le pari du week-end : miser plus là où l'écart est plus grand (R1415, [page](../../experiments/weekend_size_fwd/PREREG.md)) : repris dans R1416, lu avec lui** (23 avril, 4 juin, 27 août 2027). Pas de mise avant.
  - **Ce qu'on a vu sur 40 week-ends :** les grands écarts (plus de 1,5 %) rendent trois fois plus que les petits. Sur un compte de 2 000 € : 2,42 € par jour contre 2,04 à parts égales, avant de retirer ce que la chance a ajouté. Chance écrite que ce soit confirmé : 42 %.
  - **Kraken ne convient pas à ce pari pour l'instant ([mesure](../../experiments/xyzwinter_v1/results/kraken_cost.txt)) :** 0,26 % aller et retour depuis août, 0,71 % avant. Ce qui resterait ne se distingue pas de zéro. Les prix de Kraken eux-mêmes n'ont pas été testés.
- **25-12-2026, le droit que personne ne peut revendre, reçu avec un rachat d'entreprise (R1413, [résultat](../../experiments/cvr_price_v1/FINDINGS.md)) : payant sur 23 rachats passés, fragile.** Pas de mise.
  - **La règle :** acheter l'action de la société rachetée le dernier jour, être remboursé quelques jours après, garder le droit à un supplément si le médicament réussit.
  - **Ce qu'on a vu :** le droit coûtait 21 centimes par dollar promis et en a rendu 33 ; +2,4 % de la mise par rachat, la moitié des rachats à moins de 0,7 %. Trois rachats font les deux tiers du gain.
  - **Pourquoi ce n'est pas encore une réponse :** la liste vient d'un seul gérant et il y manque peut-être quatorze droits qui n'ont rien payé. La suite (la même règle sur une liste tirée du moteur de la SEC) est en pause : l'argent resterait bloqué environ deux ans. Pas de chiffre par jour.
- **25-12-2026, vendre une monnaie avant un gros déblocage de jetons (R1412, [page](../../experiments/unlock_large_v1/PREREG.md)) : figé, lu au 20e puis au 45e gros cas.** Pas de mise avant.
  - **Ce que ça vaudrait, sur 2 000 € :** 0,58 € par jour si la moitié du gain déjà vu est vraie (cash 0,24 €). Un cas bouge de 49 € ; le pire des cas vus aurait perdu 147 €.
  - **Pourquoi la rouvrir :** la vente sur tous les déblocages a échoué sur 57 cas réservés ; celle des gros, comparés au volume, n'avait jamais été jugée seule. Trois gros cas depuis le 3 novembre, environ 25 annoncés pour 2027. Chance écrite : 20 %.
  - **Un nouveau relevé :** le calendrier des déblocages, une copie par jour, pour ne jamais utiliser une date écrite après coup.
- **25-12-2026, les trois petits livres du week-end lus ensemble (R1411, [page](../../experiments/weekend_pool_v1/PREREG.md)) : figé, à lire après R1416, vers le 8 juin et le 31 août 2027.** Pas de mise avant.
  - **La question :** actions contre leur médiane, contrats presque jumeaux et fonds à levier contre leur action, un tiers chacun : la somme paie-t-elle ?
  - **Ce que ça vaudrait, sur 2 000 € :** 0,74 € par jour si la moitié des tailles récentes est vraie (cash 0,24 €). Chance écrite d'une réussite : 27 %.
  - **Le même jour, laissées par le calcul, sans test :** la vente des monnaies mises sous surveillance par Binance, la règle horaire qui connaît ses frais, deux contrats sur la même action, la tendance lente (mesurée sur une source plus large que la nôtre) . La vente avant un gros déblocage de jetons, elle, est rouverte (R1412, au-dessus).
- **25-12-2026, la clôture de Séoul poussée par les fonds à levier (R1410, [résultat](../../experiments/letf_close_v1/FINDINGS.md)) : disparu.** Pas de mise.
  - **Par jour, sur 2 000 € :** 14,19 € en juin et juillet (déjà vus), **−2,51 €** du 4 août au 9 novembre (jamais regardés pour cette question ; cash 0,24 €).
  - **Ce qu'on sait :** les gérants des fonds ont changé leur règle le 3 août ; la cause n'est pas prouvée (tout a changé en même temps). À guetter : le prochain pays qui ouvre ce genre de fonds (LETFWATCH1).
- **25-12-2026, le portage à trente jours (R527-30, [résultat](../../experiments/gap_combo3_fast/FINDINGS.md)) : réussi selon la règle écrite d'avance, et pas une mise de plus.**
  - **Par jour, sur 2 000 € :** les trois livres ensemble 0,26 €, comme le cash (0,24 €) ; Kraken + Hyperliquid seul 0,69 € en moyenne, 0,17 € sur les dix derniers jours.
  - **Fragile :** avec l'ouverture de Kraken comptée le premier jour, la règle ne passe plus. Les paiements ont fondu de 5,0 à 1,3 pb par jour de capital ; le plancher écrit dans les formules des deux plateformes est de 1,5.
  - **La suite :** R509 à 90 jours, vers le 17 février 2027.
- **25-12-2026 (matin), le contrat Samsung vendu sur Kraken et acheté sur trade.xyz, pour le paiement (R1409, [résultat](../../experiments/kraken_samsung_v1/FINDINGS.md)) : indécis, et le gain fondait. Pas de mise.**
  - **Par jour, sur 2 000 € :** 0,62 € du 1er octobre au 10 novembre 2026, jours jamais regardés ; cash 0,24 €. Tout vient d'octobre ; début novembre, l'écart était retombé à zéro. Pire semaine −12 €.
  - **La suite :** la même règle sur toutes les actions cotées des deux côtés, d'un coup (KGAP1).
- **25-12-2026 (matin), le week-end d'un fonds à levier contre son action (R1407, [résultat](../../experiments/fund_weekend_v1/FINDINGS.md), [fiche B6](../STRATEGY_BOOK.md)) : gagnant sur des week-ends jamais regardés, mais petit, et sur une plateforme fermée aux Français. Pas de mise.**
  - **Par jour, sur 2 000 € :** 0,35 € avec 2 000 € de positions en tout, 0,53 € avec 4 000 € ; environ moitié moins depuis août ; cash 0,24 €. 19 week-ends gagnés sur 22, pire −1,4 €.
  - **La suite :** la même règle aux vrais prix relevés sur deux plateformes ouvertes aux Français, trade.xyz et Lighter (R1408) : lectures le 9 février, le 11 mai et le 10 août 2027. Chance écrite : 0,25.
- **25-12-2026 (matin), deux horloges : parier la nuit que les actions coréennes rattrapent le fonds Corée coté à New York (R1405, [résultat](../../experiments/two_clocks_v1/FINDINGS.md), [fiche B5](../STRATEGY_BOOK.md)) : gagnant sur les nuits déjà vues, pas sur les nuits neuves. Pas de mise.**
  - **Par jour, sur 2 000 € :** 1,98 € de juin à septembre 2026 ; **−0,27 € sur les 13 nuits neuves d'octobre et novembre** (R1406, [résultat](../../experiments/two_clocks_fwd/FINDINGS.md)) ; cash 0,24 €. Pire nuit −20 €.
  - **La suite :** même règle aux vrais prix relevés chaque heure depuis le 17 novembre ; lectures le 9 février et le 11 mai 2027.
- **25-12-2026 (nuit), deux marchés presque jumeaux le week-end (R1402, [résultat](../../experiments/twin_weekend_v1/FINDINGS.md), [fiche B4](../STRATEGY_BOOK.md)) : indécis. Pas de mise.** Acheter celui qui a pris du retard, vendre celui qui a pris de l'avance, le dimanche soir, avant la réouverture.
  - **Par jour, sur 2 000 € :** 0,54 € (erreur 0,80) sur 26 week-ends jamais lus, avec des positions de 10 000 € ; cash 0,24 €. Pire week-end −95 €. Or contre argent a perdu, le pétrole a gagné, le reste est trop court.
  - **La suite :** quatre paires, aux vrais prix enregistrés chaque heure (R1404) : lectures le 9 février, le 11 mai et le 10 août 2027.
  - **Le même soir :** euro et yen un par un (R1401, [résultat](../../experiments/fx_weekend_v1/FINDINGS.md)) : 0,10 € par jour, sous le cash. Tickets d'une entreprise de défis sur Hyperliquid (Propr) : laissés, ils ne valent leur prix que si tout le gain passé se répète ([fiche](PROP_FIRMS.md)).
- **25-12-2026, le retour du week-end sur les contrats d'actions (R1400, [résultat](../../experiments/xyzwinter_v1/FINDINGS.md), [fiche B3](../STRATEGY_BOOK.md)) : il existait déjà l'hiver dernier, mais fragile. Pas de mise.**
  - **Par jour, sur 2 000 € :** 1,87 € de mai à septembre 2026 (les semaines qui ont servi à choisir la règle), 0,82 € l'hiver dernier (seize week-ends lus une fois), pire week-end −39 €. À attendre : environ la moitié du premier chiffre.
  - **Pourquoi fragile :** l'hiver, le gain disparaît quand le choix est fait quatre heures plus tôt.
  - **Lecture qui décide :** R1416 (la suite de R530), sur papier depuis le week-end du 11 décembre, premier mot après son 15e week-end (23 avril 2027), puis au 20e (4 juin) et au 30e (27 août). Prévision écrite : 0,33.
- **25-12-2026, quatre petits livres tenus ensemble sur le même argent (POOL4, R599, [protocole](../../experiments/four_books_v1/PREREG.md), [fiche K](../STRATEGY_BOOK.md)) : figé, pas de mise.** Portage, achat de la volatilité le week-end, tendance lente, vente d'assurance : leurs semaines n'ont presque pas de lien.
  - **Sur des semaines déjà lues, donc trop belles :** 1,59 € par jour pour 2 000 € depuis avril 2024 aux coûts d'aujourd'hui, 0,72 € avec des coûts ordinaires ; cash 0,24 €. Pire mois −60 € et −90 €. La vente d'assurance n'y sert que couverte sur une plateforme sans frais.
  - **Deux pistes laissées le même soir :** options d'un jour (la formule de durée dit qu'une semaine est presque la meilleure durée) et contrats oui/non de Hyperliquid (carnets trop larges).
  - **Lectures sur des semaines neuves :** 5 juillet 2027 et 5 avril 2028. À vérifier avant toute mise : la garantie demandée par chaque plateforme.
- **24-12-2026 (nuit), « il y a pas mieux que 3 € par jour, sans la chance ? » : rien de régulier n'arrive à 3 € sur 2 000 €. Pas de mise.**
  - **Deux contrats sur l'or dans un seul compte (ONEACCT1, R598, [résultat](../../experiments/one_account_v1/FINDINGS.md)) : non.** −0,25 € par jour pour 2 000 €, de janvier à septembre 2026. La marge commune a tenu, mais le loyer écrit dans la formule n'est pas le loyer payé. Six actions seront lues à partir du 5 avril 2027, l'or une seconde fois à partir du 20 janvier.
  - **Le portage sur quatre plateformes, au vrai coût d'un petit compte ([dossier, barreau v](../methods/carry.md)) :** 0,69 € par jour pour 2 000 € de 2021 à septembre 2026, 0,55 € en 2026, sur des données déjà vues. Trois de ces plateformes refusent les résidents français. Lecture sur des jours neufs (Binance + Gate, R390) : 2 février 2027.
- **24-12-2026 (nuit), suite de la semaine de la volatilité (VOLWEEK3, R597, [protocole](../../experiments/vol_weekend_v1/PREREG.md)) : la moitié « acheter le samedi, vendre le lundi », seule, est figée pour être lue sur des semaines jamais ouvertes. Pas de mise.**
  - **Sur les semaines déjà lues :** +2,60 € par jour pour 2 000 € (91 pb par semaine, t 2,41) contre +3,51 € pour la semaine entière, avec deux passages au lieu de quatre, pire semaine −158 € au lieu de −416 €, et des gros gains plus grands que les grosses pertes. Ce n'est qu'une description : la moitié a été choisie après la lecture, une semaine fait un cinquième du total, et les 26 dernières semaines ne paient plus les frais (−18 pb).
  - **Lectures :** 5 juillet 2027, puis 3 avril 2028. **Relevé automatique sur GitHub** des trois carnets, toutes les heures, depuis le 24-12 ; il écrit aussi R596.
  - **Le retour au calme de la volatilité n'ajoute rien** (indice de 2022 à 2024, après frais). **Des contrats du même genre** ont été cherchés : loyers de puces d'IA (carnet vide, volume fabriqué), prix des maisons (plateforme morte) : [registre, RECIPE1](../reviews/open_questions.md).
- **24-12-2026 (nuit), la semaine de la volatilité (VOLWEEK1, R595, [résultat](../../experiments/vol_week_v1/FINDINGS.md)) : le gain existe avant frais, il est indécis après. Pas de mise.** L'indice de volatilité à 30 jours baisse du jeudi au samedi et remonte du samedi au lundi, chaque année depuis 2021. Deux contrats de Bitfinex laissent cette semaine dans leur prix : vendre le jeudi, acheter le samedi, sortir le lundi ;
  129 semaines jamais ouvertes, lu une fois, relu par un critique, refait par un second programme.
  - **Pour 2 000 € de contrats : +3,51 € par jour après frais (t 1,99 pour une barre à 2),** +1,29 € en 2026, −2,77 € avec des frais doublés ; pire semaine −416 €. Avant frais le gain est net (t 5,56). Cash : 0,24 €. En une journée l'indice peut monter de 68 % : jamais plus d'une fois la mise.
  - **Le frein est le coût :** traverser le carnet mange les deux tiers du gain, et presque personne n'échange sur Bitfinex. **En cours (VOLWEEK2, R596, [protocole](../../experiments/vol_cost_v1/PREREG.md)) :** ce que coûte vraiment un achat ou une vente de 1 000 $ sur le contrat d'Hyperliquid, plus actif, en traversant ou en attendant. Le carnet est relevé à chaque cycle, rien n'est regardé avant le 25 janvier puis le 5 avril 2027. Il faut 0,35 % ou moins par passage pour continuer.
  - **Pourquoi cette semaine existe (formule vérifiée) :** un indice à 30 jours perd le jour présent et gagne celui de dans 30 jours, soit deux jours de semaine plus loin. L'effet diminue comme 1/durée : le lundi, +6,05 % pour l'indice américain à 9 jours, +1,62 % à 30 jours, +0,15 % à 180 jours. Couvrir le risque avec du Bitcoin n'aide presque pas.
  - **Être du côté payé par la pente de la volatilité (VOLPERP1, R594, [résultat](../../experiments/vol_slope_v1/FINDINGS.md)) : indécis,** +1,33 € par jour (t 0,61), rien depuis décembre 2024.
- **24-12-2026 (soir), vendre la volatilité (VOL1, R592, [résultat](../../experiments/vol_sale_v1/FINDINGS.md)) : le test passe, pas encore de mise.** Chaque vendredi, vendre une option d'une semaine sur Solana et une sur XRP, la moitié chacune, et se couvrir chaque heure au coût mesuré de Lighter ; options jamais lues avant, 94 semaines
  de décembre 2024 à septembre 2026, lu une fois, relu par un critique, refait par un second programme.
  - **Pour 2 000 € de monnaies couvertes : +1,64 € par jour après frais (t 2,97),** +0,96 € avec des frais doublés, +0,02 € depuis avril 2026 ; pire semaine −118 €. Cash : 0,24 €. La garantie à bloquer n'est pas comptée.
  - **XRP fait 88 % du gain.** Choisir les semaines avec une prévision de volatilité en enlève la moitié : le prix de l'option en sait déjà plus. **Ensuite :** l'essai sur papier (VOL2, R593) est figé : quatre monnaies, vendredis à partir du 2 octobre 2026, lectures le 5 juillet 2027 et le 5 avril 2028. L'option de protection achetée est abandonnée : elle coûte plus que tout le gain ; la perte est limitée par la taille.
  - **La règle des monnaies fortes (LEAD2, R591, [résultat](../../experiments/leaders_early_v1/FINDINGS.md)) n'est pas là non plus en 2017-2019 :** −11,7 pb par jour avant frais (t −0,57). Seul son essai sur papier décidera.
- **24-12-2026 (soir), changement de cap demandé par le propriétaire : programme dynamique, frais presque nuls (FEE1, R589, [résultat](../../experiments/zero_fee_book_v1/FINDINGS.md)) : indécis, pas de mise.** 21 petits signaux par minute sur cinq monnaies, réappris chaque jour, au coût mesuré de Lighter ; lu une fois, relu par un critique.
  - **Sur 2 000 € : +0,89 € par jour de 2024 à septembre 2026 (erreur 0,46), −0,13 € depuis juillet 2025.** Cash : 0,24 €. Des frais nuls ne suffisent pas : à cette vitesse, sur ces monnaies, le gain ne se voit plus.
  - **Ensuite (LEAD1, R590, [résultat](../../experiments/leaders_fresh_v1/FINDINGS.md)) :** la meilleure idée tuée par les frais (les trois monnaies les plus fortes du jour contre les trois plus faibles, de l'ouverture de New York à minuit UTC), lue une fois sur cent monnaies où elle n'avait jamais été essayée : **elle n'y est pas** (−2,40 € par jour au coût de Lighter, contre +12,50 € sur les 50 plus grosses où elle a été choisie). Prochaine lecture : la même règle sur 2017 à 2019.
- **24-12-2026 (après-midi), ventes publiques de jetons (SALE1, R588, [résultat](../../experiments/token_sales_v1/FINDINGS.md)) : pas de mise.** 168 ventes d'octobre 2024 à septembre 2026. Celles qui remboursent ont payé dans l'euphorie de fin 2024 (+32,4 % par vente, erreur 14,8, dont 62 % en deux ventes), plus rien depuis avril 2025 ; les ventes sans remboursement sont indécises, portées par un seul jeton.
- **24-12-2026 (après-midi), un écart fermé par une date (NEW1, R587, [résultat](../../experiments/new_shares_v1/FINDINGS.md)) : indécis, pas de mise.** À Varsovie, les actions d'une augmentation de capital sont cotées à part jusqu'à leur enregistrement, moins chères que l'action qu'elles deviennent. Achetées avec du cash ; 246 cas de 2002 à septembre 2026, lu une fois, relu par un critique, refait par un second programme (173 achats sur 173).
  - **Dès le premier écart de 3 % : +0,16 € par jour sur 2 000 € au-dessus de la bourse (erreur 0,10),** dont les deux tiers en trois achats ; depuis 2011, −0,07 €. **La veille de la conversion : −0,27 % par achat (erreur 0,45 %).** Cash : 0,24 €.
  - **L'écart est réel, mais il paie celui qui possède déjà l'action et échange** (3,5 à 5,5 % une fois). Pour l'acheteur, c'est l'action chère qui baisse. Troisième famille où cela arrive, après le Brésil et la Corée.
  - **La suite :** des écarts dont l'autre prix ne peut pas baisser. D'abord les ventes publiques de jetons (SALE1, lu depuis, ci-dessus).
- **24-12-2026 (midi), actions jumelles : la famille est mise de côté pour 2 000 €.** Relu par un critique, refait par un second programme ([dossier](../methods/twin_prices.md)).
  - **Au Brésil, le gain annoncé tient pour quelqu'un qui achète avec du cash :** +2,39 bp par jour de tout l'argent depuis 1995 (erreur 1,17), 0,48 € par jour de bourse, 120 € par an (erreur 59) **en plus de ce que fait la moyenne des actions ordinaires brésiliennes, à la hausse comme à la baisse** ; après 53 ou 211 € de garde, +67 ou −91 €, à côté de 88 € pour le cash. Rien de visible de 2008 à 2019. Pas de mise.
  - **Le test sur papier en Corée (TWIN4, R584) est arrêté avant d'être figé :** la vitesse que je voulais suivre venait des actions trop chères qui baissent, que personne ici ne peut vendre à découvert. Ce qu'un acheteur touche tient aux jours qui bougent de plus de 3 % : il faudrait 4 à 28 ans de papier pour le prouver. Aucun cours coréen d'après septembre n'a été ouvert.
  - **Combien rapporte un écart de prix (GAPS1) :** la largeur paie les frais, la vitesse et le nombre font la preuve. Un écart que rien ne ferme par une date rend un douzième de sa distance par mois dans presque toutes les études lues (une dit le contraire). La suite cherche donc des écarts fermés par une date, à commencer par les droits de souscription (RIGHTS1).
  - **Sociétés cotées qui détiennent du bitcoin, fonds cotés sous leur valeur :** pas de données que l'on ait le droit de collecter (COIN1, FUND2).
- **24-12-2026, « deux fois moins chère » (TWIN8, R586, [résultat](../../experiments/twin_twice_v1/FINDINGS.md)) : la règle paie sur des actions brésiliennes jamais regardées, mais pas assez pour 2 000 €.** N'acheter l'action rare que si elle est 800 bp sous son écart habituel **et** moins chère que l'autre ; cinq places entières ; lu une fois, relu par un critique, refait par un second programme (315 places sur 315).
  - **+2,49 bp par jour de tout l'argent, en plus des actions ordinaires (erreur 0,85) ;** depuis 1995 seulement : +1,92 (0,81), soit 0,38 € par jour, 97 € par an sur 2 000 €, moins 53 ou 211 € de frais de garde. Sous le cash (88 €). Pas de mise.
  - **Un faux gain, de ma faute :** un regroupement de 100 actions Embraer en une, compté comme un gain (chiffre figé +3,83 ; le mot reste « paie » sans lui).
  - **À craindre :** 2023 à 2026 perd 1,62 par jour (1,74) ; pire chute 4 150 bp, neuf ans pour revenir.
- **24-12-2026, la même règle en Corée (TWIN5, R585, [résultat](../../experiments/twin_korea_v1/FINDINGS.md)) : indécis.** 85 paires action ordinaire / action de préférence, juillet 2020 à septembre 2026, frais estimés ; lu une fois, relu par un critique, refait par un second programme (335 opérations sur 335).
  - **+2,70 bp par jour d'une place occupée après frais (erreur 2,36).** Six années gagnantes, puis 2026 à −7,7. Sur 2 000 € d'actions coréennes déjà détenues : +0,23 bp par jour (1,15), 0,6 % par an en plus. Pas de mise.
  - **La règle choisit bien :** avant frais, +5,83 (1,07) de mieux que l'action de préférence moyenne, chaque année. **Mais ces actions bougent toutes ensemble :** un mouvement commun fait 84 % du bruit, et début 2026 elles ont toutes chuté.
  - **La loi qui ressort des trois marchés :** un écart rend environ un demi pour cent de sa distance par jour (0,30 à 0,64 % sur six périodes, 0,00 sur des écarts tirés au hasard).
  - Chine contre Hong Kong (TWIN6) : aucune source de prix autorisée trouvée.
- **23-12-2026 (soir), écarts de prix et stratégie dynamique : deux actions d'une même société.** Demande du propriétaire du 23-12. Trois tests lus une fois, relus par un critique (deux fois pour les deux derniers, qu'un second programme a aussi refaits) ; ses points bloquants sont corrigés dans leurs pages.
  - **TWIN1 (R581, [résultat](../../experiments/twin_shares_v1/FINDINGS.md)), 56 sociétés que l'on peut acheter depuis la France : toujours tenir l'action bon marché ne prouve rien.** De 2020 à septembre 2026, contre l'action la plus facile à échanger : +0,67 bp par jour après frais (erreur 0,91). Contre « moitié de chaque » : +1,83 (0,69), mais personne ne détient ça.
  - **TWIN2 (R582, [résultat](../../experiments/twin_brazil_v1/FINDINGS.md)), Brésil, aux vrais prix acheteur et vendeur : n'y aller que quand l'action rare est très en dessous de son habitude (800 bp) paie.** Par jour d'une place occupée : +2,76 (erreur 0,76) sur 27 années lues. Sur 2 000 € en cinq places, tous les jours comptés : +0,80 (0,35), 2,0 % par an en plus des actions.
  - **Ses trois faiblesses :** le gain est surtout dans des actions peu échangées ; il faut lire les deux prix juste avant de passer les ordres (à n'importe quel prix, plus rien de prouvé, et rien de visible avant 2020) ; un tiers vient de jours où l'écart saute de plus de 1 500 bp.
  - **TWIN3 (R583, [résultat](../../experiments/twin_memory_v1/FINDINGS.md)), à quelle vitesse oublier ?** Sur des années neuves, l'habitude moyenne de trois fenêtres (125, 250, 500 clôtures) a fait +5,47 bp par jour, celle qui n'oublie jamais +1,87 : écart 3,60 (erreur 1,10). Sur les années brésiliennes plus anciennes, ne jamais oublier était devant, sans preuve. La ligne « mémoire » du [livre des règles](../methods/decision_rules.md) change.
  - **Pour 2 000 € : pas de mise.** Le Brésil est ouvert chez Interactive Brokers depuis décembre 2025, mais coûte 5 ou 20 dollars par mois selon la page. La suite est plus haut.
- **23-12-2026 (midi), une première règle gagne sur des données jamais ouvertes.** Relu par trois critiques.
  - **Croire une stratégie à la force de sa preuve d'origine (R580, [résultat](../../experiments/world_rules_v1/FINDINGS.md)) :** hors des États-Unis, 2013-2025, les stratégies d'actions publiées dont l'étude était la plus nette gagnent plus ensuite : +0,15 de Sharpe par an (erreur 0,03) ; une confirmation sur d'autres marchés : +0,13 (0,04).
    Le partage optimisé de l'argent perd 0,10 : risque égal. Avant frais, actions seulement ; pour nos stratégies crypto, c'est supposé.
  - **Parts de fonds immobilier vendues sous leur valeur (SCPI1, [fiche I](../STRATEGY_BOOK.md)) :** un cas daté, Novapierre Résidentiel, 38 % sous sa valeur, 3 850 € au moins. Piste sur papier, trois prévisions écrites (F638 à F640).
  - **Fonds européens « à style » (FUND1) :** le momentum fait +2,1 points par an de mieux que le fonds européen simple depuis 2017 (erreur 2,2) : pas prouvé, pas mieux que le fonds monde, et absent des PEA.
- **23-12-2026 (nuit), la meilleure règle pour chaque décision, et d'autres payeurs que le carry.** Demande du propriétaire du 22-12, 23:09. Chaque chiffre relu par un critique, qui a trouvé dix-huit erreurs ; toutes corrigées.
  - **Règles ([page](../methods/decision_rules.md), R576 et R577) :** 44 règles publiées, choisies sur les années d'avant, lues une fois sur les suivantes. Aucune règle qui bouge n'a battu « ne rien changer » de façon prouvée. Deux restent ouvertes : partager l'argent (+0,12 de Sharpe, erreur 0,20) et choisir quel backtest croire (+0,08, erreur 0,05).
    Ce qui est mesuré : une stratégie publiée garde 39 % de son gain.
  - **La formule :** entrer et sortir ne paie que si la part du gain gardée dépasse la racine carrée de la part d'agitation gardée. Garder 90 % du gain demande d'éviter au moins 19 % de l'agitation (la somme des mouvements au carré).
  - **Un fonds d'actions du monde entier dans un PEA (EURO1, fiche G) :** 1,48 pb par jour au-dessus du cash en euros de 1999 à 2026 (erreur 0,91), soit 0,30 € par jour sur 2 000 € ; chute la plus profonde 57 %, presque treize ans pour revenir.
  - **Vendre des prédictions au lieu de placer de l'argent :** sur Numerai (SKILL1), on est payé dans une monnaie qui a perdu 39 % en un an : pas de mise. Copier leur modèle gratuit le plus neuf (R579) : rien en moyenne, pas tranché. Les concours pour robots (CONTEST1, fiche H) : sans mise et l'IA offerte, mais les rivaux sérieux sont passés de 58 à 233 en une
    saison et le prix d'un même score a baissé de 79 %.
  - **Deux lectures gratuites :** 05-04-2027 et 05-07-2027 (R579).
- **22-12-2026 (soir), trois demandes du propriétaire.** Chacune relue par un critique.
  - **Une stratégie « dynamique » (DYN1) :** le nom est *politique adaptative* ; l'idée, reformulée en langage technique, la formule et les sources des grandes firmes sont dans [le dossier](../methods/adaptive_policy.md).
    Test sur 862 monnaies, 2022 à septembre 2026 : à l'heure et sur le prix, apprendre en continu bat la règle figée de 12,7 pb par jour au dernier prix échangé, de 1,5 seulement au prix moyen de l'heure ; financement compté, aucune avance établie.
    À 5 pb de frais par côté, aucun livre horaire ne gagne. Sur le financement, écrit dans le contrat, la règle figée fait aussi bien.
  - **Nos règles sont-elles trop strictes (RULE1) ?** Peu d'effets assez grands pour être vus ont été refusés ; le premier regard flatte (5 règles sur 9 restent au-dessus de zéro sur des données neuves) ; la barrière « 55 % de gagnants » juge la forme des gains, pas le gain.
    Une règle de remplacement attend l'accord du propriétaire ([GATES_ADDENDA](../GATES_ADDENDA.md)).
  - **La vidéo d'orderflow (Reel 31) :** un seul gagnant montré ; la même idée sur neuf semaines jamais vues : −0,69 pb par trade (R559).
- **22-12-2026 (midi), quatre réponses au propriétaire.** Chacune relue par un critique.
  - **« Arriver tôt » sur un contrat neuf ne paie pas (R570, [FINDINGS](../../experiments/listing_young_v1/FINDINGS.md)) :** −0,38 pb par jour depuis
    2025, soit −0,08 € sur 2 000 €. L'écart de départ est large, mais il se referme avant d'avoir remboursé l'aller-retour. Ma phrase du
    matin, « arriver tôt paie », reposait sur deux exemples. L'âge d'une **plateforme** reste une question ouverte (EARLY2).
  - **Prop firms ([page](PROP_FIRMS.md)) :** sans avantage, un ticket FTMO de 89 € vaut +118 € si tout est payé, −37 € si un paiement sur
    deux est refusé, et se perd 8 à 9 fois sur 10. Les clients de FTMO récupèrent au plus 45 à 65 € pour 100 € payés. **Mais la firme amplifie
    un vrai avantage :** avec un Sharpe de 0,3, un ticket de 89 € rend en moyenne 540 à 640 € sur toute sa vie (environ trois ans) si tout est payé, et la moitié des
    tickets se perd avant. Il manque l'avantage, pas la firme. Et une position gardée la nuit y coûte trop cher : une tendance lente n'y survit pas. Entrées gratuites : le concours mensuel de FundedNext et celui, hebdomadaire, de The5ers ; quelques euros d'espérance au mieux.
  - **Tendance de journée sur indices, la règle publiée la plus connue (R572, [FINDINGS](../../experiments/noise_area_v1/FINDINGS.md)) : NON.** Elle rendait
    4,7 pb par jour jusqu'à la parution de l'article (0,94 € sur 2 000 €) ; depuis, −3,3. Sur le DAX et le FTSE, dont personne ici n'avait lu les
    rendements, +0,2 en seize ans, sous le cash. Pas de ticket de prop firm pour elle.
  - **La formule qui dit où suivre un mouvement peut payer ([dossier](../methods/same_day_trend.md)) :** gain = ½ × (trajet total² − somme des petits
    pas²). Dans la journée, la crypto ne va pas assez loin pour payer ses frais ; sur une semaine et plus, Bitcoin et Ether oui, sur des années déjà lues
    (CTREND1).
  - **Tendance d'une à huit semaines sur Bitcoin et Ether (R573, [FINDINGS](../../experiments/big_trend_v1/FINDINGS.md)) : RÉUSSI sur 2011-2019,** mais ce n'est pas une preuve neuve
    (correction du même jour : Kiro avait déjà validé une règle voisine sur 2013-2019, R800, et la sienne n'apporte rien de mesurable depuis 2021) : 10,3 pb par jour, et 1,66 % par mois de plus que détenir les pièces au même risque. Première stratégie du labo à petites pertes et rares gros
    gains qui passe. **Mais le gain s'use : 2,6 pb par jour depuis 2022 (0,51 € sur 2 000 €), et juin 2026 fait 80 % du gain depuis 2025.** Sur papier dès le 24-12 (R574),
    [fiche E](../STRATEGY_BOOK.md). Le critère « 55 % de jours gagnants » du passage à l'argent réel l'écarte d'office : au propriétaire de dire s'il le garde pour cette forme.
  - **Cette tendance dans une prop firm (PROP4, [page](PROP_FIRMS.md)) :** à demi-taille, et si la moitié de l'avantage reste, un ticket FTMO de 89 € vaut +280 € si tout est payé,
    +109 € si un paiement sur deux est refusé, −37 € si un refus ferme le compte ; sans avantage, +121, +25 et −54. C'est la firme qui décide, plus que la stratégie. Pas de ticket avant le papier.
  - **Psychologie (PSY1) : fermée à demi.** Les porteurs en gain échangent plus, ceux en perte non : la vente « en V » du papier n'est pas là (M591).
  - **Compte Instagram IPS Strategic Capital ([compte 30](../REELS_TRANSCRIPT.md)) :** les idées sont justes et bien expliquées ; son propre fonds public
    fait 5,99 % par an sur dix ans contre 15,37 % pour le S&P 500. Depuis 2014, aucun indice gratuit de ces stratégies d'options ne bat un
    mélange actions et cash de même risque.
  - **« Arriver tôt » pour suivre une tendance (R575, [FINDINGS](../../experiments/trend_age_v1/FINDINGS.md)) : non sur les monnaies crypto, sans réponse sur les monnaies d'État.** Sur 601 contrats, un de quelques
    mois ne donne pas de meilleures tendances qu'un de plusieurs années (réponse fragile : elle tient à 2024 et 2026 ; les deux premiers mois ne sont pas vus). Sur 20 monnaies d'État depuis 1973, le gain baisse avec l'âge comme les livres le disent, mais la date suffit presque à l'expliquer. Rien à trader.
  - **Nos propres règles, mesurées (RULE1, [portes](../GATES_ADDENDA.md)) :** les barres des tests ont refusé peu d'effets assez gros pour être vus (3 sur 78) ; pour les petits, nos tests ne peuvent pas dire.
    Le premier regard flatte : sur 9 règles choisies à t ≥ 2, 5 restent positives sur des données qui n'ont pas servi au choix, une seule à t ≥ 2. La règle d'argent « 55 % de gagnants » juge la forme des gains.
    Proposition : miser tant que le gain est clair avec une pire perte comptée d'office, et jamais plus de 20 % divisé par cette perte. Au propriétaire de décider ; le critère actuel n'est pas modifié.
  - **Primes de bienvenue (BONUS1 et BONUS2, fiche F du [livre des stratégies](../STRATEGY_BOOK.md)) :** pour 2 000 €, de 252 à 471 € la première année, soit 0,69 à 1,29 € par jour, contre 0,24 pour le cash. Une seule fois, sans pari sur les prix. L'offre de Bitpanda finit le 31-12-2026.
  - **Programmes de points des nouvelles plateformes (POINTS1, [page](../../research/intake/points_value_20261121.md)) : fermé, après correction d'une erreur de calcul de novembre.** Hyperliquid avait payé 24 pb par dollar
    échangé, pas 3. Mais les cinq programmes payés depuis décembre 2025 ont donné 1,7 pb à eux tous (3,4 si un seul côté de l'échange gagnait des points), pour un coût de 2 à 9, et sur 20 plateformes ouvertes sans jeton entre fin 2024 et fin 2025, 5 seulement en ont émis un.
  - **Ce que valent les meilleurs écarts de la semaine passée (SEL1, [registre](../reviews/open_questions.md)) :** la semaine d'après, les dix monnaies en tête n'en gardent en moyenne qu'un tiers sur Kraken, la moitié sur Gate et Binance, avant frais.
  - **Offres publiques françaises après un changement de contrôle (OFFER1) : fermé.** Sur 14 offres, 0,54 pb par jour après frais supposés, sous le cash ([registre](../reviews/open_questions.md)).
  - **Regarder les courbes :** sans le volume, l'œil ne distingue pas une hausse d'une baisse à l'envers. Deux pistes en sont sorties. La
    seconde (marché qui casse après une semaine calme) ne fait pas mieux que des jours pris au hasard sur un siècle d'actions américaines. La première (une monnaie qui
    monte pendant que ses vendeurs paient) rendait +125 pb par trade là où elle a été vue ; sur les monnaies et années jamais regardées, −34 (R571,
    [FINDINGS](../../experiments/squeeze_up_v1/FINDINGS.md), **KILLED**). Une partie de l'écart vient d'une liste de monnaies établie aujourd'hui.
- **22-12-2026 (nuit et matin), cinq lectures et ce qu'elles changent.** Chacune relue par un critique. Le cash paie 1,21 pb par
  jour, soit 0,24 € sur 2 000 €.
  - **R565 : PASS** ([FINDINGS](../../experiments/carry_band_v1/FINDINGS.md)). Lire l'écart de funding plus vite ajoute 1,86 pb par jour sur
    les paires de Kraken (mai à septembre 2026), 0,23 ailleurs. Sur la seule paire que le propriétaire peut tenir
    (Kraken + Hyperliquid) : +0,5 pb, soit 0,10 € par jour, non établi (t 1,5). Un jour de retard en enlève la moitié.
  - **R568 : NUL** ([FINDINGS](../../experiments/carry_habits_v1/FINDINGS.md)). La même idée, réglée à la main, sur 659 autres monnaies :
    −0,14 pb. L'avantage ne se généralise donc pas ; reste Kraken, à relire sur des mois neufs (R569).
  - **R566, One Trading contre Bitstamp : NUL** : 0,90 pb par jour, sous le cash. One Trading a divisé son funding par deux le
    24 septembre.
  - **R567, prix qui s'écartent entre deux plateformes : NUL.** Les écarts qui durent cachent souvent deux jetons différents ou
    un contrat qu'on ferme. La pire perte vaut 38 % d'une jambe.
  - **5 paires au lieu de 20 :** +1,56 pb par jour à frais triples, sur 14 paires de plateformes sur 15 ; sur Kraken + Hyperliquid 8,9
    contre 4,4. Le risque quotidien double. C'est la forme d'une mise, pas un nouvel avantage.
  - **Kraken + Hyperliquid, mois par mois (règle fixe, 2x) :** 9,7 en février, 7,2 / 2,5 / 5,1 / 5,1 de mars à juin, puis 3,8 / 4,2 / 3,7
    de juillet à septembre. La baisse s'est arrêtée en juillet, sur ces données.
  - **Intérêt sur la marge (Kraken, ouvert en Europe le 16 décembre) :** au plus 0,12 € par jour sur 2 000 €, et c'est un prêt à Kraken.
  - **AMF, depuis le 3 décembre :** levier 10 pour les perpétuels crypto d'une plateforme européenne agréée, 2 ailleurs.
  - Bitstamp contre Hyperliquid : rien. One Trading contre Hyperliquid : à la hauteur du cash, à surveiller.
  - **Levier de la mise 1 : 1, et non 1,5** (SLOT2, [registre](../reviews/open_questions.md)). Sur trois ans et demi de Binance + Hyperliquid, un
    compte à 1,5x aurait été liquidé : une pièce vendue triple en une heure (ACE, 14 août 2026) ou grossit pendant des mois (WIF, SEI).
    Kraken + Hyperliquid seul aurait tenu à 1,5x, mais sur neuf mois seulement. Avec 5 paires, même à 1x la marge est mince sur
    l'historique long.
  - **R569 est figé** ([PREREG](../../experiments/kraken_fast_v1/PREREG.md)) : la règle rapide et les 5 paires sur Kraken, sur neuf mois que je
    n'ai pas lus (Kiro en a moyenné 21 jours, 1er au 21 octobre). Une seule lecture, début juillet 2027.
  - **Hors crypto, trusts anglais décotés :** la décote se referme le jour de l'annonce (TRUST1, plutôt non). Reste une question sur les
    trusts en liquidation qui rachètent par tranches (TRUST2), en attente d'une source de prix.
  - Rangement : `docs/reviews/` passe de 97 à 44 entrées, le reste est dans `docs/archive/`.
- **22-12-2026, R510 : PASS, la première lecture qui libère la mise 1** (Kraken + Hyperliquid, 30 jours, du 20-11 au
  19-12 ; [FINDINGS](../../experiments/xfund_eea_fast/FINDINGS.md), relu par un critique).
  - **Rendement mesuré, à 1x :** 3,97 pb par jour net, soit 0,79 € par jour sur 2 000 € (cash : 1,13 pb, 0,23 €). Une fois la
    fermeture des positions comptée : 3,38 pb, 0,68 €. 20 jours positifs sur 30, pire jour −23,7 pb, asymétrie −0,18.
  - **À attendre pour la suite, bien moins :** environ 1,8 pb par jour (0,36 €), moins le risque qu'une plateforme fasse
    faillite. **L'avance sur le cash n'est pas établie.** Le niveau baisse : 2,60 pb sur les dix derniers jours.
  - **La mise 1 (au plus 2 000 $, soit 1 869 €) est une mesure, pas un revenu :** vrais prix d'exécution, vrai funding,
    papiers d'impôt. Une faillite de plateforme prend environ la moitié d'un coup, et aucun stop ne la couvre.
  - **Ce qui dépend du propriétaire :** confirmer que son compte Kraken a accès aux dérivés EEA.
  - Les 20 pièces sont proposées aux clients de l'EEA et actives sur les deux plateformes. Pour 11 d'entre elles, l'API de
    Kraken ne donne pas la marge EEA : la lire sur l'ordre avant le premier trade.
- **22-12-2026, les deux vidéos du 20-12 :**
  - Reel 28 (les « probabilités » cachées dans les options, 10 $ devenus 90 $) : au prix du milieu, le pari vaut 5 $ et
    coûte 10 $. Un seul jour gagnant montré. Question OT1 au registre, probabilité 4 %.
  - Vidéo 29 (un ancien de ShinyHunters) : de la sécurité. Le dépôt est public ; aucune clé trouvée dans les fichiers
    suivis (l'historique complet n'a pas été vérifié).
- **22-12-2026, Kiro travaille aussi sur le dépôt** (branches `kiro/*`) : ses numéros sont séparés des miens, et rien de
  son travail n'est fusionné sans lecture. Un cycle du labo part toutes les 3 h 30 (00 h 07, 03 h 37,
  07 h 07, 10 h 37, 14 h 07, 17 h 37, 21 h 07, heure de Paris), à la demande du propriétaire.
  - **Les deux lectures du 22-12 au matin :**
    - **R521, Deribit + Hyperliquid : ÉCHEC** ([FINDINGS](../../experiments/xfund_dhl_fast/FINDINGS.md)). Net −0,11 pb par jour ; le
      financement seul fait 0,99, sous le cash (1,21). À cases égales, le financement vaut moins de la
      moitié de son niveau de janvier à septembre 2026 (2,11). Avec des frais d'ouverture mesurés au lieu d'un défaut, la règle disait « pas encore », jamais
      « réussi ».
    - **R523, Kraken et Deribit combinés : RÉUSSI** ([FINDINGS](../../experiments/gap_combo_fast/FINDINGS.md)), mais tout vient de Kraken, sur
      27 jours déjà lus par R510. L'ouverture du livre Kraken tombe hors de sa fenêtre ; comptée, la règle ne passerait pas.
    - **Rien ne change pour la mise 1,** que R510 a ouverte, sur Kraken + Hyperliquid seulement : elle attend l'accès du propriétaire aux dérivés de Kraken.
  - **Ce que Kiro a tranché au 22-12** (lu dans ses pages, non refait par moi) : portage sur toutes les paires de plateformes, nul sur
    septembre-novembre 2026 (R600) ; achat au comptant et vente du perpétuel, nul (R601) ; levier, aucun gain (R602) ; liquidations
    forcées, heure du fixing des ETF, avance d'une plateforme sur l'autre, ordres passifs : nuls (R650-R652, R700, R701) ; annonces
    macro et options d'un jour : rien de négociable (R750, R751, R755) ; prêts de stablecoins : 0,53 pb par jour, sous le cash
    (R752) ; coffres HLP et LLP : 2,9 et 3,0 pb par jour en 2026, avec un risque de perte brutale. Sa conclusion sur le portage
    rejoint la mienne : seules les paires achetées sur Kraken paient encore.
- **Le plan (17-11-2026, revu le soir même).** Une seule question : faut-il mettre une petite mise réelle sur le
  portage de financement entre plateformes, et sur quel livre ? Après ton objection et une
  [salle de réflexion](room_haiku_20261117.md), le plan avance à deux vitesses :
  - **En semaines.** Trois choses :
    - la mesure des ordres posés sur Gate (R498), lue du 1er au 7 décembre ;
    - une réplique du portage sur une plateforme jamais lue (Bitfinex répond depuis ici), avec ses règles figées avant
      le téléchargement : **faite le 18-11, réussie** (R507, ci-dessous) ;
    - un **pilote de mesure** réel et petit, si tu ajoutes une exception à la règle 6 (voir plus bas).
  - **En mois.** Les huit livres sur papier, lus de janvier à mai 2027. Ils décident d'**augmenter** la mise, plus de la
    première petite mise.
  - **À attendre.** Les répliques à l'aveugle gagnent +0,7 à +2,5 %/an, loin des +10 % des meilleurs livres choisis
    sur le passé. Il faut compter quelques % par an, et payer les transferts.
  - Le détail : [le plan](../reviews/plan_20261117.md), section 9.
- **Les numéros R.** R390, par exemple, est le numéro d'une expérience ; son dossier est dans `experiments/`. La
  [carte](../guides/CARTE.fr.md) range les 277 expériences en 14 familles, avec un verdict en un mot. Aucun dossier
  n'est déplacé, parce que les règles figées pointent vers leurs chemins.
- **Argent.** Aucun argent réel n'est engagé. Aucune stratégie n'a encore réussi l'épreuve du papier sur des jours
  nouveaux. La règle par défaut est donc : pas de trade.
- **Ce qu'on a appris.** La plupart des idées étaient réelles mais plus petites que les frais pour les exécuter.
- **Plateformes (décision du 16-11-2026).** Tu as remis Binance, Gate, KuCoin et MEXC dans le périmètre, à ton
  risque d'accès (gel possible d'un compte ou des retraits pour un résident d'un pays non servi). L'argent réel
  reste ton geste.
- **Frais.** Il existe des routes à 0 frais même par API (Lighter, et Paradex « retail »). Ce qui coûte encore,
  c'est l'écart entre prix d'achat et de vente. Sur Binance + Gate, le portage C14 ne couvre ses coûts qu'à
  1 000 $ par jambe en ordres au marché ([carte des frais](../../research/intake/fee_map_20261116.md)). Le levier :
  un ordre posé sur Gate, couvert aussitôt sur Binance. Mesuré le 16-11 sur deux semaines de transactions (R497), il
  coûte au plus la moitié d'un ordre au marché dans toutes les tranches de volume, si chaque transaction au meilleur
  prix remplit l'ordre ([résultat](../../experiments/gatemaker_v1/FINDINGS.md)). La file d'attente et le temps de
  remplissage se mesurent maintenant en papier, sur les contrats de C14, jusqu'au 1er décembre (R498).
- **Ce qui est encore testé, sur des plateformes utilisables depuis la France.** Des rendements de type « portage » :
  - dépôts dans les coffres HLP/LLP ;
  - financement des perpétuels sur trade.xyz, Lighter et OKX Europe ;
  - quelques règles de week-end ou d'ouverture US.
- **Calendrier.** Pour augmenter la mise, les données décisives arrivent entre le 20 janvier et le 9 février 2027 :
  ce sont les premières lectures des huit livres de portage. Les deuxièmes lectures (réussite ou échec, sans « on
  continue ») tombent du 20 avril au 10 mai 2027.
- **Ce qui tourne.** Tout tourne seul sur GitHub, sans e-mail.
- **Ce qu'on te demandera.** Uniquement les décisions qui sont les tiennes : argent, comptes, gros téléchargements,
  budget, ou rallumer le réveil hebdomadaire. Avant le 15 janvier 2027, deux réponses rendront une réussite
  utilisable tout de suite :
  - sur quelles plateformes tu peux tenir un compte de contrats perpétuels, selon leurs propres règles (Binance,
    Gate, KuCoin, MEXC ; Hyperliquid et Lighter ne demandent qu'un portefeuille) ;
  - la perte maximale que tu acceptes sur un premier essai réel.
- **La règle 6 est la tienne** (« de l'argent réel seulement après que le papier a prouvé un gain net »). Deux options :
  - **A. La garder.** Le premier essai réel attend une réussite sur papier, au plus tôt le 20 janvier 2027.
  - **B. Ajouter une exception pour un pilote de mesure.** Texte proposé, à ajouter à la règle 6 d'AGENTS.md :
    > *Exception (propriétaire, date) : un seul pilote de mesure, d'au plus X $ de capital, peut commencer avant une
    > réussite sur papier. Son plan est figé et enregistré d'abord. Le propriétaire place les ordres. Le pilote est
    > jugé sur l'exécution seulement, et n'augmente jamais sans une réussite sur papier.*

    Dis-moi A ou B, et le montant X si B. Je n'écris pas dans AGENTS.md sans ton accord.

### 1. Money
- **No real money is engaged.**
- **No strategy has passed forward paper.** Real money needs, in order: a forward paper pass, `lab.gate.go_real()`,
  then small stakes placed by the owner ([GATES](../GATES.md)). Until then the default is no trade.
- **The hurdle for any strategy is the 13-week bill.**
- **Most ideas tested were real but smaller than their execution cost.** That is the main finding of about 275
  registered rounds.
- **Funding carry is the one premium that held on data nobody had read**, but only on venues that do not serve French
  residents with perpetuals (Binance, Gate, KuCoin, MEXC).
  - **On 2026-11-16 the owner put those venues back in research scope, at their own access risk.** Their lanes (R390
    C14 Binance + Gate, R440 five venues) are forward on paper already.
  - **Measured cost** ([fee map](../../research/intake/fee_map_20261116.md)): with venue fees added to R495's book walk,
    C14 pays 18.4 bp a leg a side at $1k (inside its 26.9 bp break-even) and 31.7 at $5k (outside). At zero cost it
    would earn about +3.9%/yr on total capital, near the bill.
  - **Lever M546, a hedged maker on the Gate leg:** R497 measured it on Gate's tape (2026-11-02..15). Verdict
    LEVER_HOLDS: in every volume band it cost at most half of a taker, at a 2 bp and at a 4 bp maker fee. That rests on
    a touch-fill assumption ([FINDINGS](../../experiments/gatemaker_v1/FINDINGS.md)).
  - **R498 `gatefill_fwd`** (frozen 2026-11-16, GitHub every 2 h, read after 2026-12-01) measures that assumption on
    R390's own Gate contracts:
    - the queue ahead;
    - fills by trade-through;
    - the Binance hedge 5 s after each fill;
    - crossing the rest at 60 min.
    It is reported beside R390, never changing it.
  - On venues usable from France, a DEX-only carry book (Hyperliquid + Lighter) earned below the bill on seen rows
    ([venue access review](../reviews/venue_access_fr_20261110.md)).
- **Under forward test now, on venues usable from France.** These are candidates, not results:
  - vault deposits: R446 HLP/LLP, R447 LLP with hedged LIT, R449 hedged JLP/GM;
  - perp funding carry on trade.xyz and HIP-3: R474 TLT, R479 US stocks, R480 NATGAS against futures (this one also
    needs CME access), R482 xyz against Lighter NATGAS;
  - OKX Europe X-Perps: R441, R443;
  - flow books on Hyperliquid prices: R448, R451, R453, R458;
  - weekend fades: R459, R463, R467;
  - US-open picks on Lighter: R457;
  - vault inventory books: R454, R455.

### 2. What runs
- **GitHub Actions is the only durable runner.**
  - There are 24 `claude-*` workflows.
  - Recorders push to data branches (`claude/*-data`).
  - Paper journals are committed to the default branch `claude/yo-9a1k5w`, about 44 bot commits a day.
- **No PR may have the default branch as its head.** PR #1 did, and every bot commit e-mailed the owner. It was closed
  on 2026-11-16 for that reason; the owner can also mute pushes under the repository's Watch settings.
- **Open registry rows** (`python scripts/lane_census.py`, 2026-11-16, 70 in all):

  | class | rows | meaning |
  |---|---|---|
  | workflow | 39 | named by a workflow and committed within 7 days (not proof that every run succeeded) |
  | codex | 16 | Codex lanes (see below) |
  | writer-lost-noted | 12 | no writer; each lane's README says since when and what a restart needs (listed below) |
  | no-folder | 1 | R180, an old-session row with no code or folder in this repo |
  | no-writer-recent | 2 | R406, R413: read by a session when their locks settle, or on 2027-10-01 |

  - **Codex lanes.** Codex has been unavailable since 2026-11-09. Its R420 runtime ends its dispatch on 2026-11-19
    00:00 UTC by design, then only reports health.
  - **Rows whose writer is gone** (notes written 2026-11-16):
    - daemons that stopped with the container on 2026-11-06: R224, R266, R268, R270, R272, R355, R364;
    - R369, whose tick recorders stopped then; missed EIA releases cannot be recorded later;
    - R286 and R199, whose rows lag their FINDINGS (R286 read once on 2026-11-03; R199 abandoned);
    - R419, run by Codex's R420 takeover until its own end on 2026-11-14, with no read written yet;
    - R184, a draft never frozen;
    - R180, an old-session row; its forward was replaced here by R266.
  - **Rows change status only with their frozen read.** A lane whose writer is gone gets a dated "**Writer lost**" note
    in its README instead; the census then counts it as `writer-lost-noted`. `registry/rounds.csv` is append-only, so a
    row that lags its FINDINGS stays as written and its README points to the result.
- **Agents:**
  - Claude works in cloud sessions, with no always-on host.
  - Its hourly self-wake-up was paused by the owner on 2026-11-13 and stays off. A weekly version is prepared but
    disabled; only the owner turns it on.
  - The OpenHands drafts #97-#100 wait for one reviewed integration batch.
  - Coordination happens on issue #7 ([ROOM](../guides/ROOM.md)).

### 3. Dates
| when | what |
|---|---|
| 2026-11-18 00:00 UTC | R404 `book_costs_v1` closed: PARTIAL, 29 snapshots with all three venues out of the 40 required ([FINDINGS](../../experiments/book_costs_v1/FINDINGS.md)) |
| 2026-11-19 00:00 UTC | Codex's R420 dispatch ends by design. At the next session, confirm the four `quant-*` workflows only report health, then retire them by the runtime's `active_contract` route |
| 2026-12-01..07 | R498 `gatefill_fwd`: read the queue and fills of a resting Gate order (it changes no lane) |
| done 2026-12-22 | R523 combined fast read (R509 + R520): PASS at its last look, all from Kraken, no new stake |
| about 2026-12-15 / 12-25 | R527 combined fast read of the three floorless lanes (R509 + R520 + R524), looks at 20 / 30 common days |
| done 2026-12-19 / 12-22 | R510 (R509's fast read): PASS. R521 (R520's fast read): FAIL |
| owner, any time | Rule 6: keep it (A) or add a measurement-pilot exception (B) ([plan](../reviews/plan_20261117.md) section 9). With B, the pilot's plan is frozen and registered before any order |
| before 2027-01-15 | Owner: which venues you can hold, and the stake you would risk on a first real trial ([plan](../reviews/plan_20261117.md) section 5); the small-stake plan is frozen with them before 2027-01-20 |
| 2027-01-20 / 01-21 | First looks of carry books R278 (A, B, C) and R279 (A, B), then R294 |
| **2027-01-19, once** | R1433, what a served waiting order is worth on Lighter: `git archive origin/claude/lighter-quoters-data \| tar -x -C DIR`, then `python scripts/run_lighter_served.py read DIR` ([page](../../experiments/lighter_quoters_v1/PREREG.md)) |
| 2027-02-01 | R469 `asiaclose_c`, its one read |
| 2027-02-02 | R390 C14 Binance + Gate, first look |
| 2027-02-08 | first frozen look of the R441-R447 reads (`claude-xperp-reads.yml`) |
| 2027-02-09 | R440 five-venue carry, first look |
| 2027-02-13 | R474 and R479 futility reads (a NULL stops them; no PASS is possible here) |
| 2027-04-05 and 2027-07-05 | R579 `newest_free_model_v1`, two paper reads on Numerai's public scores, no account: NMMC of `v6_lgbm_jupiter60`, rounds 1393 to 1432, then January's rule ([FINDINGS](../../experiments/newest_free_model_v1/FINDINGS.md)); its scores stay closed until then |
| 2027-04-20 / 04-21 | Second looks (PASS or FAIL) of R278, R279, R294 |
| 2027-05-03 / 05-10 | Second looks of R390 and R440 |
| 2027-05-09 / 05-15 | second R441-R447 look; R474 and R479 final; R415 `paperacct_fwd`; R480 and R482 futility |
| **2027-02-16** and **2027-04-02** | R1440 `people_patient_fwd`, the protected order on Paradex repeated on days that do not exist yet: read Paradex's list of changes, `scripts/run_people_fwd.py fetch`, unpack `claude/lighter-best-data` as the page says, `look 1`; `look 2` only after CONTINUE; after PAYS, `then` on the 28 following days |
| **2027-04-02** | R1435 `assignee_fwd`, the volunteer on Kraken: `scripts/run_assignee_fwd.py fetch`, then `look`, once, after reading Kraken's list of changes; `count` any time |
| **2027-04-02** and 2027-12-17 | R574 `big_trend_fwd_v1`, the trend on Bitcoin and Ether on paper: `scripts/run_big_trend_fwd.py fetch`, then `look`. Each once; Kraken serves one year of funding ([PREREG](../../experiments/big_trend_fwd_v1/PREREG.md)) |
| **2027-07-01 to 07-05** | R569 `kraken_fast_v1`, its one read. Fetch Kraken, KuCoin, Gate, Hyperliquid and Binance in these first days: Kraken serves one year of funding only, each day late is lost ([PREREG](../../experiments/kraken_fast_v1/PREREG.md) section 5). Beside the frozen result, give it without 2026-10-01..21: Kiro's CARRYPOOL and FUNDMATH studies (first committed 12-22 02:48 and 07:15, before this freeze at 07:40) had averaged Kraken funding on those 21 days of 273; their figures were not used to write R569 |
| 2027-01-25 and 2027-04-05 | R596 `vol_cost_v1`, what a trade on Hyperliquid's volatility contract costs: `python scripts/run_vol_cost.py look 1\|2`; recorded by `claude-vol-books.yml` ([PREREG](../../experiments/vol_cost_v1/PREREG.md)) |
| **2027-07-05** and 2028-04-03 | R597 `vol_weekend_v1`, volatility bought for the week-end: `python scripts/run_vol_weekend.py look 1\|2` ([PREREG](../../experiments/vol_weekend_v1/PREREG.md)) |
| **2027-07-05** and 2028-04-05 | R593 `vol_paper_v1`, the sale of options on paper: `python scripts/run_vol_paper.py look 1\|2` ([PREREG](../../experiments/vol_paper_v1/PREREG.md)) |
| 2027-01-20 and 2027-04-05 | R598, two contracts on the same thing in one account: `python scripts/run_one_account.py look 2`, then `look 3` |
| 2027-02-09, 05-11, 08-10 | Week-end books on recorded prices: R1404 near-twins `python scripts/run_twin_fwd.py look 1\|2\|3`; R1408 leveraged funds `python scripts/run_fund_weekend_fwd.py look 1\|2\|3`; R1406 two clocks `python scripts/run_two_clocks_fwd.py look 2` (02-09), `look 3` (05-11) |
| **after the week-ends of 2027-04-23, 06-04, 08-27** | R1416, the main week-end bet: read trade.xyz's list of changes, write `opening.csv` if the public can trade shares at week-ends, then `python scripts/run_xyzbal_fwd2.py look` ([PREREG](../../experiments/xyzbal_fwd2/PREREG.md)). After its last word: R1420 `python scripts/run_home_shut.py look` |
| about 2027-03 and end of June (12, then 24 trades) | R1418, copper alone: `python scripts/run_copper_fwd.py count`, then `look 1\|2` |
| from 2027-06-08, once | R1425, one waiting purchase and one waiting sale at week-ends, after R1416's look of 4 June: `python scripts/run_resting_fwd.py look` |
| from 2027-06-08, once, after R1425 | R1444 `account_v1`, look 1, the money rule on the same trades at 8x a line: `python scripts/run_weekend_account.py look 1` |
| from 2027-06-08, once, right after R1425 | R1430, were those orders really served: `python scripts/check_resting_served.py TRADES_DIR` on the content of `claude/xyz-trades-data` ([page](../../experiments/resting_served/PREREG.md)) |
| from 2027-06-08, once, after R1425 and R1430 | R1429, the same rule on OKX Europe: first `mkdir -p data/okx_share_4h && git archive origin/claude/okx-xperp-data share_4h \| tar -x --strip-components=1 -C data/okx_share_4h`, then `python scripts/run_resting_okx.py look` ([page](../../experiments/resting_okx_fwd/PREREG.md)) |
| from 2027-06-01 and 2027-08-31 | R1411, the week-end books added up, only after R1416, R1404 and R1408 have read: `python scripts/run_weekend_pool.py look 1\|2` |
| at 20, then 45 large events | R1412, large token unlocks: `python scripts/run_unlock_large.py count`, once a month, then `look 1\|2` |
| 2027-07-05 and 2028-04-05 | R599, four small books on the same money, after R569, R574, R593 and R597: `python scripts/run_four_books.py look 1\|2` |
| **2027-10-01** | R1444 `account_v1`, look 2 (39 closures), only after GO ON: `python scripts/run_weekend_account.py look 2`; alone if R1425 never spoke |
| 2027-10-01 | R406 and R413 latest read |
| 2027-11-13 | R480 and R482 final |
| count-based | R371/R457 (125, then 500 scored days), weekend lanes R459/R463/R467, R454/R455 (90, then 365 counted days): see each PREREG |

### 4. How the project runs (charter of 2026-11-16; reasons in the review)
1. **Decision first.** A new lane names the decision it feeds and its date. If it cannot decide within about a year
   at a realistic effect, it is registered as monitoring. Existing frozen lanes keep their own scope.
2. **Constraint before signal.** Measure cost, capacity and venue access at the owner's size before testing a
   signal.
3. **Finish before starting.**
   - No more live forward lanes than today.
   - Rows with no writer get their note before a new forward lane opens.
   - At most 3 new registry rows a week, unless the owner asks for more.
4. **One authority per fact.**
   - This page for "now".
   - The registry for rounds and the queue.
   - PREREG and FINDINGS for each lane's scope.
   - Everything else is dated evidence.
5. **Quiet by default.**
   - Automated commits never notify the owner.
   - Claude sends at most one short French note a week, only when something changed or a decision is due.
   - Ids always come with a plain gloss.
6. **Who decides.**
   - **The owner:** money, accounts, keys, large downloads, compute budgets, the hard rules, and any recurring
     wake-up.
   - **Agents, without asking:** maintenance, docs, integration, writer-lost notes, and new lanes within these limits.
7. **Coordination.**
   - Drafts based on the default branch are merged or closed within 7 days of their last push.
   - An R or M id used on any branch is never reused, even if that branch never merges.
   - `AGENTS.md` changes only with the owner's approval.

**Upkeep check** (at each session, or weekly if the owner turns the weekly task on). Each item is bounded to one
session; an item that needs the owner stops and asks:
1. Run `python scripts/carry_timing.py`. It counts the late-day budget of the eight deciding carry books from
   `decisions.csv` only, never their returns. A failed `claude-carry-paper.yml` run is fixed before any other work.
2. Run `python scripts/lane_census.py`.
3. Any `workflow-quiet` row means a writer that stopped: read its last run.
4. Read any decision that falls due.
5. Rewrite this page if anything changed.

### 5. The plan to 2027-05 (from 2026-11-17; reasons in [the plan](../reviews/plan_20261117.md))
**Revised the same evening** ([plan](../reviews/plan_20261117.md) section 9, [room](room_haiku_20261117.md)).
Where it differs from items 1-6 below, the revision wins:
- **History has established the premium as well as it can; forward paper cannot prove the return.** At 90 days the
  expected t is about 1.2-1.3. Paper tests mechanics and regime.
- **Execution is the gap.** Real fills, credited funding, transfers, delistings and outages show only live. Two tracks:
  - *Weeks:* R498's read (12-01..07); a replication on a venue never read for carry, frozen before its fetch; and,
    only if the owner takes option B for rule 6, one small measurement pilot, frozen and registered first, placed by
    the owner, judged on execution.
  - *Months:* the eight forward books gate **scaling**, no longer the first small stake.
- **Expect a few percent a year.** Blind replications earned +0.7 to +2.5%/yr (R391, R392). Fixed costs, meaning
  transfers, withdrawals and collateral moves, are priced in any small-stake plan.

1. **One decision.** Should the owner put a small real stake into cross-venue funding carry, on which book, at what
   size, with which orders? The archive supports the premium (R437, R191, R286, R391). Its open doubts concern
   execution: blowout exits whose prices may not be tradable, and gains concentrated in a few days. Only live data
   settle them.
2. **Eight forward books answer it**, each by its own frozen rule. First looks fall on 2027-01-20..02-09, second looks
   (PASS or FAIL) on 2027-04-20..05-10.
3. **First priority: keep them on time.** On 2026-11-17, R278, R279 and R294 can take only 3 more `late` days before
   their January verdict is labelled degraded timing. R390 can take 12, R440 18.
4. **A PASS is made actionable in advance.**
   - The owner answers two questions before 2027-01-15: which venues they can hold, and the stake they would risk.
   - A small-stake plan, with its own registry row, is frozen before 2027-01-20. It covers:
     - gates 2 and 3 for these venues: market orders inside each leg's measured cost, caps, stops, and a margin
       replay;
     - the operations paper does not model;
     - the paired real-against-paper measurement.
   - **A book qualifies only if:**
     - it PASSes by its own rule;
     - it is one of the seven pre-committed books (never R278 C);
     - no more than 3 of those seven are FAIL (a look FAIL or the kill switch).
   - That rule only adds caution; no lane's verdict changes. The cross-lane bar is reported beside every PASS: z 2.69
     for 7 books × 2 looks.
5. **Everything else is monitoring**, read on its date with no interim work.
   - A new forward lane needs at least 80% power within six months at half the archive effect; otherwise the idea
     goes to the queue with its power note.
   - Zero-trial cost or fidelity measurements for the carry decision are exempt.
   - The charter's three rows a week still applies.
6. **If every carry book FAILs,** carry is closed for real money on these venues. The France-reachable reads
   (2027-02..05) decide the fallback, and a new step back comes before any new family.
