# Top crypto traders reverse-engineered from their public trades: what they do, whether they last, and what a retail trader can copy (REVERSE track, R930, 2026-12-23)

## Résumé pour le propriétaire

**La réponse à votre question, en trois phrases.**
1. Les 100 meilleurs traders de GMX font surtout des paris dans un seul sens, tenus des jours ou des semaines
   (74 des 96 comptes classés gardent le même sens au moins 80 % du temps) : vendeurs persistants 24 %, tendance 23 %,
   acheteurs ou vendeurs simples 15 %, cassures de 20 jours 12 %, plus quelques règles rares (retour à la moyenne 5 %,
   base 3 %, rachat après une cascade de liquidations 2 %, vente des nouvelles cryptos 2 %, position couverte 1 %),
   9 % d'inexpliqués et aucun teneur de marché ; et ils ne restent pas bons, puisque l'année suivante leur ratio de
   Sharpe moyen vaut -0,08, soit zéro à l'erreur près.
2. Vous pourriez techniquement reproduire chacune de ces méthodes avec vos frais (0,045 % par ordre) et une heure de
   retard, mais aucune ne bat le Livret A (1,70 %/an net) de façon fiable : les trois copies gagnantes de l'année
   testée (cassure +46,8 %/an, carry +24,5 %/an, tendance +9,8 %/an) ne se distinguent pas du hasard (t de 0,2 à 1,2,
   il faudrait au moins 2), et les autres perdent, y compris la copie des 100 meilleurs avec une heure de retard
   (-2,4 %/an).
3. Partir du bas pour arriver en haut reste exceptionnel (9 comptes sur 126 675 partis de 1 000 $ ou moins, environ
   1 sur 14 000), et au total rien de ce que font ces traders ne justifie d'y mettre votre argent, qui reste au
   Livret A.

**Ce qu'on a fait.**
- **La source.** GMX est une plateforme de contrats perpétuels sur la blockchain Arbitrum, ouverte aux résidents
  français. Toutes les transactions de tous les comptes y sont publiques, y compris celles des perdants et des
  comptes abandonnés. Les pages de copy-trading d'OKX, Binance, Bybit ou Bitget ne montrent que les traders encore
  là aujourd'hui ; elles ont été écartées.
- **Le test.**
  - On a classé les traders sur une année, d'octobre 2024 à septembre 2025, selon la régularité de leurs gains
    semaine après semaine. Le classement porte sur 4 935 comptes actifs au moins 8 semaines.
  - On a gardé les 100 premiers, puis on a regardé l'année suivante, d'octobre 2025 à septembre 2026.
  - Les règles ont été figées avant de regarder le résultat, et le résultat a été lu une seule fois. Aucune donnée du
    1er octobre 2026 ou après n'a été lue.
- **La comparaison.** Chacun des 100 est comparé à 5 traders qui lui ressemblaient pendant l'année de sélection :
  même volume, même taille, même nombre de semaines actives.
- **Le décodage.** On a comparé les positions de chaque trader, heure par heure, à 10 règles connues : tendance sur
  1, 7 ou 30 jours, retour à la moyenne, carry, base, cassure de 20 jours, rachat après une cascade de liquidations,
  vente des nouvelles cryptos. On a aussi cherché trois profils : teneur de marché, position couverte, simple
  acheteur ou vendeur.
