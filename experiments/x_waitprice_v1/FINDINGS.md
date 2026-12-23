# FINDINGS: x_waitprice_v1 (R885-R889), the price of waiting on redeemable assets

PREREG sha256 0a5bcbc8… frozen in 4994e9043 after the queue-only power step and before any discount statistic. Single
read: `scripts/run_x_waitprice.py run` (`results/summary.json`, input sha256s inside). Post hoc, labelled:
`scripts/x_waitprice_posthoc.py` (`results/posthoc.json`). Seen data only (< 2026-10-01); R555's BNSOL/SOL not read.

## Verdicts
One registry row, R885 (verdict NULL, 22 trials); R886-R889 are the PREREG's labels for T2-T4 and M1213 inside it
(one row per lane folder, as `lab integrity` requires).

| Round | Test | Result | Verdict |
|---|---|---|---|
| R885 | T1 stETH discount on Lido's predicted wait (coingecko, NW 30) | +0.70 bp per wait-day, t 1.26, n 838 | NULL |
| R886 | T2 buy-redeem-hedge rule (descriptive) | 2x −1.72 bp/capital-day; book after tax 2x 0.04 vs Livret A 0.466 bp/day | NULL (below the Livret A at 2x) |
| R887 | T3 pooled term structure (Driscoll-Kraay) | +0.65 bp per wait-day, t 1.15; no asset residual t ≥ 1.96 | NULL |
| R888 | T4 sUSDe cooldown DiD | +0.6 bp, t 0.30 | NULL |
| R889 | M1213 season ends (3 events, description) | ezETH 2024-04-24: 56 → 307 bp | no test |

22 trials (PREREG). Program trials after this lane: `registry.program_trials()` = 9,786,998.

## T1: the market's price of a day of waiting
- The frozen primary series, coingecko stETH/ETH, is dominated by noise: daily sd 190 bp; 200 of 702 overlap days show
  |d| > 50 bp, against 1 day for the executable Curve quote; correlation with the Curve series 0.03; median absolute
  gap 7.3 bp. The two coins' stamps differ by minutes to hours, so ETH's own move enters the ratio. The power step had
  assumed σ 10-20 bp, so the test was under-powered in fact (lesson L1 below).
- Post hoc on the executable Curve buy quote (best of the two stETH pools, 1 ETH, pool fee included; sign fixed, see
  Bugs): slope +0.12 bp per wait-day (NW t 1.68, n 1,229), i.e. 0.44%/yr. Mean discount by exit wait: 3.1 bp with no
  queue (n 928), 4.5 bp at 0.5-5 days, 13.9 bp at 5-20 days (mean W 12.6), 5.4 bp at 20+ days (mean W 38.2). At the
  2025-09 peak the market paid about 0.14 bp per day of waiting, under the T-bill (1.13 bp/day) and under the Livret A
  hurdle (0.679 bp/day pre-tax).
- wstETH-implied discount (on-chain stEthPerToken): +0.32 bp per wait-day, t 0.49 (same coingecko noise).

## T2: being the patient counterparty (descriptive, 4 episode clusters)
- 210 signal days. Mean net per capital-day (k 1.5): 1x +1.28, 2x −1.72, 3x −4.72 bp (W); with W + 5 days for the
  sweep: +2.13, +0.89, −0.36.
- Decomposition (W): discount capture 1.07 bp/capital-day, funding received by the Hyperliquid short 3.60. Most of the
  gross is the funding carry that R601 and R884 already measure; the queue discount alone does not clear costs.
- By episode (W, 2x): 2023-12/2024-01 (14 trades, W 3.3 d) −5.08; 2025-07-17..12-23 (122 trades, W 25.8 d, capture
  11.0 bp) +0.89; 2026-04/05 (10 trades, capture 32.6 bp, W 5.6 d) +1.79; outside episodes (64 trades) −6.51.
- Sequential one-ticket book (capital locked ceil(W) days, Livret A when idle, 31.4% tax on gains): 48 trades, 292
  days deployed of 1,229; after tax 1x 0.53, 2x 0.04, 3x −0.45 bp/day vs the Livret A 0.466. Not above the Livret A at
  2x costs.

## T3: pooled term structure
- Slope +0.65 bp per wait-day (DK t 1.15; 4,401 asset-days over 1,095 days), intercept 7.7 bp.
- Credit residuals (bp, NW t): rsETH +20.5 (1.15), ezETH +6.5 (0.45), sUSDe +5.3 (1.42), weETH −7.1 (−0.74), wstETH
  −8.4 (−0.97), stETH −13.3 (−1.87). None above the line at 1.96.
- Descriptive: USDf mean 20.9 bp (Jun-Sep 2026 median 41.4); late 2026 rsETH and ezETH medians 26 and 24 bp (Jun-Sep),
  52 and 55 bp in the last seen week. With Renzo's stated 7-15 days and EigenLayer's 14-day minimum, d/W ≈ 3-8 bp/day:
  a forward radar item (M1220), not a verdict, because the series are coingecko ratios.

## T4: sUSDe cooldown change (weak test)
DiD +0.6 bp (NW t 0.30; 52 days before, 48 after). sUSDe discount 8.3 → 3.4 bp; the USDe/USDC peg control 9.3 → 3.7
bp: both fell together.

## M1213 (description)
ezETH 2024-04-24 (REZ airdrop, no withdrawals yet): 55.7 bp before, 306.8 bp mean over days 0-14, max 549 bp. weETH
2024-03-18 (ETHFI TGE): 41.6 → 32.8 (one 408 bp day, likely stamp noise). weETH 2024-06-30: 13.4 → −17.1.

## Data checks
- wstETH on-chain rate growth 2024-07-01..2026-09-29 +6.298% vs DefiLlama apyBase integrated +6.309% (−1.1 bp);
  weETH +6.028% vs +5.970% (+5.8 bp). Rates pass.
- Coingecko daily ratios fail as a bp-level discount measure (T1 above). Curve quotes are executable for 1 ETH; depth
  beyond that is not measured.

## Bugs (own code)
- `scripts/run_x_waitprice.py:236` stored the Curve discount as −1e4 (q − 1) instead of the PREREG's +1e4 (q − 1).
  T2 used the right capture; the T1 Curve fit (−0.12, t −1.68 in summary.json) and the second-source correlation
  (−0.026) had the wrong sign. Not edited after the read; corrected in `results/posthoc.json`. No verdict changes.

## Cost sensitivity
T2 at 1x/2x/3x above. Perp 5.5 bp per side, 1 bp DEX slippage, gas 10 × the median L1 transaction over a 10,000 USD
ticket; hazards 0.593 bp/day of notional.

## Lessons
- L1: never measure a bp-level discount as a ratio of two separately stamped daily aggregator prices; use an
  executable on-chain quote at one block (M1219).
- L2: a hedged LST trade's gross is mostly perp funding. Report the discount capture and the funding apart.

## Not checked
Realised Lido withdrawal times (W is a model); perp-spot basis at entry and exit; depth beyond 1 ETH; LRT and sUSDe
executable quotes; kHYPE, mSOL, jitoSOL (no historical rate source); Kelp and ether.fi stated waits (docs 404 or silent).
