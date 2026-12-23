# Le carry sur deux plateformes européennes régulées (R924, x_eueu_v1), 2026-12-23

## Résumé pour le propriétaire
- **La question.** Le carry CARRY_KHL a une jambe sur Kraken (régulé en Europe) et une sur Hyperliquid (une plateforme
  décentralisée). Si Hyperliquid tombe, c'est la perte « 1 année sur 100 » de l'allocation papier : 15,6 % d'une mise
  de 10 000 €. Peut-on faire le même carry entre Kraken et une autre plateforme européenne régulée (Bitstamp, One
  Trading) ?
- **Le risque annoncé avant le calcul.** Entre Kraken et Hyperliquid, l'écart de financement vient en partie de la
  construction des deux bourses (Hyperliquid a un plancher d'intérêt de 10,95 %/an, Kraken non). Entre deux bourses
  européennes, ce plancher n'existe pas : le gain doit venir des clients de chaque bourse, et cela peut disparaître vite.
- **Ce qu'on voit sur le passé (jusqu'au 30 septembre 2026, ne décide rien) :**
  - **Kraken contre One Trading** : One Trading paie environ 7 pb/jour de moins que Kraken, sur les 10 cryptos, dans le
    même sens. Le carry gagne **3,0 pb/jour à 2x** (au-dessus du bon du Trésor américain à 3 mois, 1,13 pb/jour), soit environ **60 %** du
    revenu de CARRY_KHL sur les mêmes jours. Mais l'écart **se ferme** : 4,2 pb/jour en juillet, 2,3 en août, 1,5 en
    septembre ; une autre session (R566) l'a vu se refermer d'octobre à décembre.
  - **Kraken contre Bitstamp** : pas d'écart de fond (+0,06 pb/jour), il change de sens selon la crypto et la saison.
    Le carry gagne 1,6 pb/jour à 2x, soit **27 %** de CARRY_KHL : après impôt, moins que le Livret A.
- **Le risque (allocateur v3, 10 000 €, papier) :** à la même taille que CARRY_KHL (42 % de la mise à 2x), remplacer
  Hyperliquid par une bourse régulée fait passer la perte 1 année sur 100 de **15,6 % à 4,4 %** (5,4 % si l'on classe
  One Trading, plus jeune, avec les autres bourses centralisées) et la perte 1 année sur 20 de 2,1 % à 0,9 %. Avec le
  revenu vu de One Trading, l'allocateur mettrait 72 % à 2x pour **+194 €/an** au-dessus du livret (CARRY_KHL : +218 €)
  avec une perte 1 sur 100 de 10,8 % au lieu de 15,6 %.
- **Ce que ça change pour vous :** rien aujourd'hui (100 % cash). Si la lecture du **30 juin 2027** passe (Kraken
  contre One Trading, du 24/12/2026 au 29/06/2027, gain à 2x au-dessus de 1,13 pb/jour avec t ≥ 2), ce serait la
  version « deux bourses européennes » du carry : un peu moins de revenu, beaucoup moins de risque de faillite.
  Bitstamp n'est pas une option.
- **En une phrase :** sur le passé, le carry peut tourner entre Kraken et One Trading (pas Bitstamp) : il garde environ
  60 % du revenu de CARRY_KHL et divise par trois la perte 1 année sur 100, mais l'écart se refermait en septembre, et
  seule la lecture du 30 juin 2027 tranche.

## What was done
- Lane `experiments/x_eueu_v1` (R924), PREREG `73019a0c` frozen in 14e8f0ab2 with forecasts F920-F923, before any
  Kraken-Bitstamp or Kraken-One Trading statistic. Code: `lab/eueu.py` (lane module), `scripts/run_x_eueu.py`
  (power, gate0, tail, read), `scripts/eueu_fetch.py` (forward fetch), `scripts/x_eueu_posthoc.py`,
  `tests/test_x_eueu.py` (17 KATs).
- Data: seen rows only (< 2026-10-01, filtered at read time) from `data/allvenue_funding` (Kraken, Hyperliquid) and
  R878's `data/euperps_20261223` (Bitstamp, One Trading), through R878's frozen loaders. No request to any venue.
