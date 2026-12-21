# PREREG: d_defi_yield_v1. Blue-chip stablecoin lending against the T-bill and the 1.52 bp/day bar (M1052)

- **Registry id:** R752
- **Owner (single writer):** the Track D worker of campaign edge-xasset-1 (branch `kiro/edge-xasset-1`)
- **Date registered (UTC):** 2026-12-21
- **Code:** `scripts/run_d_defi_yield.py`, tests `tests/test_run_d_defi_yield.py`; data `scripts/fetch_defi_yields.py`
  and `scripts/fetch_gas_costs.py`
- **Queue:** M1052. Family: vaults (spot yield products held by a depositor).
- **Gate:** 0 (exploratory). The verdict window partly overlaps R483's benchmark read; see Sample limits.

Freeze with `lab.prereg.freeze()` before any statistic on yields, TVL, prices or the T-bill in the windows below. After
that, this file is never edited.

## Question
Does holding blue-chip USD stablecoin lending (Aave v3, Compound v3, Sky and Spark savings, Morpho vaults, Fluid on
Ethereum, Arbitrum and Base), either as an equal-weight basket (T1) or by a weekly rotation into the pool with the
highest trailing yield (T2), beat the 3-month T-bill and the lab's money bar of 1.52 bp a day after gas, swap and peg
costs and an explicit smart-contract loss haircut, on a 2,000 EUR stake, over 2025-12-01..2026-11-30?

This is the spot-only cash baseline that every other book of the lab is measured against: if an EU-reachable,
no-KYC yield product clears the bar alone, the bar is wrong; if not, the bar stands and this lane prices how far
below it the passive alternative sits. Ethena sUSDe is a reference row only: it is not offered to EU/EEA residents
(M481, `registry/methods.csv`).

## The one-page approach (CLAUDE.md)
0. **What the lab knows.**
   - R483 carryhurdle_v1 (`experiments/carryhurdle_v1/FINDINGS.md:14-15,68-75,92-93`; M478's rid in
     `registry/methods.csv`): Aave v3 Core USDC supply paid about 4.7-5.0%/yr over 2023-2026 and 3.6-3.8%/yr from
     2025; sUSDe 8.81%/yr over 2024-02-17..2026-09-30 and 4.72%/yr from 2025-04-09. Those were benchmarks for carry books, with no cost, no haircut and no T-bill comparison of the
     lending itself.
   - The bar (`docs/reviews/yields_20261203.md:8-11`): cash at 4.13%/yr is 1.13 bp a day; the stake's break-even,
     which counts venue failure, is 5.55%/yr at 1x and real cost, **1.52 bp a day**. The bar was built for A1's
     venues (Kraken, Hyperliquid, `docs/reviews/approach_yield_20261203.md` §6 item 5); it is used here unchanged as
     the money line. This lane's cash is the time-varying DGS3MO, not the constant 4.13%.
   - Vault family (`scripts/base_rates.py --family vaults`): 0 passes in 4 decided, 9 others (HLP, LLP, GM, JLP
     lanes, all forward or gate 0). No lane has tested plain stablecoin lending as a book.
   - Leverage demand in 2026 was low: Binance BTC cash-and-carry funding paid 2.9%/yr over 2026-01..09
     (`docs/reviews/approach_yield_20261203.md` §1), and the steady vaults fell with it (§6 item 1).
1. **Economic question.** Do lenders of dollars to crypto borrowers, or savers in governance-set savings rates, earn a
   premium over the T-bill that a small depositor can keep after the cost of moving money and a loss rate for
   contract failure?
