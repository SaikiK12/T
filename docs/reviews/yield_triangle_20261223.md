# The yield triangle: hedged staking with the best short venue (YIELDTRI, R884, 2026-12-23)

## Résumé pour le propriétaire
- **L'idée.** On garde un jeton de staking liquide (wstETH pour l'ETH, jitoSOL pour le SOL) dans son propre
  portefeuille, et on vend à découvert la même quantité en contrat perpétuel. Le prix de la crypto s'annule. Il reste
  deux revenus : le rendement du staking (environ 3 %/an sur l'ETH, 6 à 7 %/an sur le SOL) et le financement que les
  acheteurs de perpétuels versent aux vendeurs. On place la vente sur la plateforme qui paie le plus (Hyperliquid,
  Kraken, Lighter ou dYdX).
- **Résultat sur le passé (juin 2023 à septembre 2026, données vues).** Avec les coûts doublés et les risques de
  faillite des plateformes et des jetons comptés, le panier ETH + SOL a rapporté **2,89 pb par jour du capital**, soit
  **7,2 % par an après la flat tax de 31,4 %, contre 1,70 % pour le Livret A**. Le test décisif fixé à l'avance passe
  (t 3,99). Mais ce n'est pas une décision d'argent : c'est un test sur des données déjà vues.
- **Le problème, c'est la baisse.** Par an : 2023 3,6, 2024 5,6, 2025 1,6, **2026 0,5 pb/jour**. En 2026 (janvier à
  septembre), le placement aurait rapporté **environ 1,2 % par an après impôt, moins que le Livret A**. L'essentiel du
  gain venait du financement de 2023-2024 (marché haussier). Sans ce financement, le staking ETH couvert perd de
  l'argent une fois les risques et les frais payés (-0,19 pb/jour) ; le SOL reste juste positif (+0,23).
