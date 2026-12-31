# Passation : ce qui continue sans Claude après le 10-12-2026

[Accueil](../../README.md) · [Statut](../STATUS.md) · [Lectures de décembre](../reviews/december_reads/LISEZMOI.md)

Écrite le 09-12-2026, la veille de la fin de l'abonnement. Elle dit ce qui tourne seul, quand les résultats
arrivent, comment les lire, ce que tu dois faire (et ne pas faire), et comment reprendre.

## 1. Ce qui tourne seul (GitHub Actions)
- **Où ça tourne.** Le dépôt est public, donc les GitHub Actions sont gratuites. Chaque robot écrit ses résultats
  dans le dépôt.
- **Ce qui le garde en vie.** GitHub coupe les tâches planifiées d'un dépôt sans activité pendant 60 jours. Les
  commits horaires des robots suffisent à le garder actif.
- **Où regarder.** Rien ne dépend de Claude. L'onglet « Actions » du dépôt montre chaque passage.

| Robot (fichier dans `.github/workflows/`) | Ce qu'il fait | Quand |
|---|---|---|
| `claude-december-reads.yml` | Les lectures de décembre (R523, R527, R510, R512, R514, R521), puis les regards complets de R509, R520 et R524 (90 et 180 jours). Il compte d'abord les jours, ne lit qu'à la date prévue, et réécrit la page en français [LISEZMOI](../reviews/december_reads/LISEZMOI.md). Si une lecture plante, les autres continuent et le passage finit en rouge dans « Actions » | chaque jour à 09:47 UTC, du 13-12-2026 à fin juillet 2027 |
| `claude-carry-paper.yml` | Les lanes papier de carry, dont R509, R512, R514, R520 et R524, qui nourrissent les lectures de décembre | chaque heure de 00:29 à 07:29 UTC |
| `claude-flow-paper.yml` | Les lanes papier de flux (R200, R214-R225, R448, R449, R451) | toutes les 15 minutes |
| `claude-gatefill.yml`, `claude-usopen.yml`, `claude-usopen-dex.yml` | R498, R371 et R457 (papier) | plusieurs fois par jour |
| `claude-xyzwknd*.yml`, `claude-ltwknd*.yml`, `claude-oilwknd.yml`, `claude-xyzbal.yml` | Les paris du week-end (R463, R467, R459, R530 dont R1416 lit les week-ends depuis le 11 décembre) : tickets le dimanche soir, score chaque matin | week-ends et matins |
| `claude-pendle-recorder.yml` | Le relevé quotidien de tous les marchés Pendle (branche `claude/pendle-data`) | chaque jour à 00:41 UTC |
| `claude-cboe-recorder.yml`, `claude-okx-recorder.yml`, `claude-xyz-books.yml`, `claude-cuho-recorder.yml`, `claude-futroll-recorder.yml`, `claude-hlvaults-recorder.yml` | Les enregistreurs de données (options Cboe, OKX, carnets xyz, contrats, coffres Hyperliquid) | de chaque 20 min à chaque semaine |
| `claude-asiaclose-c.yml`, `claude-tltcarry.yml`, `claude-hip3carry.yml`, `claude-futroll.yml`, `claude-xvroll.yml` | Des lectures datées de 2027 (R469, R474, R479, R480, R482) | février, mai et novembre 2027 |
| `quant-*.yml` | Le runtime papier du lab (lanes `quant`) | chaque heure |

## 2. Ce qui s'arrête avec l'abonnement
- **Mes rappels planifiés** : R523 le 13-12, R527 le 15-12, R510/R512/R514 le 20-12 et R521 le 22-12. Le robot de
  décembre fait les lectures à leur place, mais il ne fait pas quatre choses :
  - écrire le FINDINGS de chaque lane ;
  - faire relire un résultat par un critique ;
  - préparer un plan de mise ;
  - lancer R546. C'est une mesure de coût, à lancer à la main après la lecture de R514 :
    `python scripts/run_maker_fwd_exec.py run --asof AAAA-MM-JJ`.
- **La recherche elle-même** : les idées nouvelles, les tests et la carte du lab.
  La carte du lab (page privée, en français) a une nouvelle adresse depuis le 14-12 :
  https://claude.ai/artifact/2vDFaZzg9Tn2iM9cnDox1L (l'ancienne a été supprimée ; le 22-12 ce lien ne s'ouvre plus
  non plus, et la copie du dépôt, `docs/guides/carte_du_lab.html`, date du 1er décembre).

