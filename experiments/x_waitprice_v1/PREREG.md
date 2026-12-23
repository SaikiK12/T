# PREREG: x_waitprice_v1, what does the market pay a patient holder for a day of waiting on a redeemable asset?

Freeze with `lab.prereg.freeze()` before running anything. After that this file is never edited.

- **Registry id:** R885
- **Owner (single writer):** Kiro unit WAITPRICE, branch `kiro/w10-waitprice`
- **Date registered (UTC):** 2026-12-23

Rounds: R885 T1 (stETH price of waiting, M1241), R886 T2 (money test, M1241), R887 T3 (pooled term structure, M1243),
R888 T4 (sUSDe cooldown change, M1243), R889 points-season ends (M1213, description). New method rows M1218-M1220.
Gate-0 on seen data only: every price, rate, queue, funding and gas row is before 2026-10-01. R555's reserved
BNSOL/SOL series is not read. No discount statistic was computed before this file was frozen: the power step
(`power.json`, sha256 327a500240f5560a605d81251ce099d817bc31e4a6f8c699cb764cf564799cc0) read only the queue.

## Question
An asset redeemable at a known value V after a wait W trades at a discount d when holders who cannot wait sell on a
DEX. In equilibrium d ≈ W × r_req + hazard. (T1) Does the stETH discount rise with Lido's predicted wait, and by how many
bp per day of wait? (T2) Did a frozen buy-redeem-hedge rule beat the Livret A after tax? (T3) Across stETH, wstETH,
weETH, rsETH, ezETH and sUSDe, what is the pooled slope and which asset sits above the line? (T4) Did sUSDe's discount
fall when its cooldown went from 7 days to a dynamic 1-7 days on 2026-03-13?

## Universe (fixed)
- Verdict assets: stETH, wstETH (Lido withdrawal queue), weETH (ether.fi), rsETH (Kelp), ezETH (Renzo), sUSDe (Ethena).
- Descriptive only: USDf (Falcon, 7-day cooldown, KYC; d = 1 − P), USDe peg (T4 control). kHYPE, mSOL and jitoSOL are
  out: no historical exchange-rate source was verified in this session. wBETH and BNSOL are reference only and not read.

## Data (`data/wait_price_20261223`, manifest sha256 ae143c0310a3a3083fed981e326924f9230e5f7c847b3bc3a4e3d617e030d665)
- Prices: DefiLlama coins daily (coingecko ids), `data/yield_tri_20261223/prices.parquet` (manifest b0629090…) for ETH,
  stETH, wstETH, weETH; `prices.csv` for sUSDe, USDe, USDC, rsETH, ezETH, HYPE, kHYPE, USDf. Date = UTC date of
  DefiLlama's stamp, same rule for both files.
- Exchange rates (on-chain, `eth_call` on https://cloudflare-eth.com at the block interpolated to 00:00 UTC, every 3rd
  day, linearly interpolated over at most 4 missing days): wstETH `stEthPerToken()`, weETH `getRate()`, sUSDe
  `convertToAssets(1e18)`, rsETH Kelp LRTOracle `rsETHPrice()`, ezETH Renzo rate provider `getRate()`. Second source:
  the on-chain wstETH and weETH rate growth 2024-07-01..2026-09-29 against DefiLlama `apyBase` integrated (yield_tri
  yields); reported in the results.
- Executable buy price: Curve stETH pools (0xDC24…7022 and stETH-ng 0x21E2…843a) `get_dy(0, 1, 1e18)`, stETH received
  for 1 ETH, pool fee included; the better of the two each day. It is also the second source for the coingecko stETH
  discount (correlation and median absolute difference reported).
- Queue: validatorqueue `historical_data.json` (sha256 7899bece…eda9, 1,218 rows 2023-05-21..2026-09-30 kept).
- Funding: Hyperliquid ETH (`panel_funding_hourly.parquet`, venue hyperliquid, symbol ETH, pyarrow filter hour <
  2026-10-01), received by the short. Gas: `data/gas_costs/gas.csv` ethereum `median_usd`, rows < 2026-10-01.
- Docs (sha256 in `fetch_log.json`): Lido help "1-5 days under normal circumstances"; Renzo: 7 days with buffer,
  10-15 days without, EigenLayer minimum delay 14 days; Falcon redemptions 7-day cooldown; Ethena docs page 404 (the
  2026-03-13 change is CHANGELOG row C16, sha256 cde4dda3…). Kelp docs 404; ether.fi FAQ fetched, no wait stated.

