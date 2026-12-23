# PREREG: x_feestake_v1, does staking a fee-yield token (DYDX, GMX) hedged by a Hyperliquid perp short beat the Livret A after tax, and does less fee yield than issuance pass into HL funding?

Freeze with `lab.prereg.freeze()` before running anything. After that this file is never edited.

- **Registry id:** R867
- **Owner (single writer):** Kiro unit FEESTAKE, branch `kiro/w12-feestake`
- **Date registered (UTC):** 2026-12-23

One registry row (R867) for the lane; T1 and T2 are labels inside it ("T1, label R867-T1"; "T2, label R867-T2").
Method rows: M1265 (K27, T1) and M1264 (K28, T2) are updated; new rows M1269 (T1 fee book DYDX + GMX with yield
bounds), M1270 (stkAAVE hedged: the brief's AAVE instance, emission-funded), M1271 (the yield split itself: dated
fee and issuance yields per token from DefiLlama holders revenue, staking TVL and on-chain emission). Forecasts F494
(T1) and F495 (T2) are written before the run; F496 and F497 resolve them. Gate 0 on seen data only: every funding and
bar row is before 2026-10-01 (pyarrow filters at read time); DefiLlama charts were cut to points before 2026-10-01 in
memory before writing; stkAAVE was read at blocks before 2026-10-01. No reserved sample is read.

## Question
H-FEE (MENDELEEV2 K27/K28, `docs/reviews/edge_table_round2_20261223.md`): fee yield is a cash transfer from a venue's
traders, issuance is a dilution transfer that holders hedge by shorting perps. If fee-yield holders hedge less, less
of the fee yield passes into HL funding and a hedged fee-staking book keeps more of it. T1 asks whether such a book
clears the after-tax Livret A hurdle H = 0.679 bp/day of capital; T2 asks whether HL funding falls less per bp/day of
fee yield than per bp/day of issuance yield.

