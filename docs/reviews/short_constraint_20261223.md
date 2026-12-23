# Short constraint behind Kraken's discount? R895 x_shortcon_v1 (H-SHORT, M1214): NULL (2026-12-23)

## Résumé pour le propriétaire
- **La question.** Le carry CARRY_KHL (long Kraken, short Hyperliquid) gagne quand le perp de Kraken paie moins de
  funding que celui d'Hyperliquid. Une idée de MENDELEEV disait pourquoi : en Europe, pour vendre à découvert une
  petite crypto dans un cadre régulé, il n'y aurait que le perp de Kraken. Ces vendeurs s'y entasseraient et
  pousseraient son prix et son funding vers le bas.
- **Le test.** J'ai compté, pour 107 cryptos et chaque mois de janvier à septembre 2026, les autres façons régulées
  de shorter depuis l'UE :
  - la marge spot de Kraken (archives de son API) ;
  - les X-Perps d'OKX Europe (66 nouvelles cotations dans l'année) ;
  - One Trading (9 cryptos) ;
  - le CME (7 cryptos).
  - Puis j'ai comparé l'écart de funding Kraken moins Hyperliquid. Le plan d'analyse a été figé avant tout calcul.
- **Le résultat est négatif.** Les 25 cryptos dont le seul short régulé est le perp de Kraken n'ont pas plus de
  décote :
  - l'écart va même dans l'autre sens, +2,2 points de base par jour (non significatif, t 0,9) ;
  - quand OKX Europe ouvre un X-Perp sur une crypto, la décote ne se referme pas (-0,8 pb/jour, mauvais sens) ;
  - une décote de 4 pb/jour ou plus liée à ce manque d'accès est exclue.
- **Ce qui ressort quand même.** Ces cryptos sans autre short régulé sont celles où l'écart est le plus large, dans
  les deux sens.
  - Elles sont en prime (les acheteurs de Kraken paient plus) 41 % des mois, contre 18 % pour les autres.
  - Leur dispersion a fondu en 2026 : écart-type de 28 à 11 pb/jour, contre 7 à 7 pour les autres.
  - On y voit plus de comptes vendeurs, mais des positions plus petites, pas « quelques gros shorts ».
