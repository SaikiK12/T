# Bubble physics (Sornette's LPPLS confidence indicator) as a crash warning for crypto, R890 NULL0 (2026-12-23)

## Résumé pour le propriétaire
- **La question.** La « physique des bulles » de Didier Sornette (modèle LPPLS) dit qu'une bulle monte de plus en plus
  vite, avec des oscillations qui se resserrent, jusqu'à une date critique où le krach devient probable. Un
  « indicateur de confiance » compte, chaque jour, la part des fenêtres d'historique où ce motif est reconnu. Nous
  l'avons calculé nous-mêmes, avec seulement le passé, sur le bitcoin, l'ether et six altcoins (2019 à 2026, une
  période que les articles publiés n'ont pas vue), en données journalières et en barres de 4 heures.
- **Le résultat : non.** Avec les règles fixées à l'avance, l'indicateur ne s'allume presque jamais (0,4 % des jours).
  Il ne prévient donc pas les krachs (baisse d'au moins 20 % en 30 jours, qui touche 38 % des jours dans cet
  échantillon). Une mesure simple fait beaucoup mieux : la volatilité des 30 derniers jours classe les jours à risque
  avec un score de 0,67 (0,50 = hasard), contre 0,50 pour l'indicateur LPPLS.
- **Pour l'argent.** Sortir d'une position longue quand l'indicateur s'allume ne change presque rien (exposition 99 %,
  même rendement que rester investi). La règle de tendance déjà testée (R800) protège mieux : perte maximale -57 % au
  lieu de -79 %. Le plafond de levier du carry (2x vers 1x) ne s'est jamais déclenché de 2024 à 2026.
- **Ce que cela change pour vous : rien.** Votre argent reste à 100 % en liquidités. Aucune nouvelle piste de test réel
  n'est proposée. En assouplissant les filtres après coup, l'indicateur s'allume plus souvent (10 % des jours) mais
  reste loin derrière la volatilité (0,53 contre 0,67).

## Question and design
Does a real-time LPPLS confidence indicator, computed from past prices only, warn of crashes (a drawdown of at least
20% within 30 days) better than volatility, run-up or trend baselines, and does it add value as a de-risking signal
for long exposure or as a cap on the carry's leverage? Frozen PREREG `experiments/x_bubble_v1/PREREG.md` (sha256
3d61db96, commit 2a1682538), registry R890, methods M1255-M1259, forecasts F455-F457.

- **Model and fit.** Filimonov and Sornette (2013), Physica A 392, arXiv:1108.0099 v3, sec. IV.1: eq. 13 writes
  ln p(t) = A + B f + C1 g + C2 h with f = (tc - t)^m, g = f cos(omega ln(tc - t)), h = f sin(omega ln(tc - t)), and
  C1 = C cos phi, C2 = C sin phi (eq. 12). The linear parameters are slaved to (tc, m, omega) through the 4x4 normal
  equations of eq. 17, so the cost F1(tc, m, omega) of eqs. 15-16 is searched in three dimensions. `lab/lppls.py`
  evaluates eq. 17 for all windows ending on one bar at once (the 13 sums are cumulative sums), on a grid of 1,800
  (tc, m, omega) points, then a 5x5x5 zoom around each window's best point.
- **Indicator.** Sornette et al. (2015, Shanghai post-mortem): the share of windows whose fit passes filter conditions,
  B < 0 for a positive bubble and B > 0 for a negative one. Frozen filter: m in [0.1, 0.9], omega in [6, 13],
  0 < tc - t2 <= 0.1 n, (omega / 2 pi) ln((tc - t1) / (tc - t2)) >= 2.5 oscillations, damping m|B| / (omega|C|) >= 0.8.
  Windows: 17 daily (40 to 360 days) and 17 at 4h (10 to 90 days). Warning: CI >= 0.10, in force 30 days.
- **Known-answer tests** (`tests/test_lppls.py`, 6): noisy synthetic LPPLS paths recover tc within 2.5 bars, m within
  0.12 and omega within 1.0; eq. 17's SSE equals a 7-parameter brute-force least squares to 1e-9; the grid fit is not
  worse than a dense brute-force grid; multi-window sums equal single-window fits; a hand-computed filter case; clean
  synthetic bubbles flag by the sign of B.