2. **Who pays, and the primary records** (pages read in full on 2026-12-21, text archived in
   `research/intake/defi_rates_20261221/` with `receipt.json`):
   - **Leveraged borrowers on lending markets.** Aave V3 Overview (`aave_v3_overview.txt`): "Interest rates adjust
     with utilization. V3 uses an interest rate model based on two slopes with an optimal utilization point" and
     "Supplier yields are funded by borrower interest net of the reserve factor." Compound III Interest Rates
     (`compound_v3_interest_rates.txt`): supply and borrow rates are separate governance-set functions of
     utilization with a kink; "Supply APR = Supply Rate / (10 ^ 18) * Seconds Per Year * 100". Morpho Interest Rate
     Model (`morpho_irm.txt`): the AdaptiveCurveIRM targets 90% utilization and shifts its curve until the rate at
     target "aligns with the market equilibrium"; supplyRate = borrowRate x utilization x (1 - fee), compounded.
     Morpho vaults (curated, such as Steakhouse and Gauntlet) allocate across such markets. Fluid's lending side is
     the same borrower-pays structure (its docs were fetched but not read in full: a JavaScript app; assumed).
   - **The Sky (and Spark) savings rate, set by governance.** Spark Savings (`spark_savings.txt`): "sUSDS is a Sky
     product with its rate set by Sky Governance"; the Sky Savings Rate "is funded by borrowing fees accrued by the
     Sky Protocol and is set by Sky Governance", "based on Sky Protocol's revenue from crypto-collateralized loans,
     U.S. treasury bills, and liquidity provisioning"; Spark Savings V2 vaults (spUSDC, spUSDT) earn through the Spark
     Liquidity Layer, "rates are managed by Spark Governance". So part of this yield is a T-bill pass-through, and the
     rest is crypto borrowers' interest.
   - The payer is real but competitive: anyone can supply, so the spread over the bill is a premium for contract,
     oracle, depeg and withdrawal-queue risk, and for the depositor's operating cost. The lane measures the premium
     net of a stated loss rate.
3. **Barrier.** None for a depositor; the costs are gas (large on Ethereum in 2023-2024 for a 2,000 EUR stake, small
   after), swaps between stablecoins and bridges between chains.
4. **Fermi** (assumed). Lending at 4-5%/yr against a bill at 3.5-4.3% is +0 to +1.5%/yr, 0 to 0.4 bp a day. The
   bar needs the net, after the 0.5%/yr haircut and costs, at 5.55%/yr: a gross of about 6.1%/yr. Base rates of
   blue-chip lending in a low-leverage year are below that, so PASS needs a rotation that captures the top of the
   cross-section.
5. **What we see that others do not.** Nothing: public DefiLlama history. The value is a fixed, cost-aware, point-in-
   time measurement on the lab's own scale.
6. **Cheapest decisive observation.** One run on data already on disk (FEAT-002 of this campaign) plus the gas series
   fetched for this lane.

## Data
- **Yields:** `data/defi_yields/` (record `docs/provenance/defi_yields.json`), from `scripts/fetch_defi_yields.py`
  (selection rule in its docstring, hashed below, as is `pools.csv`):
  - `pools.csv`: 26 pools with role `selected` or `selected+reference` (Ethereum 18, Base 5, Arbitrum 3; 10
    morpho-blue vaults, 4 sky-lending, 3 sparklend, 3 spark-savings, 3 fluid-lending, 2 aave-v3, 1 compound-v3) and
    the sUSDe reference (`66985a81-9c51-46ca-9977-42b4fe7bc6df`, role `reference`). The Aave v3 USDC pool
    `aa70268e` is both selected and the Aave reference.
  - `panel.parquet`: pool, date (floored UTC day of DefiLlama's daily snapshot near 23:00 UTC), tvlUsd, apy,
    apyBase, apyReward, from `https://yields.llama.fi/chart/<pool>`.
  - `prices.parquet`: daily USD prices of USDC, USDT, DAI, USDS and USDe (Ethereum contracts) from
    `https://coins.llama.fi/chart`, rounded to the nearest day. L2 native USDC/USDT/DAI/USDS take the Ethereum price.
  - `dgs3mo.csv`: ALFRED DGS3MO vintage 2026-12-21, percent, to 2026-12-17.
- **Gas:** `data/gas_costs/` (record `docs/provenance/gas_costs.json`), from `scripts/fetch_gas_costs.py`:
  growthepie's daily median transaction cost in USD per chain
  (`https://api.growthepie.com/v1/metrics/chains/<chain>/txcosts.json`, "Transaction Costs",
  `txcosts_median_usd`), Ethereum 2020-01-01.., Arbitrum 2021-06-01.., Base 2023-07-30..2026-12-20, no missing day.
  This is a measured series, but of the **median** transaction (mostly transfers and swaps), not of a lending
  supply or withdraw; the multiple below is assumed.
- Each data folder is checked file by file against its provenance record before and after the run.
- **Windows.** Discovery 2023-01-01..2025-11-30 (reported only). **Verdict 2025-12-01..2026-11-30** (365 days). The
  sUSDe reference starts the day after its first row (2024-02-17).
- **Reserved samples:** `docs/GATES.md:34-72` reserves Binance perps 2020, MEXC-only coins and the Gate, KuCoin and
  dYdX long tails. Nothing here is reserved.

## Sample limits (stated honestly)
- **Overlap with R483.** R483 read Aave v3 Core USDC (`aa70268e`, 2023-02-07..2026-09-30) and USDT (`f981a304`) and
  sUSDe (2024-02-17..2026-09-30) as benchmark levels. Two of the 26 pools and the reference row are therefore seen
  over 2025-12-01..2026-09-30, 10 of the verdict window's 12 months. Their level (Aave USDC 3.6-3.8%/yr from 2025,
  sUSDe 4.72%/yr from 2025-04-09) is known; the other 24 pools, the costs, the cash series in the window, the basket
  and the rotation are unread.