## 3. Le calendrier et ce que dit chaque verdict
La table est fixée depuis le 25-11 (`docs/archive/december_decision_20261125.md`, §2). La page
[LISEZMOI](../reviews/december_reads/LISEZMOI.md) la redit à chaque passage, avec le dernier verdict.

| Date (environ) | Lecture | Si PASS | Sinon |
|---|---|---|---|
| 13-12 | R523 (Kraken+HL et Deribit+HL) | Mise sur Kraken + Hyperliquid seulement | Pas de mise ; R510 décide |
| 15-12 | R527 (trois plateformes) | Comme R523 | Comme R523 |
| 19-12 / 03-01 | R510 (Kraken+HL rapide) | Mise 1 : 2 000 € sur Kraken + Hyperliquid | Pas de mise Kraken avant le regard de février |
| 19-12 | R512, R514 | Pas de mise sur ces seules lectures. R514 n'est pas une preuve d'économie (sa règle de bougies compte des échanges d'avant l'ordre) : R546, lancé à la main, décide | R512 : pas de plan à trois plateformes. R514 : on reste au coût taker |
| 21-12 / 06-01 | R521 (Deribit+HL) | Pas de mise sur ce seul résultat | Rien ne change |
| février-juillet 2027 | Regards complets de R509, R520, R524 (90 et 180 jours), lus par le même robot ; R512 se décide seul jusqu'au jour 180 | Décisions d'échelle, jamais une mise à elles seules : au-delà de 2 000 €, il faut un gain mesuré d'au moins environ 5 % par an | Un échec de R509 arrête toute mise Kraken |

- **Les lectures de 2027 faites à la main** (week-end, cuivre, volatilité, tendance, déblocages), avec la commande de chacune : [la page d'état](../STATUS.md), partie repliée. Tant que les robots GitHub tournent, les prix sont enregistrés seuls et une lecture peut attendre ; pas R569 ni R574 (Kraken ne garde qu'un an de financement), ni le calendrier de R1412 (une copie par jour).
- **Ajout du 09-12** (`december_decision_20261125.md`, addendum 12-09, écrit avant toute lecture) :
  - un FAIL qui suit un PASS l'emporte (le coupe-circuit d'une jambe arrête la mise) ;
  - le PASS de R510 suppose d'abord que tu confirmes ton accès aux dérivés Kraken EEA.

## 4. Ce que tu dois faire, et ne pas faire
- **Les ordres et l'argent sont à toi** (`AGENTS.md`). Aucun robot ne passe d'ordre.
- **La mise 1 est une calibration, pas un revenu.** Elle mesure les vrais remplissages, le vrai financement, les
  transferts et la fiscalité.
  - Le gain attendu est d'environ 40-50 € par an au-dessus du cash, après impôt et vrais coûts
    (`december_decision_20261125.md:22-24`).
  - Un regard de 30 jours ne fixe pas le niveau : son erreur type est d'environ 9,5 points par an.
- **Le détail de la mise 1** (§3 de la page de décision) :
  - 2 000 € en tout, partagés entre Kraken (EEA) et Hyperliquid ;
  - levier 1,5x au plus, marge croisée sur les deux comptes, jamais isolée ;
  - arrêt à −25 % de la mise, ou au coupe-circuit de R509 (net cumulé sous −3 %).
- **N'y mets que de l'argent dont tu acceptes de perdre la moitié d'un coup.** Une faillite de plateforme prend son
  dépôt d'un coup, et le stop ne la voit pas.
- **Un PASS seul ne suffit pas pour aller au-delà de 2 000 €.** Passer à 10 000 € demande un gain mesuré sur des
  jours nouveaux d'au moins environ 5 % par an après décroissance. Avec la tendance actuelle, ce seuil pourrait ne
  jamais être atteint.

