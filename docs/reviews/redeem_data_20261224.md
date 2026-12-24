# Redeemable tokens: daily executable quotes and redemption values, Ethereum L1, 2022-05-01..2026-09-30

## Résumé pour le propriétaire
- Ce travail ne calcule aucun gain. Il construit les données dont l'étape suivante a besoin pour tester une idée
  simple : acheter un jeton de staking (stETH, rETH, weETH…) moins cher que sa valeur de rachat, puis le racheter
  auprès du protocole après la file d'attente.
- Pour 12 jetons, chaque jour à 00:00 UTC du 1er mai 2022 au 30 septembre 2026 (1 614 jours), on a le prix
  réellement exécutable sur les grandes bourses décentralisées (Curve, Balancer, Uniswap v3), pour un achat de 1, 10
  et 100 ETH et une vente de 10 ETH, ainsi que la valeur de rachat officielle du protocole au même bloc.
- Au total 12 157 jours-jetons cotés et 91 100 cotations. Un second serveur indépendant a refait 2 % des cotations
  et 50 jours de taux : 0 écart. Les cotations stETH déjà détenues par le labo (WAITPRICE) sont retrouvées à
  l'identique (40 sur 40).
- Limite importante : en 2026, une grande partie de la liquidité est partie vers des places non cotées ici (Uniswap
  v4, Balancer V3). Pour rETH, ezETH, rsETH, osETH, pufETH et rswETH, aucun pool coté n'a assez de profondeur au
  1er juillet 2026, et l'épisode rsETH d'avril-mai 2026 n'est donc pas couvert. Un prix manquant ne veut pas dire
  « pas de décote ».
- Pour vous, rien ne change encore : l'argent reste en liquide. L'étape suivante fige sa règle avant de regarder ces
  chiffres.

## What was built
`scripts/redeem_fetch.py` (steps blocks, discover, rank, quotes, rates, xcheck, xdirect, waitcheck, checks, docs) and
`lab/redeem.py` (ABI encoding and decoding, exact block search, pool ranking), tested by `tests/test_redeem.py`
(16 known-answer tests). Data in `data/redeem_20261224/` (141 MB, linked in the pool), provenance
`docs/provenance/redeem_20261224.json` (combined sha256 in the file). No discount statistic is computed or
summarised anywhere: the next unit freezes its rule first.

## Method
- **Blocks.** For every day, the first block with timestamp at or after 00:00 UTC, found by an exact secant and
  bracket search on `eth_getBlockByNumber` (7,026 headers). Every day checks `ts(b) >= 00:00 > ts(b-1)`, so no
  interpolation is used. Last block 26,086,570 (2026-09-30T00:00:11Z). No request went past block 26,086,587
  (2026-09-30T00:03:35Z), before the cut.
- **Pools (on-chain discovery at block 26,086,587).** Uniswap v3 `Factory.getPool` (fees 100/500/3000/10000)
  found 39 pools. Curve MetaRegistry `find_pools_for_coins` plus four factories' `find_pool_for_coins`, with layout
  read by `coins(i)` and `get_dy` kind by trial, found 15 pools. Balancer V2: the public API was down (HTTP 522), so
  9 candidate pool ids from the radar and the Balancer UI were checked by `Vault.getPoolTokens`. 6 were kept and 3
  rejected for having no WETH. In total, 60 WETH/ETH-paired candidates (`pools.json`).
- **Ranking.** At each quarter start (and at month starts inside a quarter for a token with no eligible pool yet),
  candidates are ranked by the token's balance in the pool (`balanceOf`, or `getPoolTokens` for Balancer). A pool
  is eligible if it holds at least 100 ETH-equivalent. The top 3 are quoted for the quarter. This gives 141
  token-periods (`pool_rank.csv`, `selection.json`). Tokens start on their first eligible day: stETH, wstETH and
  rETH on 2022-05-01, cbETH 2022-09-01, ETHx 2023-08-01, osETH and weETH 2023-12-01, ezETH 2024-02-01, mETH, pufETH
  and rsETH 2024-03-01, rswETH 2024-07-01.
