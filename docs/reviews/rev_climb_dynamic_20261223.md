# How GMX traders climbed to the top, how long a climb lasts, and a weekly switch to the decoded strategy that is currently working (REVERSE-3 track, R932 and R933, 2026-12-24)

## Résumé pour le propriétaire

**Votre demande, et ce qu'on a étudié.** Il ne s'agit pas de copier des traders. Vous vouliez comprendre, à partir de
leurs courbes de gains et de leurs ordres, quelle stratégie suivaient les traders montés en haut du classement, quelle
information venait avant leurs entrées, combien de temps dure une montée, puis tester une stratégie dynamique qui passe
chaque semaine à la stratégie décodée qui marche en ce moment. On a étudié la stratégie et l'information, jamais la
personne : aucun compte n'est nommé. Les données viennent de GMX, une plateforme de contrats perpétuels sur la
blockchain Arbitrum où chaque ordre est public, d'août 2023 à septembre 2026. Aucune donnée du 1er octobre 2026 ou
après n'a été lue, et chaque test a été figé avant qu'on regarde son résultat.

**Les réponses en bref.**
1. **Pendant leur montée**, les grimpeurs passent plus d'ordres et renforcent plus souvent une position déjà ouverte que
   des comptes qui leur ressemblaient, sans prendre plus de levier. Les données publiques du marché n'expliquent
   presque rien de leurs entrées (2 % de mieux que le hasard). Leurs paris placés juste avant de gros mouvements
   imprévus, en 2024-2025, viennent de 5 comptes : information privée ou chance, on ne peut pas trancher. La règle
   qu'on tire de leurs positions perd de l'argent après frais.
2. **Une montée est un état passager**, et sa durée change selon l'année : rien de mesurable en 2023-2024, environ une
   semaine en 2024-2025, environ trois mois en 2025-2026 (en dollars, chez les plus gros comptes). Une montée sur deux
   vers le top 1 % est suivie d'une chute dans les trois mois.
3. **La stratégie dynamique** qui suit chaque semaine le style des comptes en train de monter est la meilleure des
   6 règles testées sur le passé : +50,8 %/an à frais doublés, +34,8 % après impôt, contre 1,70 % pour le Livret A.
   Mais elle a été choisie sur des années déjà vues, et sur aucune période seule elle ne se distingue nettement du cash
   ou de la meilleure stratégie fixe. Le verdict viendra du test sur octobre 2026 à juin 2027, lu une seule fois à
   partir du 30 juin 2027 à 01:00 UTC (03:00 à Paris).

Pour lire les chiffres : « t » mesure la netteté d'un écart ; en dessous de 2, l'écart peut venir du hasard. Le ratio
de Sharpe compare le gain au risque pris : 0 veut dire aucun gain, 1 est un bon niveau.

**1. Ce que les grimpeurs ont fait pendant leur montée**
- **Qui sont les grimpeurs.** Un grimpeur est un compte qui entre dans le top 1 % des gains sur 13 semaines alors qu'il
  n'y était pas les 13 semaines d'avant. On a trouvé 861 montées (692 comptes) entre janvier 2024 et septembre 2026.
  Chaque montée est comparée à 5 « sosies » : des comptes qui, juste avant, avaient le même volume, la même taille et
  les mêmes gains, mais ne sont pas montés. Les grimpeurs sont repérés avec la seule information connue à chaque date,
  et les comptes disparus restent dans les comparaisons.
- **Ce qui les distingue de leurs sosies :**
  - ils renforcent plus souvent une position déjà ouverte : 20 % de leurs ordres d'ouverture ou d'ajout renforcent une
    position gagnante (1 % chez les sosies), et 25 % une position perdante (11 % chez les sosies). Une partie du
    premier écart vient de la façon de les choisir : leurs positions gagnaient plus souvent, puisqu'on les a choisis sur
    leur gain ;
  - ils passent plus d'ordres (7,4 par semaine active contre 5,0) et ferment moins de positions (1,3 contre 2,2) ;
  - ils ne prennent pas plus de levier, plutôt moins : 5,9 fois leur mise contre 6,8 fois (médianes). L'écart est net
    en 2025-2026. Leur levier monte après la montée (7,2 fois) ;
  - ils gardent leurs positions perdantes moins longtemps que les gagnantes (0,67 fois la durée) : ils ne s'accrochent
    pas à leurs pertes ;
  - après une semaine gagnante, ils réduisent leur activité, comme leurs sosies, mais moins qu'eux.
- **D'où vient leur gain : notre découpage ne permet pas de le dire.** Il attribue 78 % du gain à « la taille des
  positions », 16 % à la direction du marché, 4 % au sens des positions et 1 % au choix des marchés. Mais pendant leur
  montée, ils sont sans position sur BTC ou ETH 77 % du temps, et un joueur sans talent qui reste dehors 77 % du temps
  obtient exactement 77 % « taille ». Ce chiffre décrit leur temps hors du marché, pas un talent.
- **Comment ça finit.** 420 montées sur 861 (49 %) ont, dans les 13 semaines suivantes, au moins une position liquidée
  ou une perte de plus de la moitié du capital.

**2. Quelle information venait avant leurs entrées**
- **Information publique : presque rien.** Un modèle qui lit l'état du marché juste avant chaque heure (rendements sur
  1 heure à 30 jours, volatilité, volume, funding, écart avec le prix au comptant, heure, annonces économiques) prévoit
  leurs achats et leurs ventes à peine mieux que le hasard : 2 % de mieux, et 1 à 2 % sur d'autres comptes et d'autres
  années. Pour distinguer un achat d'une vente, il a raison 57 à 60 fois sur 100, contre 50 à pile ou face. Le seul
  indice utile est le volume : ils tradent quand tout le marché trade, avec un léger penchant à acheter après une
  baisse de 4 heures et à vendre après une hausse.
- **Information peut-être privée : impossible à séparer de la chance.** On a cherché les positions ouvertes 1 à
  6 heures avant un gros mouvement imprévu (hors annonces économiques), dans le bon sens.
  - En 2023-2024 et en 2025-2026, il n'y en a pas plus que par hasard.
  - En 2024-2025, ces positions ont rapporté 9,0 millions de dollars, et un seul tirage au hasard sur 1 000 fait aussi
    bien. Mais 90 % de cette somme vient de 5 montées, et pour chacune, ce pari a rapporté 1,2 à 8,5 fois le gain total
    de la montée. Ces comptes sont dans la liste parce que ces paris ont réussi. Sans eux, il ne reste pas plus qu'en
    2023-2024 ou en 2025-2026. Information privée ou chance : ces données ne permettent pas de trancher. Une information
    privée ne serait de toute façon pas reproductible avec des données publiques, et nous ne la cherchons pas.
  - Le 10 octobre 2025, jour du message sur les droits de douane suivi du krach, à la première heure de chute brutale
    (15:00 UTC), 74 grimpeurs étaient vendeurs nets de 57 millions de dollars sur BTC et ETH. Cette position existait
    déjà 6 heures plus tôt (56 millions), et ils n'ont presque rien ouvert pendant ces 6 heures (3 ordres). On ne voit
    pas chez eux de pari placé juste avant l'annonce.
- **Peut-on reproduire la stratégie décodée ? Non.** La règle apprise sur leurs positions, appliquée à BTC et ETH avec
  une heure de retard et vos frais, gagne +6,1 %/an avant frais en 2025-2026. Après frais, elle perd : -1,8 %/an à frais
  normaux, -9,6 % à frais doublés, -17,3 % à frais triplés. Elle change de position environ 172 fois par an, et les
  frais mangent tout.