- **La copie.** On a fait tourner chaque méthode avec vos conditions :
  - 0,045 % de frais par ordre (le niveau de base d'Hyperliquid), sans remise ;
  - une heure de retard ;
  - le financement des contrats ;
  - la flat tax de 31,4 %.

  Le seuil à battre est le Livret A, 1,70 %/an net.

**Les stratégies trouvées chez les 100 meilleurs.**

| Type (nom technique) | En clair | Part du top 100 | Copie à vos coûts, année de test | Verdict |
|---|---|---|---|---|
| Vendeurs persistants (CARRY) | presque toujours à découvert, à une période où les acheteurs payaient le financement | 24 % | +24,5 %/an (t 0,50) ; -7,6 %/an à frais triplés | sous le seuil |
| Tendance (TSMOM) | du côté de la tendance de 30 jours (16), 7 jours (6) ou 1 jour (1) ; 20 sur 23 à l'achat | 23 % | +9,8 %/an (t 0,23) ; -10,5 %/an à frais doublés | sous le seuil |
| Acheteurs simples (BETA long) | toujours à l'achat | 14 % | -23,5 %/an (avec le vendeur simple) | perte |
| Cassures (BREAKOUT 20 j) | à l'achat après un plus haut de 20 jours, à la vente après un plus bas | 12 % | +46,8 %/an (t 1,18) | sous le seuil |
| Inexpliqués (UNKNOWN) | les plus actifs, dans les deux sens | 9 % | pas de règle ; copier leurs positions : -8,5 %/an (calcul fait après coup) | perte |
| Retour à la moyenne (MR) | contre un mouvement inhabituel des dernières 24 heures | 5 % | -64 %/an | perte |
| Marché sans prix de référence | aucun prix Binance pour leurs cryptos | 4 % | non testé | — |
| Base (BASIS) | parient que l'écart entre le contrat et le prix comptant (BTC, ETH) revient à sa moyenne | 3 % | -197 %/an | perte |
| Rachat après cascade (CASCADE_FADE) | à l'achat pendant 24 h après une heure de chute brutale | 2 % | trop peu de traders pour tester | — |
| Vente des nouvelles cryptos (LISTING) | à découvert sur les marchés qui viennent d'ouvrir | 2 % | trop peu de traders pour tester | — |
| Vendeur simple (BETA short) | toujours à découvert | 1 % | dans la ligne des acheteurs simples | perte |
| Position couverte (HEDGED) | à l'achat sur une crypto, à la vente sur une autre | 1 % | non testé | — |
| Teneur de marché (TWO_SIDED) | acheter et vendre en continu pour gagner l'écart | 0 % | — | absent |

- **Ce que veulent dire ces étiquettes.** Quand une règle reste du même côté presque toute l'année, on ne peut pas
  savoir si le trader la suivait ou s'il gardait simplement sa position. Par exemple, la règle « carry » était
  vendeuse 94 % du temps sur le bitcoin pendant l'année de sélection. Les 24 « carry » sont donc surtout des vendeurs
  persistants.
- **Aucun teneur de marché.** Sur GMX, ce métier n'existe pas pour les traders, car il n'y a pas de carnet d'ordres.
- **Les règles collent mal.** Elles expliquent de 2 % à 29 % des positions pendant l'année de sélection (médiane par
  type), et rien l'année suivante.

**Ce qu'ils ont réussi à prédire.**
- **Rien à court terme.** Une minute après leurs ordres, le prix n'avait pas bougé en leur faveur (-0,003 %).
- **Pendant l'année de sélection, leur gain venait de positions tenues longtemps.** Le prix allait dans leur sens un
  jour après leurs ordres (+0,37 %) et une semaine après (+0,77 %). Mais c'était une année de hausse : le bitcoin est
  passé de 63 300 à 114 000 $.
- **L'année suivante, cet avantage a disparu.** Une heure après leurs ordres, le prix allait contre eux (-0,18 %).
  Une semaine après, -0,48 %, un écart qui n'est pas significatif.
- **Les 9 inexpliqués.** Ce sont les plus actifs : 6 656 transactions en un an à eux neuf. Leurs prévisions à un jour
  marchaient pendant l'année de sélection (+0,25 %) et se sont retournées ensuite (-0,54 %).

**Les meilleurs restent-ils les meilleurs ? Non.**
- **Ils ne gagnent rien l'année suivante.** Leur ratio de Sharpe moyen vaut -0,08. Sur leur capital, ils font
  +10,5 %/an, mais ce chiffre ne se distingue pas du hasard (t = 0,65). Le trader médian a gagné 0 $, 28 des 100 ont
  gagné de l'argent, et 39 % ont arrêté de trader.
- **Leurs semblables ont beaucoup perdu.** Les traders qui leur ressemblaient pendant l'année de sélection ont perdu
  47,7 %/an. Les « meilleurs » perdent donc moins que leurs semblables, et cet écart est réel (z = 3,75). Mais ce
  n'est pas un gain.
- **Le classement affiché choisit des perdants.** Le classement que montre GMX, celui du plus gros gain en dollars,
  choisit des traders qui perdent ensuite : Sharpe moyen -0,32. Ce résultat tient même après la correction pour les
  nombreux tests faits (p = 0,006).

**Qu'est-ce que vous pourriez reproduire ?**
- **Techniquement, tout.** Les méthodes sont simples, et ni les frais ni la vitesse ne sont le problème :
  - passer l'ordre une minute au lieu d'une heure après le signal ne change le signe d'aucun résultat (cassure :
    +45,9 % puis +47,4 %/an sur le bitcoin, l'ether et le solana) ;
  - GMX exécute tout le monde au même prix d'oracle, à 0,1-0,2 point de base près du prix de Binance, donc les gros
    traders n'y ont aucun avantage d'exécution.
- **Mais aucune copie ne bat le Livret A de façon fiable :**

