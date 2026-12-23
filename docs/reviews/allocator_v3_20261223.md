# Allocator v3: the netted two-direction carry tail, venue hazards by class, the LEP rung (2026-12-23)

## Résumé pour le propriétaire
- **Argent réel : toujours 100 % cash** tant que vos contrôles (accès Kraken EEA, argent qu'on peut perdre à moitié
  d'un coup) ne sont pas faits. Tout ci-dessous est du papier, en euros après la flat tax de 31,4 %, contre l'échelle
  Livret A / LDDS / fonds monétaire (et le LEP en premier si vous y avez droit).
- **Ce qui change.** Le risque du carry est maintenant celui de vos deux comptes réels. Chacun tient des achats et des
  ventes, donc ses mouvements sont 2,5 fois plus petits. À 2x, une liquidation arrive environ 2 % des années côté
  Kraken et 0,7 % côté Hyperliquid, contre 13 % et 2 % avec l'ancien panier à sens unique. La faillite de Kraken est
  revue à environ 1 % par an (classe des bourses régulées), celle d'Hyperliquid reste vers 5 % par an.
- **Mise à jour du 2026-12-23 (VENUEHAZ2, `docs/reviews/venue_hazard_c3_20261223.md`).**
  - Hyperliquid est maintenant classé C3 (gros DEX ancien) à partir des historiques DefiLlama : 1 faillite (Drift,
    2026-04) en 28,1 années de plateforme parmi les DEX de perpétuels et les ponts, soit 5,3 % par an en moyenne.
  - Le tableau ci-dessous est celui de la nouvelle exécution. Les anciens chiffres (Hyperliquid en C4) sont la ligne de
    sensibilité « venue inputs: Hyperliquid C4 » : à 10 000 €, +228 €, perte 1 an sur 100 de 16,2 %.
- **Le tableau (Kelly sous contrainte, papier, contrôles d'aujourd'hui ; réexécuté le 2026-12-23 avec Hyperliquid
  en C3) :**

| Mise | Poids, levier | €/an après impôt | Gain sur l'échelle | Perte 1 an sur 20 | Perte 1 an sur 100 | P(battre l'échelle) | Barbell : poche à 1,5x, gain, P(battre) |
|---|---|---|---|---|---|---|---|
| 2 000 € | carry 41 % @2x | 73 | +39 € | 2,3 % (46 €) | 15,5 % (311 €) | 79 % | 3,3 %, −2 €, 42 % |
| 10 000 € | carry 42 % @2x | 388 | +218 € | 2,2 % (215 €) | 15,7 % (1 566 €) | 81 % | 3,8 %, +9 €, 73 % |
| 25 000 € | carry 42 % @2x | 968 | +543 € | 2,2 % (539 €) | 15,7 % (3 914 €) | 81 % | 3,9 %, +29 €, 76 % |
| 50 000 € | carry 41 % @2x | 1 874 | +1 038 € | 2,2 % (1 114 €) | 15,6 % (7 783 €) | 80 % | 3,8 %, +63 €, 77 % |
| **Avec LEP** 2 000 € | carry 43 % @2x | 84 | +34 € | 2,0 % (40 €) | 15,8 % (315 €) | 76 % | 5,0 %, −2 €, 50 % |
| 10 000 € | carry 43 % @2x | 441 | +191 € | 1,8 % (185 €) | 15,9 % (1 588 €) | 78 % | 5,5 %, +10 €, 70 % |
| 25 000 € | carry 42 % @2x | 1 056 | +551 € | 1,9 % (474 €) | 15,6 % (3 902 €) | 81 % | 4,6 %, +35 €, 76 % |
| 50 000 € | carry 42 % @2x | 1 963 | +1 037 € | 2,1 % (1 052 €) | 15,6 % (7 779 €) | 80 % | 4,2 %, +70 €, 77 % |