**3. Combien de temps dure une montée**
- **Le test.** Chaque semaine, on prend les 100 comptes aux gains les plus réguliers des 8 dernières semaines (environ
  le top 15 % des quelque 660 comptes actifs) et on les compare à leurs sosies pendant les 1 à 26 semaines suivantes.
  Les écarts sont mesurés en dollars, et aussi rapportés aux variations habituelles de chaque compte (en
  « écarts-types »).
- **Août 2023 à septembre 2024, le test décisif, sur des données que le labo n'avait jamais regardées : rien de
  mesurable.** La semaine suivante, le top fait 0,04 écart-type de moins que ses sosies (t -0,64), et 0,09 de moins sur
  4 semaines (t -1,02). Un avantage de plus d'environ 0,06 écart-type par semaine est exclu ; un avantage plus petit ne
  l'est pas. Verdict : NUL.
- **Octobre 2024 à septembre 2025 :** l'avance sur les sosies disparaît en environ une semaine (demi-vie 1,2 semaine).
- **Octobre 2025 à septembre 2026 :** en dollars, les comptes du haut ont continué à battre leurs sosies pendant des
  mois : +2 602 $ par compte sur 1 semaine (t 1,62), +10 128 $ sur 4 semaines (t 1,66), +45 162 $ sur 13 semaines
  (t 1,88), +93 223 $ sur 26 semaines (t 3,99). L'avance diminue de moitié en 12,5 semaines (entre 6 et 19). Rapportée
  aux variations habituelles de chaque compte, elle est indéterminée : l'écart en dollars vient surtout de comptes plus
  gros. Les périodes de 26 semaines se chevauchent, et le labo avait déjà vu cette année : c'est un indice, pas une
  preuve.
- **Ce que cela dit de votre idée.** Le succès est bien un état passager, et sa durée varie d'une année à l'autre, de
  zéro à environ trois mois. Être en haut du classement ne garantit pas d'y rester.

**4. Changer de stratégie chaque semaine bat-il la meilleure stratégie fixe et le Livret A ?**
- **Ce qu'on a testé.** 12 stratégies simples sur BTC et ETH : suivre la tendance (sur 1, 7 ou 30 jours) ; parier sur un
  retour en arrière (après une heure ou un jour de forte variation, ou après une heure de chute ou de flambée brutale) ;
  se placer du côté qui reçoit le funding ; parier que l'écart entre le contrat et le prix au comptant revient à la
  normale ; suivre une cassure des plus hauts ou des plus bas de 20 jours ; acheter ; vendre ; rester en cash. Chaque
  semaine, une règle répartit l'argent entre elles. Six règles ont été testées, en trois familles :
  - suivre les 3 stratégies qui ont le plus gagné sur les 4 ou 13 dernières semaines ;
  - une méthode classique d'apprentissage en ligne (Fixed-Share), faite pour suivre une meilleure stratégie qui change
    avec le temps ;
  - regarder dans quel style gagnent les comptes en train de monter (le top 1 % sur 13 semaines), mesuré sur leurs 13
    ou 26 dernières semaines, et mettre l'argent sur ce style (TID13 et TID26).

  Les frais sont comptés sur chaque stratégie et à chaque changement, avec une heure de retard. Les chiffres ci-dessous
  sont à frais doublés, par prudence.