| Copie | Rendement, frais normaux | Frais triplés | t (il faut 2) | Verdict |
|---|---|---|---|---|
| Cassure de 20 jours | +46,8 %/an | +45,2 %/an | 1,18 | trop instable |
| Carry (vendeur quand les acheteurs paient) | +24,5 %/an | -7,6 %/an | 0,50 | trop instable |
| Tendance | +9,8 %/an | -30,8 %/an | 0,23 | trop instable |
| Copier les 100 meilleurs, une heure plus tard | -2,4 %/an | -3,0 %/an | -1,79 | perte |
| Acheteur ou vendeur simple | -23,5 %/an | -23,6 %/an | -0,47 | perte |
| Retour à la moyenne | -64 %/an | -133 %/an | -2,61 | perte |
| Base | -197 %/an | -520 %/an | -10,89 | perte |

- **En euros, sur 10 000 €** (hors effet de change euro-dollar) :
  - le Livret A rapporte 170 € par an, sans risque ;
  - copier les 100 meilleurs avec une heure de retard aurait fait perdre environ 240 € sur l'année testée ;
  - la cassure aurait rapporté environ 4 700 € avant impôt, mais l'incertitude est énorme : son vrai rendement
    pourrait se situer n'importe où entre environ -31 % et +125 % par an.
- **Une seule année de test.** Les gains de la cassure, du carry et de la tendance viennent tous de l'année testée,
  pendant laquelle le bitcoin est passé de 114 000 à 83 600 $. Il faudrait plusieurs années de test pour savoir si
  ces règles gagnent vraiment.
- **Le piège du copy-trading.** Copier ces mêmes 100 traders pendant l'année qui a servi à les choisir donne
  +19,2 %/an. L'année suivante, la même copie donne -2,4 %/an. Une page qui affiche le passé des « top traders »
  montre justement l'année qui les a fait choisir.
- **La taille de votre mise.** Pour une mise de 2 000 à 50 000 €, ces pourcentages ne changent pas dans ce calcul,
  car les frais y sont proportionnels. L'effet d'un ordre de 50 000 € sur le prix des petites cryptos n'a pas été
  mesuré.

**Partir du bas pour arriver en haut ?**
- **Le vrai chiffre.** 126 675 comptes ont démarré avec 1 000 $ ou moins entre juillet 2023 et juillet 2024. Sur
  l'année d'octobre 2024 à septembre 2025, 9 d'entre eux étaient dans le top 1 %, soit 0,007 %, environ 1 sur
  14 000.
- **L'illusion du survivant.** Si l'on ne regarde que les comptes encore actifs pendant cette année-là, on trouve
  0,117 %, 16,5 fois plus. 94 % des petits comptes avaient disparu entre-temps.
- **La génération suivante.** Sur 11 130 nouveaux petits comptes apparus entre octobre 2024 et juin 2025, aucun
  n'est entré dans le top 1 % de l'année suivante.
- **Le profil des 9 gagnants.** Ils avaient démarré plus gros que les autres petits comptes (100 $ contre 5,60 $ en
  médiane), avec plus de volume (997 $ contre 28 $) et plus de levier (5 contre 2). C'est une description
  de 9 comptes, pas une recette.
- **Ce que ce test ne dit pas.** Il ne permet pas de savoir si les comptes qui leur ressemblaient au départ ont mieux
  réussi que les autres : avec 9 gagnants seulement, il n'y a pas assez de données pour trancher.

**Ce que cela change pour vous.**
- **Rien à copier.** Votre argent reste en liquidités (Livret A), et ce travail n'ajoute aucune stratégie à essayer.
- **Méfiez-vous des classements et des pages « copiez les meilleurs ».** Sur GMX, le classement en dollars choisit
  des perdants, et les gains affichés sont ceux de l'année qui a servi à choisir les traders.
- **Ce que ce travail ne couvre pas.**
  - Il ne couvre que GMX, avec une seule année de test.
  - Il ne dit rien des traders des bourses à carnet d'ordres comme Hyperliquid, où la tenue de marché et les remises
    de frais existent. Ce volet n'a pas été testé.

---

## 1. Question and scope
- **Owner's question (2026-12-23).** On the known platforms, look at the top traders. From their public trades and
  positions, work out:
  - which strategy they run, and what they managed to predict;
  - whether a person without their fee tier, latency or capital could reproduce it;
  - what the traders who grew from a small account did.
- **The track.** A separate, sequential track with its own sub-agents (brief `campaign/briefs/REVERSE.md`). It ran in
  six steps: REV-MAP, REV-DATA, REV-PREREG, REV-READ, REV-REVIEW and REV-REPORT (this page). The lane is
  [`experiments/x_revtop_v1`](../../experiments/x_revtop_v1/FINDINGS.md), R930, DONE/NULL with 1,285 trials.
- **Who the bar is for.** A French resident with 2k-50k EUR, not a trading professional. The bar has four parts:
  - Hyperliquid tier-0 taker costs, 4.5 bp per side, with no rebate;
  - latency of seconds to minutes (the clones fill 1 hour late, with a 1-minute label);
  - the 31.4% flat tax on gains;
  - the Livret A at 1.70%/yr tax-free ([`eur_base_20261223.md`](eur_base_20261223.md)).
