# Short-scarcity selector for the Kraken/Hyperliquid carry (R877, x_shortsel_v1), 2026-12-23

## Résumé pour le propriétaire
- **La question.** Le carry Kraken/Hyperliquid (CARRY_KHL) gagne l'écart de funding entre les deux plateformes. Sur
  certaines cryptos, le perp de Kraken est le seul moyen régulé dans l'UE de prendre une position à levier (pas de
  marge Kraken, pas d'OKX Europe, pas de One Trading, pas de CME). Sur ces 25 cryptos, l'écart de funding était bien
  plus dispersé en janvier. L'idée testée : faire le carry seulement sur ces cryptos rapporterait plus.
- **La réponse, en une phrase.** Non : limiter le carry à ces cryptos n'a pas rapporté plus de façon distinguable du
  hasard (+1,09 point de base par jour, t 0,62), et sur les trois derniers mois observés (juillet-septembre 2026)
  l'avantage était quasi nul (+0,18 pb/jour).
- **Pourquoi.** Ces cryptos sont bien là où se trouve l'argent du carry : elles font 59 % de son gain alors qu'elles ne
  sont que 24 % des cryptos. Mais la règle actuelle (prendre les plus gros écarts des 14 derniers jours) les choisit
  déjà toute seule quand elles paient. Les restreindre n'ajoute pas d'information. Cela concentre seulement le
  portefeuille (5 positions au lieu de 19) sur les carnets les plus minces et les plus chers de Kraken.
- **Le mécanisme.** L'écart plus grand sur ces cryptos vient surtout de leur faible volume (+8,9 pb/jour d'écart
  absolu, qui tombe à +3,2 et n'est plus significatif quand on tient compte du volume). Ce n'est pas l'absence d'autre
  plateforme régulée en tant que telle.
- **La durée de vie.** Cet écart se réduit de moitié en environ 7,8 mois (15,7 pb/jour en janvier, 7,2 en septembre).
  La part de ces cryptos dans le gain du carry est passée de 68 % (T1) à 32 % (T3).
- **Ce que ça change pour vous.** Rien à faire : on garde la règle du carry sur toutes les cryptos. Le vrai test est
  écrit et gelé : on le lira une seule fois, à partir du 30 juin 2027 (fin de la réserve Kraken). Il ne pourra
  confirmer qu'un avantage fort (environ 6 pb/jour). Aucun argent réel, aucun ordre.

## What was done
- Lane `experiments/x_shortsel_v1` (R877, one registry row, 74 trials). PREREG `0d8e4c28` frozen in 89d50898b after
  the power step, before any statistic linking D, |D| or P&L to `only_k`. Seen rows < 2026-10-01 only, filtered at read
  time. Code: `scripts/run_x_shortsel.py` (power, run, forward), `scripts/x_shortsel_posthoc.py`,
  `tests/test_x_shortsel.py` (6 known-answer tests, including the forward read end to end).
- Treatment: R895's `only_k` (`experiments/x_shortcon_v1/treatment.csv`). T1 uses the January 2026 status fixed over
  the window; the forward T2 uses the September 2026 status, frozen.
- The book: R275's rule (`lab.xfund`, L14d th5%) unchanged, with K scaled at R275's density (20 slots per 111 coins):
  all 106 coins K 19, `only_k` 25 coins K 5, `not_only_k` 81 coins K 15.

## Results (gate 0, 273 days 2025-12-31..2026-09-29, bp/day of book capital, week-clustered t)
| cell (14 bp per leg) | whole | 2026-07..09 |
|---|---|---|
| all-coins book | 5.94 (6.24) | 3.69 (3.76) |
| `only_k` book | 7.03 (3.47) | 3.87 (2.47) |
| `only_k` minus all (gate 0, FAIL0) | +1.09 (0.62) | +0.18 (0.15) |
| `only_k` minus `not_only_k` | +3.37 (1.65) | +0.22 (0.16) |
| `only_k` minus volume-matched book | +2.52 (1.16) | +0.22 (0.11) |
| `only_k` at 21 bp minus all at 14 bp | +0.59 (0.33) | -0.36 (-0.30) |

- At 1x and 3x the `only_k` minus all difference is +1.13 and +1.04 (whole window).
- T3 (961 coin-months, month FE, coin clusters): |mean D| on `only_k` +8.93 bp/day (t 4.68, circular: R895's P4 was
  known); with log Kraken and HL volume +3.17 (t 1.54), **mechanism NULL**. The rule's own signal predicts next-month
  carry (+0.20 per bp/day of trailing |D|, t 4.25); `only_k` adds +1.53 (t 1.13), **incremental value NULL**. The
  monthly |D| gap halves in 7.8 months (lambda/SE 2.16).
- Post hoc: `only_k` coins earn 59% of the all-coins book's net (Q1 68%, Q3 32%) on 44% of its pair-days.

## The decisive test (T2, forward) and its data
- `only_k` (11 coins, K 2) minus all (106, K 19) at 14 bp, decisions 2026-10-01..2027-06-29. Read once with
  `scripts/run_x_shortsel.py forward --root <R509 root>` on or after 2027-06-30T01:00Z. PASS if the difference > 0 with
  t >= 2 and the `only_k` net > 0. MDE80 4.6-6.0 bp/day: it is a monitor for a 2 bp/day selector. T2b replicates the
  |D| gap out of time.
- R509's forward root already records every series the read needs: daily closes and hourly funding of all 111 coins on
  both venues from 2026-10-01. It is kept only in the GitHub Actions cache. The orchestrator must keep R509 ticking
  through 2027-06-30 or rebuild the root from the public APIs before 2027-09-30 (details in FINDINGS).
- An out-of-time label on 2025-06..12 (Kraken funding rebuilt from mark/index premia, calibrated on the seen overlap)
  is designed in the PREREG (T4) and was not run.

## Checks and limits
- The pool's daily bars equal a separate fetch of the venues' own candles on every coin-day (Kraken 28,690,
  Hyperliquid 28,341). R508's table rebuilt here earns 6.15 bp/day at 1x against R508's committed 7.19 (daily
  correlation 0.88; a different Kraken fetch and start date).
- Kraken's real thin-book costs (R510: 18 bp per Kraken leg-side) are above the 7-21 bp charged. The cost-asymmetry
  cell removes most of the `only_k` advantage.
- Full tables, data notes and the forward-data plan: `experiments/x_shortsel_v1/FINDINGS.md`.