- **Data** (rows before 2026-10-01, filtered at read time): R800's `e_longhist` daily closes (Bitstamp BTC, Coinbase
  ETH, Binance spot BNB, XRP, ADA, DOGE, LINK, LTC; sha256 match `docs/provenance/e_longhist.json`); Binance USD-M
  BTCUSDT/ETHUSDT hourly klines grouped to 4h (0 missing hours; daily closes within 5.5-6.0 bp median of the spot
  sources, return correlation 0.9997). Carry: TAILEVT's forecasts through CASCADE's book code.
- **Inference.** Pooled AUC with a circular block bootstrap of 90-day blocks, the same blocks for every asset,
  B = 2,000. Power from the outcome labels only, before the freeze: minimum detectable AUC difference 0.076 (daily) and
  0.196 (4h).

## Results (all from `experiments/x_bubble_v1/results/summary.json`; tables in FINDINGS)
| Test | LPPLS | best baseline | difference [95%] | verdict |
|---|---|---|---|---|
| H1 daily, crash AUC | 0.502 | VOL 0.668 | -0.166 [-0.233, -0.097] | fail |
| H1 4h, crash AUC | 0.507 | VOL 0.620 | -0.113 [-0.217, -0.031] | fail |
| H1n daily, rebound AUC (CI-) | 0.498 | VOL 0.641 | -0.143 [-0.209, -0.069] | fail |
| H1n 4h, rebound AUC (CI-) | 0.500 | VOL 0.624 | -0.124 [-0.234, -0.003] | fail |
| H2 daily, Sharpe at 2x costs | 1.028 | always-long 1.031, trend 1.188 | -0.003 [-0.030, 0.026]; -0.160 [-0.428, 0.123] | fail |
| H2 4h (BTC+ETH), Sharpe at 2x | 0.947 | always-long 1.002, trend 1.181 | -0.055; -0.234 | fail |
| H3 carry cap, net bp/day at 2x | -0.29 (= static 2x) | static 1x +1.38 | never active | fail |

- **The indicator is silent.** CI+ > 0 on 0.44% of daily asset-dates and 0.96% of 4h dates; CI+ >= 0.10 on 7 of 7,092
  daily asset-dates. Its rare warnings lean the right way (CI+ >= 0.05: precision 0.61 [0.37, 0.84] on 31 dates vs a
  0.378 base rate) but recall is 0.7%.
- **Why (post hoc, `results/posthoc/summary.json`).** Of 121,788 daily window fits, 8.4% pass the damping condition
  and 0.072% pass all five conditions. The best fit often sits on the search edge (m >= 0.9 in 49%, omega <= 3 in 26%,
  tc at the 0.2 n limit in 27%): most windows read as a drift with a distant critical time. A looser filter
  (m 0.01-0.99, omega 2-15, damping >= 0.5) fires on 10.3% of dates and gives AUC 0.530, still -0.138
  [-0.192, -0.072] below volatility. Neither filter beats a 30-day volatility number.
- **Costs and hurdles.** Spot 12/24/36 bp one-way; carry switching 25.6 bp per unit notional on both legs. All long
  books clear cash (1.13 bp/day) on this bull-dominated path; that is market beta, not a timing edge.

## How this fits the lab and the literature
- Shu and Zhu's v1 abstract (arXiv 1905.09647) says the daily indicator fails when Bitcoin moves a lot in a short time.
  On 2019-2026 out of sample the daily indicator fails more broadly, and our 4h version (their proposed fix, at a
  coarser scale than their 1h and 30 min) fails too.
- CASCADE (R870) found that a gauge must be rare and persistent to pay for switching. LPPLS is rare but uninformative.
  R800's trend blend remains the lab's de-risking reference (max drawdown -57% vs -79% always-long at half the
  exposure), though R800 itself has no alpha after 2021.
- Not checked: the exact filter constants of the cited papers (their open copies were not reachable from this host);
  intraday 1h/30 min scales; a local optimizer seeded from the grid; survivorship of the alts.

## Next step
None for money. If LPPLS is revisited, the only open variant with a stated mechanism is Shu and Zhu's 1h/30 min
multilevel scale on BTC, as a new lane with its own frozen filter, judged against 30-day volatility.