- **Quotes.** One Multicall3 `aggregate3` per token-day, with `allowFailure` per quote. Each pool gets buy 1, 10
  and 100 ETH (WETH or ETH in) and sell 10 ETH-equivalent (token amount = 10 ETH / rate at the ranking block). The
  calls are Curve `get_dy`, Balancer `queryBatchSwap` and QuoterV2 `quoteExactInputSingle`. Raw amounts are in
  `quotes.csv`, along with the per-quote price out/in and nothing else.
- **Redemption values.** The protocol's rate function at the same block, in `rates.csv` (quoted days) and
  `rates_all.csv` (every day, all 12 tokens). Functions: stETH `getPooledEthByShares(1e18)` (1 stETH redeems
  1 ETH), wstETH `stEthPerToken`, rETH `getExchangeRate`, cbETH `exchangeRate`, ETHx StaderStakePoolsManager
  `getExchangeRate`, osETH OsTokenVaultController `convertToAssets`, weETH `getRate`, ezETH rate provider
  `getRate`, rsETH LRTOracle `rsETHPrice`, pufETH `convertToAssets`, rswETH `rswETHToETHRate`, mETH
  `mETHToETH`.
- **Redemption paths.** `redemption_paths.csv` lists each fact with its source and a verification column. Most
  start dates are from memory and marked so.

## Checks (all run)
| Check | Result |
|---|---|
| Second RPC (drpc), 2% of token-days by the same aggregate3 | 243 token-days, 0 mismatches (byte-exact) |
| Second RPC, 20 token-days by direct calls without Multicall3 | 164 decoded values, 0 mismatches. 63 byte differences are all QuoterV2's `gasEstimate` word, which depends on the caller |
| Second RPC, all rates on 50 random days | 355 calls, 0 mismatches |
| WAITPRICE `onchain.csv`, same blocks re-quoted | 40/40 exact |
| WAITPRICE, overlapping pool-days at different blocks (theirs interpolated) | 2,417 pairs, 2,405 within 1e-4 relative, all within 1e-3 |
| Rate monotonicity (`rates_all.csv`) | no decrease for stETH, wstETH, rETH, weETH, osETH, mETH, pufETH, rswETH. cbETH 2 (2022-06-22 −30.2 bp). ETHx 4 and rsETH 4, all under 5 bp. ezETH 46, one of them 2024-12-11 −25.3 bp, the rest under 5 bp |
| Failed quotes | ezETH 245, pufETH 129, wstETH 51, weETH 1 rows (`ok = 0`); 21 weETH token-days returned "out of gas" (2024-10) |

Coverage counts per token and quarter are in `coverage_counts.csv`. Liquidity coverage at each ranking date is in
`coverage_liquidity.csv`: quoted pools against the other candidates, plus the token balances of the Uniswap v4
PoolManager and the Balancer V3 Vault, plus the Balancer V2 Vault total minus the listed V2 pools. Fluid's
Liquidity layer is reported separately as an upper bound, because it includes lending. On 2026-07-01 the quoted
share is 0.996 for stETH, 0.98 for weETH, 1.00 for mETH, 0.80 for ETHx, 0.79 for cbETH and 0.08 for wstETH. It is
0 (no eligible pool) for rETH, ezETH, rsETH, osETH, pufETH and rswETH.

## Not checked or open
- Contract addresses are confirmed in fetched docs only for stETH, wstETH (Lido) and weETH (ether.fi). The other
  doc URLs returned 404, and Sourcify's check endpoint returned 404 (`docs_index.csv`). For those tokens the only
  check is on-chain: the function answers with a plausible value on every day after launch.
- The rate decreases above are not yet matched to documented events. The rsETH exploit (2026-04-18..05-25) shows no
  rsETHPrice drop above 5 bp; the incident row comes from the brief and was not verified here.
- Uniswap v4, Balancer V3, Fluid and Maverick are not quoted. Non-WETH pairs (for example pufETH/wstETH) are only
  bounded through the Vault totals.
- The 21 weETH out-of-gas days and the failed ezETH/pufETH/wstETH quotes were not retried with smaller batches.

## First-principles card (data unit)
The source of return to be tested is patient liquidity provision: the buyer takes the wait and is paid by sellers
who want out now. Large players arbitrage deep LSTs down to the cost of waiting (WAITPRICE 0.12 bp/day). Whether
LRT stress windows paid more is the next unit's question. The coverage gap above is the first observable that
could kill it: in 2026 the deep pools moved to venues this dataset does not quote.