## Instances (fixed here from documented reward sources; no outcome was looked at)
| Token | Stake | Staker reward source (document, sha256 prefix) | Class | HL perp | Exit wait |
|---|---|---|---|---|---|
| DYDX | dYdX chain native staking | docs.dydx.xyz staking-rewards (418cd5b2): "The sources of staking rewards are trading fees and gas fees collected by the protocol ... trading fees (USDC)"; live revshare config (dydx_chain_live.json f6ce2ddf): 75% of net fees to one address (the buyback, per DefiLlama's methodology), 5% + 5% to two others, community_tax 0 | fee (USDC) | from 2023-05 | 21 d (unbonding_time 1,814,400 s, live params) |
| GMX | GMX staked on Arbitrum/Avalanche | docs.gmx.io rewards (c16267c6) and gmx-token (43c2984e): "Staking GMX earns you a share of protocol fee buybacks. 27% of protocol fees are used to buy back GMX"; DefiLlama GMX V1: "30% of all collected fees goes to GMX stakers"; DefiLlama GMX EVM (V2): "The bought-back GMX is held by the GMX treasury while its distribution to stakers is suspended" | fee (ETH/AVAX V1; bought-back GMX V2) | from 2023-05 | 180 d (docs: "Since October 28, 2026, unstaking ... wait 180 days"); 0 d before that date |
| AAVE | stkAAVE (Safety Module) | DefiLlama Aave: "No revenue shared to AAVE holders" (buybacks since 2025-04-09 go to the treasury); stkAAVE `assets(stkAAVE).emissionPerSecond` and `totalSupply()` by eth_call (stkaave_onchain.csv 17bc7cd2); Umbrella docs (ac63f7dc): "20-day cooldown period and 2-day withdrawal window, consistent with the previous Safety Module" | issuance (emission from the ecosystem reserve) | from 2023-07 | 20 d |
| HYPE (T2 only) | native staking | HL staking docs (STAKEALTS static_facts f756fdaa): "Staking rewards come from the future emissions reserve", ~2.37%/yr at 400M staked | issuance (the brief called it fee-funded; the docs say emissions) | from 2024-12 | 7 d |

- JUP is excluded: DefiLlama's Jupiter listing has no staking TVL series, its holders revenue is JUP bought into the
  Litterbox wallet (not paid to stakers), and the ASR pages did not resolve (support page generic, station.jup.ag 404).
- No other token was added: a documented fee share paid to stakers with an HL perp before 2026-10-01 needs a dated
  staked-amount series too, and none was fetched within the time limit (named in "Not done").
- The T1 decisive book is the two fee tokens DYDX + GMX. AAVE (the brief's third instance) is a variant row "all3".

## Yields (coin-month, bp/day of the staked value; `lab/yieldtri.py` FEESTAKE functions; `yields_coin_month.csv`)
- DYDX fee: month-mean DefiLlama `dydx-v4` dailyHoldersRevenue (staking rewards + buyback) / (bonded DYDX 319.38M,
  live 2026-12-23, applied to every month x the month-mean HL DYDX close). **Upper bound** = all holders revenue;
  **lower bound** = x 15/90 (stakers' 15% of net fees against the buyback's 75% in the live revshare config, applied
  to every month although the buyback share was lower before its last change). No issuance.
- GMX fee: month-mean holders revenue / month-mean DefiLlama GMX staking TVL (Arbitrum + Avalanche staking, USD).
  **Lower bound** = GMX V1 holders revenue only (30% of V1 fees to stakers); **upper bound** = V1 + V2 holders
  revenue (the 27% buyback counted as paid to stakers although DefiLlama says its distribution is suspended).
  esGMX emissions are set to 0 (non-transferable; not held as a series).
- AAVE: fee 0; issuance = emissionPerSecond x 86,400 / stkAAVE totalSupply (the month's eth_call sample; a month
  without a sample carries the previous one).
- HYPE: issuance 2.37%/yr = 0.649 bp/day every month (docs anchor, as R873).
- Kraken-staked alts (T2 contrast, M1264): issuance = Kraken's posted best rate (STAKEALTS `staking_table()`,
  2025-10..2026-09; BTC, ETH, SOL and the lane instances excluded), fee 0.
- Input means (N side, power.json `inputs_only`): DYDX fee 0.287 (low) to 1.723 (up); GMX fee 0.947 to 5.842;
  AAVE issuance 0.982; HYPE 0.649 bp/day. 21 months each (2025-01..2026-09).

## Data
- Funding: `data/allvenue_funding/panel_funding_hourly.parquet`, venue `hyperliquid`, main-dex symbols (no ":"),
  hour >= 2025-01-01 and < 2026-10-01 in pyarrow; day's funding to the short = 24 x mean hourly rate x 1e4 (>= 20
  hours). All three book coins are guard `pass` (power.json).
