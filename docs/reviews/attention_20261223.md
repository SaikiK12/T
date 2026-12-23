# Investor attention from Wikipedia pageviews: Liu-Tsyvinski with an unrevised input (R863 x_attention_v1), 2026-12-23

## Résumé pour le propriétaire
- **L'idée testée.** Quand un crypto-actif attire soudain l'attention (plus de lecteurs que d'habitude sur sa page
  Wikipedia), son prix monte-t-il la semaine suivante, comme l'ont trouvé Liu et Tsyvinski (2021) avec Google, puis
  retombe-t-il 4 à 8 semaines plus tard (achats « d'attention » qui se retournent) ?
- **Les données.** Les consultations quotidiennes Wikipedia de 19 crypto-actifs (Bitcoin, Ethereum et 17 autres),
  juillet 2015 à septembre 2026. Contrairement à Google Trends (bloqué dans le labo parce que ses chiffres changent à
  chaque téléchargement), ces chiffres sont des comptes absolus. Vérification : pour le 4 mars 2024, les fichiers
  bruts de Wikimedia donnent exactement les mêmes nombres que l'API, pour les 13 pages trouvées.
- **Le résultat : non.** Une hausse d'attention d'un écart-type est suivie en moyenne de +0,8 % la semaine d'après
  (panel de 18 actifs), mais ce n'est pas distinguable du hasard (t = 1,5 ; il faut au moins 2). L'effet existait
  faiblement en 2016-2019 (+1,5 %, t 1,7) et a disparu depuis 2021 (Bitcoin −0,15 %, t −0,3). Aucune rechute
  à 4-8 semaines : les pentes sont même positives.
- **Le portefeuille.** « Acheté sur BTC/ETH (perpétuel, sans levier) la semaine qui suit une hausse d'attention,
  sinon cash », mai 2021 à septembre 2026, coûts doublés et funding payés : **0,67 point de base par jour**, moins que
  le T-bill (1,13) et bien moins que garder BTC/ETH (4,67) ou la règle de tendance R800 du labo (3,03).
- **« Gros gains, petites pertes ».** Ce portefeuille a bien une asymétrie positive (1,46 sur les mois), mais la règle
  de tendance R800 fait mieux sur tous les points : asymétrie 1,70, pire mois −10 % (contre −21 %), perte maximale
  39 % (contre 56 %). Sans leurs 10 % de meilleurs mois, les trois portefeuilles perdent de l'argent : en crypto, les
  gains viennent de quelques mois.
- **Ce que ça change pour vous : rien à acheter.** L'argent reste à 100 % en cash ou Livret A. L'attention Wikipedia
  ne donne pas d'avantage exploitable ; le jeu de données est gardé pour d'autres tests du labo.

## Question and pre-registration
- Lane `experiments/x_attention_v1`, round R863, method M937 (ATLAS-T's replacement for M092's blocked Google
  Trends input). PREREG sha256 `17143e24…` frozen and committed (`1803e7a96`) before any return was read. One read.
- Hypotheses (Liu-Tsyvinski 2021 RFS; Da-Engelberg-Gao 2011 JF; Barber-Odean 2008 RFS): weekly abnormal attention
  predicts (a) a positive next-week return and (b) a negative return over weeks 4-8. Expected result: NULL (ATLAS-T,
  `docs/reviews/method_atlas_traders_20261223.md`: the crypto anomaly zoo fails 2026 replications).
- 10 trials: H1a/H1b/H1c (BTC, ETH, pooled, next week), H2a/H2b/H2c (weeks 4-8), H3 (book), S1 (week fixed effects),
  S2a/S2b (7-language attention). Lane Bonferroni |t| 2.81.

## Data
- `data/attention_wiki_20261223` (new, in the pool; `docs/provenance/attention_wiki_20261223.json`;
  `scripts/attention_fetch.py`): Wikimedia REST per-article pageviews, agent `user`, all-access, daily 2015-07-01 to
  2026-09-30 (no request reaches 2026-10-01), for the canonical article of each coin plus all its namespace-0
  redirects. Redirects matter: after page moves the old title keeps the history (XRP: 87% of its views sit on
  "Ripple (payment protocol)"). 208 titles, 205 with data. VET has no English article; ATOM's starts 2026-04-10.
- Second source: the `pageview_complete` daily dump for 2024-03-04 equals the API on 13/13 coin articles (diff 0).
- Prices: R800's `data/e_longhist` (Bitstamp BTC, Coinbase ETH, Binance spot alts), Binance USD-M `data/klines_1h`
  (BTCUSDT, ETHUSDT) and Binance funding from `data/allvenue_funding`, all read with filters `< 2026-10-01` and
  outside 2020 (reserved). Perp against e_longhist weekly returns: correlation 0.99994, mean gap 6.3 bp per week.

## Method (`lab/attention.py`, 9 KATs in `tests/test_x_attention.py`)
- Weekly views V (Monday-Sunday UTC), abnormal growth A = ln V − ln(mean of the 8 previous weeks), standardised in
  real time on the coin's own past (expanding mean and sd, >= 26 weeks, clipped at ±4): z.
- One publication day: the forecast made with Sunday's views starts at Monday's close. Targets: the next 7 days' log
  return and the log return of weeks 4-8.
- Time series: OLS with Newey-West (lag 4, or 8 for the overlapping 5-week target). Panel: pooled OLS clustered by
  week; Driscoll-Kraay (lag 8) for the 5-week target.
- Book: long 1x perp for the week when z > 0, else flat, booked daily with R800's `lab.e_tsmom.book` (6/12/18 bp per
  side, Binance funding), against always-long and R800's BLEND_LF trend rule on the same days, 2021-05-01..2026-09-30.

