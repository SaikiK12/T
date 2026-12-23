# FINDINGS: x_yieldtri_v1 (R884). Hedged staking beat the Livret A after tax over 2023-06..2026-09 (T1 PASS, gate 0), but only through 2023-2024 funding: in 2026 it earned less than the Livret A

**Verdicts (frozen rule, `PREREG.md`):** T1 **PASS** (gate 0, seen data); T2 **PASS**; T3 **NULL**; T4 descriptive.
A gate-0 pass on seen history is not a money decision (`docs/GATES.md`).

- **Registry:** R884, 100 trials (every cell the run computed; `results/summary.json` "trials"); program trials
  after R884: 9,786,921 (`lab.registry.program_trials('registry/rounds.csv')`). Forecasts F366-F368 resolved by
  F369-F371 (1, 1, 0). Methods M1195-M1199.
- **Reproduce:** PREREG sha256 `5e446564…` frozen in commit 24b40c1c8 before any outcome. `OMP_NUM_THREADS=1 python
  scripts/run_x_yieldtri.py run` (one start, 23.5 s, 2026-12-23 ~10:22 UTC); its sha256, `lab/yieldtri.py`'s and the
  data manifest's are in `results/summary.json`. Post hoc: `scripts/x_yieldtri_posthoc.py` -> `results/posthoc.json`
  (decides nothing). Tests: `tests/test_x_yieldtri.py` (8 known-answer tests).
- **Data:** `data/yield_tri_20261223` (`docs/provenance/yield_tri_20261223.json`); funding and bars filtered
  `< 2026-10-01` in pyarrow. Sample 2023-06-20..2026-09-29: 1,198 ETH days, 1,192 SOL days, 40 months.

## T1: S1 net, bp/day of capital (L 2, hazards charged; hurdle H = 0.679 = Livret A 1.70% / (1 - 31.4%))
| Book | 1x costs | 2x | 3x | t (net - H) at 2x | 2025-01..2026-09 at 2x | 3x |
|---|---|---|---|---|---|---|
| **ETH-SOL (decides)** | 3.22 | **2.89** (SE 0.55) | 2.68 | **3.99** | **1.14** (SE 0.28, t vs H 1.65) | 0.91 |
| ETH (wstETH) | 3.26 | 2.73 (SE 0.45) | 2.58 | | 1.27 | |
| SOL (jitoSOL) | 3.12 | 2.97 (SE 0.70) | 2.71 | | 0.91 | |

- All four conditions hold: (i) t 3.99 >= 1.96, (ii) ETH 2.73 and SOL 2.97 > 0.679, (iii) 1.14 > 0.679, (iv) 2.68 > 0.679.
- After the flat tax at 2x: 1.98 bp/day = **7.2%/yr vs the Livret A 1.70%** (2023-06..2026-09); 2.9%/yr over
  2025-01..2026-09. Against the T-bill (USD, pre-tax 1.13): t 3.18.
- Against CARRY_KHL (6.65 in sample, 3.46 forward; `research/allocator/population.csv:2`): S1 is lower at every cost level.
- **Post hoc, by year (book, 2x):** 2023 (from June) 3.58, 2024 5.56, 2025 1.65, **2026-01..09 0.48** (SE 0.26; t vs H
  -0.79; 1.2%/yr after tax, below the Livret A). Quarters 2025Q4 -0.09 and 2026Q1 -0.11; 2026Q3 1.33. A log-linear fit
  on the positive quarters gives a 14.9-month half-life (biased long: the two negative quarters are left out).
- **Components (2x, full sample, bp/day of capital):** ETH staking +0.58, basis +0.03, funding +2.92, switch and
  rebalance costs -0.32, round trip -0.09, hazards -0.39. SOL staking +1.36, funding +2.74, liquidation -0.15, costs
  -0.46, round trip -0.10, hazards -0.39. Funding is 83% of the gross on ETH and 67% on SOL.
- **Staking-only floor (post hoc, funding set to 0):** ETH -0.19 bp/day (t -1.71), SOL +0.23 (t 0.99). Without
  funding, the hedged ETH staker loses money after hazards and costs.
- Leverage (wstETH, 2x): L 1 2.00, L 2 2.73, L 3 1.88 (2 liquidations); jitoSOL L 1 2.16, L 2 2.97 (1), L 3 2.79 (2).
  Other LSTs at L 2, 2x: weETH 2.37 (from 2024-01), rETH 2.64, cbETH 2.67, jupSOL 2.17 (from 2024-05), mSOL 2.96
  (`results/cells.csv`). Route B, with Kraken Pro spot at 0.40% taker for the long leg: ETH 2.29, SOL 2.29.

## T2: the staking increment (S1 minus the unstaked carry on S1's venue path)
- Book +0.83 bp/day of capital (SE 0.11, **t 7.62**, Holm first, needs 2.2414): **PASS**. ETH +0.41 (t 5.73), SOL +1.18
  (t 6.60). The unstaked carry alone: ETH 2.33 (t 5.21), SOL 1.79 (t 2.72).
- Pass-through (descriptive): the ETH-minus-BTC funding gap on Hyperliquid is -0.03 bp/day of notional (t -0.14), and
  SOL-minus-BTC is -0.31 (t -0.61), against staking legs of 0.82 and 2.03. **pi = 0.96 (ETH) and 0.85 (SOL)**: the
  yield is passed through; hedging demand has not pushed ETH or SOL funding measurably below BTC's.