- **Comment le lire.**
  - Le Kelly sous contrainte gagne nettement plus que le barbell (+218 € contre +9 € à 10 000 € ; +228 € avant la mise à jour).
  - En échange, une année sur cent, il perd environ 16 % de la mise (15,7 % depuis la mise à jour) : c'est la faillite d'Hyperliquid avec la moitié du
    carry dessus.
  - Le barbell, lui, ne perd jamais plus que les intérêts de l'année une fois sur cent, par construction : sa perte
    1 an sur 100 est 0 € et sa perte 1 an sur 20 est un gain.
  - Si vous avez droit au LEP (10 000 € à 2,5 % net), l'échelle seule rapporte 80 € de plus à 10 000 €. Le gain du
    carry sur l'échelle baisse donc un peu (+191 € au lieu de +218 €).
- **Si tous vos contrôles passent** (dont le plafond 10x), le calcul choisit maintenant **3x** : +322 € à 10 000 €,
  perte 1 an sur 20 de 4,4 % (avant la mise à jour : +332 €, 4,3 %). La règle de SIZING (demi-Kelly) dit 1,5x, et la faillite de plateforme reste la raison
  de ne pas aller à 3x.

## What changed against v2 (`docs/reviews/allocator_v2_20261223.md`)
1. **CARRY_KHL's tail is M1103's netted account tail (default `--tail netted`; `--tail evt` is v2).**
   - The inputs are SIZING's mixed accounts (`experiments/x_sizing_v1/results/accounts_daily.csv`, 297 days,
     2025-12-08..2026-09-30, streamed and stopped at the first row on or after 2026-10-01). Each is fitted by SIZING's
     own conditional EVT (`scripts/run_x_sizing.py cond_tail`, loaded, not copied) and tabulated as a daily
     exceedance frequency on 160 log-spaced points from 0.5% to 100%.
   - The annual maximum of each account is drawn by inversion, P(M >= x) = 1 - exp(-365 g f(x))
     (`lab.allocator.annual_max_from_freq`). The rate multiplier g ~ Gamma(1.5)/1.5 (mean 1) is shared by the two
     accounts: the same Jeffreys device as v2's basket.
   - In a crash year, each account's move is at least the 43.8% wick times a sampled day's net exposure
     (`netted_crash_floor`, SIZING post hoc (a)). A down wick hits the net long side and the 20.9% up move the net
     short side.
   - **Liquidation mapping** (`mixed_liq_moves`, SIZING's `liq_dist`): N = L / 2 of gross notional on each account,
     equities at REBALANCE's centre split, and the short-side distance (e/N - mm)/(1 + mm) on both mixed accounts:
     33.5% / 37.0% at 2x, 19.2% / 21.3% at 3x. A liquidated account loses its maintenance margin at the moved price
     plus the re-entry cost (v2's convention).
   - The ORDERLY_CLAMP book keeps v2's per-side basket. The netted draws come after every other draw, so the rest of
     the scenarios is unchanged (KAT `test_scenario_base_unchanged_without_accounts`).

   P(liquidation in a year), CARRY_KHL at 10k in the allocator's 20,000 scenarios:

   | L | Netted Kraken / HL (v3) | v2 basket Kraken long / HL short |
   |---|---|---|
   | 1x | 0.27% / 0.08% | 1.04% / 0.01% |
   | 1.5x | 1.05% / 0.29% | 4.84% / 0.13% |
   | 2x | 2.32% / 0.74% | 13.09% / 2.10% |
   | 3x | 12.95% / 3.60% | 61.3% / 91.6% |

   - SIZING's in-memory fit gave 0.019 / 0.007 a year at 2x; the allocator gets 0.023 / 0.006 from the committed
     CSV. Its 8 significant digits move the GARCH optimum. The p99 excursions (2.97% / 3.45%) match to 1e-9.
2. **Venue inputs by class** (`docs/reviews/venue_hazard_20261223.md`, default `--venue-inputs review`).
   - Kraken goes from 4 / 266.7 venue-years with severity 0.25 to 0 / 51.5 (C1b) with severities [0, 0, 0, 1].
   - Hyperliquid, Lighter, Orderly and Extended go from 4 / 86.8 to 4 / 86.1 (C4).
   - The hazard low/high runs use the classes' Garwood 90% bounds.
3. **LEP first rung.** With `--lep`, `ladder_spec` puts the LEP first. `lab.eur_base.cash_ladder` already filled by
   after-tax rate, so only the order of the JSON changes. Both cases were run: `research/allocator/` (no LEP) and
   `research/allocator/lep/` (`run --lep`, `run --barbell --lep`).
4. **Report.** There is a 1-in-100 column. The sensitivity rows are tail evt, venue inputs v2 and hazard low/high.
   The schema is `allocator/3`.

## Sensitivity (10k, case a; `research/allocator/2026-12-23.md`)

| Case | Weights | Over ladder | 1-in-20 loss | P(beat ladder) |
|---|---|---|---|---|
| v3 default | CARRY_KHL 43% @2x | +228 | 2.0% | 81% |
| tail: evt (v2 one-direction basket) | 41% @2x | +199 | 2.4% | 80% |
| venue inputs: v2 | 45% @2x | +236 | 2.2% | 81% |
| hazard low (Garwood lower bounds: Kraken 0, HL 1.6%) | 78% @2x | +498 | 3.0% | 83% |
| hazard high (Kraken 5.8%, HL 10.6%) | 27% @2x | +89 | 7.3% | 77% |
| v2 at BASE (both switches back) | 42% @2x | +201 | 2.9% | 79% |

- **Net effect at 10k:** +27 EUR/yr against v2.
  - The netted tail alone adds +29. It removes most of the one-direction liquidations at 2x.
  - The venue inputs take back 8. Kraken's rate falls, but its loss given failure is now all-or-nothing, so the CVaR
    constraint binds a little earlier.
- **Hyperliquid's venue failure sets the size, under both rules.** The barbell's sleeve q99 is still 42-50%, with
  Hyperliquid at C4.
  - The 1-in-100 loss of the Kelly-CVaR book is about 16% of the stake, in v2 (15.8-16.2%, rerun with the new column)
    and in v3.
- **Case b (all owner checks pass, gated).** It now picks 3x: 2k +57, 10k +332, 25k +832, 50k +1,839. The 1-in-20
  loss is 4.1-4.5% and the 1-in-100 loss 13.6-13.8%. v2 picked 2x (10k +226).
  - The netted tail makes 3x look cheap in the sample. SIZING's crash stress liquidates an account on 19% of start
    days at 3x, and its exact Kelly f* sits at the 3x venue cap.
  - Read 3x as the edge of what the data can say, not as a recommendation.

## Checks (commit message of b9e29d747 and the final commit)
- `run --legacy` is identical to BASE: 685 JSON leaves, 0 differences, and the same markdown.
- `run --tail evt --venue-inputs v2` is identical to BASE's v2 run: 1,118 leaves, 0 differences; the new keys are the
  1-in-100 fields.
- `tests/test_allocator.py`: 54 tests OK, 8 of them new known-answer tests.
  - Mixed distances by hand.
  - The inversion at exact quantiles.
  - The crash floor.
  - The netted liquidation loss: 0.5 x 2 x (0.05 (1 + 0.3348) + 0.00175) = 6.85% at 2x.
  - Unchanged draws without accounts.
  - The SIZING match.
  - The switches and the Garwood bounds: chi2 0.95 quantile with 2 df / 2 = 2.9957 for 0 events, and
    1.3663 / 9.1535 for 4.
  - The LEP rung.
- `kiro-radar.yml` runs `scripts/allocate.py run` with the same CLI, so the step is unchanged. Its inputs
  (`accounts_daily.csv`, `docs/reviews/venue_hazard_20261223/summary.json`) are committed. A v3 run takes 37 s.

## Not checked
- The netted tail is fitted on 297 days with no crash day and 30 exceedances per account. Hourly closes understate
  the intraday excursions (SIZING, Not checked).
- ADL of the winning Hyperliquid leg is not modelled. Neither is the HL clamp.
- The CEX class inputs rest on a member list tagged [K] and on secondary recoveries (the venue-hazard review).
- The decision calendar was rerun with v3 (`allocation.json`) but is not discussed here.
