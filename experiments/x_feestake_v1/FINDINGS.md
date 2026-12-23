# FINDINGS: x_feestake_v1 (R867), fee-yield staking hedged on Hyperliquid, and fee versus issuance pass-through

PREREG `PREREG.md` (sha256 6000022e) frozen at 5ece55760 after power and before any outcome statistic. Seen rows only
(HL funding and bars < 2026-10-01 in pyarrow; DefiLlama charts cut before writing; stkAAVE at blocks < 2026-10-01).
Review: `docs/reviews/fee_staking_20261223.md`. Numbers: `results/summary.json` (frozen read) and
`results/posthoc.json` (the PREREG's decisive cells, see the runner bug below).

## Verdicts
- **T1 (label R867-T1; M1265, M1269): NULL** under the frozen rule, with a negative point estimate. Fee book DYDX +
  GMX staked on-chain and hedged by HL perp shorts, L 1, 2x costs, 2025-01..2026-09, spot leg = the perp's own move
  (PREREG): lower-bound yields **-3.80 bp/day of capital** (month-clustered SE 2.81, t vs H 0.679 -1.59); upper bound
  -3.43 (t vs H -1.46, so the FAIL rule, t <= -1.96, is not met); 3x -4.09; 2026-01..09 +0.14 (SE 0.29) lower and
  +0.78 (SE 0.51) upper, against H 0.679. M1265's own line (2x net <= 0.679) is met: K27 as stated is falsified on
  the point estimate, not on the test.
- **T2 (label R867-T2; M1264, M1271): NULL.** Lower-bound fees with the Kraken alts: b_fee **-1.15** per bp/day
  (SE 0.05), b_iss **-0.93** (SE 0.14), gap b_fee - b_iss **-0.22** (SE 0.15, t -1.50): the fee slope is not closer
  to 0, it is slightly steeper. With upper-bound fees the gap is +0.56 (t 2.82). The sign of the gap depends on the
  unpinned staker share, and b_fee rests on two coins (DYDX offset +0.76, GMX -1.94 bp/day). M1264's falsifier
  (difference t < 2) is met under the decisive spec.

## Facts fixed by the documents (they matter more than the tests)
- **HYPE's staking rewards are issuance.** Hyperliquid's docs: "Staking rewards come from the future emissions
  reserve" (STAKEALTS static_facts f756fdaa). The brief and MENDELEEV2 called HYPE fee-funded; R873's pass is not a
  fee-yield effect.
- **Only DYDX and GMX pay stakers out of fees.** AAVE: "No revenue shared to AAVE holders" (DefiLlama; the 2025
  buybacks go to the treasury); stkAAVE pays emissions, 0.98 bp/day (3.6%/yr) over the window, falling from 385 to
  150 AAVE a day (`stkaave_onchain.csv`). JUP: its buybacks go to a locked wallet, not to stakers; no staking series.
- **dYdX now sends 75% of net fees to the buyback** (live revshare config: 750,000 ppm; stakers keep about 15%).
  DYDX fee yield: 0.29 (lower) to 1.72 (upper) bp/day of the staked value. Unbonding 21 days (live chain params).
- **GMX:** DefiLlama says V2's bought-back GMX "is held by the GMX treasury while its distribution to stakers is
  suspended"; V1 still pays 30% of its fees. Yield 0.95 (V1 only) to 5.84 bp/day (V1 + V2 buyback). GMX's docs: since
  2026-10-28, unstaking takes 180 days.

## T1 detail (posthoc.json, PREREG spec; bp/day of capital, L 1, 2x unless stated)
| Cell | Net | SE | t vs H | 2026 net (SE) |
|---|---|---|---|---|
| fee book, lower, 1x / 2x / 3x | -3.52 / -3.80 / -4.09 | 2.80 / 2.81 / 2.83 | -1.50 / -1.59 / -1.68 | 0.44 (0.19) / 0.14 (0.29) / -0.16 (0.42) |
| fee book, upper, 2x | -3.43 | 2.82 | -1.46 | 0.78 (0.51) |
| fee book, lower, L 2, 2x | -6.10 | 3.67 | -1.85 | -9.43 (8.49) |
| all3 (+ AAVE), lower / upper, 2x | -2.24 / -1.99 | 1.87 / 1.88 | -1.56 / -1.42 | 0.22 / 0.64 |
| fee book, lower, GMX window rule (no 180-day wait) | -3.03 | 2.76 | -1.34 | |
| frozen read, Kraken-spot leg, lower / upper (runner bug) | -5.84 / -5.47 | 2.77 / 2.78 | -2.35 / -2.21 | -3.14 / -2.50 |

- Components of the decisive cell: stake +0.31, funding +0.41, liquidation leg **-2.70**, event costs -1.34, hazards
  -0.47, transfers -0.01, gas -0.001. One event drives the window: GMX's 2025-08-09 squeeze (+104.6% HL high, seen on
  Kraken and Binance too) liquidated the L 1 short (GMX max leverage 3, liquidation at a 71% rally), and the staked
  GMX fell back unhedged. The worst month is 2025-08 (-17.7% of capital in the profile replay).