## T3: dynamic short venue vs a fixed Hyperliquid short
- Book +0.21 bp/day (SE 0.20, t 1.06): **NULL**. ETH +0.27 (t 1.20; 18 switches; Hyperliquid 44% of days, Lighter
  31%, dYdX 25%), SOL +0.16 (t 0.70; 16 switches; Hyperliquid 65%, dYdX 22%, Lighter 9%, Kraken 4%). The fixed
  Hyperliquid book makes 2.68 (t 4.95).

## T4: S2, weETH posted on Lighter (LTV 70%), ETH short on Lighter (descriptive: MDE80 1.20 > 1.0)
- 2025-01-18..2026-09-29 (620 days): **1.52 bp/day of capital at 2x** (SE 0.43; 1x 1.58, 3x 1.45); gross 2.57 (weETH
  drift 0.72, Lighter funding 1.86); hazards 0.93 (Lighter's DEX class on all the capital 0.69, LST 0.24); 0
  liquidations (a rally of 212% would liquidate). Over the same window S1 ETH makes 1.27: posting the LST as collateral
  saves the idle USDC margin, which outweighs having all the capital on one venue.

## Profile (2x; 20,000 draws of 12 iid months)
| Structure | Months | Month skew | Worst month (bp of capital) | 1-in-20 year after tax | P(beat Livret A) |
|---|---|---|---|---|---|
| S1 ETH-SOL book | 40 | +1.31 | -55.6 (2025-11) | +3.3% | 99.5% |
| S1 book, 2025-01.. only (post hoc) | 21 | -0.36 | -55.6 | +1.3% | 89.5% |
| S1 book, 2026 only (post hoc) | 9 | -0.52 | -31.2 (2026-02) | +0.3% | 16.4% |
| S1 fixed Hyperliquid | 40 | +0.96 | -132.6 (2025-04) | +2.8% | 98.6% |
| S2 weETH on Lighter | 21 | -0.04 | -74.4 (2025-04) | +1.4% | 92.0% |
| S3 dynamic over all venues (paper) | 47 | -5.45 | -1,623.7 (2022-11) | -10.4% | 77.0% |

- iid month draws ignore the decay, so the full-sample rows overstate the future.
- **Depeg episodes** (LST/underlying more than 0.5% below its trailing 30-day maximum, `summary.json`): inside the
  sample, jitoSOL -8.4% on 2025-01-20 (one day, with mSOL -5.9% and jupSOL -7.9% from 01-03 to 01-23), weETH -2.0%
  (2025-02-05), -1.6% (2024-01/02) and -1.4% (2026-07/08). Before it: wstETH -12.8% (2022-05), rETH -11.4%
  (2022-01), cbETH -7.2% (2022-08/09). mSOL -97.9% in 2021-08..11 is a coingecko artifact, outside every book.
- **The worst event is a funding crash, not a depeg.** In S3 (paper), the SOL book lost 3,202 bp in 2022-11 (FTX):
  -2,468 from funding (the shorts on Gate, Binance and Deribit paid) and -665 from basis
  (`results/posthoc.json` P7). The owner venues' sample starts in 2023-06 and holds no such month.

## Checks and second sources
- Prices: coingecko vs Binance spot 00:00 UTC open, median |log diff| 7.4 bp (ETH) and 9.9 bp (SOL), p95 49 / 62 bp.
  Coingecko stamps sit near midnight on either side, so it sets only the LST/underlying ratio; the spot leg uses
  Binance's 00:00 bars (decided before the freeze).
- Staking yield, realised ratio drift vs DefiLlama `apyBase` on the same days (%/yr): wstETH 3.01 / 2.98, weETH 2.62 /
  2.58, rETH 2.60 / 2.68, cbETH 2.83 / 2.77, jitoSOL 6.04 / 6.24, jupSOL 6.80 / 6.94, mSOL 6.45 / 6.77 (`posthoc.json`
  P5; SOL pools have DefiLlama history only from 2025-02/03).
- **Hyperliquid below-floor share (the brief's "test it"):** hours with funding below 0.01%/8h, all 233 coins: 2023
  41.4%, **2024 17.3%, 2025 41.4%, 2026 46.6%**; ATLAS-E's 17/41/47% is confirmed. ETH 12.7/34.7/49.1%, SOL
  10.6/40.1/64.9% (2024/25/26). Lighter (floor published as 0.0012%/h): 32.6% (2025), 44.5% (2026). The floor that
  paid 2023-2024's shorts binds less every year.

## Not checked
- dYdX's taker fee (0.05%) was not verified this run (docs.dydx.xyz/concepts/trading/fees and
  docs.dydx.exchange/concepts-trading/fees answered HTTP 404 at 10:29 UTC). Kraken Pro spot 0.40% is the lab's figure
  (`docs/reviews/mechanism_map.md:11`): www.kraken.com/features/fee-schedule redirects to /app/fees (200, sha256
  d0344ec6... at 10:29:02Z and 9de18e52... a minute later, a dynamic page), which gives only the app's 0.25% and says
  "Kraken Pro fees are priced separately"; the Pro tiers were not read. Route B is a sensitivity, so no verdict
  depends on it. The 1 bp half-spread on ETH/SOL perps and the 8 bp DEX cost are assumptions (2x and 3x cover them).
- The USDC margin is assumed to earn nothing. Hyperliquid's idle-USDC lending (2.7%, accounts above $10k) is not
  counted.
- Coingecko daily points are near midnight, not exact. LST withdrawal queues and the depth of DEX exits in a stress are
  not modelled; the hazard rates are class averages from `docs/reviews/venue_hazard_c3_20261223.md`.
- The French tax treatment of staking accrual and of perp funding is an open question
  (`docs/reviews/yield_triangle_20261223.md`).
