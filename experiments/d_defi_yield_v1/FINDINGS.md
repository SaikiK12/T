# FINDINGS: d_defi_yield_v1 (R752). Blue-chip stablecoin lending against the T-bill and the 1.52 bp/day bar

**Verdict: FAIL on both trials by the frozen rule (registry label FAIL).** Over 2025-12-01..2026-11-30, holding
blue-chip USD lending earned less than the 3-month T-bill once the move costs and the 0.5%/yr loss haircut are paid:
- **T1, the monthly equal-weight basket:** 1.94%/yr net at 1x (0.53 bp/day), 0.53 bp/day under cash (cash 1.06
  bp/day), t -4.59.
- **T2, the weekly rotation:** 2.45%/yr (0.67 bp/day), 0.39 under cash, t -2.54.
- **The bar:** both nets are about a third of the 1.52 bp/day bar at 1x, and near zero at 3x.

Before any cost or haircut (post hoc), the basket's gross was 3.47%/yr against a bill of 3.86%/yr (-0.11 bp/day, t
-1.56). The rotation's gross was 4.64%/yr (+0.21 bp/day, t 1.76). So blue-chip lending paid about the bill in a
low-leverage year, and the rotation's extra 0.8%/yr went in gas, swaps and the haircut. sUSDe (reference only, not
offered to EU residents) paid 3.79%/yr with the haircut, the same as cash (excess -0.02 bp/day, t -0.07). **The
lab's cash line stands: no EU-reachable no-KYC stablecoin yield product cleared the bill, let alone the bar.**
Nothing goes to FEAT-006.

- **Registry row:** R752 (trials: 2; program trials 9,785,970 after this round, from
  `lab.registry.program_trials('registry/rounds.csv')`).
- **Reproduce:** prereg sha b793eb6c8497a2f013485eb7d90e30496733ff51ee72ea1c750dd73bc846592a (frozen in commit
  ad706191e, before the run); runner `scripts/run_d_defi_yield.py` at that commit. Data were checked file by file
  against `docs/provenance/defi_yields.json` and `docs/provenance/gas_costs.json` before and after the run. One run
  on 2026-12-21 (`results/.read_started`), under 1 s.
- **Outputs:** `results/summary.json` (everything below), `results/daily_T1.csv` and `results/daily_T2.csv` (both
  windows: holding, pools, gross, cost, transactions, cash, net and excess at 1x/2x/3x), `results/run.log`.

## Verdict table (verdict window 2025-12-01..2026-11-30, 365 days, with the haircut)

| Condition (frozen) | T1 basket | T2 rotation |
|---|---|---|
| Excess over cash at 2x > 0 | -0.81 bp/day: no | -0.85: no |
| NW t at 2x >= 2.0 | -4.01: no | -3.82: no |
| Net at 2x >= 1.52 bp/day | 0.25: no | 0.21: no |
| PASS? | no | no |
| Excess at 1x < 0 with t <= -2.0 (FAIL) | -0.53, t -4.59: yes | -0.39, t -2.54: yes |
| **Verdict** | **FAIL** | **FAIL** |

## Numbers

### Net and excess by cost multiple (verdict window; cash 1.056 bp/day = 3.86%/yr, DGS3MO)

| Trial | Haircut | 1x net bp/day (%/yr) | 1x excess (t) | 2x net (%/yr) | 2x excess (t) | 3x net (%/yr) | 3x excess (t) |
|---|---|---|---|---|---|---|---|
| T1 | 0.5%/yr | 0.53 (1.94) | -0.53 (-4.59) | 0.25 (0.91) | -0.81 (-4.01) | -0.03 (-0.12) | -1.09 (-3.69) |
| T1 | none | 0.67 (2.44) | -0.39 (-3.39) | 0.39 (1.41) | -0.67 (-3.33) | | |
| T2 | 0.5%/yr | 0.67 (2.45) | -0.39 (-2.54) | 0.21 (0.76) | -0.85 (-3.82) | -0.26 (-0.93) | -1.31 (-4.28) |
| T2 | none | 0.81 (2.95) | -0.25 (-1.64) | 0.34 (1.26) | -0.71 (-3.20) | | |