- **Sur le passé (fin janvier 2024 à septembre 2026, 139 semaines) :**

  | Règle | Gain par an, frais doublés | Sharpe |
  |---|---|---|
  | Suivre le style des grimpeurs sur 13 semaines (TID13) | +50,8 % | 1,00 |
  | La même sur 26 semaines (TID26) | +44,3 % | 0,85 |
  | Meilleure stratégie fixe sur ces mêmes semaines : la tendance sur 30 jours | +38,9 % | 0,73 |
  | Suivre les 3 stratégies qui ont le plus gagné sur 13 semaines | -0,3 % | -0,01 |
  | Fixed-Share (deux réglages) | -26,0 % et -41,5 % | -0,91 et -1,75 |
  | Cash (bons du Trésor américain, avant impôt) | +4,1 % | |
  | Livret A (net d'impôt) | +1,70 % | |

- **Ce que fait vraiment TID13.** Elle parie sur le sens de BTC et ETH : 80 à 94 % de son argent va à « acheter »,
  « vendre » ou « se placer du côté qui reçoit le funding ». Pendant l'année de hausse 2024-2025, elle était surtout
  acheteuse (58 % de son poids). Pendant l'année de baisse 2025-2026, elle était surtout vendeuse (57 %). Elle a suivi
  le sens dans lequel gagnaient les grimpeurs.
- **Contre la meilleure stratégie fixe choisie à l'avance** (« acheter BTC et ETH », les deux années) : en 2024-2025,
  -6,4 points par an (t -0,09) ; en 2025-2026, +56,3 points par an (t 0,65), car cette stratégie fixe a perdu 26,3 %
  pendant la baisse alors que TID13 a gagné 30,0 %. Aucun des deux écarts n'est net.
- **Contre le cash et le Livret A.** TID13 gagne plus que le cash sur chacune des trois périodes (+68,1, +53,0 et
  +25,9 points par an), mais sans netteté (t de 0,55 à 1,10). Après la flat tax de 31,4 %, elle fait +34,8 %/an sur
  l'ensemble et +20,6 % en 2025-2026, contre 1,70 % pour le Livret A. Sur le papier, elle bat le Livret A ; ce n'est
  pas prouvé.
- **Pourquoi ce n'est pas une preuve.** Le labo avait déjà vu ces années. TID13 est la meilleure de 6 règles, et la
  meilleure de plusieurs paraît toujours bonne sur les données qui ont servi à la choisir. Attendez-vous à moins sur
  l'avenir.
- **Un indice à confirmer.** Regarder le style des grimpeurs a mieux marché que suivre les stratégies qui avaient le
  plus gagné : +51,0 points par an d'écart (t 2,35) sur le passé. C'est le cœur de votre idée : les grimpeurs diraient
  quelque chose sur l'état du marché que les rendements des stratégies seuls ne disent pas. Une partie peut venir
  simplement de la tendance du marché sur 13 semaines, qu'on n'a pas testée seule.
- **La règle apprise sur leurs positions n'aide pas** : ajoutée comme 13e stratégie, elle reçoit un poids nul.

**5. Quand vient le verdict**
- Le test décisif porte sur les 39 semaines du 1er octobre 2026 au 29 juin 2027. Le labo s'interdit de regarder ces
  données avant la lecture. Elle se fait une seule fois, à partir du 30 juin 2027 à 01:00 UTC (03:00 à Paris), et ne
  peut pas être refaite.
- TID13 réussit si, à frais doublés, elle bat à la fois la tendance sur 30 jours et le cash, avec un t d'au moins 2 pour
  chacun. Battre le cash (environ 4,1 %/an avant impôt) suffit pour battre le Livret A après impôt (4,1 % × 0,686 =
  2,8 %, plus que 1,70 %), hors effet du change entre l'euro et le dollar.
- Ce test ne voit qu'un très grand avantage, environ 150 points par an d'écart (un Sharpe annuel d'environ 3,3). Un
  résultat nul ne prouvera donc pas que l'idée est fausse. Si les données GMX de 2027 sont incomplètes, un contrôle
  arrête tout avant la lecture, qui reste disponible ; le résultat serait alors « données manquantes », jamais
  « réussi ».

**Ce que ça change pour vous**
- Rien à investir aujourd'hui. Pas d'argent réel avant le verdict de 2027, et seulement si les contrôles du
  propriétaire passent. Votre argent reste en cash ; le Livret A (1,70 %/an net) reste la référence à battre.
- Regarder les meilleurs traders ne donne pas une stratégie à reproduire : leurs entrées ne s'expliquent presque pas
  par les données publiques, la règle apprise sur eux perd après frais, et une montée sur deux finit par une chute.
- Ce qui pourrait servir, c'est le style du groupe en train de monter, comme thermomètre du marché pour choisir chaque
  semaine entre acheter, vendre ou rester en cash. C'est la stratégie dynamique que vous proposiez. Le test de 2027
  dira si elle tient sur des données neuves.

**Les noms techniques, pour la suite.** La règle apprise sur leurs positions est un clonage de comportement, la forme la
plus simple de l'apprentissage par renforcement inverse. Lire le style d'une courbe de gains s'appelle l'analyse de
style par les rendements (Sharpe 1992). La durée d'une montée est la demi-vie de la persistance des performances.
« Suivre les stratégies qui ont gagné » est le momentum de stratégies (Gupta et Kelly 2019). Fixed-Share vient de
Herbster et Warmuth (1998). TID13 est un détecteur de régime informé par les traders.

---

## 1. Question and scope
- **The owner's request (2026-12-23, French).** Reverse-engineer how top traders climbed: the decision rule they
  followed during their rise (their "expansion"), the public information that came before their entries, and their
  sizing and risk behaviour. Measure how long such a climb lasts. Then test a dynamic strategy that, each week,
  switches to the decoded strategy that is currently working. The owner stated that this is not copy trading: the
  object is the strategy and the information, never the trader. No account is named on this page or in the committed
  post hoc file.
- **What came before.**
  - R930 (`x_revtop_v1`, [`rev_top_traders_20261223.md`](rev_top_traders_20261223.md)): GMX v2's formation top 100
    did not keep winning (mean Sharpe -0.08, z -0.96), 74 of 96 typed traders held one direction, and no rule-library
    clone beat the after-tax Livret A reliably.
  - R931 (`x_revhl_v1`, [`rev_hl_traders_20261223.md`](rev_hl_traders_20261223.md)): the same NULL on Hyperliquid,
    with much less power (MDE80 1.41).
  - Both compared one year with the next. This track measures persistence week by week, decodes the climb itself and
    tests the switching idea.
- **Two lanes.**
  - **R932 [`experiments/x_revclimb_v1`](../../experiments/x_revclimb_v1/FINDINGS.md), decode the climb.** T1 (decisive
    at gate 0, on pre): weekly skill persistence and its half-life. T2: climb anatomy and behaviour. T3: the information
    set. T4: the decoded policy run as a strategy. **Verdict: T1 NULL, T4 LOSS**; T2 and T3 are labels.
  - **R933 [`experiments/x_revdyn_v1`](../../experiments/x_revdyn_v1/FINDINGS.md), dynamic switching.** Gate 0 on seen
    windows (decides nothing alone), a frozen selection rule, and the decisive forward test T-FWD on
    2026-10-01..2027-06-29. **Status: PENDING**, read once on or after 2027-06-30T01:00Z.
- **Steps**, all on branch `kiro/rev3-dyn`: REV3-DATA, REV3-PREREG, REV3-READ, REV3-REVIEW, REV3-FIX and REV3-REPORT
  (this page). The handoffs are in `campaign/handoffs/REV3-*.md`.
- **The owner's bar.** Retail taker costs of 4.5 bp per side (Hyperliquid tier 0), a 1-hour delay and Binance funding,
  at 1x, 2x and 3x, with switching charged on every weight change. GMX's own fee (6 bp per side) is a sensitivity row.
  The hurdles are the after-tax Livret A at 1.70%/yr ([`eur_base_20261223.md`](eur_base_20261223.md)), cash at
  1.13 bp/day and the stake bar at 1.52 bp/day ([`yields_20261203.md`](yields_20261203.md)). Gains are taxed at the
  31.4% flat tax.
- **Data cut.** No venue row at or after 2026-10-01 was requested or read (section 2).

## 2. Data and design
- **Data.** `data/rev3_gmx_20261224`, built by REV3-DATA: 736 MB in 1,065 files, linked into the pool. Its provenance is
  [`docs/provenance/rev3_gmx_20261224.json`](../provenance/rev3_gmx_20261224.json) (combined sha256 d5ed8ae2…).
  `manifest.jsonl` logs 1,047 requests (Subsquid 68, Envio 979), at most 2 a second per host, each with URL, body, UTC
  time, status and sha256; one HTTP 502 was retried. The folder holds:
  - weekly GMX v2 `periodAccountStats` frames for every account over 165 weeks (2023-08-01..2026-09-30): 1,164,533
    account-weeks and 180,819 accounts. The 61 weekly pre frames are new; formation and evaluation come from REV-DATA;
  - fills and position changes of 1,242 accounts: every point-in-time climber and its rank-1 matched control (952
    newly fetched, 290 held from REV-DATA). The brief's cap of about 3,000 accounts did not bind. REV-DATA's 960
    accounts are outcome-selected on formation and are reached only through this point-in-time plan;
  - hourly BTC and ETH market state from Binance (returns, volatility, volume, taker share, funding, basis, macro
    release flags, unscheduled 4-sigma jump flags), each value known at the bar's close;
  - weekly returns of the 12 experts at 1x, 2x and 3x costs.
- **Checks against a second source.**
  - The weekly pre frames match the held monthly frames (volume, realized pnl and closed count within 1% or 1 USD) for
    100% of 146,950 accounts.
  - The new fills' summed size matches the frame volume within 1% for 952 of 952 accounts.
  - Every Binance zip opened was checked against `docs/provenance/binance_1m.json`.
- **Data cut, in practice.**
  - Frame windows end at or before 2026-09-30T00:00Z, and fill requests carry `timestamp_lt` at most that time.
  - Funding is filtered on both `hour` and `settle_ms` < 1790812800000, and macro calendar rows are filtered while
    reading.
  - Only Binance zips of months up to 2026-09 were opened.
  - One unbounded diagnostic request (5 accounts) returned no row after 2024-05-17 and is unused (provenance
    `disclosures`).
- **Windows**, fixed by REV3-DATA before any outcome statistic:

  | segment | grid weeks | dates | status |
  |---|---|---|---|
  | pre | 0-60 | 2023-08-01..2024-10-01 | fresh for these questions (R930 used its monthly frames only for T4 cohort membership) |
  | formation | 61-112 | 2024-10-01..2025-10-01 | read by R930 as a yearly aggregate: gate 0 |
  | evaluation | 113-164 | 2025-10-01..2026-09-30 | read by R930 as a yearly aggregate: gate 0 |
  | forward (R933) | 39 weeks | 2026-10-01..2027-06-29 | reserved; read once on or after 2027-06-30T01:00Z |

- **Point-in-time climbers.**
  - The ranking universe at week e holds the accounts with at least 10,000 USD of trailing 13-week volume.
  - A climb entry at week e means the account is in the top 1% of that universe by trailing 13-week mark-to-market pnl
    and was in no top 1% of weeks e-13..e-1. The climb ("expansion") is weeks e-12..e.
  - There are 861 events by 692 accounts: pre 270, formation 393, evaluation 198 (382 new accounts, 479 seasoned).
- **Matched non-climbers.** Each event has 5 controls, drawn with replacement from accounts in the universe that were in
  no top 1% of weeks e-13..e. Seasoned climbers are matched on the 13 weeks before the climb (volume, max capital, pnl,
  pnl sd and active weeks, within an active-week stratum). New accounts are matched on their first active week's
  capital and volume; that week lies inside the climb, a disclosed limit. Dead accounts stay in the pools.
- **Freeze.**
  - Both PREREGs were frozen with `lab.prereg.freeze` in 7b3e503d7, before any outcome statistic. The same commit holds
    forecasts F980-F984 and F990-F994 and R933's two denylist rows.
  - Power used placebo groups on pre rows (R932) and dispersions of expert differences on weeks 0-112 (R933) only.
  - R932's PREREG sha256 is f5b61bc1… (15 pins) and R933's is f0b8d8c8… (12 pins). Both verify, and every pin matches.
- **Reads.**
  - R932 was read once from 2026-12-24T04:52:03Z (marker `results/.read_started`). The read took three processes: a
    background process stopped silently, and a crash in T3's descriptive block needed a one-line fix. No specification
    changed (FINDINGS "Disclosures").
  - The T4 policy model (sha256 f97affe4…) was trained on rows before 2025-10-01 before any evaluation row was opened.
  - R933's gate 0 ran once at 05:16Z (marker `results/.gate0_started`).

## 3. What the climbers did during the climb (R932 T2, labels)
Sources: `experiments/x_revclimb_v1/results/t2.json`, `t2_events.csv` and FINDINGS.

- **Attribution of the climb's price pnl.** This is an exact split in the spirit of Grinblatt and Titman (1993), on 825
  events with a mapped market. P is 109.9 M USD, of 127.3 M USD of frame mark-to-market pnl.

  | segment | BETA | SELECTION | TIMING_SIGN | SIZING | P (M USD) |
  |---|---|---|---|---|---|
  | pre | -6% | 4% | 19% | 83% | 30.1 |
  | formation | 16% | 15% | -6% | 75% | 56.9 |
  | evaluation | 47% | -37% | 11% | 79% | 22.9 |
  | all | 16% | 1% | 4% | 78% | 109.9 |

- **What the split cannot say (REV3-REVIEW finding 1).**
  - SIZING = Σ s (|E| - Ā) r, where Ā is the mean |E| over all climb hours, flat hours included. Entering and leaving
    the market is therefore booked as SIZING, not as timing.
  - For a trader who holds one constant size and side for a share f of the hours and is flat otherwise, SIZING =
    (1 - f) P exactly, whatever the skill.
  - Formation climbers are flat in 77.4% of their BTC/ETH climb hours (`results/policy_model.json`, `class_counts`).
    A zero-skill trader with that flat share gets a SIZING share of 0.774; the measured pooled share is 0.78. The
    split does not separate the climbers from such a trader.
  - Climbers are selected on climb pnl, so tests of each component against 0 are mechanical and are not quoted.
  - The split of SIZING into an in/out-of-market part and a size-while-in-position part was not done.
- **Behaviour, medians** over climb weeks, own pre-climb weeks, own follow-up weeks and the matched controls' climb
  weeks:

  | measure | climb | pre-climb | follow-up | controls |
  |---|---|---|---|---|
  | leverage (size / collateral) | 5.9 | 5.0 | 7.2 | 6.8 |
  | concentration (Herfindahl) | 0.955 | 0.962 | 0.932 | 1.000 |
  | pyramiding (adds into a winning open position, share of all increase fills) | 0.20 | 0.14 | 0.21 | 0.01 |
  | martingale (adds into a losing open position, same base) | 0.25 | 0.33 | 0.25 | 0.11 |
  | disposition (loss / gain holding time) | 0.67 | 0.95 | 0.79 | 0.82 |
  | house money (slope of next week's log volume change on a gain week) | -1.09 | -0.42 | 0.00 | -2.97 |
  | fills per active week | 7.4 | 6.3 | 8.0 | 5.0 |
  | closed positions per active week | 1.3 | 1.0 | 1.75 | 2.2 |

- **Holm-significant contrasts** (within each segment, two-sided Wilcoxon):
  - against controls, climbers pyramid more (all three segments), add more to losers (pre, formation), cut their
    volume less after gain weeks (pre, formation), close fewer positions (all three) and trade more fills (formation);
  - they use less leverage than their controls in evaluation (median difference -1.16, Holm p 0.029);
  - against their own follow-up, they use less leverage (pre -0.22, Holm p 0.011).
- **Reading.**
  - What distinguishes climbers from look-alikes: more adds to open positions (winning and losing), more fills and
    fewer closes, with similar or lower leverage, which rises after the climb.
  - The frequency gap fits Barber and Odean's (2000) overconfidence signature.
  - There is no disposition effect in Odean's (1998) sense: losers are held for a shorter time than winners.
  - The house-money measure (Thaler and Johnson 1990) shows both groups trading less after gains, the controls more
    so.
  - Part of the pyramiding gap is mechanical: climbers, selected on climb pnl, held winning positions more often.
- **Blow-up base rate.**
  - 420 of 861 climbs (48.8%, Wilson 45.5-52.1%) have at least one liquidated position (order type 7) or a drawdown
    above 50% of the climb's largest max capital within 13 weeks.
  - That is 310 drawdowns and 340 events with a liquidation; 110 have a liquidation and no such drawdown.
  - By segment: pre 44.1%, formation 58.5%, evaluation 35.9%. New accounts 56.5%, seasoned 42.6%. On the 823 events
    with a full follow-up: 49.6%.

## 4. What information preceded their entries (R932 T3, labels)
Sources: `results/t3.json` and `posthoc/prejump_concentration.json`.

- **Behavioural cloning of the entry decision.** The rows are the hours of each climb window, per symbol (BTC, ETH),
  labelled buy, sell or none. The model sees 13 public state features at the last closed bar. It is fitted as a
  multinomial logistic regression and as gradient-boosted trees, scored by grouped 5-fold cross-validation by account on
  formation, and out of time on evaluation and (backward) pre.

  | model | CV skill (formation) | CV AUC buy vs sell | OOT evaluation skill / AUC | OOT pre (backward) skill / AUC |
  |---|---|---|---|---|
  | logistic | 0.0165 | 0.577 | 0.0155 / 0.574 | 0.0215 / 0.603 |
  | boosting | 0.0202 | 0.580 | 0.0084 / 0.571 | 0.0214 / 0.590 |

  Skill = 1 - log-loss / log-loss of the class-frequency model. The public state explains about 2% of the entry
  log-loss.
- **Attributions.** Permutation importance replaces SHAP, which is not installed in the shared venv.
  - `z_log_volume` comes first for both models. The 24-hour funding mean, the 30-day return and the hour of day follow,
    an order of magnitude smaller.
  - Standardized logistic coefficients: buys rise with volume (+0.14), after 4-hour falls (-0.07) and when funding is
    low (-0.07). Sells rise with volume (+0.10) and after 4-hour rises (+0.06).
- **Pre-jump positioning event study.** It counts increase fills opened 1-6 h before unscheduled 4-sigma hours
  (|z_1h| > 4 with no macro release within 1 hour; 237 BTC and 220 ETH jump hours). The null makes 1,000 circular
  shifts of each climber's fill times inside its own climb window.

  | segment | events with fills | fills before jumps | pooled Q | p | correct-sign pairs | p (count) |
  |---|---|---|---|---|---|---|
  | pre | 245 | 313 | 0.010 | 0.229 | 226 | 0.046 |
  | formation | 324 | 779 | 0.157 | 0.001 | 482 | 0.004 |
  | evaluation | 154 | 1,382 | 0.017 | 0.310 | 590 | 0.365 |

- **Why formation's p 0.001 is not evidence of information (REV3-REVIEW finding 2).**
  - The post hoc concentration file reproduces the read's numerator: 9,005,626 USD, Q 0.1572.
  - 5 events (5 accounts) hold 90.4% of it, the largest one 37.7%. Each of those 5 numerators is 1.18 to 8.46 times
    that event's whole 13-week climb pnl, so these climbs come from these entries. Without the 5, Q is 0.015, the level
    of pre (0.010) and evaluation (0.017).
  - The null shifts fill times but never re-selects the climbers. With zero information, accounts whose large bets
    happened to precede a jump are still over-represented among climbers. The p-value cannot separate information from
    the lucky bets that made the climb, and the same holds for the correct-sign counts.
  - F988 stays 1 under the frozen rule, and the PREREG's label stands: a possible private-information edge, never
    pursued. Whether public data could reproduce these entries was not tested.
- **2025-10-10, descriptive.** The first unscheduled BTC jump hour of the day opened at 15:00Z (r_1h -1.2%).
  - Of the 200 climber accounts whose spans cover it, 74 held BTC/ETH exposure at its open: net -57.0 M USD (short),
    and -56.1 M six hours earlier.
  - In those 6 hours they made 3 increase fills (0.10 M USD long, 0.01 M short). The short book was in place before;
    no positioning in the last hours is visible among climbers.

## 5. The decoded strategy as a strategy (R932 T4, gate 0)
- **Policy.** A multinomial logistic regression on the T3 features, trained once on formation climbers' climb hours
  (classes: short 133,382, flat 1,177,136, long 209,888). The position is P(long) - P(short) per symbol, on
  equal-weight BTC + ETH at 1x per leg, with a 1-hour delay and Binance funding.

  | window | 1x %/yr (NW t) | 2x | 3x | GMX 6 bp | gross 1x | BTC beta | verdict |
  |---|---|---|---|---|---|---|---|
  | evaluation (gate 0) | -1.8 (-0.42) | -9.6 (-2.24) | -17.3 (-4.08) | -4.4 | +6.1 | 0.08 | LOSS |
  | formation (in sample) | -7.3 (-1.24) | -15.3 | -23.3 | -10.0 | +0.8 | 0.02 | LOSS |
  | pre (backward out-of-time label) | -4.3 (-0.65) | -15.8 | -27.3 | -8.1 | +5.6 | -0.03 | LOSS |

- Against cash the evaluation 1x net is -5.9%/yr, and against the after-tax Livret A -3.5 points. The policy turns over
  172 times a year, and costs take all of its +6.1%/yr gross.

## 6. How long a climb lasts (R932 T1)
- **Design.**
  - Each week w, an eligible account has at least 6 active weeks of w-7..w, a trailing 8-week volume of at least
    10,000 USD, and a non-zero sd. On pre that is 222-749 accounts a week, median 659.
  - The score is the t of the weekly mark-to-market pnl over 8 weeks. The top 100 (about the top 15%, not T2's top-1%
    climbers) is compared with its 5 nearest controls outside the top 100 (same active-week count; log volume, log max
    capital, asinh sd).
  - The outcome is the later pnl over h weeks divided by the account's sd × √h, clipped at ±10.
  - PASS needs the h = 1 and h = 4 differences above 0 with Holm-adjusted one-sided NW p < 0.05 on pre. Pre outcomes
    stay inside pre.
- **Decisive cells (pre, `results/t1_pre.json`):**

  | h | selection weeks | D (sd units) | NW t | Holm p | D (USD per account) | t |
  |---|---|---|---|---|---|---|
  | 1 | 53 | -0.040 | -0.64 | 1.000 | -780 | -0.45 |
  | 4 | 50 | -0.085 | -1.02 | 1.000 | +4,242 | 0.76 |

  - **Verdict NULL.**
  - The realized MDE80 is 0.18 sd units (h = 1) and 0.24 (h = 4). The NW se came out 2.5 to 3 times the placebo
    median, so the test had less power than the PREREG's 0.07-0.10.
  - The one-sided 95% upper bounds are +0.064 and +0.054: an edge above about 0.06 sd units a week is ruled out, a
    smaller one is not.
  - At h = 26 the top does worse than its controls (-0.246, t -3.00).
- **Replications (gate 0, `results/t1_rep.json`):**

  | segment | h = 1 D sd (t) | h = 4 | h = 13 | h = 26 | h = 1 D USD (t) | h = 4 | h = 13 | h = 26 |
  |---|---|---|---|---|---|---|---|---|
  | formation | -0.053 (-0.57) | -0.031 (-0.22) | -0.162 (-2.85) | -0.145 (-4.70) | +1,440 (1.03) | +4,938 (0.63) | +13,719 (1.64) | +1,012 (0.09) |
  | evaluation | -0.029 (-0.50) | -0.113 (-1.13) | +0.055 (0.26) | +0.271 (2.90) | +2,602 (1.62) | +10,128 (1.66) | +45,162 (1.88) | +93,223 (3.99) |

- **Persistence curve and half-life.** The fit is a ρ^(k-1) over later weeks k = 1..26, with 1,000 moving-block
  bootstrap draws. A half-life of 0 means the fitted excess starts at or below 0.

  | segment | excess in sd units: half-life (95% CI) | excess in USD: half-life (95% CI) |
  |---|---|---|
  | pre | 0 weeks (0-10.0); a -0.053, nothing to decay | 0 (0-4.7) |
  | formation | 1.2 weeks (0-2.0) | 2.2 (0-4.9) |
  | evaluation | 16.2 weeks (0-86.6), undetermined | 12.5 (6.1-18.9) |

- **Reading.**
  - On fresh data no persistence is measurable. On formation the excess fades in about a week.
  - On evaluation the larger top accounts kept beating their look-alikes in dollars for months. At h = 26 the top made
    +64,962 USD per account while its controls lost 28,261 USD, and the USD excess half-life is 12.5 weeks.
  - In each account's own sd units the evaluation excess is near 0, so the USD gap is a size effect.
  - The 27 overlapping 26-week windows hold about two independent half-years, so t 3.99 is fragile. The USD cells lie
    outside the pre-registered label family. With the 8 cells added to its 17 labels, the h = 26 USD cell's Holm p
    would be 0.006; the smallest Holm p of the 17 labels alone is 0.064.
  - Regime check (pre, h = 1): the BTC beta of D is 0.76 (t 0.49), with an intercept of -0.055 (t -0.93).

## 7. Weekly switching to the strategy that is currently working (R933 gate 0, seen windows)
- **Experts.** The 11 R930 rules on an equal-weight BTC + ETH book, plus CASH. The rules are TSMOM_1d/7d/30d, MR_1h/1d,
  CARRY (-sign of the trailing 24-hour funding), BASIS, BREAKOUT_20d, CASCADE_FADE, BETA_LONG and BETA_SHORT. Each pays
  4.5 bp per side × c on every position change, with a 1-hour delay and funding. LISTING_SHORT was not built (no alt
  prices before 2024-08).
- **Meta-policies, in simplicity order.**
  - **SM4, SM13: strategy momentum** (Gupta and Kelly 2019; Ehsani and Linnainmaa 2022). Equal weight on the 3 experts
    with the best trailing 4- or 13-week net return.
  - **FS_Q, FS_M: Fixed-Share** (Herbster and Warmuth 1998). Theory rates for T = 52 weeks with m = 4 or 13 switches
    (α 0.0784, η 2.017; α 0.2549, η 3.131).
  - **TID13, TID26: the trader-informed detector.** Returns-based style weights (Sharpe 1992; b >= 0, sum 1, small
    ridge) of the GMX trailing 13-week top-1% cohort's equal-weight weekly return on max capital, regressed on the
    experts' gross returns over the last 13 or 26 weeks. The cohort is fixed at week t-1. No fills are needed.
  - Switching is charged c × 4.5 bp × Σ|ΔW| on non-cash experts, with no netting across experts.
- **Gate 0 at 2x** (the selection cost), net of the experts' and the switching costs (`results/gate0.json`):

  | variant | pooled 26-164 Sharpe | pooled %/yr | pre 26-60 %/yr (Sharpe) | formation 61-112 | evaluation 113-164 |
  |---|---|---|---|---|---|
  | SM4 | -0.17 | -7.1 | -23.7 (-0.54) | -8.2 (-0.20) | +5.2 (0.13) |
  | SM13 | -0.01 | -0.3 | -24.2 (-0.56) | +1.7 (0.05) | +13.8 (0.44) |
  | FS_Q | -0.91 | -26.0 | -20.6 (-0.59) | -31.5 (-1.09) | -24.1 (-1.02) |
  | FS_M | -1.75 | -41.5 | -47.1 (-1.67) | -41.5 (-1.79) | -37.7 (-1.78) |
  | **TID13** | **1.00** | **+50.8** | +72.2 (1.29) | +57.1 (1.15) | +30.0 (0.60) |
  | TID26 | 0.85 | +44.3 | +89.1 (1.54) | +56.4 (1.12) | +1.9 (0.04) |
  | EW (benchmark) | -5.70 | -68.5 | -55.1 | -69.9 | -76.2 |
  | CASH | | +4.1 | +4.1 | +4.1 | +4.1 |
  | BEST_STATIC, chosen before each window | | | none | BETA_LONG +63.5 (1.13) | BETA_LONG -26.3 (-0.49) |
  | TSMOM_30d, best static on weeks 26-164 (in sample) | 0.73 | +38.9 | | | |

- **Selection (frozen rule).** The highest pooled 2x Sharpe over weeks 26-164 is TID13's (0.997), then TID26's (0.848);
  there is no tie. The best static non-cash expert on the same weeks is TSMOM_30d. `gate0.json` holds `selected: TID13`
  and `best_static_forward: TSMOM_30d`, and the forward read stops with STOPPED_MISMATCH if its recomputation differs.
- **TID13 against the benchmarks at 2x** (NW t, lag 4):

  | window | vs BEST_STATIC | vs CASH | vs EW | after tax %/yr | BTC beta | switching turnover / cost |
  |---|---|---|---|---|---|---|
  | pre | (none) | +68.1%/yr (t 1.01) | t 2.03 | +49.5 | 0.01 | 28.7 a year / 2.6%/yr |
  | formation | -6.4%/yr (t -0.09) | +53.0%/yr (t 1.10) | t 2.95 | +39.2 | 0.37 | 17.8 / 1.6% |
  | evaluation | +56.3%/yr (t 0.65) | +25.9%/yr (t 0.55) | t 2.43 | +20.6 | -0.27 | 23.2 / 2.1% |

  Pooled after tax, TID13 makes +34.8%/yr against the Livret A's 1.70%. No difference with cash or with the best
  static expert reaches t 2 inside a single window.
- **Key contrast (label): best TID minus best SM.** TID13 minus SM13, pooled weeks 26-164 at 2x: **+51.0%/yr, NW t
  2.35** (139 weeks). This is the best of 2 TID against the best of 2 SM variants, on seen windows, with no
  across-family selection control, so it is exploratory. Read at face value, the style mix of the cohort in expansion
  carried information about which experts would pay next week beyond what the experts' own trailing returns said.
- **What TID13 holds.** Its mean weights per window, recomputed for this page with the frozen
  `lab/revdyn.variant_weights` on `scripts/run_x_revdyn.load_inputs()` (held rows before 2026-10-01 only). They match
  REV3-REVIEW's recomputation (`campaign/handoffs/REV3-REVIEW.md:263-264`).

  | window | BETA_LONG | BETA_SHORT | CARRY | the three together | next largest |
  |---|---|---|---|---|---|
  | pre (weeks 26-60) | 0.371 | 0.128 | 0.300 | 0.80 | TSMOM_7d 0.096 |
  | formation (61-112) | 0.576 | 0.042 | 0.320 | 0.94 | TSMOM_30d 0.031 |
  | evaluation (113-164) | 0.179 | 0.572 | 0.114 | 0.87 | TSMOM_7d 0.066 |

  - In practice TID13 takes a BTC/ETH direction: mostly long in the rising formation year, mostly short in the falling
    evaluation year. Its CASH weight is 0 (below 1e-15) in every week of the three windows.
  - The cohort is ranked on trailing 13-week pnl, so part of what TID13 detects may be the 13-week trend itself. The
    library has no 13-week trend rule (TSMOM_30d is its longest), so this was not separated.
- **+POLICY label (evaluation).** R932's T4 policy was added as a 13th expert. TID13 gives it 0 weight and stays at
  +30.0%/yr (2x). Alone, the policy makes -1.8, -9.6 and -17.3%/yr at 1x, 2x and 3x. It helps no variant.
- **Fixed-Share loses in every window and at every cost.** Its theory rates spread weight over all 12 experts, including
  the cost-heavy ones (pooled at 2x: BASIS -487%/yr, TSMOM_1d -182%/yr, MR_1h -75%/yr), close to EW.
- **Earlier dynamic results in the lab** ([`adaptive_policy.md`](../methods/adaptive_policy.md)): R233's regime
  switching was NULL, R600's weekly best-pair choice was NULL on its sealed quarter, DYN1/M600 established no lead on
  what is cashed, and R810's timing gauges were NULL. This gate 0 is the first dynamic rule in the lab with a large
  in-sample edge. It counts only after the forward read.

## 8. The forward test (R933 T-FWD, decisive, pending)
- **Window.** 39 weeks, 2026-10-01T00:00Z to 2027-06-30T00:00Z exclusive: 38 weeks of 7 days and a last week of 6 days
  (2027-06-24..2027-06-30). META carries its state from the gate-0 history, and switching is charged from week 164's
  weights.
- **Read.** Once, on or after **2027-06-30T01:00Z**. The fetch, the frame check and the read all refuse to run earlier,
  and the read refuses a second run (marker `experiments/x_revdyn_v1/results/.fwd_read_started`; KATs in
  `tests/test_revdyn.py` with a synthetic forward window).
- **Rule (`lab/revdyn.tfwd_verdict`), at 2x costs.** PASS iff mean(TID13 - TSMOM_30d) > 0 with Newey-West t (Bartlett,
  lag 4) >= 2.0 **and** mean(TID13 - CASH) > 0 with NW t >= 2.0. REVERSAL (a label) iff the t against TSMOM_30d is at
  most -2.0. Otherwise NULL. DATA_GAP if the forward data cannot be fetched (never PASS). Labels: META at 1x and 3x,
  every other variant at 2x, after-tax %/yr against the Livret A, and the BTC beta.
- **Power.** With 39 weeks, MDE80 is an annualized Sharpe of 3.3 for the difference, about 147%/yr against TSMOM_30d
  and 168%/yr against cash (`experiments/x_revdyn_v1/power.json`). Only a very large edge can pass, so a NULL is weak
  evidence. Forecasts: F990 (PASS) p 0.03 and F993 (forward mean above cash, sign only) p 0.40, resolved at the read by
  F995 and F998.
- **Run order on the lab host:**
  ```
  cd /projects/sandbox/wt-reverse3
  .venv/bin/python scripts/rev3_fwd.py fetch     # repeatable; exits 3 while a monthly Binance zip is unpublished
  .venv/bin/python scripts/rev3_fwd_check.py     # every forward GMX frame parsed and counted, nothing written
  .venv/bin/python scripts/rev3_fwd.py read      # one shot: writes results/forward.json and prints the verdict
  # or, with the frame check in its preflight:
  .venv/bin/python scripts/kiro_forward_reads.py run --lane R933
  ```
- **The frame check (REV3-FIX, review finding 5).**
  - The frozen read claims its marker before it parses the GMX frames. Empty frames would therefore burn the only read,
    and thin ones would leave TID13 in CASH and give NULL or REVERSAL instead of DATA_GAP.
  - `scripts/rev3_fwd_check.py` requires each of the 39 weekly windows to hold at least 1,498 accounts (half the held
    evaluation weekly median of 2,996) and the end-state window to be non-empty. On failure it exits 3 and the read
    stays available.
  - `tests/test_rev3_fwd_check.py` has 7 known-answer tests, including an empty-frame fixture.
- **Requirements and risks.**
  - The read needs the held folder `data/rev3_gmx_20261224` on the host. A GitHub runner stops at PREFLIGHT (exit 3)
    and starts nothing. If the pool is lost before 2027-06-30, the held inputs must be rebuilt and verified against
    their provenance; the read refuses any mismatch.
  - GMX frames come from the Subsquid indexer at read time. The raw Arbitrum-log fallback is not written. If the
    indexer is gone and no fallback reproduces the evaluation frames within 1%, the lane records DATA_GAP.
  - A genuine fall of GMX activity below 1,498 accounts a week would also stop the read. The check prints each failing
    window's count, so the operator can tell a thin market from a broken response and must decide by hand, with the
    reason in FINDINGS.
- **Reserved series.** The freeze commit added `research/discovery/radar/denylist.csv` rows
  `gmx,all,accounts+fills,2026-10-01,2027-06-30` and `binance,BTCUSDT|ETHUSDT,funding+price,2026-10-01,2027-06-30`
  (R933), citing `experiments/x_revdyn_v1/PREREG.md:77` (window) and `:79` (read date). R449's GMX reserve ends
  2027-05-11; overlapping reserves on Binance prices are the lab's usual practice.

## 9. Costs at 1x, 2x and 3x
GMX 6 bp is the GMX-fee row (6 bp per side, c = 1.33). Sources: `x_revdyn_v1/results/gate0.json` and
`x_revclimb_v1/results/t4.json`.

| series, %/yr (Sharpe) | 1x | 2x | 3x | GMX 6 bp |
|---|---|---|---|---|
| TID13, pre (weeks 26-60) | +80.6 (1.44) | +72.2 (1.29) | +63.8 (1.15) | +77.8 (1.39) |
| TID13, formation | +64.5 (1.30) | +57.1 (1.15) | +49.7 (1.01) | +62.1 (1.25) |
| TID13, evaluation | +35.7 (0.72) | +30.0 (0.60) | +24.3 (0.49) | +33.8 (0.68) |
| TID13, pooled 26-164 | +57.8 (1.13) | +50.8 (1.00) | +43.7 (0.86) | +55.5 (1.09) |
| TID13, pooled after tax | +39.7 | +34.8 | +30.0 | +38.0 |
| TID13 minus BETA_LONG, evaluation (NW t) | +62.0 (0.72) | +56.3 (0.65) | +50.6 (0.58) | +60.1 (0.69) |
| TID13 minus CASH, evaluation (NW t) | +31.6 (0.68) | +25.9 (0.55) | +20.2 (0.43) | +29.7 (0.64) |
| TSMOM_30d, pooled 26-164 | +51.8 (0.99) | +38.9 (0.73) | +25.9 (0.48) | +47.5 (0.90) |
| SM13, pooled 26-164 | -0.4 | -0.3 | -5.0 | +1.4 |
| R932 T4 learned climber policy, evaluation | -1.8 | -9.6 | -17.3 | -4.4 |

- Going from 1x to 3x costs takes 14 points a year off TID13's pooled return (+57.8% to +43.7%); its switching
  turnover is 18 to 29 a year.
- The best static expert is re-chosen at each cost level from earlier weeks. In evaluation it is BETA_LONG at every
  cost (-26.3%/yr, almost no turnover).
- R932's T1-T3 use the traders' own net mark-to-market pnl (their fees paid), so a cost multiplier does not apply to
  them.

## 10. Forecasts (written in the freeze commit 7b3e503d7)

| Id | Event | p | Outcome | Resolve row |
|---|---|---|---|---|
| F980 | R932 T1 PASS | 0.35 | 0 (NULL) | F985 |
| F981 | pre excess half-life at most 4 weeks | 0.55 | 1 (0 weeks: no positive excess to decay, so no measured duration) | F986 |
| F982 | T4 REPRODUCIBLE | 0.05 | 0 (LOSS) | F987 |
| F983 | pre-jump positioning beats its null at p < 0.05 in at least one segment | 0.20 | 1 (formation p 0.001; selection, section 4) | F988 |
| F984 | blow-up base rate at least 20% | 0.35 | 1 (48.8%) | F989 |
| F990 | R933 T-FWD PASS | 0.03 | pending (2027-06-30) | F995 |
| F991 | the selection picks a TID variant | 0.30 | 1 (TID13) | F996 |
| F992 | best TID beats best SM at gate 0 | 0.45 | 1 (Sharpe 0.997 against -0.008) | F997 |
| F993 | forward mean above cash (sign only) | 0.40 | pending (2027-06-30) | F998 |
| F994 | selected variant beats evaluation's BEST_STATIC at gate 0 | 0.45 | 1 (+56.3%/yr, t 0.65, sign only) | F999 |

The Brier score of the 8 resolved forecasts is 0.311 (R932's 5: 0.278), computed for this page from
`registry/forecasts.csv`. That is worse than 0.25, the score of a constant 0.5: the gate-0 events and the pre-jump test
came out 1 more often than forecast.

## 11. Independent review and how its findings were handled
- **Verdict.** REV3-REVIEW returned CHANGES_REQUESTED with 7 blocking findings: 3 high, 2 medium and 2 low
  (`campaign/handoffs/REV3-REVIEW.md`).
- **What held:** the freeze order, the data cut, point-in-time selection, T1's decisive NULL, T4's LOSS, R933's
  gate-0 computation and its frozen forward choice (TID13 against TSMOM_30d).
- **Fixed by REV3-FIX in 57303990e** (FINDINGS, the methods notes and the R932/R933/F988 rows; views in b2a700236). No
  read was rerun, no `results/` file changed, and no verdict or forecast value changed.
  1. **High: the 78% SIZING share is the zero-skill share of a trader who is often flat.** The text now says so, and
     the p < 1e-25 claim is gone. The split of SIZING into in/out-of-market and in-position parts is disclosed as not
     done.
  2. **High: the formation pre-jump result is carried by 5 accounts whose climbs come from those bets.** The text now
     says the null ignores selection, corrects "more than any shuffle" to one shuffle in 1,000, and drops "public data
     cannot reproduce it". The committed post hoc file `posthoc/prejump_concentration.py` gives the concentration
     numbers. F988 stays 1.
  3. **High: « pas plus d'une semaine » overstated the duration answer and left out 2025-26.** The answer is now per
     period: nothing measurable on pre, about 1 week on formation, and USD persistence with a 12.5-week half-life on
     evaluation, with the size and overlap caveats. The replication USD cells are reported.
  4. **Medium: the behaviour summary left out that climbers used less leverage.** The leverage contrasts were added
     (5.9x against 6.8x; evaluation -1.16, Holm p 0.029), and the pyramiding base, the house-money wording and
     « au moins une position liquidée » were corrected.
  5. **Medium: R933's one-shot read had no DATA_GAP path.** `scripts/rev3_fwd_check.py` now runs in the wrapper's
     preflight, with 7 known-answer tests; the frozen `rev3_fwd.py` is untouched. The raw-log fallback is still not
     written (disclosed).
  6. **Low: two trial counts.** R933 went from 90 to 108. R932 went from 130 to 141, not the review's 133: REV3-FIX also
     counted the 8 replication USD cells that finding 3 now quotes with t-statistics. **The orchestrator decides
     between 141 and 133 before the merge** (section 13).
  7. **Low: « copier ».** It became « Peut-on reproduire la stratégie décodée ? ». This page uses « reproduire » too.
- **Asked of this page by the review:** saying that TID13 in practice takes a BTC/ETH direction (section 7) and giving
  the 2027 run order (section 8). Both are done.

## 12. Limits and what was not checked
- **Scope.** One venue, GMX v2 on Arbitrum. The experts and the learned policy trade BTC and ETH only. Alt markets
  enter T2's attribution only where Binance prices cover the climb; the rest goes to the residual (13.7% of climb mtm
  pnl overall, with fees and funding).
- **Seen windows.** Formation and evaluation are gate 0 for both lanes. Pre is fresh for R932's T1, but R933's
  selection used all three windows (pooled weeks 26-164), so its gate-0 numbers include their own selection.
- **Regime.** Formation rose and evaluation fell. TID13's BTC beta is 0.37 on formation and -0.27 on evaluation.
- **Outcome selection in T2 and T3.** Climbers are chosen on climb pnl. Neither PREREG stated this pitfall for T2 and
  T3; FINDINGS now discloses it.
- **Not done, though named in the brief:**
  - the per-account curve fingerprints (skewness, drawdown profile, hit rate, payoff ratio, autocorrelation, beta) and
    per-account constrained style regressions on all accounts. They are in neither PREREG; returns-based style analysis
    enters only through R933's cohort detector;
  - the GMX market state (long/short open interest, borrowing and funding rates): the indexer serves it, but it was not
    fetched, so T3 used Binance's state only;
  - the LISTING_SHORT expert and alt markets in the expert book.
- **Not checked:**
  - a pre-jump null that re-selects climbers, and another jump threshold;
  - the SIZING split;
  - the boosting fit against a fit on hour-level aggregated rows;
  - TID13's sensitivity to the cohort definition (top 1%, 13 weeks) or to the ridge, and a 13-week trend expert to
    separate it from trend;
  - the EUR/USD effect on a euro stake, and price impact at the owner's size.
- **The forward test** can detect only a very large edge (section 8).

## 13. What it changes
- **For the owner.** Nothing to invest. Real money stays in cash until the forward verdict and the owner checks; the
  Livret A stays the hurdle. Watching top traders gives no strategy to reproduce at retail costs. The open question is
  whether the climbing cohort's style mix works as a regime signal on data nobody has seen, and the 2027 read answers
  it.
- **For the lab.**
  - **No public-information policy survives retail costs.** Public BTC/ETH state explains about 2% of the climbers'
    entries, the learned policy loses (-1.8%/yr at 1x on evaluation), and half of the climbs end in a blow-up within
    13 weeks (M1339-M1343 TESTED).
  - **Skill persistence depends on the regime.** It is not measurable on fresh 2023-24 weeks, lasts about 1 week in
    2024-25, and shows only as a USD size effect over months in 2025-26.
  - **TID13 is the lab's first dynamic rule with a large in-sample edge.** It is mostly a BTC/ETH direction call. M1344
    to M1348 stay REGISTERED until the forward read.
  - **Candidate next lanes, each with a new id if wanted:** a 13-week trend expert to separate TID13 from trend on seen
    weeks; a pre-jump test whose null re-selects climbers; the GMX raw-log fallback before 2027-06-30.
  - **Program trials:** 9,789,395 (`registry.program_trials('registry/rounds.csv')` at b2a700236), with R932 at 141 and
    R933 at 108.
- **Items for the orchestrator.**
  1. **R932's trial count:** 141 (REV3-FIX) or 133 (REV3-REVIEW). The row is new on this branch and becomes protected
     after the merge.
  2. **`lab integrity`'s baseline is now 6 SIDECAR_INVALID errors**, all in other lanes' frozen sidecars: the brief's
     four (parting_v1, twin_brazil_v1, twin_memory_v1, twin_shares_v1), twin_korea_v1 (on BASE since 05f79680f) and
     twin_twice_v1 (R586, which came in with the default branch that integrate.py merged). None was edited.
  3. **A lane family row for the other session's R586.** R586 `twin_twice_v1` was frozen on the default branch
     (d6aa65f73) without a `registry/lane_families.csv` row. Without it, `scripts/carte.py --check` and
     `tests/test_carte.py` fail and integrate.py cannot end clean. This branch adds `twin_twice_v1,xsec`, the family of
     its four twin_* siblings, as was done for R581 in 41598d168 (#176). R586's session can reclassify it. If that
     session adds its own row, keep only one after the union merge.
  4. **R933's forward read** runs on the lab host only (section 8), in the order fetch, frame check, read.
  5. **The GMX raw-log fallback** is not written, so the 2027 read depends on the Subsquid indexer.
  6. **Locks** `campaign/locks/REV3-DATA` through `REV3-REPORT` are left for the orchestrator.

## 14. Records
- **Ids used (the whole allocation):**
  - rounds R932 (DONE / NULL, 141 trials) and R933 (REGISTERED / PENDING, 108);
  - forecasts F980-F984 and F990-F994, with resolve rows F985-F989, F996, F997 and F999; F995 and F998 resolve at the
    forward read;
  - methods M1339-M1343 (TESTED) and M1344-M1348 (REGISTERED).

  No id is returned unused.
- **Commits on `kiro/rev3-dyn`:**

  | Commit | Step |
  |---|---|
  | fcf7f1e54 | REV3-DATA |
  | 7b3e503d7 | REV3-PREREG, the freeze |
  | acb44abf3 | REV3-READ, code and results |
  | 01389dd2d | REV3-READ, FINDINGS and registry rows |
  | 57303990e | REV3-FIX |
  | b2a700236 | REV3-FIX, regenerated views |
  | this page | REV3-REPORT |

- **Code.**
  - Frozen (pinned by the PREREGs): `lab/rev3data.py`, `lab/revclimb.py`, `lab/revdyn.py`, `scripts/rev3_data.py`,
    `scripts/rev3_power.py` and `scripts/rev3_fwd.py`.
  - Read code: `lab/revclimb_labels.py`, `scripts/run_x_revclimb.py` and `scripts/run_x_revdyn.py`.
  - Forward guard and post hoc file: `scripts/rev3_fwd_check.py` and
    `experiments/x_revclimb_v1/posthoc/prejump_concentration.py`.
  - The R933 lane in `scripts/kiro_forward_reads.py`.
- **Known-answer tests:** `tests/test_rev3data.py`, `test_revclimb.py`, `test_revclimb_labels.py`, `test_revdyn.py`,
  `test_rev3_fwd_check.py` and `test_kiro_forward_reads.py`.
- **Data:** `data/rev3_gmx_20261224` (736 MB, 1,065 files), linked into the pool with its provenance record.
- **Reproduce:**
  ```
  PY=.venv/bin/python
  $PY -m unittest tests.test_rev3data tests.test_revclimb tests.test_revclimb_labels tests.test_revdyn \
      tests.test_rev3_fwd_check tests.test_kiro_forward_reads
  $PY scripts/run_x_revclimb.py read   # refuses: results/.read_started exists (the read ran once)
  $PY scripts/run_x_revdyn.py gate0    # refuses: results/.gate0_started exists (gate 0 ran once)
  ```