- **Survivorship.** `/pools` lists live pools only, and the selection used today's TVL (>= 50e6). A pool that died,
  was drained or shrank before 2026-12-21 is missing. That favours the products: a CASH-LIKE or FAIL is
  conservative, and a PASS must be read with it.
- **Source gaps.** The sparklend DAI pool (`e26ce7d9`) has a 363-day hole 2025-04..2026-04; two pools
  (`4d87430b` sky-lending USDS, `54e9b138` sparklend USDS) have no apyBase at all (rewards only), so they are never
  eligible in the primary and enter only the with-rewards secondary.
- **Latest vintage.** DefiLlama may recompute history (R483 noted an sUSDe adaptor change on 2025-04-08); growthepie
  likewise. Every series is the capture of 2026-12-21.
- **What I read before this freeze:** pools.csv metadata (ids, project, chain, symbol, underlying, first and last
  date, row counts), per-pool null counts of apyBase, tvlUsd and apyReward, the panel and price schemas, and the gas
  series' coverage with its 2024 mean (Ethereum 2.35 USD, Arbitrum 0.063, Base 0.062) and its last value (Ethereum
  2026-12-20, 0.0146 USD). The runner was exercised end to end on a **synthetic** panel with random yields (same pool
  ids and chains). No yield, TVL, price change or T-bill value of the windows was computed or printed, and no
  eligibility was evaluated on the real panel (it reads tvlUsd: that is part of the run).

## Rule
Day d runs over UTC calendar days; every input of d is dated d-1 or earlier, except the price P(d) of the day's own
peg change and the gas of the day a move is made.
- **Eligible on d:** the pool's row dated d-1 exists with tvlUsd >= 50e6 and a non-null rate field (apyBase in the
  primary), and its first row is at least 90 days before d. Point in time; no fill.
- **Pool return on d** = rate / 100 / 365 + P_u(d) / P_u(d-1) - 1, where rate is the field dated d-1 (if that row
  lacks it, the latest value of d-2..d-8; if none, 0 and counted as a stale day), and P_u the forward-filled daily
  price of the pool's underlying u (USDC, USDT, DAI or USDS, mapped from the pool's single native underlying token).
  apyBase is base only; reward tokens are excluded in the primary and included in a secondary (field `apy`).