- **Data cut.** No venue row at or after 2026-10-01 was requested or read. Requests were bounded at request time
  (`timestamp _lt 1790812800`, windows with `to` <= 1790812800, and monthly zips up to 2026-09). Pool files were read
  with pyarrow filters. No current leaderboard or copy-trading list was used to select or score anyone.

## 2. Data and design
- **Source choice** ([`rev_map_20261223.md`](rev_map_20261223.md)). GMX v2 on Arbitrum is the only free source probed
  that keeps every trader's complete, timestamp-bounded history before the cut, with losers and quitters included:
  - the first trade is on 2023-07-13;
  - there are 5,558,066 position changes before 2026-10-01;
  - server-side PnL is available for any past window.

  GMX executes at an oracle price, so the owner gets the same execution as a top trader. Copy-trading pages show
  today's survivors only. Drift's archive is empty. dYdX lists no traders.
- **Collection** (REV-DATA; [`docs/provenance/rev_gmx_20261223.json`](../provenance/rev_gmx_20261223.json)).
  - The data are `periodAccountStats` for every account in each window, plus fills and position changes for 960
    accounts sampled on formation rows only.
  - There were 1,375 bounded requests, each logged with URL, body, time and sha256.
  - Checks against a second source:
    - 24 of 24 formation fills match their Arbitrum receipts;
    - summed fill `base_pnl_usd` equals the frame's `realizedPnl` within 1% for 960 of 960 accounts.
- **Windows.** They were fixed in the REV-DATA handoff before any evaluation statistic:

  | Segment | Dates |
  |---|---|
  | pre | 2023-07-13..2024-09-30 |
  | formation | 2024-10-01..2025-09-30 |
  | evaluation | 2025-10-01..2026-09-30 |

- **Freeze.** [`PREREG.md`](../../experiments/x_revtop_v1/PREREG.md) (sha256 995a314d…) was frozen in commit
  3cf2d4ea7, with forecasts F950-F957 in the same commit. The power section used formation rows only.
- **Read.** The read ran once, at 2026-12-23T19:35:36Z, with `scripts/run_x_revtop.py read`. Its code was committed
  before the read, in bf9116861.
- **Prices for T2 and T3.** Binance USD-M 1h bars:
  - 49 symbols were fetched, months 2024-08..2026-09
    ([`docs/provenance/rev_px_20261223.json`](../provenance/rev_px_20261223.json));
  - BTC, ETH and SOL come from the pool;
  - 51 of the 53 GMX index symbols map to Binance.

## 3. Do top traders keep winning? (T1, decisive: NULL)
- **Top group.** The 100 accounts with the best formation weekly mark-to-market t, among the 4,935 accounts with at
  least 8 active weeks.
- **Controls.** The 5 nearest accounts for each, by Mahalanobis distance on log volume, log capital and active
  weeks, drawn from the 4,685 eligible accounts outside the top 250.
- **Outcome.** Each account's annualized Sharpe ratio of weekly pnl over the 52 evaluation weeks, net of the costs
  it paid. An account with no record counts as 0, so there is no survivor filter.
- **Test.** A week-block bootstrap (block 4, 2,000 draws). PASS needs both TOP and DIFF to have z >= 2.

| Group | TOP | CTRL | DIFF | z TOP | z DIFF |
|---|---|---|---|---|---|
| **Primary, top 100** | **-0.081** | **-0.339** | **+0.258** | **-0.96** | **+3.75** |
| Top 50 | -0.040 | -0.277 | +0.237 | -0.48 | +2.95 |
| Top 250 | -0.163 | -0.308 | +0.144 | -1.60 | +1.90 |
| Costs x2 | -0.204 | -0.439 | +0.235 | -2.41 | +3.66 |
| Costs x3 | -0.329 | -0.517 | +0.188 | -3.76 | +3.08 |
| Leaderboard view: top 100 by formation USD pnl | -0.324 | -0.127 | -0.196 | -3.11 | -1.50 |
| Without the 5 best evaluation t | -0.184 | -0.335 | +0.151 | -2.05 | +2.33 |

- **Verdict: NULL.** TOP fails and DIFF passes. The intersection-union rule needs both, so the verdict is not
  REVERSAL either. The formation ranking separates traders who lose a lot from traders who lose little. It does not
  pick traders who earn.
- **Money view (L2).** Equal-weight return on capital:
  - top: +10.5%/yr (NW t 0.65);
  - controls: -47.7%/yr (t -2.37);
  - difference: +58.2%/yr (t 3.49).

  At 2x and 3x costs the top makes -12.4% and -33.8%/yr.
- **USD totals (L5).** The top 100 made +100,281 USD in total. Their controls made -579,435 USD (the mean of 5,
  summed). The median top account made 0, and 28 of the 100 made a profit.
