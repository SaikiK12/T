# Hedge-venue map out of time and the fixed-direction carry on staked coins (R868, 2026-12-23)

## Résumé pour le propriétaire

- **La question.** En 2026, sur Hyperliquid, les cryptos que Kraken propose en staking avaient un funding plus bas
  que les autres : 2,26 points de base (pb) par jour de moins. On en avait tiré une idée : les gens qui stakent se
  couvrent sur Hyperliquid. Si c'était vrai, il suffirait de toujours être acheteur sur Hyperliquid et vendeur
  ailleurs sur ces cryptos, sans attendre de signal.
- **Le test.** On l'a refait sur une autre période, juin 2023 à novembre 2025, que personne n'avait regardée. On a
  reconstruit la liste des cryptos stakées chez Kraken mois par mois, à partir de 25 archives de leur site.
- **Résultat 1.** L'écart existe bien sur Hyperliquid (-0,95 pb/jour), mais il est aussi fort, voire plus fort, sur
  Binance (-2,42), OKX, Gate et KuCoin. Ce n'est donc pas un effet propre à Hyperliquid. Kraken stake surtout de
  grosses cryptos, et les grosses cryptos paient moins de funding que les petites, partout.
- **Résultat 2.** Si on compare chaque crypto à elle-même sur les autres plateformes, Hyperliquid est même un peu
  *plus cher* que les autres sur ces cryptos (+0,81 pb/jour). L'idée « les stakers se couvrent sur Hyperliquid » est
  fausse sur cette période.
- **Résultat 3 (l'argent).** La stratégie « toujours acheteur Hyperliquid, vendeur Binance » sur ces cryptos perd
  1,90 pb par jour du capital engagé, frais doublés compris, soit environ -7 % par an. Elle fait 1,48 pb/jour de moins
  que la règle actuelle (R275), avec une statistique t de -4,2. Testée sur Kraken en 2026, elle perd aussi.
- **Ce que ça change pour vous.** Rien à mettre en place. Le carry ne doit **pas** fixer sa direction sur les cryptos
  stakées. La règle actuelle reste la meilleure des deux, et même elle reste sous le taux sans risque (bons du Trésor
  US à 3 mois, environ 1,33 pb/jour sur la période) et sous le Livret A net d'impôt. L'argent reste en cash.

**One sentence for the owner:** no, the carry should not fix its direction on staked coins. Long Hyperliquid / short
the other venue lost about 1.9 bp/day of capital out of time, and also lost on Kraken in 2026.

## What was tested

MENDELEEV2's anomaly K26 (`docs/reviews/edge_table_round2_20261223.md`, M1262) rests on two 2026 facts:
- R872 T3: HL funding on Kraken-staked coins sat 2.26 bp/day below unstaked coins;
- R893: Kraken sat +2.65 bp/day above HL on those coins.

The reading was that stakers hedge on HL, so long HL / short Kraken on staked coins is structural. R868
(`experiments/x_hedgemap_v1`, PREREG sha256 5988da5a, frozen e0152b43d after power and before any out-of-time
statistic) tests this on 2023-06..2025-11 and on the other venues, with 35 trials.

- **Treatment.** Kraken's staking list month by month, from 25 Wayback captures of kraken.com's staking pages
  (2023-01..2025-09, new folder `data/hedge_map_20261223`, read from each page's `__NEXT_DATA__` coin records with
  `field_staking_type` "On-chain"). STAKEHEDGE's captures and table cover 2025-10..2026-09. That gives 16-22 coins a
  month. There is also an on-chain proof-of-stake proxy (53 tokens).
- **T1.** Per venue: staked mean minus unstaked median funding, same day. T1b removes each coin's cross-venue median
  first, which is the specificity test.
- **T2.** FIX (long HL / short X, always on) against R275's trailing-mean book on the same staked coins, with
  lab.xfund_v3 accounting and R630's runner pieces. Binance decides, because Kraken funding before 2025-12-17 is not
  held. OKX and Gate are labels; Kraken + HL is shown for 2026 only.

## Results (out of time, month-clustered t)

| Venue | T1 raw offset | T1b venue-relative |
|---|---|---|
| Lighter (11 months) | -2.72 (t -3.35) | -1.96 (t -2.26) |
| Binance | -2.42 (t -6.67) | -0.40 (t -4.91) |
| Gate | -1.61 (t -4.25) | +0.37 (t +4.01) |
| KuCoin | -1.50 (t -4.98) | -0.12 (t -0.82) |
| OKX | -1.29 (t -10.40) | -0.21 (t -3.21) |
| **Hyperliquid** | **-0.95 (t -2.76)** | **+0.81 (t +3.65)** |
| dYdX | +1.69 (t +3.33) | +2.23 (t +5.98) |
| Deribit (15 months) | +1.78 (t +1.65) | +1.16 (t +1.43) |

- **T1 on HL: `REPLICATED`**, but HL ranks 6th of 8. The raw offset is a large-cap composition effect present on
  every CEX.
- **T1b on HL: +0.81 (t +3.65).** On staked coins, HL is relatively *dearer* than the coin's other venues. This is
  the wrong sign for the hedge-venue reading.
- T1d: HL's slope on Kraken's posted rate is -0.02 (t -0.04), against R872's -0.69 in 2026.
- **T3, migration:** the most negative venue on the venue-relative offsets is Binance in four of six OOS half-years.
  HL's relative offset converged from +1.3 (2023H2) to about 0 (2025H1, 2026). Hedgers did not migrate onto HL.
- **T2: `HARM0`.** On Binance + HL at 2x, FIX - R275 is -1.48 bp/day of capital (t -4.23); 1x -1.60, 3x -1.36.
  - FIX's own net is -1.90 per deployed capital (t -3.58). The loss is the funding (-1.85), and M1262's falsifier
    is met.
  - OKX -1.28 (t -4.36) and Gate -1.40 (t -3.36) agree.
  - Kraken + HL in 2026: FIX - R275 -0.30 (t -1.95), FIX deployed -0.44 (t -3.07).
  - R275 on these coins made +0.49 at 2x (t 3.13), below the T-bill (1.33) and the stake bar (1.52).

Data checks: treatment seam (20 of 20 coins agree at 2025-09/10, plus BTC and BNB added); panel vs venue
(Hyperliquid API corr 0.944, Binance archive corr 0.908 on SOL 2024-07); see `check_second_source.json`.

## Limits
- No Kraken funding before 2025-12-17. Venue listings are current survivors. No yields for the proof-of-stake proxy.
- F498-F499 were not written before the read, so they are returned unused rather than written after the outcome.

Details: `experiments/x_hedgemap_v1/FINDINGS.md`.
