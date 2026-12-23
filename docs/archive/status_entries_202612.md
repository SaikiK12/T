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
