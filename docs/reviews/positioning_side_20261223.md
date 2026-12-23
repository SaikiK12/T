# Kraken's long/short head count and the carry's side, R926 (x_position_v1, K35), 2026-12-23

## Résumé pour le propriétaire
- **La question.** Kraken publie, pour chaque contrat perpétuel, combien de comptes clients sont acheteurs (long) et
  combien sont vendeurs (short). Est-ce que ce chiffre aide le carry Kraken/Hyperliquid à choisir son sens, et à éviter
  les entrées perdantes ?
- **La réponse : non pour le choix du sens, oui comme petit indicateur.**
  - Quand une pièce a plus de comptes acheteurs que d'habitude, l'écart de financement entre Kraken et Hyperliquid
    (ce que le carry encaisse) baisse un peu la semaine suivante. L'effet est d'environ 1 à 1,5 point de base par jour
    pour un écart-type de positionnement, et il est statistiquement solide sous sa forme « écart à la normale de la
    pièce » (t -6).
  - Mais le carry n'entre que sur des écarts d'environ 23 à 27 points de base par jour, soit à peu près dix fois plus
    que ce que le positionnement peut faire bouger. Aucune des 180 entrées passées n'aurait été retournée par ce signal.
  - La règle qui saute les entrées où le positionnement « contredit » le sens gagne **0,31 point de base par jour de
    moins** que la règle actuelle, sur les mêmes 273 jours (à 14 pb de coût par jambe). Toutes les variantes et tous
    les coûts testés sont négatifs. Les entrées signalées démarrent un peu moins bien la première semaine (-25 pb), mais
    elles rapportent plus sur toute leur durée.
- **Ce que ça change pour vous.** Rien dans le carry : on garde la règle actuelle (moyenne des 14 derniers jours). Le
  chiffre long/short de Kraken devient un indicateur de suivi, pas un filtre d'entrée. Une lecture « en avant » sur
  2026-12-24..2027-06-29 est prévue une seule fois, à partir du 30 juin 2027. L'argent réel reste à 100 % en cash.
- **En une phrase.** Savoir combien de clients Kraken sont long ou short prédit un peu l'écart de la semaine suivante,
  mais n'aide pas le carry à choisir son sens ni à éviter les entrées perdantes : la règle actuelle fait mieux.

## Question and design
H-POSITION (MENDELEEV2's K35): Kraken's captive EEA clientele moves slowly and its head-count imbalance sets the local
price. So today's log(long accounts / short accounts) predicts D (Kraken minus Hyperliquid funding) over the next week
beyond D's trailing 14-day mean. A side rule that uses it should avoid gaps that are about to flip. The motivation is
R895 P3: short accounts multiply where Kraken longs pay more (t -4.89, contemporaneous, pooled). EDGESURVIVAL found
the carry's money is lost at entry.

PREREG `dc13cd9c` (commit b065772a6) was frozen after power and before any statistic linking positioning at t to D
after t, with forecasts F938-F941. Seen rows only: the funding panel filtered on both `hour` and `settle_ms` before
2026-10-01, and R862's analytics panel.

## Results (experiments/x_position_v1/FINDINGS.md has every cell)
- **T1 (decisive at gate 0): PASS, narrowly.** The slope of next-week D on lsr, with c14, coin FE and week clusters, is
  -3.04 bp/day per log point (t -2.05), -0.98 per within-coin sd. This is K35's sign. The level form does not survive
  week FE (t -1.81), D's last days (t -1.26) or coin clusters (t -1.47).
- The deviation from the coin's 90-day norm (z) is robust: -1.51 per sd (t -6.11). Post hoc, with D's recent path and
  week FE it is -0.90 (t -3.90).
- **T2 (label): the side rule loses.** skip1 minus R275 is -0.31 bp/day at 2x (t -1.44). flip1 is -0.34 and skip05
  -0.19. All 12 cost cells and all windows are negative.
- Entry losses: R275's entries flagged at s x z >= 1 have a first-7-day net 25 bp below the unflagged (+37 against
  +62, t -0.53), but a whole-trade net 127 bp higher. The share whose entry side D contradicts over days 0-6 is 14%
  for flagged entries against 29% for the others.
- **T3 (decisive for money): open.** Read once on or after 2027-06-30T01:00Z. MDE80 0.58 bp/day. The positioning for
  the window is fetched at the read: the endpoint keeps daily history from 2023-05-31, and re-served values are
  identical to R862's.
- Mechanism (post hoc): the predicted move is about 2.45 bp/day on flagged entries, against an entry gap of about
  23 bp/day. Positioning can slow a gap but not reverse it at R275's entry threshold.

## Costs and hurdles
- 1x/2x/3x = 7/14/21 bp per leg-side, plus R510's measured 18 bp. R275's book makes 6.21/5.75/5.29/5.49 bp/day of
  book capital on these days. It clears cash (1.13) and the stake bar (1.52), as R508, R877 and R923 already showed.
- The side rule's difference is negative at every cost. For the owner in EUR, the Livret A (1.70%/yr tax-free) is the
  bar against a carry taxed at 31.4% (EURBASE). Nothing here changes that comparison.

## Trials and what was not checked
- 37 frozen trials plus 6 post hoc. Program trials before this row: 9,787,526. A t of -2.05 is not a discovery at
  that count.
- No independent second source exists for Kraken's account counts. The re-fetch shows stability only.
- Counts are heads, not notional. The EEA share of the accounts is not known.
- Five of R508's 111 coins have no analytics (a survivor-only universe), and they follow R275 in every book.

## Methods
- M1316 (TESTED, R926): predictive slope of D on Kraken positioning beyond the trailing mean. PASS in level form at
  t -2.05 (fragile); robust in z form.
- M1317 (TESTED, R926): positioning-signed side rule on R275's candidates. NULL at gate 0 (-0.31 bp/day at 2x);
  forward read pending.
