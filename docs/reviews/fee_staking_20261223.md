# Fee-yield staking hedged on Hyperliquid, and fee versus issuance pass-through (FEESTAKE, R867, 2026-12-23)

## Résumé pour le propriétaire

- **La question.** Certains jetons versent à ceux qui les « stakent » une part des frais payés par les traders
  (DYDX en USDC, GMX). L'idée était : si on achète le jeton, qu'on le stake et qu'on vend en face un contrat perpétuel
  sur Hyperliquid pour ne plus dépendre du prix, on encaisse ces frais sans risque de prix, et peut-être mieux que
  le Livret A.
- **Le résultat.** Non. Sur janvier 2025 à septembre 2026, ce portefeuille DYDX + GMX perd environ **3,8 points de
  base par jour** du capital (environ -14 % par an), contre +0,68 pour le Livret A après impôt. Le test statistique
  ne tranche pas formellement (trop peu de jetons, une seule grosse journée), mais l'estimation est négative.
- **Pourquoi.** Le 9 août 2025, GMX a doublé en quelques heures puis est retombé : la position vendeuse est
  liquidée en haut et le jeton staké retombe sans couverture. Cette seule journée coûte plus que deux ans de frais.
  En 2026, sans cet accident, le gain est de 0,14 à 0,78 point de base par jour : autour du Livret A, pas au-dessus
  de façon sûre.
- **Ce que les documents ont appris (le plus utile).**
  - Le staking de HYPE n'est pas payé par les frais : la documentation d'Hyperliquid dit qu'il vient de la réserve
    d'émissions futures (de nouveaux jetons). La réussite de HYPE (R873) n'a donc rien à voir avec les frais.
  - dYdX envoie aujourd'hui 75 % de ses frais au rachat de jetons ; les stakers n'en gardent qu'environ 15 %.
  - GMX : le rachat de jetons n'est plus distribué aux stakers (selon DefiLlama), et depuis le 28 octobre 2026 il
    faut attendre 180 jours pour retirer des GMX stakés.
  - AAVE ne reverse pas de frais aux stakers : le rendement du Safety Module (environ 3,6 %/an) est une émission.
- **Ce que ça change pour vous.** Rien à faire : cette piste est fermée en l'état. Pour un contrat vendeur sur un
  petit jeton, une seule envolée peut tout effacer.
- **Question fiscale ouverte.** Des récompenses de staking versées en USDC (DYDX) ou en ETH/GMX sont-elles imposées
  à la réception (revenu, BNC) ou seulement lors de la conversion en euros (régime 150 VH bis) ? Le calcul ici
  applique la flat tax de 31,4 % au gain net, ce qui peut être faux dans les deux sens. À voir avec un comptable.