## Results (`experiments/x_attention_v1/results/decision.json`, `books.csv`)
| Test | slope per sd | t | n | verdict |
|---|---|---|---|---|
| H1a BTC next week | +0.64% | 1.03 | 499 weeks | NULL |
| H1b ETH next week | +1.51% | 1.49 | 487 | NULL |
| H1c panel next week | +0.79% | 1.51 | 6,237 coin-weeks | NULL |
| H2a BTC weeks 4-8 | +2.12% | 1.05 | 488 | NULL (no reversal) |
| H2b ETH weeks 4-8 | +3.87% | 1.17 | 479 | NULL (no reversal) |
| H2c panel weeks 4-8 | +1.06% | 0.43 | 6,109 | NULL (no reversal) |
| S1 panel, week fixed effects | +0.41% | 1.40 | 6,061 | NULL |
| S2a / S2b 7 languages, BTC / ETH | +0.49% / +1.00% | 0.84 / 1.05 | 499 / 487 | NULL |

By period (descriptive): 2016-2019 BTC +1.55% (t 1.54), ETH +2.88% (t 1.75), panel +1.49% (t 1.73); 2021-2026 BTC
−0.15% (t −0.28), ETH +0.16% (t 0.17), panel +0.67% (t 1.12); 2026 panel +0.32% (t 0.40). The sign Liu-Tsyvinski
reported appears near their sample and fades after 2021, like the other replications ATLAS-T collected.

**Power.** Planned MDE (80%, two-sided 5%) 1.25% / 1.65% / 1.11% per sd; realised from the standard errors 1.73% /
2.84% / 1.46% (the panel's design effect was larger than assumed). Whole-sample CI95 for the panel is −0.23..+1.82%:
an effect up to about 1.5% per sd is not excluded. On 2021-2026, BTC's CI95 (−1.19..+0.89%) excludes the 1.2% working
size; ETH's and the panel's do not.

| BTC+ETH perp book, 2x costs | net bp/day | Sharpe | max DD | month skew | best 10% months / up months | worst month |
|---|---|---|---|---|---|---|
| Attention long/flat | 0.67 | 0.07 | 56% | 1.46 | 65% | −21% |
| Always-long | 4.67 | 0.28 | 77% | 0.40 | 45% | −41% |
| R800 trend | 3.03 | 0.46 | 39% | 1.70 | 59% | −10% |

H3: alpha on always-long −1.27 bp/day (NW t −0.40, beta 0.41), minus trend −2.36 (t −0.75); 1x 0.88, 3x 0.45 bp/day.
Below cash (1.13 bp/day) at every cost level. H3 was declared a futility screen (alpha MDE 10.4 bp/day).

## What changes
- Registry: R863 NULL (10 trials); M937 TESTED (NULL0); M092 note: its attention input now exists unrevised, its
  other inputs stay blocked; new rows M1115 (book), M1116 (reversal), M1117 (week-FE cross-section), M1118
  (multi-language), all TESTED NULL; forecasts F408-F410 resolved 0 by F411-F413.
- No forward lane: detecting the 2016-2019 size (about 1.5% per sd) forward would take about 350 weeks.
- For the owner's convex profile, R800's trend rule stays the lab's best long-only shape; attention adds nothing to it
  in this test.

## Limits (not checked)
Liu-Tsyvinski's attention tables (not read; no PDF tool on this host); Google Trends and Twitter counts; daily or
intraday timing; a short side; alts' non-English articles; second-source days other than 2024-03-04; automated
traffic misclassified as `user`.