- Context: R878 (`experiments/x_euperps_v1/FINDINGS.md`, `docs/reviews/eu_perps_family_20261223.md`) measured both EU
  venues against Hyperliquid; R566 (`experiments/eu_carry_v1`, other session) read One Trading against Bitstamp on
  2026-10-01..12-21 and found it NULL (its result files were not opened here).

## T1, gate 0 (seen; decides nothing)
| | Kraken - Bitstamp | Kraken - One Trading |
|---|---|---|
| Coins, coin-days | 14, 3,482 | 10, 2,535 |
| G = Kraken minus venue, day mean (NW t) | +0.06 (0.12) | +6.90 (12.42), every coin positive |
| Median coin AR(1); mean sign run | 0.75; 5.0 days | 0.26; 4.0 days |
| R275 book K 3, net 1x / 2x / 3x, bp/day of capital (NW t) | +1.84 (5.67) / +1.59 (4.46) / +1.33 (3.32) | +3.13 (9.18) / +3.03 (8.39) / +2.93 (7.59) |
| Net at venue fees (3.25 / 12.5 bp per leg-side) | +1.98 | +3.05 |
| 2x vs cash 1.13: NW t of the excess | 1.28 | 5.26 |
| Share of CARRY_KHL kept, same coins (frozen) / whole book (post hoc) | 2.06 / 0.27 | 3.46 / 0.59 |
| 2x net, Jul / Aug / Sep 2026 (post hoc) | 2.87 / 1.83 / 2.31 | 4.18 / 2.25 / 1.51 |

The frozen same-coin share is above 1 because CARRY_KHL earns little on large coins (0.77-0.87 bp/day); its money is
in Kraken's thin alts (R877: the 25 coins whose only EU-regulated short is Kraken's perp earn 59% of it), and the two
EU venues list 17 and 10 coins, mostly large. The whole-book share is the one that matters for income.

## T2, the tail (allocator v3, read-only)
`scripts/allocate.py run_alloc_v2` at 10,000 EUR, case a, every v3 hook on; a wrapper moves CARRY_KHL's Hyperliquid
leg to a second regulated venue in memory (the allocator files are not edited). Reference CARRY_KHL 41.9% at 2x.

| Sleeve | 1-in-20 / 1-in-100 at 41.9% @2x | Weight at the same 1-in-100 | Allocator's pick, over the ladder |
|---|---|---|---|
| CARRY_KHL (Hyperliquid C3) | 2.11% / 15.58% | 41.9% | 41.9% @2x, +218 EUR/yr |
| Both legs C1b, CARRY_KHL's mean | 0.87% / 4.38% | 100% | 89.4% @2x, +565 |
| One Trading at C2, CARRY_KHL's mean | 0.92% / 5.41% | 100% | 78.9% @2x, +488 |
| Post hoc: KOT, mean x 0.59 | 2.17% / 5.53% | 100% | 72.2% @2x, +194 (1-in-100 10.76%) |
| Post hoc: KB, mean x 0.27 | 3.83% / 7.36% | 79.9% | 0% (below the ladder) |

## T3, decisive (forward)
Kraken against One Trading (higher gate-0 2x net, the frozen rule), scored 2026-12-24..2027-06-29 (188 days), read
once on or after 2027-06-30T01:00Z: `python scripts/eueu_fetch.py forward` then `python scripts/run_x_eueu.py read`
(or `--kraken-root` on R509's forward root). PASS if the 2x net beats 1.13 bp/day with NW t of the excess >= 2. MDE80
is a 2x net of 1.99 bp/day; at September's 1.5 the power is about 0.22, so a FAIL at that level says "too small to
see", not "zero".

## Limits and what was not checked
- Seen data, survivor universe, small K. No order book or fill measured; Kraken's alts cost 18 bp per leg-side (R510).
- T2 keeps CARRY_KHL's market tails, maintenance rates, capacity drag and transfer costs for the EU sleeve; Bitstamp's
  and One Trading's margin rules were not read. The two C1b legs draw independent hazard rates.
- One Trading is C2 by the hazard review's classes (outside the top 20, under 10 years old); both rows are shown.
- Access from France: R878 read Bitstamp's EU retail launch and One Trading's Countries API (France allowed for
  dated futures); no register was checked.