- **Individual skill.** BH at q = 0.10 finds 0 of 100. Barras-Scaillet-Wermers over the 4,935 eligible accounts:
  pi0 1.00, skilled share 0.0%.
- **Attrition.** 39% of the top 100 quit, against 44% of the controls.
- **The leaderboard view.** TOP is -0.324 (z -3.11).
  - Its one-sided p is 0.0009, and 0.006 after Holm over 11 tests: the 10 label tests in FINDINGS plus this one.
  - Formula: one-sided normal p (Φ(z) for this negative claim, 1 - Φ(z) for each DIFF), then Holm step-down.
  - Inputs: `results/t1.json`. This was recomputed for this page, and the 10 label values equal FINDINGS.
  - Ranking by USD pnl, which is what GMX's leaderboard shows, picks accounts that then lose. FINDINGS reads them
    as large risk takers, as in R450 (Hyperliquid vaults chosen on their record) and the priors M164/M166.

## 4. What the top traders do (T2 catalog, label)
- **Typing.** It uses formation hours only, in the frozen order TWO_SIDED, HEDGED, RULE (agreement >= 0.30 at
  coverage >= 0.30), BETA, UNKNOWN.
- **The rule library.** Ten sign rules on Binance 1h bars:
  - TSMOM on 1, 7 and 30 days;
  - MR on 1 h and 1 d;
  - CARRY, which is minus the sign of the trailing 24 h funding;
  - BASIS, for BTC and ETH;
  - BREAKOUT on 20 days;
  - CASCADE_FADE;
  - LISTING_SHORT.

| Type | Share of top 100 | Eval t mean / median | R2 in / out of sample | Clone verdict (T3) |
|---|---|---|---|---|
| CARRY (short holders while funding > 0) | 24% | +0.40 / +0.20 | 0.04 / -0.42 | BELOW_HURDLE |
| TSMOM (16 on 30 d, 6 on 7 d, 1 on 1 d) | 23% | -0.27 / 0.00 | 0.07 / -0.23 | BELOW_HURDLE |
| BETA_LONG | 14% | -0.44 / 0.00 | 0.07 / -0.05 | LOSS (BETA family) |
| BREAKOUT_20d | 12% | -0.25 / 0.00 | 0.06 / -15.6 | BELOW_HURDLE |
| UNKNOWN | 9% | -0.67 / -1.02 | 0.04 / -0.17 | no clone; MIRROR by type -8.5%/yr (post hoc) |
| MR (all on MR_1d) | 5% | -0.14 / 0.00 | 0.04 / -0.31 | LOSS |
| NO_MAPPED_MARKET | 4% | +0.40 / +0.28 | n/a | not cloned |
| BASIS | 3% | -1.09 / -0.93 | 0.29 / -0.55 | LOSS |
| CASCADE_FADE | 2% | -0.67 / -0.67 | 0.08 / -0.13 | not cloned (< 3 traders) |
| LISTING (short new markets) | 2% | +1.95 / +1.95 | 0.19 / -0.13 | not cloned (< 3 traders) |
| BETA_SHORT | 1% | +1.24 | 0.02 / -1.57 | LOSS (BETA family) |
| HEDGED | 1% | +2.50 | 0.08 / -0.07 | not cloned |
| TWO_SIDED (market making) | 0% | n/a | n/a | n/a |

- **One direction dominates.**
  - 59 of the 71 rule-typed traders hold one side in at least 80% of their exposure hours.
  - With the 15 BETA traders, 74 of the 96 typed accounts are one-side holders.
  - The CARRY signal was short in 94% of BTC and 92% of ETH formation hours, so the 24 CARRY traders are mostly short
    holders.
  - 20 of the 23 TSMOM traders are long.
  - When a rule's signal is this persistent, the library cannot tell a rule follower from a one-side holder. The RULE
    labels therefore describe the direction held, not a rule shown to be followed (REV-READ disclosure 4,
    REV-REVIEW finding 6).
- **No market making.** The median AR(1) of hourly exposure is 0.99, and every trader is in the 0.80-1.00 range. GMX
  has no order book, so no account there can earn a maker rebate.
- **Low and unstable fit.** The median in-sample R2 is 0.02-0.29 by type. Every type's median out-of-sample R2 is
  negative.

## 5. What they predicted (markouts, execution, timing; labels)
- **Short horizons carry no information.** These are BTC/ETH/SOL fills on 1-minute bars, in formation:

  | Horizon | Markout | t |
  |---|---|---|
  | 1 m | -0.3 bp | -0.6 |
  | 5 m | -1.4 bp | -1.8 |
  | 1 h | +1.9 bp | 0.9 |
  | 1 d | +37.3 bp | 3.6 |
  | 7 d | +77.0 bp | 2.8 |

  The formation gains came from holding over days in a rising year. BTC went from 63,309 to 113,989 USD, Binance
  close.
