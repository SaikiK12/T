# Redeemable tokens, extension venues: Fluid DEX, Uniswap v4 and Balancer V3 on REDEEMDATA's daily blocks

## Résumé pour le propriétaire
- Ce travail ne calcule aucun gain ni aucune décote. Il complète les données de REDEEMDATA : en 2025-2026, une
  partie de la liquidité des jetons de staking est partie vers Fluid, Uniswap v4 et Balancer V3, que REDEEMDATA ne
  cotait pas.
- Nouvelles cotations exécutables (achat de 1, 10 et 100 ETH, vente de 10 ETH), aux mêmes blocs de 00:00 UTC :
  3 598 jours-jetons, 17 320 cotations, dont 14 717 réussies (Fluid 10 435, Uniswap v4 4 282). Un second serveur a
  refait 2 % des jours (72 jours, 376 appels) : 0 écart.
- Fluid couvre maintenant ezETH, osETH, rsETH, weETH et wstETH ; Uniswap v4 ajoute rETH, rswETH, rsETH, stETH et
  wstETH. Balancer V3 n'apporte rien de cotable : ses pools de ces jetons sont soit vides, soit des pools « boostés »
  (ETH placé dans un coffre), non cotés ici.
- Fait important pour l'épisode rsETH : le pool Fluid rsETH/ETH refuse toute transaction du 19 avril au 25 mai 2026
  (37 jours sur 38). Pendant la crise, ce marché était fermé, ce n'était pas une décote.
- Les 21 jours weETH qui avaient échoué (manque de gaz) sont maintenant cotés à 81 %. La plupart des échecs ezETH
  restent des échecs.
- Pas encore fait : la vérification des dates de rachat et des incidents (tâche 3). La liste complète des pools
  Uniswap v4 avec « hook » est incomplète, et la part de liquidité couverte reste sous 80 % pour 86 jetons-trimestres.
  Pour vous, rien ne change : l'argent reste en liquide, et la règle de test ne peut pas encore être figée.

## What was built
`scripts/redeem_ext_fetch.py` (steps logs, discover, fluid, wrappers, rank, quotes, xcheck, retry, coverage,
checks; each resumable) and `lab/redeem_ext.py` (topics, log decoders, encoders and decoders of the three quoters, v4
hook flags and token amounts), tested by `tests/test_redeem_ext.py` (13 known-answer tests on hand-built responses;
`tests/test_redeem.py` 16 still pass). Data in `data/redeem_ext_20261225/` (linked in the pool), provenance
`docs/provenance/redeem_ext_20261225.json`. `data/redeem_20261224` is only read. No discount statistic is computed.

## Method
- **Cut.** Day blocks are REDEEMDATA's `blocks.csv`. Every block read and every log window ends at or before block
  26,086,587 (2026-09-30T00:03:35Z). Highest quoted block: 26,086,570.