Against the bar (1.52 bp/day): T1 reaches 35% of it at 1x, T2 44%. Against the lab's constant cash line (1.13
bp/day, 4.13%/yr), both are below as well.

### By year (with the haircut; net bp/day (%/yr), excess (t))

| Trial | Window | Year (days) | Gross bp/day | Cash | 1x net | 1x excess | 2x net | 3x net |
|---|---|---|---|---|---|---|---|---|
| T1 | verdict | 2025-12 (31) | 0.90 | 1.01 | 0.15 (0.55) | -0.86 (-1.43) | -0.47 | -1.08 |
| T1 | verdict | 2026 to 11-30 (334) | 0.95 | 1.06 | 0.57 (2.07) | -0.49 (-4.40) | 0.31 | 0.06 |
| T2 | verdict | 2025-12 (31) | 1.53 | 1.01 | 1.40 (5.09) | +0.39 (2.17) | 1.40 | 1.39 |
| T2 | verdict | 2026 to 11-30 (334) | 1.25 | 1.06 | 0.60 (2.20) | -0.46 (-2.87) | 0.10 | -0.41 |
| T1 | discovery | 2023 (365) | 0.89 | 1.44 | -4.01 (-14.6) | -5.45 (-3.04) | -8.77 | -13.53 |
| T1 | discovery | 2024 (366) | 2.01 | 1.42 | -4.53 (-16.5) | -5.95 (-2.30) | -10.93 | -17.32 |
| T1 | discovery | 2025 to 11-30 (334) | 1.22 | 1.17 | -0.19 (-0.69) | -1.35 (-2.87) | -1.46 | -2.74 |
| T2 | discovery | 2023 (365) | 0.82 | 1.44 | -12.33 (-45.0) | -13.78 (-3.47) | -25.35 | -38.37 |
| T2 | discovery | 2024 (366) | 2.39 | 1.42 | -12.11 (-44.2) | -13.53 (-3.58) | -26.46 | -40.82 |
| T2 | discovery | 2025 to 11-30 (334) | 1.52 | 1.17 | -0.41 (-1.49) | -1.57 (-2.65) | -2.20 | -3.99 |

- **No year is positive over cash at 1x except T2's December 2025** (31 days, +0.39 bp/day). No best-year share is
  defined: every full-window net excess sum is negative.
- **Discovery is dominated by Ethereum gas:** a 2,000 USD stake paying 4 x growthepie's median transaction (2.35 USD
  in 2024) per lending call loses 4.2 bp/day (T1) and 10.0 bp/day (T2) to gas. Before costs, discovery lending paid
  about the bill too: T1 gross 5.03%/yr against 4.92% (+0.03 bp/day, t 0.14), T2 5.76% (+0.23, t 0.99). 2024 was the
  only year in which lending clearly beat the bill gross (T1 2.01 against 1.42 bp/day, T2 2.39).

### Costs (1x, USD on 2,000 USD)

| Trial | Window | Switches | Transactions | Gas | Swaps (3 bp) | Total | bp/day |
|---|---|---|---|---|---|---|---|
| T1 | verdict | 8 | 221 | 19.76 | 0.85 | 20.61 | 0.28 |
| T2 | verdict | 36 | 149 | 22.41 | 11.40 | 33.81 | 0.46 |
| T1 | discovery | 24 | 201 | 897.22 | 3.81 | 901.03 | 4.23 |
| T2 | discovery | 66 | 247 | 2,090.76 | 30.00 | 2,120.76 | 9.96 |

- In the verdict window, a lending call cost about 0.09-0.15 USD on average: gas is no longer the barrier it was in
  2023-2024. The haircut (0.137 bp/day) and the rotation's turnover (36 switches, 11.40 USD of swaps) are.
- T1's basket grew from 12 eligible pools in December 2025 to 23 in September-November 2026. Each change resizes
  every pool (221 transactions in the year).