- Bars: `panel_bars_daily.parquet`, Hyperliquid perps and `kraken_spot`, day < 2026-10-01 in pyarrow.
- `data/fee_stake_20261223` (this lane; `scripts/feestake_fetch.py`; fetch_log.jsonl has URL, UTC, status and sha256
  of every raw body): defillama_fees.csv (7f4b9d03), defillama_staking_tvl.csv (4aa8b91b), stkaave_onchain.csv
  (17bc7cd2), defillama_fees_methodology.json (26feee7d), dydx_chain_live.json (f6ce2ddf), docs/*.html.
- Gas: `data/gas_costs/gas.csv` (ba1504ef; growthepie daily median tx cost USD; ethereum for AAVE, arbitrum for GMX
  and, as a proxy, for the dYdX chain). Transfers: `research/allocator/transfer_costs.json` (732190bc).
- Second source (power.json, no outcome): HL perp vs Kraken spot daily open-to-close moves on the 1,914 book
  coin-days differ by a median 22.2 bp (p95 151.6); GMX's 2025-08-09 squeeze (+104.6% HL high, +98.5% Kraken,
  +211% Binance spot) is on all three venues, so it is a real event and stays in.

## Book and money formulas (STAKEALTS `simulate()` from `scripts/run_x_stakealts.py` sha256 ffcd3c86, `lab/yieldtri.py`)
- Capital K = N (1 + 1/L); notional share n = 1/(1 + 1/L); day gross = n_t x (stake + spot - perp + funding).
- **Spot leg (decisive): the perp's own move** (basis telescoped out). The stake sits on-chain; Kraken is only the
  entry and exit venue and its fee is charged. Power shows Kraken daily bars add bar noise, not money: the 2026 book
  SE is 2.69 with the Kraken-spot leg and 0.29 with the perp's own move. The Kraken-spot-leg book is reported.
- Band rule and liquidation (R884/R872): mm = 1/(2 x HL maxLeverage) (DYDX 5, GMX 3, AAVE 10); reset when |x| >=
  0.4 x_liq; on a liquidation the spot stays unhedged from x_liq to the close and the margin is lost.
- Costs at 1x, bp of notional per side, x1/x2/x3 (**2x decides**): Kraken spot 40 (Tier 1 maker; 2x = taker), EUR ->
  USDC margin 20 on n/L, HL perp 7.6 (R510). REBALANCE band transfers at 10,000 EUR (`transfer_costs.json`). Gas: 2
  transactions per spell side + 1 claim a month at that day's chain median tx cost, x the cost multiple, as bp of the
  coin's capital (10,000 EUR x 1.17 USD/EUR / coins in the book).
- Unbonding: each spell exit charges the wait at the hurdle on n (`unbond_charge_cap`); a band reset loses the
  stake on the moved part for the wait. Decisive waits: DYDX 21, GMX 180 (the rule the owner faces), AAVE 20 days;
  variant: GMX 0 (the rule in force inside the window).
- Hazards, bp/day of capital: HL C3 (5.33%/yr x severity 0.4875) on the margin n/L; protocol hazard on the stake n
  = R884's LST hazard (12/72.78 x 0.032 + 0.0069 x 0.4875 per year). No slashing allowance on top (AAVE's Safety
  Module slashing design is named in "Not done").
- Hurdle H = 0.0170/365 x 1e4/(1 - 0.314) = 0.679 bp/day of capital; cash 1.13 bp/day (T-bill, USD).

## Power (run before this file was written: `scripts/run_x_stakealts.py`-based `scripts/run_x_feestake.py power`, `power.json`; dispersion only)
| Series (L 1, 2x, spot leg = perp move unless noted) | SE | n / clusters | MDE80 (bp/day) |
|---|---|---|---|
| T1 fee book DYDX + GMX, lower bound, 2025-01..2026-09 (decides) | 2.812 | 638 / 21 | **7.88** |
| T1 same, upper bound | 2.819 | 638 / 21 | 7.90 |
| T1 same, lower bound, 2026-01..09 | 0.294 | 273 / 9 | 0.82 |
| T1 same, upper bound, 2026 | 0.505 | 273 / 9 | 1.42 |
| T1 all3 (+ AAVE), lower bound | 1.871 | 638 / 21 | 5.24 |
| T1 fee book, Kraken-spot leg, lower bound | 2.774 | 638 / 21 | 7.77 |
| T1 fee book L 2, Kraken-spot leg, lower | 3.238 | 638 / 21 | 9.07 |
| T2 slope gap b_fee - b_iss, lower-bound fees, with Kraken alts (decides) | 1.078 | 251 coin-months / 21 | **3.02** |
| T2 same, upper-bound fees | 0.371 | 251 / 21 | 1.04 |
| T2 instances only (DYDX, GMX, AAVE, HYPE), lower | 1.296 | 84 / 21 | 3.63 |

- Component SEs of the decisive book (power.json): the liquidation leg 2.69 (GMX's 2025-08-09 squeeze), event costs
  0.69, funding 0.30, stake 0.19. The full-window test is dominated by one real squeeze.
- **Power reading, stated before the run.** MENDELEEV2 expected 1.0 bp/day (K27) and a slope gap of 0.7 (K28). T1's
  full-window MDE80 is 7.9 and T2's 3.0: neither can decide at the expected effect, so both are **descriptive**
  under UNIT_RULES section 4. The rules below still decide what they can: T1 can PASS only above about 6.2 bp/day
  and FAIL only if the upper-bound net is below about -4.8; T2 is SUPPORTED only for a gap above about 2.2. The 2026
  row (MDE80 0.82) is the only cell near the expected effect; it is reported with its t and does not decide alone.

## Tests and decision rules
- **T1 (label R867-T1; M1265, M1269; M1270 for the AAVE variant).** Book = equal-weight daily mean over DYDX and GMX
  on the days both (or either) are active; statistic = mean daily book net at L 1, 2x, 2025-01-01..2026-09-30,
  month-clustered CR1 (21 clusters, `lab.yieldtri.cluster_stats`).
  **PASS** iff, with lower-bound yields, (i) t(net - H) >= 1.96 at 2x, (ii) the 3x net > H and (iii) the
  2026-01..09 net at 2x > H. **FAIL** iff, with upper-bound yields, t(net - H) <= -1.96 at 2x. Else **NULL**.
  Reported: bounds low/up, L 1 and 2, 1x/2x/3x, fee book and all3, the Kraken-spot leg, the GMX window rule, each
  over the full window and 2026; per-coin rows; month profile (skew, worst month, 1-in-20 year after tax,
  P(beat the Livret A)). M1265's own line (2x net <= 0.679 or t < 1.96 falsifies) is recorded as a second reading.
- **T2 (label R867-T2; M1264, M1271).** Offset = coin-day HL funding minus the same-day median over HL main-dex coins
  that are not a lane instance, not HYPE and not Kraken-staked (that month from 2025-10; any snapshot month before);
  coin-month mean. Panel: DYDX, GMX, AAVE, HYPE 2025-01..2026-09 plus Kraken-staked alts 2025-10..2026-09. OLS
  offset = a + b_fee x fee + b_iss x iss, month-clustered CR1 (`lab.yieldtri.ols_cluster`, `slope_gap`).
  **SUPPORTED** iff, with lower-bound fees and the alts, b_iss < 0 and t(b_fee - b_iss) >= 2. Else **NULL**.
  Reported: upper-bound fees, instances only, coin-clustered SEs, coin means. M1264's own line (difference t < 2
  falsifies) is recorded as a second reading; at MDE80 3.0 it is not informative and is labelled so.
- Multiplicity: every cell is a trial (`results/summary.json` "trials"); read against `registry.program_trials()`.

## Run
- `OMP_NUM_THREADS=1 python scripts/run_x_feestake.py run` verifies this file's sha256 first, refuses a second read
  (`results/.read_started`), and records its own sha256, `lab/yieldtri.py`'s, STAKEALTS' runner's and the data files'.
- Post hoc checks, if any, go to `results/posthoc.json` and decide nothing.

## Not done (stated before the run)
- No dated staked-DYDX series (archive heights pruned on three public REST nodes; today's bonded amount is applied to
  every month) and no dated buyback-share history: the DYDX yield is a bound pair, not a point.
- GMX: the date on which V2 buyback distribution to stakers was suspended is not pinned; esGMX emissions are 0.
- No order-book depth or slippage on Kraken DYDX/GMX/AAVE beyond the fee rows; no Kraken withdrawal fees; the dYdX
  chain's gas is proxied by Arbitrum's median tx cost.
- AAVE Safety Module slashing (stkAAVE is first-loss capital) is not priced beyond the protocol hazard.
- Price risk during an unbonding wait after a liquidation is not modelled (the spot cannot be sold while unbonding).
- French tax: staking rewards paid in USDC (DYDX) or ETH/GMX (GMX) may be taxed on receipt as income (BNC) or only on
  conversion to euros under the 150 VH bis crypto regime; this lane applies the 31.4% flat tax to the net, which
  may be wrong in either direction (open question for the owner's accountant).
- JUP and any further fee-share token (SKY's USDS staking rewards, SUSHI's xSUSHI, ETHFI's sETHFI, JTO's vault) are
  candidates, not tested.