- **The edge did not persist.** In evaluation the same fills give:
  - 1 h: -17.8 bp (t -3.7);
  - 1 d: +5.4 bp (t 0.4);
  - 7 d: -47.8 bp (t -1.1).

  On all mapped markets, the evaluation markouts are -22.5 bp at 1 h (t -3.3) and -27.9 bp at 1 d (t -2.0).
- **No execution advantage.** GMX's own execution price (the post hoc `oracle_exec` variant) is within 0.1-0.2 bp of
  the Binance 1-minute close in both windows. The frozen oracle formula is wrong on decreases, so FINDINGS reports it
  only as a labelled artefact.
- **Timing.** 70% of the top 100 have a non-uniform UTC hour profile. No type concentrates its fills on US macro
  releases: the median lift is 0.36-2.06 by type.
- **The 9 UNKNOWN traders.** They are the most active: 6,656 formation fills between them. In formation they gain
  +25 bp at 1 d (t 2.2). In evaluation they lose -54 bp at 1 d (t -4.4). They have the worst evaluation t of the
  large types (median -1.02).

## 6. Can a retail trader reproduce it? (T3, label)
- **Clone design.**
  - Each clone holds equal capital per (trader, market) leg at 1x notional.
  - The signal at the close of hour h is filled at the close of hour h + 1.
  - Costs are 4.5 bp per side at 1x, 9 bp at 2x and 13.5 bp at 3x, plus Binance funding.
  - The window is the 52 evaluation weeks.
- **Hurdles.** After tax means x(1 - 0.314) when positive. The bars are cash at 1.13 bp/day, the stake bar at
  1.52 bp/day and the Livret A at 1.70%/yr.
- **Verdict rule.** REPRODUCIBLE needs all three of:
  - an after-tax 1x net above the Livret A;
  - a 2x-cost net above 0;
  - an NW t of at least 2 after Holm across the 7 families.

| Clone family | Traders / legs | 1x %/yr | 2x %/yr | 3x %/yr | bp/day 1x | After tax 1x %/yr | NW t 1x | Holm p | Formation 1x %/yr (t), in sample | Verdict |
|---|---|---|---|---|---|---|---|---|---|---|
| BREAKOUT | 12 / 44 | +46.8 | +46.0 | +45.2 | +12.85 | +32.1 | 1.18 | 0.83 | +54.5 (1.29) | BELOW_HURDLE |
| CARRY | 24 / 76 | +24.5 | +8.4 | -7.6 | +6.72 | +16.8 | 0.50 | 1.00 | -6.1 (-0.10) | BELOW_HURDLE |
| TSMOM | 23 / 74 | +9.8 | -10.5 | -30.8 | +2.70 | +6.7 | 0.23 | 1.00 | +10.1 (0.24) | BELOW_HURDLE |
| MR | 5 / 11 | -64.0 | -98.5 | -133.0 | -17.58 | -64.0 | -2.61 | 1.00 | -17.4 (-0.52) | LOSS |
| BASIS | 3 / 11 | -197.1 | -358.7 | -520.3 | -54.15 | -197.1 | -10.89 | 1.00 | -123.5 (-4.32) | LOSS |
| BETA (14 long, 1 short) | 15 / 41 | -23.5 | -23.6 | -23.6 | -6.46 | -23.5 | -0.47 | 1.00 | +57.3 (1.06) | LOSS |
| MIRROR (all 100, own exposure, 1 h late) | 100 / 297 | -2.4 | -2.7 | -3.0 | -0.66 | -2.4 | -1.79 | 1.00 | +19.2 (6.54) | LOSS |

- **No family is REPRODUCIBLE**, so F954 resolves 0.
  - BREAKOUT, CARRY and TSMOM are positive at 1x. All three exceed cash (1.13 bp/day) and the stake bar
    (1.52 bp/day) at 1x, TSMOM by the least (+2.70 bp/day). But their t is 0.2-1.2.
  - CARRY turns negative at 3x costs, and TSMOM at 2x.
  - BREAKOUT's 95% interval at 1x is about -31% to +125%/yr. That is the mean ± 1.96 x mean / t, with 46.8 / 1.18
    giving a standard error of 39.7%/yr.
- **One falling year.** All three positive clones made their gains in one evaluation year, in which BTC fell from
  113,989 to 83,577 USD.
  - No beta decomposition is in the lane's code (REV-REVIEW finding 7).
  - The independent review regressed the weekly 1x series on BTC's weekly return. It found:

    | Clone | BTC beta | NW t | Part of the %/yr explained by beta |
    |---|---|---|---|
    | CARRY | -0.71 | -4.3 | about 14.5 of 24.5 |
    | BREAKOUT | -0.21 | -0.7 | about 4.3 |
    | TSMOM | -0.20 | -0.6 | about 4.0 |

  - Source: `campaign/handoffs/REV-REVIEW.md`, finding 7. This regression was not rerun here.