- **Fluid DEX.** The DexFactory (`0x9171…9085`) lists 50 DEXes (`getDexAddress`). Each one's deployment block was
  found by `eth_getCode` bisection, and its `DexT1Deployed(dex, dexId, token0, token1)` log was read at that block
  (50 of 50 found). Five pair a universe token with native ETH: wstETH `0x0b1a513e`, weETH `0x86f87421`, rsETH
  `0x27608452`, ezETH `0xdd72157a`, osETH `0xc0652bdd`. Quotes call each DEX's `swapIn(swap0to1, amountIn, 0,
  0x…dEaD)`, which reverts with `FluidDexSwapResult(amountOut)`. That is the path `DexResolver.estimateSwapIn`
  (`0x11D8…cC07`) wraps, but the resolver only exists from block 23,881,747. At block 24,500,000 both gave the same
  amounts (1 ETH → 0.815653540172 wstETH). Addresses and verified-source links come from Fluid's public
  `deployments.md` (sha256 in provenance); the verified source itself was not fetched.
- **Uniswap v4.** Pools were found two ways: (a) PoolIds of 5,762 hook-free keys (12 tokens × ETH/WETH × 24 fees ×
  10 tick spacings), kept when `StateView.getSlot0` is non-zero at the anchor; (b) PoolManager `Initialize` logs
  (currency0 and currency1 indexed). The log scan is **incomplete**: cloudflare answered HTTP 429 after about 200
  `eth_getLogs` calls, drpc's free plan caps ranges at 100 blocks, and the fallback rpc.mevblocker.io gave 504s
  (84 windows of 10,000 blocks). Result: 41 live hook-free pools, and 2 hooked wstETH pools from the scanned windows,
  both ineligible (fee 0 with swap-permission hooks). `lab.redeem_ext.v4_swap_pricing_unchanged` treats a hook as
  eligible only when its address has none of the 4 swap bits and the fee is static. Hooked pools outside the scanned
  windows are unknown. Quotes use `V4Quoter.quoteExactInputSingle`.
- **Balancer V3.** Pools come from the factories' `getPoolsInRange` (26 factory deployments listed in
  balancer-deployments `mainnet.json`, 2,353 pools), with tokens from `Vault.getPoolTokens`. This replaces the
  planned `PoolRegistered` log scan, for the same rate-limit reason. 37 pool-token pairs hold a universe token, but
  only 4 hold WETH directly, and none holds 100 ETH-eq at a quarter start (for example rETH `0xac33c750` holds
  434,858 wei). The others pair with ERC-4626 WETH wrappers (boosted pools), which need the BatchRouter buffer path
  and were not quoted. The Router query (`0x5C6f…9FDd`, `querySwapSingleTokenExactIn` with sender) was checked: from
  the zero address it reaches the pool (`PoolNotInitialized`, `TradeAmountTooSmall` on those pools); from a non-zero
  origin it reverts with `NotStaticCall()`.
- **Ranking.** At each quarter start from 2024-10-01: v4 pools by the in-range virtual reserve of the token (from
  `getLiquidity` and `getSlot0`), top 3 with at least 100 ETH-eq; Balancer V3 by `getPoolTokenInfo` balancesRaw;
  every Fluid LST/ETH pool from its deployment day. Result: 47 token-periods, 2025Q1..2026Q3 (`selection_ext.json`,
  `pool_rank_ext.csv`). The lane takes the best quote across REDEEMDATA's top 3 and these pools.
- **Quotes.** One Multicall3 `aggregate3` per token-day from the zero address, with the same sizes, sell amount
  (10 ETH / rate at the ranking block) and columns as REDEEMDATA (`quotes_ext.csv`).

## Results (counts only)
| Item | Result |
|---|---|
| New quotes | 3,598 token-days, 17,320 rows, 14,717 ok (Fluid 10,435/11,828, v4 4,282/5,492) |
| Second RPC (drpc), 2% of token-days, same aggregate3 | 72 token-days, 376 calls (v4 136, Fluid 240), 0 mismatches (byte-exact) |
| rsETH, 2026-04-18..05-25 | Fluid pool ok on 2026-04-18 only. From 04-19 to 05-25 every quote reverts with error `0x2fee3e0e` (code 51,043), then `Panic` on 6 days to early June |
| Retry of REDEEMDATA's 21 weETH no-response days (one aggregate3 per pool) | 204 of 252 rows ok (`quotes_retry.csv`, `rates_retry.csv`) |
| Retry of REDEEMDATA's ok = 0 rows | ezETH 3/248, pufETH 43/172, wstETH 17/68, weETH 3/4 now ok |
| Coverage (`coverage_ext.csv`, 216 token-periods) | ≥ 0.8: 68; under 0.8: 86; undetermined: 1 (wstETH 2026-04: 0.08 to 0.83); no measured liquidity: 61 |

Coverage keeps REDEEMDATA's denominator. v4 per-pool holdings were not measured, so the share is a bound (low: the
quoted v4 pools count 0; high: the whole PoolManager balance counts). Fluid is outside the denominator (its
Liquidity layer mixes lending). So ezETH, osETH and rsETH show 0 in 2026 although Fluid quotes them daily.

## Not done or open
- **Task 3, the redemption-path and incident table, was not started.** `redemption_paths_verified.csv` does not
  exist. The rate decreases (cbETH 2022-06-22, ezETH 2024-12-11) are not matched to events.
- The v4 `Initialize` scan is incomplete (see above), so unknown hooked pools may exist.
- Balancer V3 boosted pools are not quoted.
- Fluid error 51,043 was not decoded against Fluid's error list.
- Fluid's share in the coverage denominator is not measured.

## First-principles card (data unit)
The source of return under test is patient liquidity provision. The rsETH result changes the card's kill
observable: in the one stress window, the deepest new venue stopped quoting. A buyer could not have bought the
"discount" there.