**En une phrase :** staker des jetons qui reversent des frais et se couvrir sur Hyperliquid n'a pas battu le Livret A
(environ -3,8 points de base par jour, à cause d'une envolée de GMX), et le staking de HYPE est payé par des
émissions, pas par des frais.

## 1. What was tested
- Lane `experiments/x_feestake_v1` (R867, one registry row; T1 and T2 are labels inside it). PREREG sha256 6000022e,
  frozen at 5ece55760 after power and before any outcome statistic. Seen rows only (< 2026-10-01).
- H-FEE (MENDELEEV2 K27/K28): fee yield is a cash transfer from traders; issuance is a dilution that holders hedge by
  shorting. If fee holders hedge less, less of the fee yield passes into HL funding, and a hedged fee-staking book
  keeps more.
- T1 (M1265, M1269): DYDX and GMX bought on Kraken spot, staked on-chain, hedged with HL perp shorts; unbonding wait
  charged at the hurdle (DYDX 21 d, GMX 180 d, AAVE 20 d); Kraken 40 bp, margin conversion 20 bp, HL 7.6 bp per side,
  gas from `data/gas_costs`, REBALANCE's band transfers; HL C3 hazard on the margin, R884's protocol hazard on the
  stake. AAVE (stkAAVE) is the variant "all3" (M1270).
- T2 (M1264, M1271): coin-month HL funding offset (against the same-day median of unstaked HL coins) regressed on fee
  yield and issuance yield separately, with R872's Kraken-staked inflation coins as the contrast.

## 2. Instances and yields (documents and data, `data/fee_stake_20261223`)
| Token | Who pays the staker | Yield used, bp/day of staked value (mean 2025-01..2026-09) |
|---|---|---|
| DYDX | trading fees in USDC (docs.dydx.xyz); 75% of net fees now go to the buyback (live revshare config) | fee 0.29 (lower: stakers' 15%) to 1.72 (upper: all holders revenue) |
| GMX | V1: 30% of fees; V2: 27% of fees buy GMX, "distribution to stakers suspended" (DefiLlama) | fee 0.95 (V1 only) to 5.84 (V1 + V2 buyback) |
| AAVE | none from fees ("No revenue shared to AAVE holders"); stkAAVE emission by eth_call | issuance 0.98 (385 -> 150 AAVE a day) |
| HYPE | "Staking rewards come from the future emissions reserve" (HL docs) | issuance 0.65 (2.37%/yr anchor) |

- JUP was dropped: no staking series on DefiLlama, buybacks go to a locked wallet, the ASR pages did not resolve.
- DYDX's staked amount (319.4M bonded, live 2026-12-23) is applied to every month; public REST nodes had pruned the
  archive heights. That and the undated buyback share make DYDX a bound pair.

## 3. Results
**Power first** (`power.json`, dispersion only): T1 MDE80 7.88 bp/day for the decisive full-window cell (2026 row
0.82), T2 MDE80 3.02 per bp/day for the slope gap. Both were declared descriptive before the run.

**T1: NULL, negative point estimate** (`results/posthoc.json`, the PREREG's cells):
| Cell (L 1) | 1x | 2x | 3x | 2026 at 2x |
|---|---|---|---|---|
| fee book, lower bound | -3.52 | **-3.80** (SE 2.81, t vs H -1.59) | -4.09 | +0.14 (SE 0.29) |
| fee book, upper bound | | -3.43 (t vs H -1.46) | | +0.78 (SE 0.51) |
| + AAVE (all3), lower | | -2.24 | | +0.22 |
| fee book at L 2, lower | | -6.10 | | -9.43 |

- The liquidation leg (-2.70 bp/day) is GMX's 2025-08-09 squeeze (+104.6% HL high, also on Kraken and Binance);
  GMX's HL max leverage is 3, so the L 1 short is liquidated at a 71% rally and the staked GMX falls back unhedged.
- Per coin at 2x: DYDX +0.14 (lower) to +0.74 (upper); GMX -7.75; AAVE +0.94 (t vs H 1.15), mostly HL funding
  paid to its short (+1.50), not the stake.
- M1265's falsifier (2x net <= 0.679) is met. The frozen rule's FAIL (upper bound t <= -1.96) is not.

**T2: NULL.** Decisive spec (lower-bound fees, with the alts, 251 coin-months, 21 month clusters): b_fee -1.15
(SE 0.05), b_iss -0.93 (SE 0.14); gap -0.22 (t -1.50). The fee slope is not closer to 0. With upper-bound fees the
gap is +0.56 (t 2.82), so the sign rests on the unpinned staker share; b_fee is set by two coins (DYDX offset +0.76,
GMX -1.94 bp/day). Inflation coins keep the largest discounts (DYM -12.4, MINA -7.0, ATOM -5.2 bp/day).

## 4. Bug
`scripts/run_x_feestake.py` run() built the T1 cells with the Kraken-spot leg, while the frozen PREREG makes the
perp's own move decisive. The frozen read says FAIL (-5.84, t vs H -2.35); the PREREG's cell says NULL (-3.80,
t -1.59). The registry row follows the PREREG. `scripts/x_feestake_posthoc.py` recomputes the PREREG cells through the
same code. Both readings are negative; the verdict label is the only thing that differs.

## 5. Open questions and what was not checked
- French tax on staking rewards paid in USDC (DYDX) or ETH/GMX: income on receipt (BNC) or a gain only on conversion
  to euros (150 VH bis)? The lane applies the 31.4% flat tax to the net.
- DYDX's dated staked amount and buyback-share history; GMX's suspension date; AAVE slashing; Kraken book depth on
  DYDX/GMX/AAVE; price risk during an unbonding wait after a liquidation.
- Candidates not tested: SKY's USDS staking rewards (fee-funded, HL perp only from 2025-09), SUSHI's xSUSHI, ETHFI's
  sETHFI, JTO's vault.

## 6. Next step
The only cell near the hurdle is AAVE's, and its money is HL funding paid to the short. That is carry, not staking.
If anything here is pursued, it is a forward monitor of the 2026 fee-book row (MDE80 0.82) with a lower leverage cap
on thin squeeze-prone perps. It is not a new lane.
