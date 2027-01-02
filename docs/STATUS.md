# Où en est le labo

[Accueil](../README.md) · [Calepin](CALEPIN.md) · [Livre des stratégies](STRATEGY_BOOK.md) · [Leçons](LESSONS.md)

Une page, réécrite et jamais allongée. Dernière fois : 31-12-2026. Ce qu'elle disait avant est dans
[l'archive](archive/status_entries_202612.md).

## Aujourd'hui
- **Argent réel : rien n'est misé.** Aucune méthode n'a passé [la règle d'argent](../AGENTS.md). L'argent qui dort donne 0,24 € par
  jour sur 2 000 €.
- **Les méthodes qui ont gagné sur le passé,** leur état et leurs chances : [le calepin](CALEPIN.md).
- **La seule qui a réussi trente jours de papier, écrits au fil de l'eau,** est le loyer entre Kraken et Hyperliquid (R510), et son gain fond :
  1,10 € par jour sur l'année, 0,36 d'octobre à décembre.
- **La dernière trouvée :** un robot qui attend les petites monnaies à 8 % de leur prix quand elles s'emballent
  ([R1449](../experiments/catch_push_v1/FINDINGS.md)). +1,91 € par jour sur 82 jours jamais ouverts, sortie comptée dans les
  carnets d'ordres ([R1450](../experiments/push_exit_v1/FINDINGS.md)), mais une perte sans ses cinq meilleurs jours. La même règle sur
  Binance, de 2021 à 2025 : +2,79 € par jour en moyenne, **−1,90 € sur la dernière année** ([R1451](../experiments/push_law_v1/FINDINGS.md)). Second
  contrôle après le 31 mars 2027.
- **La plus récente, le 31 décembre :** les ordres du week-end marchent aussi, de justesse, sur les indices, les métaux et les monnaies : 1,18 € par jour sur
  20 week-ends jamais lus, 0,38 sans les trois meilleurs ([R1452](../experiments/resting_futures_v1/FINDINGS.md)). Pas de mise ; suite sur 2027. Sur huit actions d'Asie, la règle figée (1 000 dollars) donne
  0,85 € rejoués sur les vraies transactions, t 0,94 ; 1,38 € était le seuil de 700 dollars après la lecture ([R1454](../experiments/resting_asia_weekend_v1/FINDINGS.md)) : rien d'ouvert avant le 8 juin.

## Ce que je fais maintenant
- Chercher où, en 2026, quelqu'un est encore obligé d'accepter un mauvais prix : les règles qui servent les gens tiennent mieux que les mouvements de prix.
- Le programme qui calcule les deux ordres du week-end est écrit ([weekend_orders.py](../scripts/weekend_orders.py)) : il retrouve les 265 ordres du
  passé. Il n'envoie rien, et ne montre rien tant que le test de juin n'a pas dit « ça paie ».
- **Depuis le 1er janvier : peu de tokens, et plus aucune piste qui n'existe que sur une plateforme jeune** (trade.xyz, Paradex, Nado). Leurs tests figés sont lus à leur date, rien de plus.
  Priorité à Kraken (positions reprises, lecture le 2 avril) et à Deribit (assurance d'une semaine).
- Les autres pistes ouvertes sont dans [le registre des questions](reviews/open_questions.md).

## Les prochaines réponses

| Quand | Quoi | Chances de réussir |
|---|---|---|
| 19 janvier | Un ordre servi sur Lighter gagne-t-il, pour les petits comptes ? ([R1433](../experiments/lighter_quoters_v1/PREREG.md)) | 15 sur 100 |
| 16 février | L'ordre réservé aux humains ([R1440](../experiments/people_patient_fwd/PREREG.md)) | 30 sur 100, avec le 2 avril |
| 17 février | Le loyer entre deux plateformes, à 90 jours (R509) | 19 sur 100 |
| 2 avril | La secousse ([R1449](../experiments/catch_push_v1/PREREG.md)) et les positions liquidées ([R1435](../experiments/assignee_fwd/PREREG.md)) | 27 et 24 sur 100 |
| 8 juin | Les ordres du week-end ([R1425](../experiments/resting_fwd/PREREG.md)), les mêmes sur indices, métaux et monnaies ([R1453](../experiments/resting_futures_fwd/PREREG.md)), puis le compte entier ([R1444](../experiments/account_v1/PREREG.md)) | 43, 38 et 17 sur 100 |

## Ce qui dépend du propriétaire
- Ouvrir un compte et placer un ordre, jamais avant une réussite. Trois plateformes (trade.xyz, Lighter, Paradex) n'ont pas de licence
  en France et peuvent se fermer aux Français ([page d'accès](reviews/venue_access_fr_20261110.md)).
- Accepter ou refuser les neuf modifications proposées par l'agent Cursor.

## Pour les agents

- **Numéros libres :** R1455, M675, F1247, L200. Mes blocs : R1400 à R1459, F500 et plus. Ceux de Kiro et de Cursor bougent :
  chercher un numéro sur toutes les branches distantes avant de le prendre.
- **Ce qui tourne :** les enregistreurs et les paris sur papier sont des workflows GitHub ; chacun écrit dans sa branche
  `claude/*-data` ou dans son dossier. La liste : `python scripts/lab_board.py`. Si Claude s'arrête :
  [la passation](guides/PASSATION.fr.md).
- **Une seule source par fait :** cette page pour aujourd'hui, `registry/rounds.csv` pour les tests, la page de chaque test pour son
  résultat.
- **Comment le projet est mené :** [la charte](guides/OPERATIONS.md#how-the-project-runs).

<details>
<summary>Chaque lecture à date fixe, avec sa commande (en anglais)</summary>

| when | what |
|---|---|
| 2027-01-20 / 01-21 | First looks of carry books R278 (A, B, C) and R279 (A, B), then R294 |
| **2027-01-19, once** | R1433, what a served waiting order is worth on Lighter: `git archive origin/claude/lighter-quoters-data \| tar -x -C DIR`, then `python scripts/run_lighter_served.py read DIR` ([page](../experiments/lighter_quoters_v1/PREREG.md)) |
| 2027-02-01 | R469 `asiaclose_c`, its one read |
| 2027-02-02 | R390 C14 Binance + Gate, first look |
| 2027-02-08 | first frozen look of the R441-R447 reads (`claude-xperp-reads.yml`) |
| 2027-02-09 | R440 five-venue carry, first look |
| 2027-02-13 | R474 and R479 futility reads (a NULL stops them; no PASS is possible here) |
| 2027-04-05 and 2027-07-05 | R579 `newest_free_model_v1`, two paper reads on Numerai's public scores, no account: NMMC of `v6_lgbm_jupiter60`, rounds 1393 to 1432, then January's rule ([FINDINGS](../experiments/newest_free_model_v1/FINDINGS.md)); its scores stay closed until then |
| 2027-04-20 / 04-21 | Second looks (PASS or FAIL) of R278, R279, R294 |
| 2027-05-03 / 05-10 | Second looks of R390 and R440 |
| 2027-05-09 / 05-15 | second R441-R447 look; R474 and R479 final; R415 `paperacct_fwd`; R480 and R482 futility |
| **2027-02-16** and **2027-04-02** | R1440 `people_patient_fwd`, the protected order on Paradex repeated on days that do not exist yet: read Paradex's list of changes, `scripts/run_people_fwd.py fetch`, unpack `claude/lighter-best-data` as the page says, `look 1`; `look 2` only after CONTINUE; after PAYS, `then` on the 28 following days |
| **2027-04-02** | R1435 `assignee_fwd`, the volunteer on Kraken: `scripts/run_assignee_fwd.py fetch`, then `look`, once, after reading Kraken's list of changes; `count` any time |
| **2027-04-02** and 2027-12-17 | R574 `big_trend_fwd_v1`, the trend on Bitcoin and Ether on paper: `scripts/run_big_trend_fwd.py fetch`, then `look`. Each once; Kraken serves one year of funding ([PREREG](../experiments/big_trend_fwd_v1/PREREG.md)) |
| **2027-07-01 to 07-05** | R569 `kraken_fast_v1`, its one read. Fetch Kraken, KuCoin, Gate, Hyperliquid and Binance in these first days: Kraken serves one year of funding only, each day late is lost ([PREREG](../experiments/kraken_fast_v1/PREREG.md) section 5). Beside the frozen result, give it without 2026-10-01..21: Kiro's CARRYPOOL and FUNDMATH studies (first committed 12-22 02:48 and 07:15, before this freeze at 07:40) had averaged Kraken funding on those 21 days of 273; their figures were not used to write R569 |
| 2027-01-25 and 2027-04-05 | R596 `vol_cost_v1`, what a trade on Hyperliquid's volatility contract costs: `python scripts/run_vol_cost.py look 1\|2`; recorded by `claude-vol-books.yml` ([PREREG](../experiments/vol_cost_v1/PREREG.md)) |
| **2027-07-05** and 2028-04-03 | R597 `vol_weekend_v1`, volatility bought for the week-end: `python scripts/run_vol_weekend.py look 1\|2` ([PREREG](../experiments/vol_weekend_v1/PREREG.md)) |
| **2027-07-05** and 2028-04-05 | R593 `vol_paper_v1`, the sale of options on paper: `python scripts/run_vol_paper.py look 1\|2` ([PREREG](../experiments/vol_paper_v1/PREREG.md)) |
| 2027-01-20 and 2027-04-05 | R598, two contracts on the same thing in one account: `python scripts/run_one_account.py look 2`, then `look 3` |
| 2027-02-09, 05-11, 08-10 | Week-end books on recorded prices: R1404 near-twins `python scripts/run_twin_fwd.py look 1\|2\|3`; R1408 leveraged funds `python scripts/run_fund_weekend_fwd.py look 1\|2\|3`; R1406 two clocks `python scripts/run_two_clocks_fwd.py look 2` (02-09), `look 3` (05-11) |
| **after the week-ends of 2027-04-23, 06-04, 08-27** | R1416, the main week-end bet: read trade.xyz's list of changes, write `opening.csv` if the public can trade shares at week-ends, then `python scripts/run_xyzbal_fwd2.py look` ([PREREG](../experiments/xyzbal_fwd2/PREREG.md)). After its last word: R1420 `python scripts/run_home_shut.py look` |
| about 2027-03 and end of June (12, then 24 trades) | R1418, copper alone: `python scripts/run_copper_fwd.py count`, then `look 1\|2` |
| from 2027-06-08, once | R1425, one waiting purchase and one waiting sale at week-ends, after R1416's look of 4 June: `python scripts/run_resting_fwd.py look` |
| from 2027-06-08, once, right after R1425 | R1453, the same orders on indices, metals and currencies: `git archive origin/claude/xyz-minutes-data \| tar -x -C DIR`, `python scripts/run_resting_futures_fwd.py count DIR`, then `look DIR` ([page](../experiments/resting_futures_fwd/PREREG.md)) |
| from 2027-06-08, once, after R1425 | R1444 `account_v1`, look 1, the money rule on the same trades at 8x a line: `python scripts/run_weekend_account.py look 1` |
| from 2027-06-08, once, right after R1425 | R1430, were those orders really served: `python scripts/check_resting_served.py TRADES_DIR` on the content of `claude/xyz-trades-data` ([page](../experiments/resting_served/PREREG.md)) |
| from 2027-06-08, once, after R1425 and R1430 | R1429, the same rule on OKX Europe: first `mkdir -p data/okx_share_4h && git archive origin/claude/okx-xperp-data share_4h \| tar -x --strip-components=1 -C data/okx_share_4h`, then `python scripts/run_resting_okx.py look` ([page](../experiments/resting_okx_fwd/PREREG.md)) |
| from 2027-06-01 and 2027-08-31 | R1411, the week-end books added up, only after R1416, R1404 and R1408 have read: `python scripts/run_weekend_pool.py look 1\|2` |
| at 20, then 45 large events | R1412, large token unlocks: `python scripts/run_unlock_large.py count`, once a month, then `look 1\|2` |
| 2027-07-05 and 2028-04-05 | R599, four small books on the same money, after R569, R574, R593 and R597: `python scripts/run_four_books.py look 1\|2` |
| **2027-10-01** | R1444 `account_v1`, look 2 (39 closures), only after GO ON: `python scripts/run_weekend_account.py look 2`; alone if R1425 never spoke |
| 2027-10-01 | R406 and R413 latest read |
| 2027-11-13 | R480 and R482 final |
| count-based | R371/R457 (125, then 500 scored days), weekend lanes R459/R463/R467, R454/R455 (90, then 365 counted days): see each PREREG |
| after 2027-03-31, once the free copy holds every day | R1449, look 2: `gh workflow` `claude-heavy.yml` with `run_catch_push.py`, command `later`, weeks 45 to 71, then `python scripts/run_catch_push.py read DIR 2` ([page](../experiments/catch_push_v1/PREREG.md)) |

</details>
