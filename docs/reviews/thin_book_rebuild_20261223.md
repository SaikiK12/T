# Thin-coin Kraken funding rebuilt from public order events (R927, x_thinbook_v1)

## Résumé pour le propriétaire
- **La question :** l'argent du carry CARRY_KHL vient surtout des petites cryptos de Kraken (97 % du gain de R508 sur
  des pièces qui échangent moins de 100 000 $ par jour). Ces écarts de financement existaient-ils déjà en 2024-2025,
  ou seulement en 2026 ? Pour le savoir, il faut recalculer le financement de Kraken sur ces années, car Kraken ne
  le fournit pas.
- **Ce que j'ai fait :** j'ai reconstruit le carnet d'ordres de Kraken à partir de son historique public d'ordres
  (chaque ordre posé, modifié, annulé), puis appliqué la formule officielle de Kraken (prix « impact mid » contre
  l'indice, minute par minute). Test d'abord sur 2026, où l'on connaît les vrais taux publiés : 6 petites pièces
  (CATI, RSR, BRETT, SAND, SNX, RUNE), une heure par jour sur 10 jours.
- **Résultat : échec.** Sur les jours de validation, la reconstruction ne suit pas les taux publiés (corrélation
  -0,04 au lieu de 0,90 exigé ; signe de l'écart Kraken - Hyperliquid juste 80 % du temps au lieu de 85 %). Sur
  environ la moitié des heures, l'écart est faible (moins de 5 points de base). Mais sur les autres, le carnet public
  dit l'inverse de Kraken, et ce même avec 12 heures d'historique. Kraken utilise donc une liquidité qui n'apparaît
  pas dans ses données publiques.
- **Ce que ça change pour vous :** rien ne change pour l'argent, qui reste à 100 % en cash. Mais on ne peut toujours
  pas vérifier si la partie rentable du carry existait avant 2026 : bougies gratuites (R920, R925), puis maintenant
  carnet public (R927), tout échoue. Les seuls chiffres de ces petites pièces restent ceux de 2026 et le suivi en
  papier en cours. Il faut les traiter comme une preuve faible : un seul régime, pas d'historique.
- **Une phrase :** les écarts qui paient le carry sur les petites cryptos ne peuvent pas être mesurés en 2024-2025
  avec des données publiques. On ne sait donc pas s'ils existaient déjà.

## Technical body
Lane `experiments/x_thinbook_v1` (PREREG `2e332ede`, frozen in a758e25c9 with F942-F945 before any validation-day,
out-of-time or gap statistic). Code: `lab/thinbook.py` (book, impact mid, trimmed premium, rate; 6 KATs in
`tests/test_x_thinbook.py`), `scripts/thinbook_fetch.py` (bounded fetch), `scripts/run_x_thinbook.py`
(calib/power/t0), `scripts/x_thinbook_posthoc.py`. Data: `data/thin_book_20261223` (provenance
`docs/provenance/thin_book_20261223.json`).

### Static facts
- Kraken's spec: 60 minutely premiums of the Impact Mid against the Real Time Platform Ticker, mean of the middle 30,
  divided by n. The Impact Mid is the mean of the average sell and buy price of `impactMidSize` contracts, published
  per contract in the instruments endpoint and "regularly updated".
- Instruments captures (live and 7 Wayback captures 2024-02..2026-05) give `impactMidSize` over time, and
  `fundingRateCoefficient` 24 / `maxRelativeFundingRate` 0.0025 in every capture to 2026-05-08 (8 / 0.005 live).
  This is the venue's own record of R920's regime change.

### Calibration and T0
- Six thin contracts (2026-01..05 median Kraken volume $66 to $60.5k a day). Days 2026-01-05 + 15k, one measured
  hour per day. Fit on even k, validation on odd k. 126 variants: warm-up 10/20/30 min, 20/30/60 measured minutes,
  size 0/0.5/1/2 x impactMidSize, strict or partial fill, lag 0/1. The rule (lowest fit MAE with a window of at most
  50 minutes) chose warm 20 / 30 min / 0.5 x / strict / lag 0.
- **T0 FAIL** on 25 validation thin coin-hours: corr -0.04 (gate 0.90), MAE 56.3 bp/day (published MAD 46.8),
  sign of D 0.80 (gate 0.85). The plain mid gives -0.02 and size 1 partial -0.09. Fit days: -0.07 for the frozen
  variant, 0.74 for the plain mid (one outlier hour).
- Post hoc, 49 windows: the book's plain-mid premium is within 5 bp of the published average premium on 55% of hours
  (median |diff| 4.4 bp). The misses are where Kraken's mark and the published rate sit 0.4-0.9% below the index
  while every visible order's mid sits above it (BRETT 2026-02-04 and 03-06, CATI 2026-02-04). A 12-hour warm-up
  shows the same 6-7 resting orders as 30 minutes. In one outlier hour, CATI 2026-02-19, the best visible ask is
  31% above the index. The liquidity behind Kraken's impact mid on thin books is not in the public order stream.

### T1 and T2
Not run (T0 failed); no out-of-time request was made. On a 30-minute budget T1 was underpowered: the 2026 comparator
level is 33.7 bp/day against a sign-flip floor of 27.4, and the MDE80 over 19 coin-blocks is 38.6, above the pass bar
of 16.9.

### Costs
No P&L computed; R920's liquid half: +1.09 / +0.62 / +0.14 bp/day at 1x/2x/3x, below cash 1.13 and the stake bar
1.52.

### Program
R927 NULL, 178 trials; program trials 9,787,748. M1318 TESTED; M1319 and M1320 BLOCKED. Forecast outcomes
F942-F945: 0/0/0/0 (resolve ids needed).