## 5. Ce qui reste ouvert (où reprendre)
- **Les PT Pendle tenus à l'échéance (R549, puis R551) : verdict OUVERT.**
  - R549 est un ARTEFACT (unités ; ne jamais le relancer). R551 le refait avec la seule correction d'unité. Il a été
    gelé le 09-12 après deux critiques et a tourné une fois ([FINDINGS](../../experiments/pendle_pt_fix_v1/FINDINGS.md),
    relu par un troisième critique).
  - Le filtre de l'agent (PT de stablecoins sur Ethereum, taux ≥ 8 %) promettait 2,76 pb par jour.
  - La lecture 2 en garde 0,84 (0,17 € par jour sur 2 000 €). Son intervalle à 90 % (−1,88 à +2,71) contient le
    cash et la barre : on ne peut pas trancher.
  - Les marchés qui ont un historique gardent +2,03 pb, ceux que l'API ne liste plus −2,55 : le signe dépend d'eux.
    Les faillites de novembre 2025 (Stream, Elixir, Yala, YieldFi) font les pertes visibles.
  - La lecture stricte (−14,4) compte à zéro 29 sorties sans prix. La lecture 2 en met 11 au pair, par défaut.
  - **Pas de lane papier R552** : le PREREG de R549 la réservait à un « prometteur ». Le relevé Pendle quotidien
    continue seul (branche `claude/pendle-data`).
  - Ce qui trancherait : un second prix de sortie (une cotation DEX à l'échéance) pour les 29 sorties sans prix et
    les marchés retirés de l'API.
  - La suite : un choix des émetteurs selon leur risque de faillite (ligne PT1 du registre), mesuré sur ce que Pendle
    liste vraiment (R550 ci-dessous mesure une autre population).
- **R550, le taux de faillite des stablecoins : fait le 09-12** (une mesure, sans verdict d'argent ;
  [FINDINGS](../../experiments/stable_failure_v1/FINDINGS.md), relu par deux critiques après le passage).
  - Les pièces de base du livre PT : 2 faillites en 74 pièces-années, soit 2,7 % par an (intervalle 0,3-9,7 %).
    Toutes les stablecoins en dollars : 12,6 % par an (8,9-17,3 %), et chaque année depuis 2021 en compte.
  - **Ce n'est pas le risque du livre PT.** Sur les quatre émetteurs qui ont coûté de l'argent à R551 (Elixir, YieldFi,
    Yala, Stream), la classe mesurée n'en contient qu'un. Les autres sont des jetons « enveloppes » ou absents de la
    liste de DefiLlama. Le livre a perdu 3 à 6 fois ce que 2,7 % prédit ([dossier PT](../methods/pendle_pt.md),
    « Rung d »).
  - Ne jamais relancer R550 (la sonde est hors du dépôt, et son empreinte changerait).
- **Deux pistes de faible priorité, lues le 09-12** (`docs/reviews/room_20261209/reader_okx_hodler.md`) :
  - l'échéance trimestrielle d'OKX et de Binance (moyenne de l'indice de 07:30 à 08:00 UTC ; OKX montre aussi une
    page à une heure). La vérification la moins chère est une donnée : l'historique public des prix de livraison
    d'OKX contre la moyenne de l'indice sur 30 minutes et sur une heure, échéances avant le 18-11 ;
  - les airdrops HODLer de Binance (jetons versés une heure avant l'ouverture). La même famille que M297, dont le
    short de cotation était nul (R188, R189).
- **Deux lanes lancées en parallèle le 09-12 à 22:18 UTC** (deux sessions Claude Code sur le dépôt, chacune sur sa
  branche, avec une PR brouillon vers `claude/yo-9a1k5w`) :
  - **R553**, la décote des LST sur Binance (WBETH/ETH, BNSOL/SOL ; la piste GE1 tirée de Gemini) : **fait et
    fusionné le 09-12** ([FINDINGS](../../experiments/lst_discount_v1/FINDINGS.md), relu par un critique avant le gel et
    un après).
    - Réussi sur la règle gelée, dans l'échantillon (données jusqu'au 17-11, déjà vues) : un ordre passif d'achat de
      BNSOL 30 pb sous sa valeur, revendu à sa valeur, ajoute +0,92 pb par jour (0,18 € sur 2 000 €) au capital au
      repos, aux frais Binance payés en BNB (0,075 % par côté).
    - Si l'on ne compte que les remplissages sûrement complets : +0,47 pb par jour, avec peu de preuves. WBETH
      tombe sous la barre et s'épuise (3 aller-retours en 2026).
    - À 2x les frais, tout est à zéro. Le capital au repos doit être du SOL, couvert, et non du cash : son rendement
      n'est pas mesuré.
    - Cela corrige le pilote du 08-12 (« plutôt fermé ») : le pilote payait l'écart achat-vente qu'un ordre passif
      encaisse.
    - Ce que cela gagne : une lane papier sur BNSOL après la fenêtre scellée, qui mesure la taille de chaque
      remplissage. Pas d'argent.
  - **R554**, un second prix de sortie pour les PT Pendle que R551 n'a pas pu valoriser : **fait et fusionné le
    10-12** ([FINDINGS](../../experiments/pendle_exit2_v1/FINDINGS.md), relu par deux critiques). Il valorise 7 des 29
    sorties. R551 reste OUVERT : la lecture 2 passe de +0,84 à −0,12 pb par jour, mais presque toute la baisse vient
    de trois cotations sur un seul pool mince. La suite : les pools Uniswap v4 (174 des 213 listés), non cotés ici.
- **Deux autres lanes lancées le 09-12 à 22:49 UTC**, de la même façon :
  - **R555**, la lane papier de BNSOL : **gelée et fusionnée le 10-12** ([PREREG](../../experiments/lst_fwd_v1/PREREG.md),
    relu par un critique, 4 points bloquants corrigés).
    - La règle de R553 (BNSOL −30/0), inchangée, sur des données qui commencent le 11-12-2026. Un aller-retour ne
      compte que si au moins 15 BNSOL ont traversé les deux prix.
    - Point d'étape le 13-06-2027 (il ne peut qu'arrêter) ; lecture finale le 13-12-2027 : PROMETTEUR à 0,39 pb par
      jour ou plus avec au moins 8 aller-retours complets, MORT sous 0,20. Puissance 0,56-0,64.
    - Elle se lit seule : `.github/workflows/claude-lst-fwd-read.yml` télécharge les fichiers publics de Binance à la
      date et écrit `experiments/lst_fwd_v1/results/`. **À surveiller :** GitHub coupe les tâches planifiées d'un dépôt
      public après 60 jours sans activité. Si rien n'est écrit dans `results/` au 15-06-2027, lance le workflow à la
      main (onglet Actions, « Run workflow ») ; il ne lit que l'étape due.
    - Attention : sur 2026 seul, le rendement de R553 en remplissages complets était 0,36 pb par jour, sous la barre.
  - **R556**, le taux de faillite des actifs dans lesquels les PT de Pendle sont libellés (la population que R550 ne
    couvre pas ; résout F150), branche `claude/pendle-hazard-r556`, identifiants F156-F160 et L110.
  - **Le 09-12 à 22:52, la limite d'usage de 5 heures du compte a arrêté les quatre sessions** (L111). R554 et R555
    ont été relancées le 10-12 à 08:15 ; R554 est fini et fusionné. R556 a été faite le 10-12 par sa session (PR
    #104) et intégrée le 14-12 : 12,3 % de faillites par an-pièce (15,0 % pendant la vie des marchés).
  - Lis d'abord le corps de chaque PR : la ligne de rendement, la table par année, le verdict, le maillon faible.
    Ne fusionne une PR qu'après qu'un critique a lu ses chiffres (c'est écrit dans la PR).
- **Le registre des questions ouvertes** : `docs/reviews/open_questions.md`. Chaque ligne y a sa prochaine étape.
- **Les leçons** : `docs/LESSONS.md` (la plus récente en haut). La dernière revue de soi est
  `docs/reviews/self_review_20261209.md`.

## 6. Reprendre avec un autre agent
- **Les règles valent pour tout agent :**
  - `AGENTS.md` (l'argent, les fichiers gelés, les journaux en ajout seul) ;
  - `CLAUDE.md` (la méthode) ;
  - `docs/archive/GEMINI_BRIEF.md` (une file de tâches prête) ;
  - `docs/guides/ROOM.md` (comment un autre agent livre son travail sans conflit, par un dépôt séparé et une PR brouillon).
- **L'agent gratuit déjà branché** (`.github/workflows/free-ai-agent.yml`). Écris un commentaire sur une issue du
  dépôt avec `/gemini` (ou `/cohere`) suivi de ta demande. Il faut que la clé `GEMINI_API_KEY` (ou `COHERE_API_KEY`)
  soit enregistrée dans les secrets du dépôt (Settings → Secrets and variables → Actions). Je ne peux pas voir si
  elle l'est.
  - Commence par lui demander de lire `AGENTS.md`, `CLAUDE.md` et `docs/archive/GEMINI_BRIEF.md`.
- **Si Claude revient,** la première chose à faire est `python scripts/lab_board.py`, puis la page LISEZMOI des
  lectures de décembre.
