# Convex sizing on the trend book: Turtle pyramiding and the price of trend (R881 x_convex_v1), 2026-12-23

## Résumé pour le propriétaire
- **La question :** ATLAS-T a montré que « petites pertes, gros gains » ne vient que de trois mécanismes : suivre la
  tendance, acheter des options (trop chères), ou **grossir la position quand elle gagne** (la « pyramide » des
  Turtles). Le labo n'avait jamais testé le troisième. On l'a testé sur la règle de tendance R800 (Bitcoin et Ether) :
  on commence avec un quart de la position, on ajoute un quart à chaque hausse d'une demi-volatilité journalière
  moyenne (N/2), jusqu'à quatre quarts, et tout est coupé si le prix retombe de 2N sous le dernier achat.
- **Résultat sur 2013-2019 : oui.** À exposition moyenne égale et frais doublés, la pyramide gagne +3,9 points de base
  (pb) par jour de plus que les mêmes trades à taille fixe (t 5,1), avec une asymétrie plus forte (skew mensuel 3,2
  contre 2,6). Le critère pré-enregistré est rempli : **PASS0** (porte 0, sur des années déjà vues).
- **Résultat depuis mai 2021 : rien.** +0,12 pb/jour (t 0,24), et négatif avant frais ou avec le funding des perps.
  C'est le même profil que R800 : la prime de tendance a payé dans les premières années de la crypto, pas depuis. Sur
  les 18 autres cryptos de R800, rien non plus (+0,24, t 0,84). La moitié du gain vient d'un bêta plus élevé (la
  pyramide est grosse quand la tendance a déjà couru), pas d'un vrai alpha.
- **Ce que vous auriez eu (BTC+ETH, frais doublés) :** depuis mai 2021, la pyramide rapporte 1,21 pb/jour, à peine le
  taux du bon du Trésor (1,13), pour une perte maximale de 25 % et une année sur cent à -23 %. Le Livret A après impôt
  fait 0,47 pb/jour sans aucun risque (0,68 pb/jour brut équivalent pour un gain taxé à 31,4 %).
- **Le prix de la tendance :** une option « lookback » d'un mois (qui paie le plus haut moins le plus bas du mois),
  évaluée au prix du marché des options Deribit (DVOL), a coûté en moyenne 2,1 % du prix du Bitcoin de plus que ce
  qu'elle a rapporté (t -2,1, deux mois sur trois perdants), et à peu près son prix pour l'Ether. Les livres de
  tendance gagnent bien les mois où cette option aurait gagné (t 3,3), mais **on ne sait pas prévoir ces mois** avec
  la volatilité implicite contre la volatilité récente, ni avec le rapport passé amplitude/prix (t entre -0,1 et +0,2).
- **Ce que cela change pour vous :** rien à trader. L'argent reste à 100 % en liquidités. Une piste « papier » ne
  pourrait trancher qu'en trois ans, et seulement si l'effet de 2013-2019 revenait. La forme « petites pertes, gros
  gains » existe bien (le meilleur dixième des mois fait 90 % du gain), mais elle coûte des baisses de 20 à 40 %.

## What was tested
R800 (`experiments/e_tsmom_long`, CONFIRMED on 2013-2019 only) is a vol-targeted long/flat blend of the signs of the
trailing 20/60/120-day returns. R881 runs R800's three sign signals as Turtle systems on BTC (Bitstamp) and ETH
(Coinbase), 2013-2019 and 2021-05..2026-09 (2020 reserved, never loaded; every row < 2026-10-01):
- **P (M931):** one quarter-unit of R800's vol-scaled weight on a fresh positive sign, one more per +N/2 close above
  the last fill (N = Turtle 20-day ATR at entry), at most 4, all stopped at a close 2N below the last fill, exit on
  R800's own exit, one-day delay, daily vol targeting. After a stop the horizon waits for a fresh signal.
- **F:** the same trades at a constant size with the same mean exposure (primary comparator). **T1 (M939):** one
  unit with its own 2N stop. **R:** R800 rescaled to the same exposure.