- **Cash on d** = DGS3MO(d-1) / 100 / 365, DGS3MO forward-filled over weekends and holidays (Monday uses Friday's
  print through Sunday's fill).
- **T1, passive basket:** equal weight over the pools eligible on the window's first day and on the first day of
  every month; weights fixed between rebalances (drift ignored; second order). A pool that stops being eligible stays
  until the next rebalance.
- **T2, weekly rotation:** on the first day and every Monday, all of the stake in the eligible pool with the highest
  mean rate over d-7..d-1 (at least 5 values; ties to the lower pool id); held for the week.
- With no eligible pool the stake sits in the wallet in USDC (peg change only).
- **Entry and exit:** the stake starts in the wallet in USDC on the first day and returns there on the last.
- **Reference (no verdict):** sUSDe, daily rate 52 x ((1 + apyBase/100)^(1/52) - 1) / 365 (M481: DefiLlama
  annualises the latest payment with weekly compounding; the inverse used by R483) plus the USDe peg change; no cost.

## Costs (each move, in USD; 1x, then 2x and 3x scale all of it)
- **Stake:** 2,000 EUR = **2,000 USD** at the lab's parity convention (`docs/reviews/yields_20261203.md:8-9`: "the €
  columns assume parity"). A smaller USD stake makes gas a larger share, so parity is conservative for the products
  if EUR > USD.
- **Gas per lending transaction on chain c and day d** = **4 x** growthepie's median transaction cost of c on d.
  The 4 is **assumed**: a lending supply or withdraw is about 150-250k gas, and growthepie's 2024 Ethereum median
  (2.35 USD at roughly 15 gwei and 3,000 USD per ETH, both assumed) implies a median transaction of about 50k gas.
  No first-party gas figure for Aave or Morpho calls was read.
- **Transactions per move** (from weights old to new): opening a pool 2 tx (approve and deposit), closing 1 tx
  (withdraw), resizing a pool that stays 1 tx (when its weight changes), on the pool's chain. When money moves
  between two positions across chains, 1 bridge tx on each chain whose total weight changes (a CCTP-style burn and
  mint; no bridge fee assumed). The stake arrives from and leaves to the wallet on whichever chain is needed at no
  bridge cost (exchanges withdraw to all three chains; their fee is ignored, as it is for cash).
- **Swap:** 3 bp of the amount moved between underlyings (turnover = half the sum of absolute changes in the
  weights by underlying, the wallet counted as USDC), plus 1 tx at the Ethereum price for each underlying whose
  weight falls.
- **Smart-contract haircut:** a fixed loss rate of **0.5%/yr (0.137 bp/day)**, subtracted every day, **assumed** (no
  hazard estimate for blue-chip lending was measured; the lab's house-pool estimate of 1.3-3.3%/yr in
  `docs/reviews/approach_yield_20261203.md` §6 item 5 is for younger perp-DEX pools). Results are reported without it
  too.
- Daily net = pool return (weighted) - haircut - m x cost of the day's move / 2,000.

## Verdict rule (each trial, verdict window, primary field apyBase, with the haircut)
Let ex_m be the mean daily net minus cash at cost multiple m (bp/day), t_m its Newey-West t (`lab.stats.newey_west_t`,
10 calendar lags, Bartlett), net_m the mean daily net (bp/day of stake).
- **PASS** if ex_2 > 0 and t_2 >= **2.0** and net_2 >= **1.52** bp/day.
- **FAIL**, if not PASS, when ex_1 < 0 and t_1 <= **-2.0**.
- **CASH-LIKE**, if neither, when |ex_2| <= **0.2** bp/day or t_2 < 2.0 (an undefined t counts here).
- **ABOVE-CASH** otherwise: beats the bill with t >= 2 at 2x by more than 0.2 bp/day, but below the bar.
- Registry labels: PASS = PASS, FAIL = FAIL, CASH-LIKE = NULL, ABOVE-CASH = PARTIAL.
- The plan's three labels (PASS, CASH-LIKE, FAIL) left the case "beats cash clearly, below the bar" without a name;
  ABOVE-CASH is added for it before the freeze, and the order PASS, FAIL, CASH-LIKE removes overlaps.

## Reported, not decided on
- Per trial and window (verdict and discovery): net bp/day and %/yr, excess over cash, NW t at 1x/2x/3x, with and
  without the haircut; by calendar year; switches, transactions, total cost in USD and in bp/day (gas and swap
  apart); stale pool-days; the max drawdown of the 1x net path, of the cumulative excess, the worst day, days with a
  negative net; pools held and their days; eligible pools by month.
- **Largest pool:** the pool with the largest share of the trial's summed gross (weight x pool return), and the whole
  trial re-run with that pool removed from the universe.
- **With rewards** (field apy) and the excess **without the peg term**.
- **sUSDe reference** in both windows (excess over cash, t, drawdown, worst day).
- **Peg events:** days with a stablecoin price below 0.995 or a daily change beyond 50 bp, all five coins.
- Program trials from `lab.registry.program_trials('registry/rounds.csv')`.

## Feature lineage and point-in-time availability

| Feature / formula | Parent fields | Provider, venue, instrument, units | Window and close rule | Computed time | Available by decision time? | Coverage | Missing rule |
|---|---|---|---|---|---|---|---|
| eligibility | tvlUsd, apyBase (or apy), first row date | DefiLlama /chart, per pool, USD and % a year | row dated d-1 | DefiLlama snapshot near 23:00 UTC of d-1 | yes, before d starts | per pool, 2022-10..2026-12 | no row on d-1: not eligible |
| T2 score | apyBase over d-7..d-1 | as above | 7 rows, at least 5 | Monday 00:00 UTC | yes | as above | under 5 values: not a candidate |
| accrual | apyBase (apy) dated d-1 | as above; apyBase as DefiLlama computes it per adaptor (Aave: liquidityRate APR; Morpho: vault APY; Sky: SSR) | daily, simple | d-1 | yes; it is the payoff, not a signal | as above | d-2..d-8, else 0 (stale) |
| peg change | price | coins.llama.fi, Ethereum token, USD | P(d)/P(d-1), rounded to the day | d | outcome of the day held | 2020-01..2026-12 (USDS from 2024-09) | forward fill |
| cash | DGS3MO | ALFRED vintage 2026-12-21, % | print of d-1, forward filled | d-1 | yes | to 2026-12-17 | forward fill |
| gas | txcosts_median_usd | growthepie, per chain, USD | day of the move | d | a cost, not a signal | Ethereum 2020.., Arbitrum 2021-06.., Base 2023-07.. | missing: the run stops |

- apyBase is a **latest-vintage** field computed by DefiLlama's adaptors; history may have been recomputed. M478's
  note: for Aave, apyBase is liquidityRate, an APR accrued as simple interest; dividing by 365 is exact there. For
  pools whose apyBase is a compounded APY (Morpho, per its docs), apy/365 overstates the daily rate by about 0.03 bp a
  day at 5%: in the products' favour, stated, not corrected.
- Eligibility, the score and the accrual use the snapshot of d-1, taken before d starts (DefiLlama's stamps sit near
  23:00 UTC; R483 counted the exceptions, all on their own UTC date).

## Power (before the freeze, no outcome read)
n = 365 days. The daily sd of the excess is unknown; it is dominated by the peg term (daily price noise of a few bp,
assumed). With an iid approximation, the smallest excess reaching t = 2: sd 1 bp, 0.10 bp/day; sd 2 bp, 0.21; sd 4
bp, 0.42. The CASH-LIKE band (0.2 bp/day, 0.73%/yr) is set at about that resolution. The level condition (net >=
1.52) is what binds a PASS: it needs about 6.1%/yr gross after the haircut, not a statistical test.

## Pre-mortem: "it failed because..."
1. Lending tracked the bill: in a low-leverage year blue-chip supply rates sat at or below DGS3MO, so both trials
   are CASH-LIKE. (Most likely.)
2. Gas and resizing: T1's equal weight over about 20 pools resizes every pool whenever the basket changes, which at
   Ethereum prices costs more than the spread on a 2,000 USD stake (certain in discovery 2023-2024, small in 2026).
3. The rotation chased noise: the highest trailing 7-day rate mean-reverts within the week (Morpho's adaptive curve
   moves the rate within days), and T2's switches buy the peak and pay to move.
4. One pool carries it: a single vault with an unusual rate (incentives folded into base, or a short-lived curator
   strategy) makes the trial's excess, and the without-largest re-run falls under the band.
5. A peg event dominates: a USDT or USDS daily print off by tens of bp makes the worst day and the t, not the
   yield.

None changes the design.

## Look-ahead audit (written by me; no critic available)
- Eligibility, the T2 score and the accrual use rows dated d-1 or earlier; tested with a row on d that would change
  the answer (`Eligibility`, `Accrual`, `Rotation` in the tests).
- The 90-day history rule uses the pool's first row, known before d.
- Cash uses DGS3MO of d-1, forward-filled; tested over a weekend.
- The price change on d and the gas of the move's day are payoffs and costs, not inputs to a choice.
- The universe is today's survivors (survivorship, above). This is a look-ahead in membership that favours the
  products; it cannot be removed with /pools.
- The haircut and the gas multiple are assumed, not fitted.

## Self-check (no Haiku critic was available)
No critic model was available to this campaign. In its place: the pre-mortem and look-ahead audit above, a synthetic
end-to-end run, and mutations of the runner on scratch copies outside the repo (`/projects/sandbox/.uv/mut_r752`
and `mut_r752b`, removed after). Caught: eligibility reading the row of d instead of d-1 (2 failures); cash reading
DGS3MO of d (1); accrual on 360 days (3); the cost multiple ignored (1); every rebalance day counted as a switch (1);
the T2 window shifted to d-6..d (1); T1 rebalanced weekly (2). Not caught alone: removing the `old == new` early
return in `transition`, because the per-pool rule already charges nothing for an unchanged position (the same
mutation with an unconditional resize is also absorbed by the early return; the two guards are redundant).

## Multiplicity
Two trials (T1, T2), one decision family (stablecoin lending as a book). The secondaries (rewards, no haircut, no
peg, without the largest pool, 1x and 3x, discovery, sUSDe) are reported, never decided on. Program trials before
this round (`lab.registry.program_trials('registry/rounds.csv')`): **9,785,968**; after: 9,785,970. The raw sum is
bookkeeping, not an independent-test count.

## Forecast (outside view, written before the freeze)
- **Family: vaults.** `python scripts/base_rates.py --family vaults`: 0 passes in 4 decided (Laplace 0.17, implied
  prior 0.33). The plan named a Laplace prior of 0 of 2 (0.25, from `docs/reviews/approach_yield_20261203.md` §7);
  the registry now has 4 decided, so 0.17.
- PASS needs a level of about 6.1%/yr gross in 2025-12..2026-11, a year with low leverage demand (funding 2.9%/yr in
  2026-01..09). T1, a basket of blue-chip supply rates, is unlikely to reach it (0.03); T2 picks the top of the
  cross-section each week (0.08).
- **P(PASS of either trial) = 0.10.**
- **P(T1 is ABOVE-CASH or PASS) = 0.35** (lending above the bill by more than 0.2 bp/day with t >= 2 at 2x).
- **Under 20% P(PASS):** worth one cycle because it is one run on data already on disk, it puts the lab's cash
  hurdle on a measured footing for the product the owner can actually hold, and it prices the depositor's real
  operating cost by chain and year, which every later yield lane can reuse.

## Evidence lineage and admission
- Canonical method id: M1052. Parent reads: R483 (benchmark levels), M478 (lending rate as a benchmark), M481
  (sUSDe). No round has tested stablecoin lending as a book against the bill with costs.
- `docs/GATES.md` sha256 e7dd02fa... (hashed below). Gate 0; the result stays exploratory.
- A PASS earns a forward paper lane (FEAT-006), not money. A CASH-LIKE says the 1.13 bp/day cash line is the right
  hurdle for a USD depositor and that DeFi lending adds nothing to it.

## Stop rules
- One run. `results/.read_started` blocks a second.
- No new pools, windows, fields, cost multiples, gas multiple, haircut or thresholds after the run; a changed idea is
  a new lane id.
- Rungs left open: Pendle PTs (R551), leveraged loops, Morpho markets direct, other chains, a USD-hedged EUR
  depositor's real cash (euro short rates), a measured lending-call gas cost.

## Inputs
The runner refuses to run if any of these changed (`check_hashes`).

| File | sha256 |
|---|---|
| `scripts/run_d_defi_yield.py` | 2d84b35c36b7b08f66c5c885e50a1b4e7cfb9e65cc60f78b98ccd0249723901e |
| `tests/test_run_d_defi_yield.py` | 6d0aee4e1ba121799207c6e56aba7a9b6558c787a8e88e9658d9015137ddae8c |
| `scripts/fetch_defi_yields.py` | 6c4c53563d24ba87332de0622365189b205d3f56130877397a4ab16ff5cfb247 |
| `data/defi_yields/pools.csv` | 60673ffd856bd9fd0c25d127f47b5692b21a8b265200f6745e860abf35281650 |
| `docs/provenance/defi_yields.json` | 218a36378abe20a82a5b0c0a1bb50228f6015014b3c22b3686f33e6e428d9564 |
| `scripts/fetch_gas_costs.py` | 31e5dce7551303f155a9cf22d5077b95479f3eb6504800a92c0220b8a9ae0eec |
| `docs/provenance/gas_costs.json` | 69fe43ba0ee9d9149c747de371508287b35184ace426a7731598e00c02704def |
| `lab/prereg.py` | 3574d23d3218e86f32305e670c492091bc2d6aa65d2e8a72675be3971b66c508 |
| `lab/stats.py` | bc323ae56d57077dcace41ea9e0af02dfc03c0d954cf7eb736979350a537ca34 |
| `docs/GATES.md` | e7dd02fa43747598959838677cb413578ce8f7cfee59704bd20e4fdfca15a926 |
| `research/intake/defi_rates_20261221/receipt.json` | aab554e92dca320202e229674091ff71e03f8a22eb5e06ccb10ff32870851d5c |
| `docs/reviews/yields_20261203.md` | 6271336df6893d1bec6ddbb0d1c306e0743fc368195de2d7bcbd35243bf93c89 |
