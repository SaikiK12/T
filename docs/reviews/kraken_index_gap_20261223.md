# Kraken's discount: index or perp? Index-vs-flow split of CARRY_KHL's level (R894, 2026-12-23)

Lane `experiments/x_indexgap_v1` (PREREG `df655dda`, frozen in 837780d30 before any reference price was read),
FINDINGS `experiments/x_indexgap_v1/FINDINGS.md`, data `data/index_gap_20261223`
(`docs/provenance/index_gap_20261223.json`), code `lab/indexgap.py`, `scripts/run_x_indexgap.py`,
`scripts/x_indexgap_posthoc.py`, tests `tests/test_x_indexgap.py`.

## Résumé pour le propriétaire
- **La question.** Le carry Kraken/Hyperliquid gagne surtout quand le financement de Kraken est négatif : les
  acheteurs (longs) sont payés. Ce financement mesure l'écart entre le prix du perpétuel Kraken et l'indice de prix
  de Kraken. Un écart négatif peut avoir deux causes :
  - le perpétuel Kraken se traite sous le prix mondial, parce que des vendeurs pèsent sur le carnet ;
  - l'indice de Kraken est calculé trop haut, ce qui serait un défaut de conception.

  Si c'était l'indice, l'avantage serait durable et on pourrait choisir les pièces à l'avance.
- **Ce qu'on a mesuré.** Pour 111 pièces, de décembre 2025 à septembre 2026, on a comparé l'indice et le prix de
  Kraken à deux prix mondiaux : le spot de Binance et le perpétuel d'Hyperliquid.
- **Le résultat.**
  - Face au spot Binance, la référence la plus propre, l'indice explique **3 %** des écarts de financement entre
    pièces (intervalle -14 % à 28 %). Le prix du perpétuel Kraken explique le reste.
  - Face à Hyperliquid, le chiffre est de 45 %, mais avec une incertitude énorme (-6 % à 150 %). La différence
    s'explique : le perpétuel d'Hyperliquid a en partie la même décote que celui de Kraken.
  - Verdict selon la règle fixée d'avance : « mixte ». En clair, **l'hypothèse « c'est l'indice » n'est pas
    soutenue**.
- **La composition de l'indice ne prédit rien.** Le nombre de bourses dans l'indice, la présence de Kraken ou de
  Binance et la part des bourses en dollars n'ont aucun effet. Seules les pièces peu échangées sur Kraken ont un
  indice un peu plus haut, mais leur perpétuel suit l'indice : le financement ne bouge pas.
- **Ce que ça change pour vous.**
  - L'avantage du carry vient des vendeurs sur le perpétuel Kraken. C'est un écart que d'autres arbitragistes
    peuvent refermer, et il s'est déjà resserré en 2026. Le resserrement porte sur ce terme : l'écart-type est passé
    de 32,5 à 11,7 bp/jour.
  - Il n'y a pas de nouveau filtre de pièces : on garde la moyenne de financement sur 14 jours (R275).
  - Le test de gain en argent (T3) n'a pas été lancé, parce que sa condition, une part de l'indice d'au moins 50 %,
    n'est pas remplie.
  - Rien ne change pour l'argent réel, qui reste 100 % en cash tant que les contrôles du propriétaire ne sont pas
    passés.

## 1. Method
- **Identity:** on any common timestamp, `ln(mark/index) = ln(mark/G) - ln(index/G)`.
- **Inputs:**
  - Kraken's index is the charts v1 tick type `spot`, fetched at 1h for 111 PF_ contracts, 2025-12-17..2026-09-30.
  - The daily snapshot is the 23:00 UTC candle close, against the same UTC day's close of G.
  - G = BN: Binance spot `<KEY>USDT` x Kraken USDT/USD.
  - G = HL: Hyperliquid perp x Kraken USDC/USD.
- **Primary premium P:** Kraken's daily funding / 3 (`lab.funding_math.kraken_rate`: hourly rate = premium / 8). The
  mark premium failed a second-source check against Kraken's funding on thin coins (corr 0.97 on the 53 lower-noise
  coins, -0.12 on all 106), so it is a sensitivity only. This was decided in the PREREG, before G was read.
- **Terms:** index term c = -1e4 ln(index/G); flow term f = P - c.
- **T1:** the cross-coin variance share S = Cov(P, c)/Var(P), with a 2,000-draw coin-bootstrap CI.
- **Power (before the freeze):** 106 coins, MDE80 0.27 if the residual SD equals the SD of P.