- **Latency does not matter.** Filling BTC/ETH/SOL legs 1 minute after the signal instead of 1 hour changes no
  family's sign (`results/t3.json`, `label_btc_eth_sol`):
  - BREAKOUT: +45.9 -> +47.4%/yr;
  - CARRY: +28.2 -> +29.9%/yr;
  - TSMOM: +26.6 -> +28.6%/yr;
  - MR: -68.6 -> -48.9%/yr;
  - BASIS: -271 -> -194%/yr;
  - BETA: -21.3 -> -21.0%/yr;
  - MIRROR: -3.1 -> -2.9%/yr.

  The owner's latency is not what separates him from these traders.
- **The copy-trading trap.** Copying the same 100 accounts on the year they were chosen gives +19.2%/yr (t 6.54). Out
  of sample, the copy gives -2.4%/yr (t -1.79). This is the survivorship that copy-trading pages show.
- **Stake size.** The model's costs are proportional, so the percentages do not depend on a 2k-50k EUR stake. Price
  impact for a 50k EUR order on thin markets was not measured.

## 7. From the bottom to the top (T4, label)
| Cohort | Small-start accounts | Reach top 1% | Rate (Wilson 95%) | Survivor-only rate | Reach 100k USD capital |
|---|---|---|---|---|---|
| Primary: first month 2023-07..2024-07, capital <= 1,000 USD in the first 3 months -> formation | 126,675 | 9 | 0.0071% (0.0037-0.0135%) | 9 / 7,668 = 0.117% | 13 (0.010%) |
| Replication: new in formation -> evaluation | 11,130 | 0 | 0% (0-0.035%) | 0 / 1,094 | 3 (0.027%) |

- **Survivorship.** Counting only the accounts still visible a year later inflates the rate 16.5-fold. 94% of small
  starters had no formation record at all.
- **The primary cohort is in sample.** It is scored on the formation window, which REV-DATA ranked and REV-PREREG
  summarised before the T4 definitions were written (REV-REVIEW finding 3). The replication cohort, 0 of 11,130, is
  the out-of-sample check.
- **Lookalikes are uninformative** (REV-REVIEW finding 1, fixed in FINDINGS in cb907e363).
  - With 9 winners and 20 neighbours each, the lift can only be 0 or at least 78.
  - 0 of 180 neighbour slots is consistent with a lift up to about 235.
  - The test cannot say whether early behaviour marks future winners.
- **Early medians.** These describe 9 accounts and are not a tested marker. Winners against all small starters:
  - first capital: 100 against 5.6 USD;
  - first volume: 997 against 28 USD;
  - leverage: 5.0 against 2.0.

## 8. Forecasts (written at the freeze)
| Id | Event | p | Outcome |
|---|---|---|---|
| F950 | T1 PASS | 0.20 | 0 |
| F951 | TOP > 0 | 0.50 | 0 |
| F952 | DIFF > 0 | 0.62 | 1 |
| F953 | At least 50 of the top 100 typed UNKNOWN | 0.40 | 0 (9) |
| F954 | At least one clone family REPRODUCIBLE | 0.08 | 0 |
| F955 | T4 base rate < 0.05% | 0.70 | 1 (0.0071%) |
| F956 | Lookalike lift >= 2 | 0.55 | 0 (the statistic had no power) |
| F957 | At least 5 BH discoveries at q = 0.10 | 0.30 | 0 (0) |

The resolve rows are F958-F965 in `registry/forecasts.csv`.

## 9. Independent review and open items
- **Verdict.** REV-REVIEW returned CHANGES_REQUESTED, with 1 blocking and 7 non-blocking findings (report:
  `campaign/handoffs/REV-REVIEW.md`).
- **What held.** The T1 NULL, the data cut (requests and reads), T1 selection, the signal and fill timing, and the
  survivorship handling all held.
- **Finding 1 (blocking): fixed.** The T4 lookalike lift was reported as a negative result. Commit cb907e363 rewrote
  it in FINDINGS as uninformative. No number, verdict or forecast resolution changed.