### Largest pool and the result without it (verdict window, 2x, with the haircut)

| Trial | Largest pool by share of gross | Share | Without it: 2x net | 2x excess (t) | Rule |
|---|---|---|---|---|---|
| T1 | morpho-blue Gauntlet USDC Prime (GTUSDCP), Base, `e0672197` | 8.1% | 0.23 | -0.83 (-4.13) | FAIL |
| T2 | fluid-lending USDC, Ethereum, `4438dabc` (119 of 365 days held) | 38.2% | 0.30 | -0.75 (-3.52) | FAIL |

T2 held, by days: Fluid USDC Ethereum 119, Morpho Steakhouse USDC Base (`81ae8812`) 49, Morpho Gauntlet USDC Prime
Base (`e0672197`) 49, Fluid USDT Ethereum (`4e8cc592`) 43, Sky sUSDS Ethereum (`d8c4eff5`) 28, then three Morpho
vaults and Fluid USDC Arbitrum at 14 days each, and Aave USDT, Aave USDC and a Morpho vault at 7 days each. T1 held 8 pools for all 365 days (Fluid USDC and USDT Ethereum, Aave USDC, sDAI, sUSDS, three
Morpho Steakhouse vaults).

### Secondaries (verdict window, 2x, with the haircut)

- **With reward tokens** (field apy): T1 -0.81 bp/day (t -3.84), FAIL; T2 -0.20 (t -0.78), CASH-LIKE. Rewards lift
  the rotation to cash and no further.
- **Without the peg term:** T1 excess -0.806, T2 -0.779 bp/day. The peg changes add nothing to the mean; they only
  add noise and the worst day.

### sUSDe reference (no verdict; no cost; with the haircut unless stated)

| Window | Net bp/day (%/yr) | Excess over cash (t) | Without haircut: excess (t) | Max drawdown | Worst day |
|---|---|---|---|---|---|
| 2025-12-01..2026-11-30 | 1.04 (3.79) | -0.02 (-0.07) | +0.12 (0.43) | -2.34% | 2026-02-02, -194 bp (USDe print 0.979, back the next day) |
| 2024-02-17..2025-11-30 | 2.86 (10.45) | +1.58 (5.30) | +1.72 (5.76) | -0.68% | 2024-03-08, -68 bp |

By year: 2024 gross 4.22 bp/day (excess +2.67), 2025 1.83 (+0.53), 2026 1.20 (-0.00). R483 measured 8.81%/yr over
2024-02-17..2026-09-30 and 4.72%/yr from 2025-04-09; this lane's reference adds the USDe peg term and the haircut
and extends to 2026-11-30. Its 2024 premium is gone in 2026.

### Risk: drawdown, worst day, peg events (1x, with the haircut)