## 2. T1: the index share (R894, MIXED by rule; H-INDEX not supported)
| | G = BN | G = HL |
|---|---|---|
| coins | 92 | 104 |
| S, CI95 | **0.03 (-0.14, 0.28)** | 0.45 (-0.06, 1.50) |
| S on 91 common coins | 0.03 | 0.32 |
| S, mark premium | 0.20 (0.11, 0.35) | 0.48 (0.20, 0.88) |

- **Reconciliation (post hoc):** S_HL - S_BN equals the slope of HL's own premium over Binance spot on Kraken's P
  (0.30, corr 0.21, 91 coins). A perp-wide discount on the same coins shows up as "index" when G is a perp.
- **The common level of c is not identified.** Kraken USDT/USD averaged -6.1 bp from par; at par, the mean c moves
  from -3.9 to +2.2 bp. The frozen coin-month classes (89% / 84% "index-driven") read that level.
  - Month-demeaned (post hoc), the index-driven share is 37% (BN) and 52% (HL).
  - S, the decisive statistic, does not depend on the level.

## 3. T2: index bias against composition (PREREG label R895 in R894's row, PARTIAL)
- **Regression:** OLS with HC1 SEs of b = -c (bp) on n_const, usd_fiat_share, has_kraken, has_binance and log10 of
  the Kraken perp's median daily USD volume. Composition comes from the Kraken EEA constituents page (Wayback
  2026-07-18).
- **Result:** only the volume proxy passes (Holm p 3e-5): -0.97 bp per decade under BN (t -5.24) and -2.68 under HL
  (t -4.51). R² is 0.23 (BN) and 0.29 (HL). The Spearman correlation of b with n_const is -0.30 (BN) and -0.04 (HL).
- **Caveat:** has_binance has no variance in the BN sample, so its BN coefficient is not identified.
- **The bias does not reach funding:** corr(c, f) across coins is -0.58 (BN) and -0.85 (HL). Kraken's perp follows
  its own index.

## 4. T3: not run (rule: S >= 0.5 under both G)
No selector and no PnL were computed. R275's trailing 14-day mean stays. For reference, a round trip costs
51/102/154 bp at 1x/2x/3x; the hurdles are cash at 1.13 bp/day and the stake bar at 1.52 bp/day.

## 5. T4: the 2026 compression by term (label R896 in R894's row, descriptive; `results/monthly.csv`)
G = BN, funding-equivalent bp/day, cross-coin SD:

| month | funding | flow term | index term | S (month) |
|---|---|---|---|---|
| 2026-01 | 30.0 | 32.5 | 13.6 | 0.02 |
| 2026-09 | 8.6 | 11.7 | 7.9 | 0.00 |

- Discount coins, mean funding: -7.4 (January) and -4.6 (September); the index term stayed at -11.9 and -11.3.
- Under HL, the monthly S rises to 0.53-0.85 in June-September, which is the shared perp discount of §2.
- **Dated index changes:**
  - On 2026-02-02 Kraken's MTF registered index family took effect, under the UK Benchmarks Regime, for linear
    futures listed on 2026-02-05.
  - Between 2026-07-18 and 2026-12-23, constituent counts changed on 107 of 111 coins (mean -0.96).
  - No break in S follows either change.

## 6. What it implies
- **Persistence:** the discount is in the perp price (H-FLOW), which is the part that compressed in 2026. It is a gap
  that arbitrage capital closes, not a design artifact. A change to Kraken's index would not remove it, and more
  long-side capital would.
- **Coin selection:** the index composition gives no ex ante selector. Keep R275's trailing funding mean. The
  thin-coin index bias is offset inside Kraken (the perp follows the index).
- **Radar:**
  - Keep `support.kraken.com/articles/index-constituents-eea` and the MTF "Indices Update" page as context on the
    ANNOUNCE list.
  - The pages that matter are on the flow side: Kraken's long/short and open-interest analytics (KRAKENWHY) and the
    cross-coin funding dispersion.
- **Not checked:**
  - per-asset index weights;
  - whether the index converts USDT quotes;
  - intraday timing inside the daily snapshot;
  - anything at or after 2026-10-01.
- **Trials:** 20 frozen + 6 post hoc; `registry.program_trials()` is 9,786,976 after these rows.