- **Findings 2-8 (non-blocking): applied to FINDINGS by the orchestrator before merge** (commit on `kiro/rev-track`,
  merged in #184; no number, verdict or resolution changed). This page handled them as follows:
  - **2. L4 flags are post-cut state.** The contract and EIP-7702 flags come from `eth_getCode` at the latest block, on
    2026-12-23, so they are post-cut chain state, and EIP-7702 status can date from after 2026-10-01. L4 is a label.
    Dropping the 27 EIP-7702 accounts moves TOP from -0.081 to -0.077.
  - **3. T4's primary cohort is in sample.** Said in section 7.
  - **4. Label Holm.** Recomputed here from `results/t1.json`, with the formula given in section 3. The values equal
    FINDINGS, and L9's TOP is quoted with its adjusted p.
  - **5. Uncounted trials.** R930's 1,285 trials leave out the post hoc and unplanned variants: MIRROR by type (39
    cells), the two oracle variants, the 1-minute latency label (14 cells) and the 10-test label Holm. Readers of
    `registry.program_trials()` should add them. `rounds.csv` is append-only, so the row stays as written.
  - **6. French T2 wording.** This page describes the RULE labels as one-side holding (section 4 and the French
    summary). FINDINGS' French bullets now say the same.
  - **7. Market-fall attribution.** This page says only that the gains came in one falling year, and quotes the
    review's beta regression with its source (section 6). FINDINGS now says the same.
  - **8. Data handling.**
    - (a) `scripts/run_x_revtop.py` loads `data/macro_calendar/releases.csv` whole, then drops rows at or after the
      cut in memory. 16 of its 232 rows are scheduled release times and URLs after the cut; they hold no venue rows
      and no values.
    - (b) The code that fetched GMX's `markets.ts` and `tokens.ts` is not in the repo. The manifest records both
      fetches: 19:10:00Z (sha256 0e3585de…) and 19:10:01Z (8268e708…).
- **Also found while writing this page.** FINDINGS' cost section says that only BREAKOUT and CARRY exceed cash and
  the stake bar at 1x. TSMOM does too, at +2.70 bp/day (`results/t3.json`). No verdict depends on it.

## 10. Limits and what was not checked
- **Scope.** This is GMX only.
  - GMX has no order book, so maker strategies, rebates and fee tiers are out of scope by construction.
  - Hyperliquid's 26 pre-cut Wayback leaderboard captures (REV-MAP's secondary source) were not used.
  - The complete Hyperliquid record is requester-pays, so it is out of scope.
- **Sample.** There is one evaluation year, with 100 top traders and 5 controls each. T2 typed 96 of them; 4 trade
  only markets without a Binance price.
- **Not checked:**
  - a second price source for the 49 fetched symbols;
  - each GMX market's index token against on-chain market data;
  - the pre-cut GMX fee schedule (the fee pages were read live, but each fill records the fees actually paid);
  - price impact at a 50k EUR size;
  - the EUR/USD exchange effect on a EUR stake.

## 11. What it changes
- **For the owner.** Nothing to copy. Real money stays in cash, and no lane is added to the forward queue.
- **For the lab.**
  - The top-trader idea joins the lab's other negative evidence on copying and ranking:
    - R450 NULL (Hyperliquid vaults chosen on their record);
    - R205, R211, M127 and M129, all NULL (aggregate "top traders against the crowd" positioning);
    - R561 (REGISTERED/PENDING, other session), where OKX's own ratio ranked its copy-trading leads in reverse.
  - The one stable fact is a selection effect, not a payer: a formation ranking on weekly t avoids the heaviest
    losers (DIFF +0.258, z 3.75). A dollar leaderboard picks them (TOP -0.324).
  - M065 (Hyperliquid top-trader mirror) stays BLOCKED. The Wayback captures could unblock a T1/T4 cross-check on the
    owner's venue in a new lane.

## 12. Records
- **Ids used.**
  - R930;
  - F950-F957, with resolve rows F958-F965;
  - M1330-M1333 (TESTED).
- **Ids returned unused.** R931-R938, F966-F999 and M1334-M1348.
- **Commits on `kiro/rev-track`.**

  | Commit | Step |
  |---|---|
  | 12d7dd5cd | REV-MAP |
  | abc96d5dd | REV-DATA |
  | 3cf2d4ea7 | freeze |
  | bf9116861 | read code |
  | 925b0a843 | read |
  | cb907e363 | review fix |
  | this page | REV-REPORT |

- **Code.**
  - `lab/revgmx.py`, `lab/revtop.py` (frozen) and `lab/revtop_clone.py`;
  - `scripts/rev_map_probe.py`, `scripts/rev_gmx_fetch.py`, `scripts/x_revtop_power.py`, `scripts/run_x_revtop.py` and
    `scripts/x_revtop_posthoc.py`.
- **Known-answer tests.** `tests/test_revgmx.py` (4), `tests/test_revtop.py` (11) and `tests/test_revtop_clone.py`
  (15).
- **Data.** `data/rev_gmx_20261223` (764 MB) and `data/rev_px_20261223` (44 MB), both linked into the pool with their
  provenance records.
- **Reproduce:**
  ```
  PY=.venv/bin/python
  $PY -m unittest tests.test_revgmx tests.test_revtop tests.test_revtop_clone
  $PY scripts/run_x_revtop.py read    # refuses: results/.read_started exists (the read ran once)
  ```