- **Ce qui marche et ce qui ne marche pas.**
  - Le staking s'ajoute bien au portage classique (+0,83 pb/jour, t 7,6) : le financement de l'ETH et du SOL n'est pas
    plus bas que celui du BTC, donc le rendement du staking n'est pas « mangé » par le marché.
  - Changer de plateforme selon le financement ne rapporte rien de sûr (+0,21 pb/jour, t 1,1) : Hyperliquid seul fait
    presque aussi bien.
  - Déposer le weETH directement chez Lighter comme garantie (un seul compte, frais nuls) rapporte 1,52 pb/jour en
    2025-2026, plus que la version à deux comptes sur la même période (1,27 sur l'ETH), mais tout le capital est alors
    chez Lighter.
- **Le risque principal** n'est pas la décote du jeton (au pire -8 % sur une journée pour le jitoSOL le 20 janvier
  2025). C'est un krach où les vendeurs doivent payer le financement : en novembre 2022 (FTX), la même stratégie sur
  le SOL aurait perdu 32 % du capital en un mois sur Gate, Binance et Deribit. S'y ajoutent les risques de
  plateforme (Hyperliquid environ 2,6 % de perte attendue par an sur l'argent qui y est) et de jeton (0,86 %/an).
- **Question fiscale ouverte.** En France, on ne sait pas encore avec certitude comment sont imposés (a) les
  récompenses de staking accumulées dans le prix d'un wstETH (probablement imposées seulement à la revente en euros,
  comme une plus-value d'actifs numériques, article 150 VH bis, flat tax 31,4 %), et (b) le financement reçu sur un
  perpétuel (aucun texte ne classe les perpétuels ; régime 150 ter possible). Cette revue applique 31,4 % à tout le gain.
  Il faut le confirmer avec un conseiller ou le service des impôts avant d'y mettre de l'argent. Les comptes à
  l'étranger (Kraken) se déclarent sur le formulaire 3916-bis.
- **Ce que cela change pour vous.** Rien pour l'instant : l'argent réel reste en liquide. Le staking couvert est un
  bon candidat de réserve quand le financement remonte. Un scanner hebdomadaire est proposé (spécification
  ci-dessous) pour savoir quand ce sera le cas.

## What was tested
Pre-registered lane `experiments/x_yieldtri_v1` (PREREG `5e446564…`, frozen in 24b40c1c8 after the power run and
before any outcome). Gate 0 on data before 2026-10-01; full numbers in `experiments/x_yieldtri_v1/FINDINGS.md`.
- **S1:** LST long in a wallet, perp short on the owner venue with the best trailing 14-day funding to shorts, switched
  only when 14 days of the gain beat the switch cost; USDC margin N/L (L 2 decides) with REBALANCE's band resets and
  liquidations replayed on daily highs; costs at 1x/2x/3x; venue hazards (Hyperliquid 5.33%/yr x 0.49, DEX class
  5.18%/yr x 0.49, Kraken 0.97%/yr x 0.25) on the margin and the LST class (0.86%/yr) on the LST.
- **Hurdle:** the Livret A 1.70% tax-free equals 0.679 bp/day of a gain taxed at 31.4%.
- **Power first:** T1 MDE80 1.52 bp/day over 40 months; T4 MDE80 1.20, so T4 is descriptive.

| Test | Result (2x costs, bp/day of capital) | Verdict |
|---|---|---|
| T1 ETH-SOL book, 2023-06..2026-09 | 2.89 (t 3.99 vs 0.679); ETH 2.73, SOL 2.97; 2025-01.. 1.14; 3x 2.68 | **PASS** (gate 0) |
| post hoc: 2026-01..09 | 0.48 (t -0.79 vs 0.679) | below the Livret A |
| T2 staking increment | +0.83 (t 7.62); pass-through 0.96 ETH, 0.85 SOL | **PASS** |
| T3 dynamic venue vs fixed Hyperliquid | +0.21 (t 1.06) | NULL |
| T4 S2 weETH on Lighter, 2025-01..2026-09 | 1.52 (SE 0.43), 0 liquidations | descriptive |
| S3 all panel venues (paper) | ETH fixed shorts 0.33-3.33; SOL dynamic 0.65 (2022-11: -3,202) | not a money claim |

## Mechanism, as measured
- **The money is funding, and funding is the cyclical part.** Funding is 83% of the gross on ETH and 67% on SOL. The
  floor design that paid 2023-2024's shorts binds less every year: Hyperliquid's hours below 0.01%/8h were 17.3% (2024),
  41.4% (2025) and 46.6% (2026) over 233 coins, confirming ATLAS-E (ETH 12.7/34.7/49.1%, SOL 10.6/40.1/64.9%).
- **The staking leg is passed through, not arbitraged away.** If stakers' hedging pushed funding down by the yield,
  ETH and SOL funding would sit below BTC's by about 0.8 and 2.0 bp/day of notional; on Hyperliquid the gaps are -0.03
  (t -0.14) and -0.31 (t -0.61). STAKEHEDGE (`kiro/w8-stakehedge`) tests the same pressure on Kraken.
- **The staking leg alone does not clear the hurdle on ETH.** After LST and venue hazards and costs, the funding-free
  floor is -0.19 bp/day on ETH and +0.23 on SOL (post hoc). SOL's 6-7% yield is the only part that survives without
  funding.
- **Venue choice adds little.** Hyperliquid had the highest trailing funding most days. The rule switched 16-18 times
  in 40 months; the gain is +0.21 bp/day, inside the noise.
- **Capital efficiency matters more than venue choice.** S2 earns more than S1 per unit of capital over 2025-2026
  (1.52 vs 1.27 on ETH) because posting the LST as collateral removes the idle margin. Its cost is concentration: the
  Lighter hazard is charged on all the capital (0.69 bp/day).

## Allocator: population row proposal (not applied)
`experiments/x_yieldtri_v1/results/population_row_proposal.csv`, id `HEDGED_STAKE_S1`, family carry, unit bp/day of
total capital at 1x: is_effect 1.585, is_se 0.361 (2025-01..2026-09, 1x costs, hazards charged), half-life 14.9 months
(weak, post hoc), noise series `results/t1_book_daily.csv`, owner checks: LST self-custody, Hyperliquid access, the
French tax treatment. I used the decay window rather than the full sample, because the full-sample 3.22 is mostly
2024 funding.

## Weekly triangle scanner for the radar (spec only; T1 passed)
- **Instances:** one per (coin, LST, short venue, collateral mode), where collateral mode is wallet + USDC margin (S1)
  or LST posted on the venue (S2). New instances open automatically:
  - a new LST pool with TVL above $100M in `yields.llama.fi/pools`;
  - a new perp venue or coin in `data/allvenue_funding`;
  - a new collateral type on a venue's docs page (sha256-tracked).
- **Each Monday, 00:30 UTC:**
  - trailing 28-day LST/underlying drift (coingecko via coins.llama.fi) and DefiLlama `apyBase` as a check;
  - trailing 14- and 28-day funding to shorts per venue;
  - the net per capital at L 2 and 2x costs with the hazards above;
  - the same against the hurdle 0.679 and against CARRY_KHL's current allocator mean.
- **Flags:**
  - the net is above 0.679 for 4 weeks in a row;
  - a depeg deeper than 1% against the trailing 30-day maximum;
  - funding to shorts below 0 on the held venue for 3 days;
  - Hyperliquid's below-floor share above 50% in the last 28 days.
- **Output:** `research/discovery/radar/yield_triangle.csv`, one row per instance and week, plus a radar line. A
  flag opens a forward lane with its own PREREG. It never moves money.
- **Data rule:** each fetch is cut in memory at the radar's allowed date before writing, as `scripts/yieldtri_fetch.py`
  does.

## Open questions
- **French tax (open):**
  - Is the accrual inside a non-rebasing LST taxed only on conversion to euros under 150 VH bis? A crypto-to-crypto
    swap is tax-neutral.
  - Is perp funding a 150 VH bis gain, a 150 ter derivative gain, or BNC?
  - OWNERCHECKS (`docs/reviews/owner_checks_20261223.md`) found no text that classifies perps.
  - This review taxes the whole gain at 31.4%.
- Is the 2026Q3 rebound (1.33 bp/day) a new cycle or noise? Only forward data can tell. Hyperliquid is reserved from
  2026-10-01 (R569), so a forward lane would use a recorder.
- Exit liquidity and LST withdrawal queues in a stress (stETH queue, jitoSOL unstake epoch) are not modelled.

## Files
- Lane: `experiments/x_yieldtri_v1/` (PREREG, power.json, FINDINGS, results/summary.json, cells.csv, posthoc.json, daily
  CSVs, population row proposal).
- Code: `lab/yieldtri.py`, `tests/test_x_yieldtri.py`, `scripts/run_x_yieldtri.py`, `scripts/x_yieldtri_posthoc.py`,
  `scripts/yieldtri_fetch.py`.
- Data: `data/yield_tri_20261223` (`docs/provenance/yield_tri_20261223.json`).

**Pour le propriétaire, en une phrase :** de mi-2023 à septembre 2026, le staking couvert aurait battu le Livret A
après impôt d'environ 5,5 points par an (7,2 % contre 1,7 %), mais en 2026 il a fait environ 1,2 % (moins que le
Livret A), et le risque principal est un krach où les vendeurs de perpétuels paient le financement, en plus d'une
faillite de plateforme.
