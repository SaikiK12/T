# DRAFT PREREG (not frozen; becomes PREREG.md at the freeze): stable_failure_v1 (R550). The loss rate of dollar stablecoins per coin-year, against a PT book's break-even

**Status: draft 2, 2026-12-09.** Not frozen and not registered. Rung d of `docs/methods/pendle_pt.md`. Draft 1 was
read by a critic (`docs/reviews/room_20261209/critic_r550_draft.md`, 7 blocking items); this draft answers it. It is
read only after R549's run, because it shares R549's outcomes. No stablecoin price has been read for this design.

## What the lab knows (approach item 0)
- R549 (`experiments/pendle_pt_v1/`) replays the agent's PT filter through the failures on 70 issuers. Its power table
  says a book of that size cannot estimate the issuer failure rate.
- M535 (`registry/methods.csv:442`, R488) used DefiLlama's per-coin supply (coin 146, USDe). M192 (`:193`) is a
  different question. The lab holds no stablecoin price series.
- The reader's incident table (`docs/reviews/room_20261208/reader_pendle_pt.md:120-130`): xUSD, deUSD/sdeUSD, USD0++,
  USDe's Binance print, USR.
- **UST and USDN, dated** (`docs/reviews/room_20261209/reader_ust_usdn.md`):
  - UST first fell below $0.90 on 2022-05-09 (Liu, Makarov and Schoar, PDF p.29: "dropped precipitously to $0.75. It
    hovered between $0.2 and $0.9 for a few days"). Its 7-day run starts by 2022-05-11.
  - USDN's April 2022 dip lasted 2 days; its durable run below 0.90 starts 2022-12-01.
  - **Disclosed:** to date them, the reader opened DefiLlama's price charts (`coins.llama.fi/chart`) of these two
    coins, before the freeze. Both are in the KNOWN list, their failure was general knowledge, and the rule does not
    move. UST's stablecoin-API price is a set zero, so it is reported as unmeasured whatever its chart says. No other
    coin's price has been read.

## Label and why
**Gate 0, a measurement.** The critic's power calculation (binomial, 350 coin-years assumed) shows that a decision
against the break-even would read UNDECIDED most of the time (0.86-0.96 for true rates near h*). So this round
measures and reports; it decides nothing about money. Its use: the hazard input of R549's null and of any credit-like
carry, with an honest interval.

## The break-even it is compared with (critic B1)
- A failure at rate h per issuer-year hits every open position of that issuer (s = 1, R549's mechanism) and loses L
  of face. The loss per capital-day is h·L/365 to first order, whatever the holding time.
- So the break-even rate is **h* = 365 × (Y_promised − 1.52) / (10⁴ × L)** per issuer-year.
- It is fixed now, before any read, as a range, not from R549's outcomes: Y_promised 2.2-3.5 bp a day (R549's
  prediction), L 0.5-0.97.

  | Y_promised \ L | 0.5 | 0.75 | 0.97 |
  |---|---|---|---|
  | 2.2 | 5.0% | 3.3% | 2.6% |
  | 2.8 | 9.3% | 6.2% | 4.8% |
  | 3.5 | 14.5% | 9.6% | 7.5% |

- The bar 1.52 holds a venue-risk allowance of 0.39 bp a day over cash (`scripts/prove_best_edge.py:44-45`). Using
  cash (1.13) instead raises each h* by 365 × 0.39 / (10⁴ × L), which is 1.5-2.8 points. Both are reported.

## Data (fetched by `probe` before the freeze, sealed, and hashed at the freeze)
- `python scripts/run_stable_failure.py probe` fetches every response the run needs into `results/probe/` and prints
  only their structure (keys, types, lengths), never a value. It runs only after R549's run (and after R551's,
  which shares R549's outcomes). The probe is too large to commit (`results/probe/` is ignored by git), so the freeze
  writes one digest over its files (`probe_digest`: name and bytes, sorted) as "Probe sha256" below, and `run`
  refuses a probe that differs. The data is fixed before the rule is frozen, and nothing in it is read until `run`.
  A coin request that fails is listed by the probe and asked again by a second probe before the freeze.
- `stablecoins.llama.fi/stablecoins` (the list), `/stablecoin/{id}` (each coin's supply history) and
  `/stablecoinprices` (daily prices), per the reader's report from the docs and source
  (`docs/reviews/room_20261209/reader_defillama_stablecoins.md`). The free API publishes no rate limit: a 429 waits
  and retries, and is never cached.
- Known before the freeze from the source: "Assets without a gecko_id never have a price entry", and
  `finalRes["terrausd"] = 0` is a set value. A constant series counts as unmeasured, never as a price.

## Rule
- **Population: exposure, not a 1 January census** (critic B2). A peggedUSD coin enters on the first day its supply is
  at least $10m in its own history. Exposure runs to its failure, to a sunset at par or a quote stop at or above 0.90
  (censored), or to 2026-12-01. Failures are counted per coin-year of exposure.
- **Failure:** the daily price below $0.90 for at least 7 consecutive days, counted on continuous days across year
  ends and dated to the run's start. A quote stop whose last quote is below 0.90 is a failure.
- **Readings** (critic B6): main, a missing day breaks a run; second, the last price carries over gaps of up to 7
  days. Both are reported. The lower and upper ends of the interval use the reading that gives fewer and more
  failures respectively.
- **Unit and issuer** (critic m9): coins are mapped to R549's issuers with R549's `ALIASES` and `merge_shared`. An
  issuer that fails through two coins fails once.
- **The book class** (critic B5): R549's type-0 accounting assets, mapped to their base coin by ERC-4626 `asset()` at
  the latest block (or the SY's underlying), then to a DefiLlama id by address or gecko_id. The map is frozen as a file
  with its hash before any price is read. The unmapped share is reported.
- **Coverage, reported before any rate** (critic B3, B4): every known failure with its DefiLlama id and whether it has
  a series on its failure dates (xUSD, deUSD, sdeUSD, USD0, USR, USDX, UST, USDN); the number of listed coins whose last
  quote is more than 30 days old; the population share with no price series.
- **Estimates:** failures ÷ coin-years for the book class and for all peggedUSD coins, each with a cluster bootstrap
  by issuer (10,000 draws, seed 550) and an exact Poisson (Garwood) interval over the coin-years as the narrower
  reference. Draft 2 named Clopper-Pearson on the rounded coin-years, which treats an exposure as coin flips.
- **Exposure under the carry reading** ends where the main reading's does. A coin that fails earlier under the carry
  reading keeps a little exposure after its failure, so the carry rate is very slightly low. Named, not corrected.
- **Second event class, a sensitivity** (critic B6): a published redemption floor or halt below 0.90, dated from the
  primary record (USD0++'s 0.87 floor; Stream's halt). Counted as a trial.

## What is reported (no verdict)
1. The by-year table first: coins, coin-years, failures, the largest issuer's share of the failures.
2. The coverage table.
3. The loss rate per coin-year with both intervals, set against the h* table above, in words: "inside", "above" or
   "below" the h* range, with no money consequence.
4. The sensitivities: $1m entry, 0.95 threshold, the second event class, cash instead of 1.52. Each is a trial.

## Forecast (to `registry/forecasts.csv` at the freeze)
- The lab's prior on the book class's durable-failure rate, assumed: 2-6% a year, from 5-10 known events over an
  assumed 150-400 coin-years. That overlaps the h* range, which is why no verdict is set.
- Point forecast, assumed: the main-reading rate for the book class lies inside the h* range with probability 0.6.

## Pre-mortem: it failed because…
1. The list dropped the dead coins, so the rate is survivorship-biased low. The coverage table shows it first.
2. UST and the 2022 cohort are unmeasured (a set zero, no series). Named, not counted as non-failures.
3. Wrappers did not map to base coins, so the book class is small. The unmapped share is reported.
4. A repricing like USD0++ sits at 0.87-0.92, near the threshold. The second event class covers it.
5. Failures cluster (the 2025-11 wave), so the Poisson interval is too narrow. The cluster bootstrap is the main interval.

## Open before the freeze
- The runner (`scripts/run_stable_failure.py`) and its tests: written 2026-12-09, 7 tests including the probe and the
  computation end to end on fake responses, and the command itself run from a shell (L102). The parsers follow the
  documented shapes; the probe's structure print checks them before the freeze.
- The base-coin map: built 2026-12-09 (`experiments/stable_failure_v1/base_map.csv`, ERC-4626 `asset()` and
  `symbol()` at the latest block, followed up to three levels; no price). 62 type-0 accounting assets of R549 map to
  53 base coins; 52 are already a base coin, 10 are wrappers. The base symbols are matched to DefiLlama's list by a
  case-folded symbol rule at run time, so the list is not read before the freeze. Its hash goes into the inputs.
- Primary records for UST and USDN dates: done (above).
- A second critic on this draft and the runner (L102).
- The program-trials count at the freeze.
