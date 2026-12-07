# Scout: EVM counterparty "house" vaults, DefiLlama daily history (2026-12-03)

Scope: GMX v2 GM/GLV (Arbitrum, Avalanche), Gains gTrade gUSDC/gDAI/gETH, Ostium OLP, Avantis USDC (Base), Synthetix/Kwenta, Vela, plus any other house vault above $10M TVL that turned up.
Source of the numbers: `https://yields.llama.fi/pools` (fetched 2026-12-03 23:49 UTC) and `https://yields.llama.fi/chart/<id>`. Raw files are in the session scratchpad, not in the repo.
Method for the yearly figure: the simple mean of the daily `apyBase` points in each calendar year, with n = the number of points. This is DefiLlama's own yield figure, not computed from on-chain share prices, and it is not compounded.

## Lab coverage (read before anything else)
- **R449 (jlphedge_v1)** already covers **GM ETH-USDC** (Arbitrum). Its coin is `arbitrum:0x70d95587d40A2caf56bd97485aB3Eec10Bee6336` (`scripts/run_jlphedge.py:42`), priced from `coins.llama.fi`, from 2023-09. The gate-0 window is 2024-02-01..2026-11-10. Results: the hedged book G earned +19.4 (2024), +9.5 (2025) and +7.2 %/yr (2026 to 11-10), with the pool-token leg at +13.8 %/yr over the window (`experiments/jlphedge_v1/FINDINGS.md`). The R449 pool file `pool_G.csv` is not in this checkout (`experiments/jlphedge_v1/` holds only `journal/`, `results/`, PREREG and FINDINGS). Its DefiLlama coin series is not reconciled here to the yields pool below, so no GM ETH-USDC number in this report is a new test.
- **R446 (dexvault_v1)** covers LLP and HLP (Lighter and Hyperliquid). Both are out of scope for this scout and were not fetched. Its FINDINGS note that LLP needs staked LIT and that HLP has a 4-day lockup.
- `data/defillama/` holds only `manifest.json`, `mapping.csv`, `protocols.json` and parquet files for other tokens. No GMX, Gains, Avantis or Ostium daily series is held.
- `seen_rounds.py --pages "vault"` lists R-rounds on option flows, liquidation and margin, and HLP incidents; none of them tests an EVM house vault. `--pages "GMX"` lists `approach_yield_20261203.md`, `pnl_ranking_20261111.md` and `yield_lanes_b.md`.

## Vault table

Rows with TVL above $10M are the candidates. Rows below that are listed because the family was asked for. "Secondary" means the claim comes from a non-primary page or a search snippet, not from the protocol's own page.