- Costs 12/24/36 bp one way (spot) and 6/12/18 bp plus Binance funding (perp, 2021-2026).
- **M935 / M1101:** the Goldman-Sosin-Gatto lookback straddle at each month start, sigma = Deribit DVOL (fetched and
  matched to dvolvrp_v1 on 127/127 dates), against the realised range; then two ex ante cheapness gauges.

Frozen PREREG `experiments/x_convex_v1/PREREG.md` (commit `8272e5b4f`) before any outcome; one run; full tables in
`experiments/x_convex_v1/FINDINGS.md`.

## Results

| BTC+ETH, spot, 2x | Delta P - F, bp/day (NW t) | Alpha of P on F (t), beta | Month skew P / F |
|---|---|---|---|
| 2013-2019 + 2021-05..2026-09 | **+2.25 (4.47)** | +1.11 (2.56), 1.16 | 3.21 / 2.59 |
| 2013-2019 | +3.93 (5.05) | +1.56 (2.22), 1.20 | 2.48 / 2.14 |
| 2021-05..2026-09 | +0.12 (0.24); gross -0.16; perp -0.08 | +0.04 (0.08), 1.08 | 1.93 / 1.54 |
| 18 alts, whole | +0.24 (0.84) | +0.13 (0.49) | 4.75 / 3.40 |

- Costs help P: it trades 7.1 times a year against F's 11.3, because most failed trades stop at one quarter-unit.
- 2013 (+10.1) and 2017 (+7.4) carry the whole-sample t; without them +1.00 (t 2.34). The best 10 of 149 months make
  71% of the summed monthly Delta.
- t 4.47 is below the program-wide Bonferroni bar (about 5.7 at 9.79 million trials), and every year was seen.

| Owner profile, 2x | Mean bp/day | Month skew | Best 10% of months / gain | Worst month | Max DD | 99% 1-year loss |
|---|---|---|---|---|---|---|
| P, whole | 9.46 | 3.21 | 88% | -10.4% | 25.7% | 17.8% |
| F, whole | 7.22 | 2.59 | 91% | -9.3% | 27.9% | 18.8% |
| R800 as published, whole | 12.72 | 3.56 | 91% | -13.1% | 41.5% | 28.7% |
| P, 2021-05..2026-09 | 1.21 | 1.93 | 266% | -10.5% | 25.2% | 22.9% |
| P perp with funding, same | 0.89 | 1.89 | 347% | -10.4% | 25.9% | 23.3% |
| CARRY_KHL net 1x (297 in-sample days) | 7.35 | 1.68 | 21% | +1.2% | 0.6% | n/a (no losing month) |
| Cash / Livret A after tax | 1.13 / 0.466 | | | | 0 | 0 |

| Price of trend, 2021-04..2026-09 | Range minus GSG price at DVOL, % of spot a month (NW t) | Months range > price | Loading of R800 coin book (t) |
|---|---|---|---|
| BTC | -2.1 (-2.11) | 33% | pooled b 0.34 (3.33); pyramided 0.15 (2.52) |
| ETH | -0.4 (-0.22) | 41% | |

Ex ante (M1101, NULL): ln(RV30 / DVOL) and the trailing 3-month ln(range / price) give slopes of -0.02% to +0.12% a
month per sd (|t| <= 0.19) on the R800 and pyramided coin books; the frozen MDE was 3% a month.

## What this means
- Convex sizing does what the books say on the era when trends paid: more mean at the same exposure and more right
  skew. It does not create a trend premium where there is none. Since 2021 the premium is gone (R800 t 0.51), and the
  pyramid inherits that.
- The lookback option that trend replicates was dear on BTC at implied vol. Trend followers own it without paying the
  premium, and pay instead through whipsaw, which matches R800's fade. No cheapness gauge times it.
- Mechanism 3 of ATLAS-T is now tested for pyramiding. CPPI on the carry (M930) remains for the allocator unit.

## Next step
No lane is opened. The one-year MDE of a forward monitor is 3.4 bp/day (three years: 2.0), against a recent effect of
0.1. If R574's owner extends `big_trend_fwd_v1`, P and F can be logged as a shadow column at no cost.
