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
- Les dates de rachat ont été vérifiées sur les contrats eux-mêmes, jour par jour, et non plus de mémoire
  (`redemption_paths_verified.csv`, 65 lignes : 49 vérifiées sur la blockchain, 5 dans des documents, 11 non
  vérifiées). Exemples : ezETH rachetable depuis le 11 juin 2024 (et non juillet) ; rsETH depuis le 2 mai 2024 ;
  le délai de sortie d'EigenLayer est passé de 7 à 14 jours le 17 avril 2025.
- Crise rsETH, établie sur la blockchain : vol de 116 500 rsETH le 18 avril 2026 à 17:35 UTC, gel des contrats
  46 minutes plus tard, rachats rouverts le 14 mai 2026 à 17:18 UTC, dernier remboursement le 25 mai. Pendant
  26 jours, ni le rachat ni le pool Fluid ne fonctionnaient.
- Restent non vérifiés : cbETH, osETH et pufETH (pas de chemin de rachat établi), et plusieurs délais annoncés.
  L'étape suivante comptera ces jours comme non rachetables, ce qui est prudent. Les baisses de taux (cbETH
  -30 points de base en juin 2022, ezETH -17 en décembre 2024) sont datées au bloc près, mais aucune explication
  publiée n'a été trouvée.
- La liste des pools Uniswap v4 avec « hook » reste incomplète, et la part de liquidité couverte reste sous 80 %
  pour 86 jetons-trimestres. Pour vous, rien ne change : l'argent reste en liquide.

## What was built
`scripts/redeem_ext_fetch.py` (steps logs, discover, fluid, wrappers, rank, quotes, xcheck, retry, coverage,
checks, and for task 3 state, transitions, events, docs_ext, verified; each resumable) and `lab/redeem_ext.py` (topics, log decoders, encoders and decoders of the three quoters, v4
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

## Redemption paths and incidents (task 3)
`redemption_paths_verified.csv` replaces REDEEMDATA's `redemption_paths.csv` for the lane. It has 65 rows: 49
`verified_onchain`, 5 `verified_doc` and 11 `unverified`. Each row carries a source (URL or RPC call), a UTC time
and a sha256, plus a `change` column saying what moved against REDEEMDATA's row and why. Unverified rows mean "not
redeemable" for the lane.

- **Method.** The withdrawal contracts were resolved on-chain from each token's own contracts (for example Kelp's
  `LRTOracle.lrtConfig().getContract(keccak("LRT_WITHDRAW_MANAGER"))`). Their state (`paused()`, delays, cooldowns,
  request counters, rETH's `getTotalCollateral()`) was read with one `aggregate3` on each of the 1,614 daily blocks
  (`state_daily.csv`). Every change between two days was then located to its first block by bisection, and dated by
  that block's timestamp (`state_transitions.csv`, 66 changes). This is the contracts' own record of what Paused and
  Unpaused events do, read without `eth_getLogs`. A pause shorter than one day between two 00:00 blocks would not
  show.
- **Withdrawals possible from** (first block unpaused): stETH and wstETH 2023-05-15T15:15:59Z; ETHx
  2023-06-05T18:41:35Z; mETH 2023-10-06T09:39:35Z; weETH 2023-11-10T19:15:11Z; rsETH 2024-05-02T14:14:59Z;
  ezETH 2024-06-11T13:39:59Z; rswETH 2024-07-24T02:35:59Z. rETH can be burned on every day, but only up to
  `getTotalCollateral()`, which was 0 on 128 daily blocks from 2022-05-11 to 2022-09-16. cbETH, osETH and pufETH
  stay unverified.
- **Waits over time** (on-chain):
  - Renzo cooldown: 1 day, 3 days from 2024-06-18, 7 days from 2025-09-04, 14 days from 2026-04-23. The
    2025-04-26 Wayback capture of Renzo's docs says 3 days, which agrees.
  - Kelp `withdrawalDelayBlocks`: 57,600 blocks, then 50,400 from 2024-05-02, 7,200 from 2024-07-08, 300, and 0
    from 2025-07-23. Kelp's operator unlock step is not measured.
  - Mantle `numberOfBlocksToFinalize`: 128 blocks, 600 from 2023-11-03, 3,600 from 2025-05-19.
  - EigenLayer escrow: 50,400 blocks (7 days) in M1 from 2023-06-09 and in the DelegationManager from block
    19,612,172 (2024-04-08T16:35:59Z), then 100,800 blocks (14 days) from 2025-04-17T22:30:11Z.
- **rsETH 2026 incident.**
  - 116,500 rsETH left the LayerZero OFT adapter `0x85d4…8ef3` at block 24,908,285 (2026-04-18T17:35:35Z).
  - The rsETH token, LRTWithdrawalManager and LRTDepositPool were paused at block 24,908,516 (18:21:59Z). This
    matches the 17:35 and 18:21 UTC times of CredShields' report (Wayback capture 2026-05-15).
  - The token was unpaused 2026-05-14T17:18:11Z, withdrawals 2026-05-14T17:18:47Z and deposits
    2026-05-15T14:44:59Z.
  - The final refill, 20,373.7201 rsETH to the adapter, landed at block 25,173,433 on 2026-05-25. That is the
    same amount Kelp's recovery post gives.
  - So redemption was shut on the 26 daily blocks from 2026-04-19 to 2026-05-14.
  - Fluid's error 51,043 is `DexT1__SwapAndArbitragePaused` (Fluid `errorTypes.sol`, line 104): the Fluid rsETH
    pool was paused, not drained.
  - mETH unstaking was also paused 2026-04-19T07:58:59Z..04-24T13:58:11Z.
  - The "100% backing restored" claim is not computed here.
- **Other pauses.** rsETH withdrawals and deposits were paused 2025-04-30T07:51:59Z..05-01T07:48:59Z. mETH unstaking
  was paused 2023-10-24..25 and 2025-05-07..09. EigenLayer StrategyManager had only bit 0 set in its paused bitmap
  three times in 2023-24; bit 0 is the deposits bit (from memory, not checked against the source). Lido, Stader,
  ether.fi and Renzo show no pause at a daily block after launch. No cause was documented for these pauses.
- **Rate decreases**, located to the block:
  - cbETH −30.17 bp at block 15,003,737 (2022-06-21T19:03:21Z);
  - ezETH −17.39 bp at block 21,368,693 (2024-12-10T01:01:23Z);
  - ETHx −4.50 bp (2024-08-21) and −1.15 bp (2024-07-31);
  - ezETH −3.55 bp (2024-04-13) and −2.54 bp (2024-12-17).

  None was matched to a documented event. REDEEMDATA's ezETH −25.3 bp for 2024-12-11 is the sum of moves over the
  day; the largest single block is −17.4 bp.

## Not done or open
- No primary source was reachable for cbETH (Coinbase 403), osETH, pufETH, Stader, Swell or ether.fi waits (404 or
  silent). The stETH 2022 and 2023-10 impairment rows stay unverified.
- The v4 `Initialize` scan is incomplete (see above), so unknown hooked pools may exist.
- Balancer V3 boosted pools are not quoted.
- The Fluid Panic (`0x4e487b71`) on 6 days to early June 2026 is not decoded.
- Fluid's share in the coverage denominator is not measured.

## First-principles card (data unit)
The source of return under test is patient liquidity provision. The rsETH result changes the card's kill
observable: in the one stress window, the deepest new venue stopped quoting. A buyer could not have bought the
"discount" there.