- Per coin (lower bound, 2x): DYDX +0.14 (SE 0.16), 2026 +0.23; GMX -7.75 (SE 5.63), 2026 +0.06; AAVE +0.94
  (SE 0.22, t vs H 1.15), 2026 +0.38. AAVE's net comes from HL funding paid to its short (+1.50), not from the stake.
- Profile (PREREG spec, lower, 2x): P(beat the Livret A over a year) 0.000 (full window), 0.006 (2026 months);
  1-in-20 year after tax -40.1% (full), -1.0% (2026).

## T2 detail (summary.json)
| Spec | n / clusters | b_fee (SE) | b_iss (SE) | gap (t) |
|---|---|---|---|---|
| lower fees + alts (decides) | 251 / 21 | -1.15 (0.05) | -0.93 (0.14) | -0.22 (-1.50) |
| upper fees + alts | 251 / 21 | -0.51 (0.22) | -1.07 (0.18) | +0.56 (2.82) |
| lower, instances only | 84 / 21 | -1.20 (0.03) | +2.13 (0.54) | -3.33 (-6.29) |
| upper, instances only | 84 / 21 | -0.90 (0.09) | -0.72 (0.56) | -0.19 (-0.34) |
| lower + alts, coin clusters | 251 / 20 | -1.15 (0.11) | -0.93 (0.36) | -0.22 (-0.75) |

- Coin-mean offsets (bp/day, HL funding minus the unstaked median): AAVE +1.66, DYDX +0.76, HYPE +3.07, GMX -1.94;
  inflation alts DYM -12.36, MINA -6.98, ATOM -5.24, SEI -3.53.
- The realised SEs are far below power.json's (0.15 vs 1.08 for the gap): power used residuals under no relation.
  The test was better powered than planned, and still does not support H-FEE.

## Bugs
- Own, `scripts/run_x_feestake.py` run(): built the T1 cells with the Kraken-spot leg (`book(..., leg="")`) while
  the frozen PREREG makes the perp's own move decisive. Impact: the frozen read says FAIL (-5.84, t vs H -2.35); the
  PREREG's cell says NULL (-3.80, t -1.59). The registry row follows the PREREG (NULL); both are reported.
  `scripts/x_feestake_posthoc.py` recomputes the PREREG cells through the same code with `leg=":nobasis"`.

## Costs at 1x, 2x, 3x
In the T1 table: -3.52 / -3.80 / -4.09 bp/day (lower bound, L 1). Cash 1.13 bp/day; stake bar 1.52; H 0.679.

## Trials
82 in the frozen read (summary.json) + 33 PREREG-spec cells in posthoc.json = 115 for R867. Read against
`registry.program_trials()`: nothing here is near a multiplicity-adjusted pass.

## Not checked
DYDX's staked amount and buyback share are not dated (bounds); GMX's suspension date is not pinned; no order-book
depth on Kraken DYDX/GMX/AAVE; AAVE's slashing design is not priced; price risk during unbonding after a liquidation
is not modelled; French tax on USDC/ETH staking rewards is open (review, section 5).

## Note added by the orchestrator (2026-12-23): FEESTAKE's functions moved to `lab/feeyield.py`
- FEESTAKE appended five functions (`fee_yield_bp_day`, `emission_yield_bp_day`, `gas_bp`, `ols_cluster`,
  `slope_gap`) to `lab/yieldtri.py`. HOMETOKEN (R866), frozen the same afternoon on another branch, hashes
  `lab/yieldtri.py` at the version before that addition (sha256 62d0c36d). The lab's rule keeps a frozen file at its
  frozen version (`scripts/frozen_inputs_check.py`), so the two lanes could not both be merged as they were.
- The fix: `lab/yieldtri.py` is back at 62d0c36d, and the five functions live verbatim in `lab/feeyield.py`.
  `scripts/run_x_feestake.py` and `tests/test_x_feestake.py` import them from there (`fy.`). No function body changed.
- This lane's frozen read ran on `lab/yieldtri.py` sha256 f655a1cb (recorded in `results/summary.json`), which held
  the unchanged yieldtri code followed by these same bodies. The KATs pass on the moved code.