| Trial | Window | Max drawdown | Excess cumulative drawdown | Worst day | Days with net < 0 |
|---|---|---|---|---|---|
| T1 | verdict | -0.47% | -207 bp | 2026-01-19, -45 bp | 82 |
| T2 | verdict | -0.83% | -241 bp | 2026-01-19, -83 bp | 88 |
| T1 | discovery | -28.9% | -4,647 bp | 2024-04-01, -624 bp (a rebalance day's gas) | 373 |
| T2 | discovery | -60.9% | -10,542 bp | 2024-03-11, -911 bp (a switch day's gas) | 365 |

- **Peg events in the verdict window** (price < 0.995 or a daily change beyond 50 bp): USDC 2026-01-18 at 1.00828
  (+68 bp) and 2026-01-19 at 0.99979 (-84 bp); USDe 2026-02-02 at 0.979 (-195 bp) and back on 02-03 (+203 bp). The
  USDC pair is most likely a print of coins.llama.fi rather than a market move (USDC above 1.008 for a day, back to
  0.9998 the next); it nets to -16 bp over 2026-01-17..19 and makes both trials' worst day. It was not removed:
  the rule takes the source as published.
- **Discovery** has 70 such days: USDC and DAI around SVB (2023-03-11..13: USDC 0.960, DAI 0.967) and USDS's first
  weeks (2024-09-28..10-16, prints between 0.958 and 1.04, a thin early market).

## Sample limits and survivorship
- **Survivorship favours the products:** the 26 pools are those live with TVL >= 50M USD on 2026-12-21. Pools that
  died, were drained or shrank are missing. A FAIL on survivors is conservative: a point-in-time universe could only
  have done worse.
- **Overlap with R483:** Aave v3 Core USDC (`aa70268e`) and USDT (`f981a304`) and sUSDe were read by R483 as
  benchmark levels to 2026-09-30, 10 of the 12 verdict months for 2 of the 26 pools. Aave USDC is one of T1's
  365-day holdings; T2 held each Aave pool for one week.
- **Assumed inputs:** the gas multiple (4 x the median transaction) and the haircut (0.5%/yr). The verdict does not
  depend on them: at zero cost and zero haircut, T1's gross is under cash and T2's is +0.21 bp/day with t 1.76 (post
  hoc, below), which the rule would call CASH-LIKE, still far from the bar.
- **Latest vintage:** DefiLlama and growthepie may have recomputed history; DGS3MO is not revised.

## Post hoc (no decision rests on it)
Gross minus cash, no cost and no haircut, NW t (10 lags), from `results/daily_*.csv`:

| Trial | Verdict window | Discovery |
|---|---|---|
| T1 | -0.106 bp/day (t -1.56); gross 3.47%/yr against cash 3.86 | +0.031 (t 0.14); 5.03 against 4.92 |
| T2 | +0.215 bp/day (t 1.76); gross 4.64%/yr against cash 3.86 | +0.229 (t 0.99); 5.76 against 4.92 |

By month in the verdict window, the basket's gross was below cash in 10 of 12 months (above in April 2026, equal in
August). The rotation's gross was above cash in 10 of 12 months (below in February and March 2026, 0.83 and 0.80
against 1.01).
Monthly costs at 1x ran 0-5.8 USD.

## What it means
1. **The 1.13 bp/day cash line is the right hurdle, and if anything generous to DeFi.** A USD depositor who lends
   blue-chip stablecoins earns the bill minus about 0.4%/yr before costs (T1) and, by chasing the best pool every
   week, the bill plus 0.8%/yr. That margin does not pay a 0.5%/yr contract-loss allowance plus the moves. The
   payers are real (borrowers on utilization curves, a savings rate set partly from T-bill income), and the Spark
   page says as much: the Sky Savings Rate is funded in part by "U.S. treasury bills". Competition prices the
   spread over the bill at about the risk.
2. **No book of the lab is beaten by a passive DeFi product in 2026.** sUSDe's premium (+5.8%/yr over cash in
   2024-25) is gone in 2025-12..2026-11 (-0.07%/yr), and the lending pools sit at or under the bill.
3. **Gas made small-stake DeFi rotation a loss in 2023-2024; in 2026 it is the haircut and turnover.** A lending
   call cost a few USD on Ethereum then (on 2,000 USD, a basket rebalance cost about 37 USD, 1.9%); about 0.1 USD now.

## Read against the program
Two trials, one family (vaults: 0 passes in 4 decided before this round; this FAIL adds one). Program trials 9,785,970. The forecasts F238
(PASS of either, 0.10) and F239 (T1 ABOVE-CASH or PASS, 0.35) resolve 0 and 0.

## Not checked
- Lending-call gas from the chains themselves (the multiple is assumed); bridge fees beyond gas; exchange withdrawal
  fees; the EUR/USD conversion of a euro depositor (parity convention) and the euro short rate as the euro cash line.
- Withdrawal liquidity at high utilization, Morpho curator risk, oracle events: none shows in the daily snapshots.
- Whether DefiLlama's apyBase of each Morpho and Fluid pool is an APR or a compounded APY (dividing an APY by 365
  overstates by about 0.03 bp/day at 5%, in the products' favour).
- Pools below 50M USD TVL, other chains, Pendle PTs (R551), leveraged loops.

Paper only. No order, no money, no key.