| Name | Protocol and chain | Mechanism | Depositor holds | Lockup, cooldown, caps, token | France access | TVL now (DefiLlama, 2026-12-03) | DefiLlama pool id, chart range, rows | apyBase mean 2025 / 2026 | Known loss events | Lab data |
|---|---|---|---|---|---|---|---|---|---|---|
| GMX GM ETH-USDC | GMX v2, Arbitrum | Counterparty pool (traders' PnL offset by pool; net pending PnL counted in pool value) | GM token with ETH and USDC backing; needs an ETH hedge (R449 uses one) | No fixed lockup. Redemption can be blocked when liquidity reaches zero (GMX docs). Required token: none beyond USDC or ETH | No restriction found in a summary of GMX terms (not verbatim; see below) | 29.17 M | `61b4c35c-97f6-4c05-a5ff-aeb4426adf5b`; 2023-10-09 to 2026-12-03; 1139 rows | 18.62 (n 360) / 9.24 (n 332) | None found on GM v2 in this scout. GMX v1 GLP exploit 2025-07-09 is not the same pool (see Risks) | yes, R449 (coin series, not the pool file); `experiments/jlphedge_v1/FINDINGS.md` |
| GMX GM WBTC.B-USDC | GMX v2, Arbitrum | Counterparty pool | GM token with BTC and USDC backing; BTC hedge needed | As above | As above | 38.47 M | `5b8c0691-b9ff-4d82-97e4-19a1247e6dbf`; 2023-10-09 to 2026-12-03; 1139 rows | 15.92 (n 360) / 7.42 (n 332) | None found | no |
| GMX GM ETH-ETH | GMX v2, Arbitrum | Counterparty pool | GM token, ETH only; no USDC leg | As above | As above | 10.70 M | `5e2aac09-71c8-4092-ba4f-00f1ac0d04fd`; 2024-04-18 to 2026-12-03; 949 rows | 7.52 (n 360) / 5.55 (n 332) | None found | no |
| GMX GLV vaults | GMX v2, Arbitrum | Multi-market vault that moves liquidity across GM markets | GLV token, a basket of GM markets | Same redemption limits as GM (GMX docs) | As above | No DefiLlama row found with symbol GLV | none | none | none found | no |
| Gains gUSDC | gTrade (Gains Network), Arbitrum | Counterparty vault; trader losses go to the vault, trader wins are paid out of it (Gains docs) | USDC only | Withdrawal request system: "a staker may withdraw either 1, 2, or 3 epochs after making a request" (Gains docs, secondary read). Deposit caps and minimums not stated in the pages read | Not found in Gains docs. Gains terms page returned 404 (not fetched) | 2.44 M | `c48595c8-49bc-4853-80e4-f18c470bbfc3`; 2024-05-28 to 2026-12-03; 911 rows | 11.21 (n 362) / 10.38 (n 331) | None for gTrade found. A January 2024 exploit hit Gamma Strategies' gDAI vaults, a different product, not gTrade (secondary) | no |
| Gains gUSDC (Base) | gTrade, Base | Same as above | USDC only | Same as above | Same as above | 0.59 M | `d511efb8-f61b-43ce-bb1e-dffc6a57727f`; 2024-10-24 to 2026-12-03; 762 rows | 11.29 (n 362) / 6.62 (n 331) | None found | no |
| Gains gDAI, gETH | gTrade, Arbitrum | Same as above | gDAI (DAI) or gETH (ETH); no DefiLlama rows fetched | Gains docs describe a discount-for-lock option of 7d to 365d on gDAI (`staker-functions.md`) | Same as above | not fetched | not fetched | not fetched | none found | no |
| Avantis USDC vault | Avantis, Base; DefiLlama lists it under project `veranta` | Counterparty vault (secondary: Avantis's vault is the house for its perps) | USDC only | Not read (avantis.trade host did not resolve from this session) | Not read | 9.31 M (on 2026-12-03); 99.4 M on the first 2026 point | `ae3397ed-1f0f-4aa4-ab62-44413ea8cd9e`; 2024-03-05 to 2026-12-03; 1002 rows | 8.35 (n 363) / 13.13 (n 337); 2026 daily range 0 to 36.0 | None found in this scout. Its 2026 TVL fell about 90% (see Risks) | no |
| Avon megavault USDM | Avon, MegaETH | Counterparty vault (secondary) | USDM | Not read | Not read | 10 k | `09b78979-e88a-4750-bf24-12c4283ca328`; 2026-02-12 to 2026-12-03; 295 rows | 0 in every 2026 row | none | no |
| Ostium OLP | Ostium, Arbitrum | Counterparty market-making vault (its docs: OLP earns 30% of opening fees, and trader PnL moves its price) | USDC; converts to OLP at the next daily settlement | Withdrawals burn OLP for USDC after 24-48 hours (secondary: docs via search) | Not found. `ostium.io/terms` redirects to `www.ostium.com/terms`, which returned 404 | Not on DefiLlama's pools list. Secondary: about $0.8 M to $9 M after the exploit (sources conflict) | none; not on the pools endpoint | not computable | **2026-07-15: trading halted after an oracle exploit, $18 M to $23.7 M USDC drained** (secondary: cryptobriefing, The Block; attribution to a compromised oracle signer key by Blockaid, secondary). Ostium's own X post (secondary quote): "We have paused all trading. The team is investigating." No primary post-mortem found | no |
| Synthetix / Kwenta | Synthetix v3 perps on Base, then Ethereum mainnet | Counterparty pool (Synthetix pool) | sUSD or SNX stakers | Not read | Not read | no DefiLlama row found | none | none | none found | no |
| Vela | Vela Exchange, Arbitrum | Oracle-priced pool (VLP) per CoinClear review; described as an on-chain order book by Bybit (secondary; the two conflict) | USDC into VLP | Not read | Not read | Conflicting: a DefiLlama page shows $0 for late Sep to Oct 2026; another snapshot shows $8.75 M (undated) | none found | none | none found | no |

**Share-price series.** No DefiLlama chart returns a `pricePerShare` for these pools in the fields used here, so every return in this table is DefiLlama's `apyBase`, not an on-chain share price. Share-price history needs the protocols' own contracts, which were not read.

## What the French depositor can hold now, by family
- **GMX GM (Arbitrum):** the three pools above, with TVL between $10 M and $39 M. A depositor in a GM ETH-USDC or WBTC.B-USDC pool holds the volatile leg and must hedge it, as R449 does. The USDC-only and stable-only GM pools (e.g. the USDG-USDG pools in `rows.txt`) were not checked and are not counted as candidates here.
- **gTrade gUSDC:** USDC only and clear mechanics, but TVL is $2.4 M on Arbitrum and $0.6 M on Base, below the $10 M threshold.
- **Avantis USDC (Base):** USDC only, with 2025 and 2026 means of 8.4 and 13.1%, but TVL fell from $99 M to $9 M in 2026. Its terms were not read.
- **Ostium OLP:** paused since 2026-07-15 after the exploit. Not a current candidate.

## Top 3 USDC-only house vaults (candidates, not recommendations)
1. **Gains gUSDC (Arbitrum)**: USDC only, a withdrawal-epoch system (secondary read of Gains docs), 2025 mean 11.2% and 2026 mean 10.4% (apyBase, DefiLlama). Weakness: TVL $2.4 M and no terms read.
2. **Avantis USDC (Base)**: USDC only, 2025 mean 8.4% and 2026 mean 13.1% (apyBase). Weakness: TVL down about 90% in 2026 and terms not read.
3. **Gains gUSDC (Base)**: USDC only, 2025 mean 11.3% and 2026 mean 6.6%. Weakness: TVL $0.6 M.

GMX GM ETH-USDC and WBTC.B-USDC have far larger TVL (about $29 M and $38 M) and the best history in this table, but both carry the volatile leg and fall outside a USDC-only basket.

## Two biggest risks
1. **Oracle and pool-drain exploits.** Ostium lost $18 M to $23.7 M on 2026-07-15 through an oracle signer key (secondary). GMX v1's GLP pool lost about $40 M to $42 M on 2025-07-09 (third-party reports; GMX stated V2 and the GMX token were unaffected; primary post-mortem not found). A counterparty vault's loss is fast and rarely recovered.
2. **Decay and flight.** DefiLlama shows apyBase falling year over year for the GMX GM pools (ETH-USDC 18.6% in 2025 to 9.2% in 2026; WBTC.B-USDC 15.9% to 7.4%). Avantis's TVL fell from $99 M to $9 M in 2026. A high 2025 average is not a current rate, and a shrinking pool holds more of each withdrawal.

## Not checked, and why
- **France access (all vaults):** not read from a primary terms page. GMX's terms page was read only through a summary tool, which named no restricted country; that is not a verbatim quote. The Gains terms page returned 404; `www.ostium.com/terms` returned 404; `avantis.trade` did not resolve from this session. The owner checks jurisdiction, not this scout.
- **Lockups and deposit caps:** only Gains (docs, secondary read) and Ostium (secondary) were read. GMX's pages named no deposit cap.
- **Loss events:** Gains' gTrade vaults show none. Avantis and Vela show none in this scout, but a search snippet is thin evidence.
- **Ostium's primary statement:** the only Ostium words are a secondary quote of its X post. Its docs say they are "deprecated and may be outdated."
- **DefiLlama mapping:** the Avantis pool is listed under project `veranta`, identified as Avantis by a search snippet (secondary). The GM ETH-USDC mapping to R449's coin is inferred from the underlying tokens, not verified.
- **GLV:** no DefiLlama row was found under the symbol GLV or in the gmx-evm list; the GMX docs name GLV pools.
- **Synthetix and Vela:** no DefiLlama rows, and the 2026 status of both is conflicting or unread.
- **Rows:** a DefiLlama chart can skip days (e.g. 1139 rows for 1151 calendar days in the GM ETH-USDC chart). No gap was imputed.
- **Numbers not computed:** no share-price return, no on-chain TVL, no net-of-hedge yield. None is estimated here.