## Definitions (frozen)
- d (bp) = 1e4 × (1 − P_token / (rate × P_underlying)); stETH rate 1; sUSDe underlying = USDe market price.
- Lido predicted wait W = max(exit_wait, 2) + 1 days (`lab/waitprice.py:predicted_wait_days`, floor 2, lag 1).
- LRT stated wait 7 days (all dates); sUSDe 7 days before 2026-03-13 (excluded from T3 after it).
- Episode: days with exit_wait ≥ 5, joined when gaps ≤ 14 days (4 seen: 2024-01-05; 2025-07-20..12-30; 2026-04-25..05-06;
  2026-06-20..21).

## Tests and decision rules
- **T1 (R885, decides).** OLS d_stETH(coingecko) on W, daily 2023-05-21..2026-09-30, Newey-West 30 lags. PASS if the slope
  t ≥ 1.96, FAIL if ≤ −1.96, else NULL. Reported: slope (bp per day of wait), its annual rate (slope × 365 / 100 %),
  the same fit on the Curve buy-quote discount and the wstETH-implied discount (robustness), mean d by exit-wait bin.
  Power: MDE80 0.36 bp per wait-day (σ 10 bp, residual AR(1) 0.9) to 1.26 (σ 20, 0.97); expected 1.37 at 5%/yr.
- **T2 (R886, descriptive: 4 episode clusters, MDE80 2.8 bp/capital-day).** Each day t, capture c = 1e4 × (q_buy − 1)
  from the Curve quote. Enter when `entry_signal`: c / W > hurdle × k + cost / W − f̄ + h, with hurdle 0.679 bp/day of
  capital (Livret A 1.70% tax-free over (1 − 0.314)), k = 1.5 (token + perp margin at L 2), cost = 2 × 5.5 bp perp + 1 bp
  DEX slippage + gas (10 × median L1 tx in USD over a 10,000 USD ticket), f̄ the trailing 7-day mean Hyperliquid funding
  (lagged one day), h = 0.593 bp/day of notional (Hyperliquid 5.33%/yr × 0.4875 on the margin half + LST class C3
  0.86%/yr on the token; venue_hazard_c3_20261223.md:70,:113, run_x_yieldtri.py:58). Trade: request at t, claim after W
  (and W + 5 days for the sweep), short ETH perp for the wait, realised funding. Net and net per capital-day at 1x/2x/3x
  costs, per episode; plus a sequential one-ticket book (capital locked for ceil(W) days, Livret A while idle) after the
  31.4% tax vs the Livret A. No PASS/FAIL is read from T2.
- **T3 (R887, decides).** Pooled OLS d_{a,t} = α + β W_{a,t} over the six verdict assets, Driscoll-Kraay errors (scores
  summed by calendar day, Newey-West 30 lags). PASS if β t ≥ 1.96, FAIL if ≤ −1.96, else NULL. Asset residual (credit
  residual) = mean residual by asset with Newey-West 30-lag SE; "above the line" when its t ≥ 1.96. Power: MDE80 0.64 bp
  per wait-day (σ 15 bp, AR(1) 0.9).
- **T4 (R888, weak: MDE80 18.2 bp against an expected −8 bp).** DiD of the sUSDe discount minus the USDe peg discount
  (1 − P_USDe/P_USDC), 90 days before and after 2026-03-13; inference by Newey-West (30 lags) on the daily difference
  regressed on a post dummy. PASS if t ≤ −1.96, REVERSED if t ≥ 1.96, else NULL.
- **M1213 (R889, description only).** Mean discount 14 days before vs days 0-14 after: ezETH 2024-04-24 (REZ airdrop),
  weETH 2024-03-18 (ETHFI TGE, season 1 end), weETH 2024-06-30 (season 2 end). Three events < the ten the method needs.
- Trials: T1 3 fits, T2 2 waits × 3 cost levels, T3 1 fit + 6 residuals, T4 1, M1213 3: 22 trials. Read against
  `registry.program_trials()`.
- Costs at 1x/2x/3x (T2). Cash comparisons: T-bill 1.13 bp/day; the stake bar 1.52 bp/day; Livret A 0.466 bp/day after tax.

## Run
- `scripts/run_x_waitprice.py run` verifies this file's sha256 first, refuses a second read (`results/.read_started`),
  and records its own sha256, `lab/waitprice.py`'s and the data manifests' in `results/summary.json`.
- Known limits, stated before the read: coingecko stamps are near midnight and not synchronised across coins; the
  realised Lido wait is not observed (W is a model; W + 5 is the sensitivity); perp-spot basis at entry and exit is not
  modelled; LRT waits are stated, not measured; DEX depth beyond the 1-ETH quote is not measured.