- **Ce que ça change pour toi.**
  - Rien sur l'argent : 100 % cash tant que les contrôles ne sont pas passés.
  - L'avantage de CARRY_KHL ne dépend pas d'un manque de shorts régulés en Europe. L'arrivée de nouveaux produits
    régulés (comme les X-Perps d'OKX) n'est donc pas un signal de sortie.
  - On garde la règle actuelle de choix des cryptos (moyenne des 14 derniers jours, R275).

## What was tested
- **H-SHORT (M1214):** EU-perimeter traders who can short a small coin only on Kraken's perp concentrate their
  shorts there and push the perp below world prices. The lane froze its PREREG `1655d6b9` (commit cf890aba7) after
  power and before any statistic linking discounts to short access. Seen rows only (< 2026-10-01, filtered at read
  time). Details: `experiments/x_shortcon_v1/FINDINGS.md`.
- **Treatment:** N counts the EU-reachable regulated short venues other than Kraken's perp, per coin-month: Kraken spot
  margin (`leverage_sell` in 6 full Wayback snapshots of AssetPairs), OKX Europe X-Perps (first daily bar), One
  Trading (R566's 9 coins), CME futures. `only_k` = 1 when N = 0. It covers 25 coins in January and 11 in September.
- **Outcomes:** D, Kraken minus HL funding (bp/day, winsorized at the pooled 1%/99%); INDEXGAP's flow term f_BN;
  log(long/short accounts). Controls: log Kraken volume, log age, R862 unlock pressure, HL-native. Month FE, coin
  clusters.
- **Power first** (`power.json`): MDE80 for `only_k` on D is 5.44 bp/day. Power is 0.18 at 2 bp/day and 0.91 at one
  cross-coin SD (6.45). The lane decides the strong form of H-SHORT only.

## Results
| test | frozen rule | result | verdict |
|---|---|---|---|
| P1 D ~ only_k | b < 0, t <= -2, FM t <= -2, flow t <= -1.645 | **+2.21** (t +0.92), FM +2.47 (t +1.44), flow +1.28 (t +0.76) | NULL (wrong sign) |
| P1 M1214 rule: D ~ no Kraken margin | b < 0, t <= -2 | +1.83 (t +0.83) | falsified as written |
| P2 66 X-Perp listings, DiD | mean > 0, t >= 2, placebo p < 0.05 | **-0.78** (t -1.40), placebo p 0.95 | NULL (wrong sign) |
| P3 log(long/short accounts) ~ only_k | t >= 2 (fewer, larger shorts) | **-0.29** (t -2.87): more, smaller shorts | REVERSED |
| P4 compression by January group | descriptive | only_k: mean +8.6 -> +3.6, SD 28.0 -> 10.7; others SD 6.9 -> 6.9 | descriptive |

- **Lane verdict: NULL.** CI95 of the P1 primary is -2.49 to +6.91 bp/day. Discount effects of -4 (t 2.59) and
  -6.45 (t 3.61) are rejected. A -2 bp/day effect is not ruled out (power 0.18).
- **Post hoc** (`results/posthoc.json`): dropping the five premium coins (mean raw D > +15) gives -0.03 (t -0.02).
  Discount months make up 48% of `only_k` coin-months against 57% for the others; premium months 41% against 18%.
  P3 survives D as a control (-0.26, t -2.72). Short accounts rise with D (t -4.89).
- **Checks:**
  - Margin list, API live against Kraken's margin-pairs page (2026-10-30): 105 of 109 universe coins agree; CAKE,
    MELANIA, MNT and W differ.
  - X-Perp first bars match the contract suffix date minus five years, within 1.5-5 days, in all 21 groups.
  - Not measured: EU CFDs, Gemini, Coinbase and Crypto.com EU derivatives.

## Implications
- **Persistence:** CARRY_KHL's discount does not last because regulated short supply stays thin. Sixty-six new
  regulated short venues did not close it.
- **Coin selector:** short access gives no ex ante selector. Keep R275's trailing 14-day mean. `only_k` coins are where
  the gap is widest in both directions (post hoc, not a selector).
- **Radar:** no alarm for a held coin getting a new EU-regulated short venue (it would have fired 66 times with no
  effect). Keep the flow-side watch: Kraken's long/short accounts and open interest.
- **Who pays, after R862, R883, R893, R894 and R895:**
  - not unlock hedgers, EU-hours traders or stakers;
  - not Kraken's index;
  - not a regulated-short bottleneck.
  - The discount is Kraken's perp flow below world spot (R894). On the thinnest coins it swings to a premium and
    back. Its payers are still unidentified beyond KRAKENWHY's account data.

## Costs and hurdles
- No money statistic was computed (gate 0 at most). For reference:
  - a CARRY_KHL round trip costs 51/102/154 bp at 1x/2x/3x;
  - cash pays 1.13 bp/day, and the stake bar is 1.52 bp/day;
  - the Livret A pays 1.70%/yr tax-free (about 0.47 bp/day), against a carry taxed at 31.4%.
- Trials: 22 frozen plus 4 post hoc.

## Data and code
- `data/short_con_20261223` holds the AssetPairs response (live and 9 Wayback captures), the Kraken margin and EEA
  pages, the Bitstamp markets list and the CME press release (Wayback). Provenance:
  `docs/provenance/short_con_20261223.json`.
- Code: `scripts/shortcon_fetch.py`, `scripts/run_x_shortcon.py`, `scripts/x_shortcon_posthoc.py`,
  `tests/test_x_shortcon.py` (7 KATs).
