# Hedged staking beyond ETH/SOL: Kraken-staked alts with a Hyperliquid short fail (R872), HYPE staked and hedged on Hyperliquid passes gate 0 (R873), and Hyperliquid's funding prices in the staking yield (R874)

## Résumé pour le propriétaire
- **Ce qu'on a testé.** L'idée « staker une crypto pour toucher son rendement, et vendre à découvert le même montant
  en perpétuel pour ne pas subir le prix ». Deux versions : (A) acheter des altcoins sur Kraken (ATOM, DOT, TIA,
  MINA, INJ, etc., 20 pièces), les staker dans Kraken Earn et les couvrir sur Hyperliquid ; (B) acheter du HYPE, le
  staker directement sur Hyperliquid (7 jours d'attente pour retirer) et le couvrir sur Hyperliquid. Données d'avant le
  1er octobre 2026 seulement.
- **Version A : non.** Elle perd environ 1,6 point de base par jour du capital (environ -5,8 %/an) après frais et
  risques, sur 2025-10..2026-09, et elle perd aussi en 2026. Trois raisons : les vendeurs à découvert de ces pièces
  sur Hyperliquid **payaient** le financement au lieu de le recevoir, les frais Kraken Pro au comptant sont élevés
  pour un petit compte (0,40 % à 0,80 % par ordre, lus en direct aujourd'hui), et les pièces volatiles forcent des
  rééquilibrages coûteux.
- **Pourquoi ça ne marche pas : le marché l'a déjà intégré.** Sur Hyperliquid, plus une pièce rapporte en staking,
  moins les vendeurs à découvert reçoivent : environ 0,7 point de base de financement en moins par point de base de
  rendement. Les gens qui font déjà cette couverture « mangent » le rendement.
- **Version B (HYPE) : oui, sur le passé, mais de peu en 2026.** Environ 1,8 point de base par jour du capital, soit
  **4,4 %/an après la flat tax**, contre 1,70 % pour le Livret A, sur 2025-01..2026-09. Mais 2026 seul donne environ
  **2,0 %/an après impôt** : à peine au-dessus du Livret A. Près de 90 % du gain vient du financement payé par les
  acheteurs à levier de HYPE, pas du staking (environ 2,4 %/an brut). Tout l'argent est sur une seule plateforme
  (Hyperliquid), dont le risque de défaillance coûte déjà 0,7 point de base par jour dans le calcul.
- **Ce que ça change pour vous.** Rien à placer. Version A : abandonnée. Version B : la meilleure version 2026 de
  cette famille, à suivre en papier avec un vrai test en avant. Il reste à vérifier que le staking HYPE et le
  comptant Hyperliquid vous sont accessibles depuis la France, et comment ces revenus sont imposés. Votre argent reste
  100 % en cash.
- **Une phrase :** couvrir des altcoins stakés sur Kraken avec Hyperliquid perd de l'argent. Staker du HYPE et le
  couvrir sur Hyperliquid a battu le Livret A depuis 2025, mais seulement de justesse en 2026. Ce n'est pas encore un
  placement.

## Scope
Unit STAKEALTS (wave 10), lane `experiments/x_stakealts_v1`, PREREG sha256 163828d0… frozen in c4199b74d after the
power run (`power.json`) and before any outcome. Rounds R872 (T1), R873 (T2), R874 (T3); methods M1210, M1209 (tested),
M1221 (bonded variant), M1222 (kHYPE variant), M1223 (pass-through offset). Seen data only (< 2026-10-01, filtered in
pyarrow). Details and every number: `experiments/x_stakealts_v1/FINDINGS.md`, `results/summary.json`,
`results/posthoc.json`.

## Design
- **S-A (M1210):** the coin is bought on Kraken spot and staked in Kraken Earn (flexible decides, bonded is a variant
  whose lockup is charged at the hurdle). The same coin's perp is shorted on Hyperliquid. Equal weight over the coins
  Kraken lists for staking each month and Hyperliquid lists as perps: 20 coins, 192 coin-months, 2025-10..2026-09.
- **S-B (M1209):** HYPE is bought on Hyperliquid spot and staked natively (docs: about 2.37%/yr at 400M staked; a 7-day
  unstaking queue, charged at the hurdle on exit and on resets). The HYPE perp is shorted. Window 2025-01..2026-09.
- Capital = coin + perp margin N/L. Band resets and liquidations follow R884 (`lab/yieldtri.py`). Maintenance is
  1/(2 x max leverage) from Hyperliquid's `meta`: the alts allow only 3x-5x.
- **Costs at 1x** (x2 decides, x3 reported): Kraken Pro spot Tier 1 maker 0.40% per side (the 2x row equals the Tier 1
  taker fee, 0.80%; www.kraken.com/pro/fees read live, sha256 c56048a0…); EUR->USDC for the margin 0.20%; Hyperliquid
  perps 7.6 bp per leg-side (the carry's measured cost); Hyperliquid spot 4.0 bp; REBALANCE's transfer cost.
- **Hazards:** Kraken C1 on the staked coin, Hyperliquid C3 on the margin, and a 0.10%/yr slashing allowance (S-A).
  For S-B, Hyperliquid's hazard is counted once on all the capital: 0.71 bp/day.
- **Hurdle:** the after-tax Livret A, H = 0.679 bp/day of capital. Cash is 1.13 bp/day.
- **Power:** at L 2 the alts' liquidations dominate the variance (MDE80 5.91), so L 1 decides both tests. MDE80 is
  1.84 for T1 and 0.72 for T2.

## Results (bp/day of capital, L 1, 2x costs)
| Test | Net | SE | t vs H | 2026-01..09 | Verdict |
|---|---|---|---|---|---|
| T1 S-A flexible book | -1.58 | 0.66 (12 month clusters) | -3.43 | -1.07 | **FAIL** |
| T2 S-B HYPE native | 1.77 | 0.26 (NW, lag 14) | 4.27 | 0.80 | **PASS (gate 0)** |
| T3 book funding offset (bp/day of notional) | -2.26 | 0.40 | t -5.61 vs 0 | | hedgers eat the yield |

- **T1 components:** staking +0.44, basis +0.22, funding -0.58, liquidations -0.52, costs -0.72, hazards -0.40. The
  bonded variant scores -1.33, the alts-only book -1.79, L 2 -5.35. Without the worst coin (DYM) the book still makes
  -0.75 (t vs H -5.01, post hoc).
- **T2:** 1x 1.82, 3x 1.72; L 2 2.45 (2026 1.18). Funding is 87.5% of the gross. 2025 made 2.50 and 2026 0.80; quarters
  fall from 4.10 (2025Q1) to 0.66-0.88 (2026). kHYPE instead of native staking makes 0.52 over 2026-03..09, against
  0.81 for native on the same days.
- **T3:** slope of the coin-month offset on the staking rate -0.69 (t -4.62). It is -0.52 to -1.13 when ATOM, DYM or
  MINA is left out, so it does not hang on ATOM, unlike STAKEHEDGE's -0.59. R884 found the ETH and SOL gaps to BTC near
  zero (pi 0.96 / 0.85). On the Kraken-staked alts the gap to BTC is -3.12 bp/day.
- **Profile:** for S-A, the worst month is -228 bp (2025-11) and P(beat the Livret A) is 0%. For S-B, every one of the
  21 months is positive (worst +8.4 bp, 2026-04). P(beat the Livret A) is 99.97% over the full sample and 81.6% on 2026
  months (iid draws; the decay makes the 2026 figure the relevant one). Funding-crash replay: S-A's first-month coins
  through Binance's 2022-11 funding lose 226 bp of capital in the month. HYPE has no such month in its history.

## Comparison with R884 (ETH/SOL)
At 2x, R884's book made 2.89 over 2023-06..2026-09, 1.14 over 2025-01..2026-09 and 0.48 in 2026, all at L 2. S-B
makes 2.45 at L 2 over 2025-01..2026-09 and 1.18 in 2026: it beats ETH/SOL over the same window and in 2026. S-A loses
at every leverage, cost level and variant.

## What this changes
- **M1210:** falsified on seen data (net below cash and below H at every cost level). The bridge "regulated staking +
  DeFi short" is not uncrowded: Hyperliquid's funding already prices the staking yield, and the Kraken spot fee eats
  the rest.
- **M1209:** gate-0 pass. Next step: a forward paper lane on HYPE native staking + HYPE perp short at L 1. It needs a
  read date at which 2026's 0.80 bp/day can be told apart from H 0.679. Detecting that 0.12 bp/day margin with 80%
  power needs an SE of 0.043, against 0.13 over 9 months: about 9 times the sample, i.e. years. A forward lane on it is
  a monitor, not a test. Owner checks first: Hyperliquid spot and staking access from France, and the tax treatment of staking rewards and funding.
- **Allocator:** row proposals in `experiments/x_stakealts_v1/results/population_row_proposal.csv` (not applied).
- **For selectors (CARRY_KHL, EDGESURVIVAL):** on Hyperliquid, Kraken-staked coins carry funding about 2 bp/day below
  unstaked coins. That is a short-side cost for any book that shorts them there.

## Not checked
The EEA staking list (one LT snapshot); Kraken's paid rate as opposed to its posted mid; HYPE's rate history (a
constant docs anchor; kHYPE's 1.95% would lower 2026 to about 0.74 by arithmetic); Hyperliquid spot bars (S-B basis
set to 0); historical maximum leverage; Kraken spot spreads and depth; EUR/USD; French tax.
