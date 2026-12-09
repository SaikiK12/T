# DRAFT PREREG (not frozen; becomes PREREG.md at the freeze): pendle_pt_v1 (R549). Ethereum stablecoin Pendle PTs held to maturity, failures included

**Status: draft 2, 2026-12-09.** Not frozen and not registered. It answers the critic of draft 1
(`docs/reviews/room_20261209/critic_r549_draft.md`, 15 blocking items, each answered in the table at the end).
A second critic reads this draft before the freeze (CLAUDE.md rule 3, L084).

## What was read before the freeze (disclosed; critic items 11 and 26)
- **Census frame.** `scripts/pendle_census.py` called Pendle's `historical-data` once per market. It kept only the
  HTTP status, the message, the row count and the first and last dates (`scripts/pendle_census.py:93-102`). No
  implied rate, TVL or price was kept or printed.
- **One market's history, before this design.** The xUSD market `0x577aff6d…` (PT-xUSD-25SEP2025), read for the
  dossier (`docs/methods/pendle_pt.md:67-72`): its dates (2025-07-11 to 2025-09-24) are quoted there. Its values
  were not used.
- **Row format.** One history call on a market outside the universe (`0x643c3a3b…`, expiry 2027-02-25). It gave the
  keys (baseApy, impliedApy, maxApy, timestamp, tvl, underlyingApy) and the row count. One row's values checked the
  units: `impliedApy` is a decimal (0.044 is 4.4%), so the filter's 8% is 0.08, and `tvl` is in USD.
- **Contract calls tested** at the latest block on that same live market: pyIndexStored, exchangeRate, yieldToken,
  previewRedeem. No past block, no matured market.
- **Outcomes known in kind before the freeze**, from news, a scout's DefiLlama read and a contract read:
  - xUSD (Stream Finance): 1.26 on 2025-11-02, 0.24 on 11-04 and about 0.05 on 12-01 (the scout's DefiLlama read).
    The xUSD SY reported 1.266 USDC per xUSD on 2026-12-09 (my contract read).
  - sdeUSD (Elixir): 0.0027 on 2025-11-15 (the scout's DefiLlama read). deUSD has no DefiLlama series.
  - USD0++ (Usual): an incident in 2025-01, from the reader's list, not checked on a primary source.
  - USDX (Stables Labs): a depeg in 2025-11, from news, not checked.
  - These markets stay in the universe by the rule. The runner marks them (`known_failure`) and reports the yield
    without them. The decision uses the full universe: dropping known failures could only favour the edge.

## The approach page (short; the full one is `docs/methods/pendle_pt.md`)
0. **What the lab knows.**
   - M508 (`registry/methods.csv:415`) probed the factories on 11-11. GE2 is in `docs/reviews/open_questions.md`.
   - The census of 12-09 holds 699 Ethereum markets: 405 in the stablecoin class, 74 of them flagged by the API.
   - arXiv 2610.34930 uses API survivors and zero slippage; its buy-and-hold figure is on a winners' subset.
   - `scripts/live_paper_trader.py:371` trades this filter on paper today, on every chain. This round is the first
     replay of that filter through the markets that failed.
1. **Question.** Does an Ethereum stablecoin PT, bought on the agent's filter and held to maturity, earn the stake's
   break-even net of the issuers that failed?
   - The break-even is 1.52 bp a capital-day (5.55% a year), the venue-risk hurdle
     (`scripts/prove_best_edge.py:46`). Cash is 1.13 bp a day (4.13% a year, `:45`).
2. **Mechanism.**
   - YT buyers pay for the floating yield and the points, and PT holders receive the fixed rate. Points never reach a
     PT holder.
   - The PT holder carries the issuer's default. At maturity a PT redeems to SY at the YT's index, which never falls
     (below). So a fall in the SY's rate is the PT holder's loss.
   - A failure can also hide behind a frozen rate. The xUSD SY still reported 1.266 USDC per xUSD on 2026-12-09.
     Only the yield token's market price shows that loss.
3. **Barrier.** None to entry. The spread should price default risk, unless points demand on the YT side pushes the
   PT's rate above it.
4. **Fermi (assumed).**
   - Locked rates of 10-14% a year, against the 5.55% bar.
   - A failed issuer loses 50-99% on the positions it hits.
   - The book's own decomposition (below) replaces draft 1's approximate identity.
5. **What we see.** Every factory market, the 122 the API will not serve included, and the token a holder actually
   receives at maturity.
6. **Cheapest decisive observation.** The filter's book replayed to maturity, at the contract's own redemption index
   and the yield token's market price.

## Gate and label
- **Gate 1 window.** Pendle's archive, never read by the lab for this question, with the partial reads above
  disclosed. Ethereum only: the census covers Ethereum's five factories, so other chains are out.
- **Label: futility screen** (GATES.md, "Power"), by the power table below. On this universe's 78 issuers, 80% power
  needs a true yield near 3 bp a day, a book with almost no failures. The round measures more than it can decide:
  - the yield the filter actually earned;
  - its exact split into promised yield and failure loss;
  - the failure rate and severity, which feed the next rung.

## Universe (`experiments/pendle_pt_v1/universe.csv`, hashed at the freeze)
Built by `python scripts/run_pendle_pt.py universe` before the freeze. It reads the census, the lists, the accounting
file and `PT.expiry()` on chain: fixed fields only.
- **Class.** The stablecoin rule of `docs/methods/pendle_pt.md`, applied by `scripts/pendle_census_summary.py`
  (`classify`).
  - The 6 markets with no PT symbol get the same rule on their on-chain accounting-asset and yield-token symbols.
    The rule is mechanical, not a hand call (critic item 10).
  - Assets whose name contains "test" are out.
  - The 4 "not found" markets are classed like any other unlisted market, and are flagged.
- **Expiry.** `PT.expiry()` on chain (immutable; critic item 13), in [2023-01-01, 2026-12-01).
- **Issuer** (the cluster):
  - the list's `protocol`;
  - for an unlisted market, the protocol of a listed market with the same case-folded asset name;
  - else the yield token's symbol.

  The column `issuer_source` says which rule applied.
- **Issuer aliases.** One company under two labels is merged by a fixed table (`ALIASES` in the runner), written
  from the labels and the yield tokens' own `name()` before the run. Examples: "Staked deUSD" is Elixir, and the
  Umbrella and aToken wrappers are Aave. Merging only makes clusters larger, which widens the null.
- **Duplicates.** Same case-folded asset and expiry day. Kept and counted (`dup_n`).
- **Counts** (`universe.csv`, built 2026-12-09):

  | Count | Value |
  |---|---|
  | Markets | 349 |
  | Listed / unlisted | 260 / 89 |
  | Flagged | 63 |
  | Expiring in 2024 / 2025 / 2026 | 32 / 157 / 160 |
  | Flagged by expiry year | 3 / 34 / 26 |
  | Issuers after aliases | 78 |
  | Largest issuers | Ethena 42, Midas 25, Strata 17, infiniFi 15, Aave 14 |
  | Single-market issuers | 16 |
  | Issuer rule | list protocol 260; a listed market of the same asset 74; yield token 15 (some by alias) |
  | LP accounting assets (type 1) | 6: two GHO-USR gauges, two Balancer GHO-USDf yVaults, two Royco apyUSD tranches |
  | Known failures | 8: USD0++ 4 (expiries 2024-10-31 ×2, 2025-01-30, 2025-03-27), sdeUSD 2 (2025-12-11), xUSD 2 (2025-09-25, 2025-12-18) |
  | Classed by on-chain symbols | none: the 6 markets without a PT symbol are 2 Balancer ETH pools and 4 USDe markets expiring after the window |

  - The 4 "not found" markets are "What????" test markets of 2024-09-03, outside the stablecoin class.
  - The accounting read matched the API's accounting asset on 521 of 522 listed markets. The exception is an EIGEN
    market, outside the class.

## Data (fetched after the freeze by the runner, every response cached under `results/raw/`)
- **History.** Pendle `historical-data?time_frame=day`: implied APY and TVL at the 00:00 UTC snapshot. The runner
  checks the row count against `total`.
- **Exit reads.**
  - The block one hour after expiry, from Blockscout.
  - At that block, from the archive node eth.drpc.org: `SY.exchangeRate()`, `YT.pyIndexStored()`, `SY.paused()`
    and `SY.previewRedeem(yieldToken, 10^decimals)`.
- **Prices.** DefiLlama `prices/historical` (searchWidth 12 h) for the yield token at exit and the accounting asset
  at entry and at exit.

## The exit, from Pendle's code (`PendleYieldToken.sol`, main, fetched 2026-12-09, sha256 d390a356…a6ba167)
- `_redeemPY` (lines 323-345) pays `assetToSy(index, amountPY)` with `index = _pyIndexCurrent()`.
- `_calcSyRedeemableFromPY` (lines 353-362) takes no fee from the holder. Interest after expiry goes to the
  treasury.
- `_pyIndexCurrent` (lines 403-406) sets `index = max(SY.exchangeRate(), _pyIndexStored)`. The index never falls.
- **So one PT redeemed at block B** gives 1/I SY, with I = max(exchangeRate, pyIndexStored) at B. That SY gives
  previewRedeem yield tokens, which also covers a rebasing yield token.
  - V = ratio / I × p_yield, in USD.
  - Draft 1's 1/exchangeRate overstated V whenever the rate had fallen below its peak (critic item 1). Pendle's
    "redeemable 1:1 for the accounting asset" (dossier lines 9-10) is this same rule when the rate never fell.
- **Assumed:** the YTs deployed on old factories carry the same max rule. Check: the runner reports I / exchangeRate
  per market, which must be ≥ 1.
- **Redemption block.** One hour after expiry.
  - If `SY.paused()` answers 1, the runner tries again at +7 days, then +30 days.
  - An SY without `paused()` counts as not paused. SYBase's own pause rule was not read: its path was not found.
  - Paused at +30 days: reading 1 values the position at 0, reading 2 at the accounting value.
- **Two readings** (critic item 7):
  - **Reading 1, the bound.** A reverting previewRedeem, a missing yield-token price or a pause past 30 days is
    worth 0.
  - **Reading 2, the generous one.** The same values where they exist. Otherwise the protocol's own accounting value
    A_exit × exchangeRate / I, where A_exit is the accounting asset's price (1.0 if missing). If nothing on chain
    can be read, par.
- **Marks, not fills.** DefiLlama prices are marks. In a failure a seller may get less, so reading 1 is not a lower
  bound for a failure with a stale mark. The sale of the yield token is costed inside the round trip below.

## The book rule
- **Entry** (the agent's filter, `scripts/live_paper_trader.py:371`, read on the line 2026-12-09):
  - The source reads `if liq >= 2_500_000 and imp >= 8.0 and dtm >= 30`, with `liq` the pool's
    `details.liquidity`.
  - History has `tvl` and no `liquidity`, so TVL ≥ $2.5m stands in for it. Whether TVL ≥ liquidity is assumed:
    the proxy may admit markets the agent's filter would not.
  - The book enters at the first 00:00 UTC snapshot where the filter holds. It assumes the snapshot's implied rate
    could be had that day: there is no swap data to price a block (critic item 19).
  - One position per market, equal stakes.
- **Flagged markets** (no history): entered at an implied 8%, 90 days before expiry or at creation if later, when at
  least 30 days remain. This is the bound, and both of its biases are conservative (critic item 25):
  - 8% understates a healthy market's locked rate;
  - it sets a higher entry price, so a failure loses more against entry.

  The yield is also reported without them.
- **Cost.** 50 bp a position at 1x: the agent's Ethereum round trip (`live_paper_trader.py:372`), covering the entry
  swap and the yield token's sale. Also reported at 2x and 3x. Redemption itself has no fee (lines 353-362).
- **Return** in USD: R = V / (P₀ × A₀ × (1 + c)) − 1.
  - P₀ = (1 + implied)^(−days/365). A₀ is the accounting asset's USD price at entry (1.0 if missing, counted).
  - Reading 1 at 1x decides.

## Statistics
- **Y_book** = 10⁴ × Σ R / Σ days, in bp per capital-day. One convention, simple per day, fee included.
- **Exact decomposition** (critic items 2-4). Let w = 1/(P₀(1+c)) and E = V/A₀. Then:
  - R = (w − 1) − (1 − E)·w, so Y_book = Y_promised − Y_loss;
  - Y_promised = 10⁴ Σ(w − 1)/Σ days;
  - Y_loss = 10⁴ Σ(1 − E)·w/Σ days.

  It holds on the book's own markets (critic item 3): no population transfer, no annualisation.
- **h_book and L_book.** h_book is the share of book positions with E < 0.9; L_book is the mean of 1 − E among them.
  Reported, not decided on.
- **Universe context.** On every universe market with a token accounting asset, F = V per PT against a $1 face; h
  and L are computed on F. Context only, since the book is a selection.
- **Also reported:**
  - by expiry year, with the largest issuer's share of the loss (the by-year table comes first in FINDINGS);
  - the cluster bootstrap by issuer, as description;
  - ī and τ̄;
  - the counts of exits by status (ok, paused, no price, reverts);
  - the yield without the flagged bound, and without the known failures;
  - the two-sided trimmed mean (top and bottom 10 positions).

## Decision (truth table; `decide` in the runner)
- **The null** (GATES.md gate 1: "a threshold calibrated by simulation under a dependent null"). The book's own
  positions, issuers, prices and days are kept. Each issuer fails independently with probability q₀. A failed
  issuer's position is hit with probability s, losing a severity drawn from the hits seen. With no hit seen,
  s = 0.5 and L ~ U(0.5, 0.99), assumed. q₀ is set so that the expected yield is 1.52. B = 10,000, seed 549.
- Draft 1's cluster bootstrap could not control size. In the power simulation it said PROMISING 41% of the time at a
  true yield exactly on the bar: a sample with no failure looks tight (the peso problem).

| Condition (1x) | Verdict |
|---|---|
| Reading 1: Y_book > the null's 95th percentile, **and** the top-trimmed Y_book (10 best positions out) ≥ 1.52, **and** the leave-two-issuers-out Y_book ≥ 1.52 | **PROMISING** |
| Otherwise, reading 2: Y_book < the null's 5th percentile | **CLOSED at this rung** |
| Otherwise, when the null cannot be built because Y_promised < 1.52 under reading 2 | **CLOSED** (the promise is below the bar) |
| Otherwise | **OPEN**, with both percentiles written |

- α is 0.05 on each side, under the null's independence. Reading 2 is never below reading 1, so a book cannot be
  both PROMISING and CLOSED.
- **The bottom trim is not a gate.** Removing the 10 worst positions removes the failures, which are the question.
  It is reported, as GATES asks.
- **What each verdict buys.**
  - PROMISING earns a forward paper lane on the recorder's markets and nothing else.
  - CLOSED closes this rung: Ethereum, this filter, these years.
  - No money in any case: a forward lane cannot see a failure in months, and access is the owner's.

## Power (`power_sim.py`, every input assumed; the runner's own `null_draws` and `decide`)

| True Y (bp/day) | N 150, K 40: PROMISING / CLOSED | N 250, K 60 | N 400, K 100 |
|---|---|---|---|
| 3.00 | 0.01 / 0.00 | 0.24 / 0.00 | 0.80 / 0.00 |
| 2.00 | 0.01 / 0.02 | 0.07 / 0.01 | 0.13 / 0.02 |
| 1.52 | 0.01 / 0.07 | 0.02 / 0.03 | 0.06 / 0.03 |
| 1.00 | 0.00 / 0.06 | 0.01 / 0.07 | 0.01 / 0.07 |
| 0.00 | 0.00 / 0.15 | 0.00 / 0.17 | 0.00 / 0.21 |

- 400 repetitions each, MC error about ±0.025.
- **On the universe's own issuers** (`power_sim.py universe FRAC`: the 349 markets' real issuer labels, 78 issuers;
  each market bought with probability FRAC, assumed):

  | True Y (bp/day) | FRAC 0.6 (N about 209): PROMISING / CLOSED | FRAC 0.9 (N about 314) |
  |---|---|---|
  | 3.00 | 0.70 / 0.00 | 0.81 / 0.00 |
  | 2.00 | 0.12 / 0.02 | 0.14 / 0.02 |
  | 1.52 | 0.05 / 0.04 | 0.04 / 0.05 |
  | 1.00 | 0.02 / 0.09 | 0.01 / 0.06 |
  | 0.00 | 0.00 / 0.19 | 0.00 / 0.21 |

- **Size holds:** PROMISING at the bar is 0.01-0.06.
- **Power is low except far above the bar.** On this universe, 80% power comes only near a true 3 bp/day, which
  is a book with almost no failures. At 2 bp/day it is 0.12-0.14. CLOSED reaches about 0.2 when the truth is 0.
  Hence the futility label.
- **Independence is the weak point.** Failures came in a wave in 2025-11, and Stream's loss touched Elixir. A
  correlated world has wider tails than this null, so the true size of PROMISING is larger than shown.

## Predictions and forecast (into `registry/forecasts.csv` at the freeze; `scripts/base_rates.py` run 2026-12-09)
- **Base rates.** Carry passes 16 of 29 decided (55%) and vaults 0 of 2. Neither had a size-controlled gate against
  rare large losses. Those pass shares count a different test, so they bound nothing here.
- **Prior over the true yield**, assumed. The filter (implied ≥ 8%) selects the high-yield stables, and the 2025-11
  wave hit exactly those:

  | True yield (bp/day) | ≥ 3 | 2-3 | 1.52-2 | < 1.52 |
  |---|---|---|---|---|
  | Prior | 0.10 | 0.15 | 0.10 | 0.65 |

- **Forecast on the universe's issuers** (the mean of the two FRAC columns):
  - P(PROMISING) = 0.10 × 0.75 + 0.15 × 0.13 + 0.10 × 0.045 + 0.65 × 0.015 ≈ 0.11;
  - P(CLOSED) ≈ 0.65 × 0.12 + 0.10 × 0.045 ≈ 0.08;
  - P(OPEN) ≈ 0.81.
- **Point predictions:**
  - Y_promised between 2.2 and 3.5 bp/day;
  - h_book between 2% and 10%;
  - L_book between 0.5 and 0.97;
  - Y_book between −2 and 3 bp/day.
- **Why a cycle at P(PROMISING) ≈ 0.11** (near CLAUDE.md's 10% line, so say why). The agent trades this filter on paper
  today. This replays it, for the first time, through the failures that API survivors hide. The decomposition and
  the failure rate are the inputs the next rung needs: the issuer failure rate on a population of hundreds, from
  DefiLlama's stablecoin series.

## Pre-mortem: it failed because…
1. The marks hid the loss. DefiLlama kept a stale price for a failed yield token. Check: compare the price at +1 h
   with +7 d for every hit.
2. An old YT used another index rule. Check: I / exchangeRate ≥ 1 on every market. A value below 1 is named.
3. TVL admitted thin pools. The entry rate was not executable at size, and reading 1 overstates the yield.
   Capacity caveat; 2x and 3x costs.
4. Contagion. Failures were correlated, so the null's 95th percentile is too low. Size caveat.
5. The class rule admitted non-dollar or LP assets. The universe table names every asset type 1 and every
   `accounting symbols` class.

## What could invalidate it
- The exit index rule on old YTs.
- DefiLlama marks in a failure.
- TVL standing in for liquidity.
- The independence of the null.
- An issuer label that splits one issuer into two clusters (`token:` issuers are the risk).

## Order (at the freeze)
1. Build `universe.csv`, and fill its counts and the power row at its N and K.
2. A second critic reads this draft and the runner.
3. Freeze with `lab.prereg.freeze`. Then a REGISTERED row R549 and the forecasts.
4. One run: `python scripts/run_pendle_pt.py run` (`resume` after a stop).
5. FINDINGS with the by-year table first. A critic reads it before the owner.

## Answers to the critic of draft 1
| Item | Answer |
|---|---|
| 1 exit | The index rule read on Pendle's code; V = ratio / I × p |
| 2-4 identity | Replaced by the exact decomposition on the book's own markets |
| 5 power | Re-simulated on the runner's own `decide` and `null_draws` |
| 6 forecast | Prior by yield bin; base rates cited and set aside with the reason |
| 7 readings | PROMISING on reading 1, CLOSED on reading 2; marks named |
| 8 pause | +1 h, +7 d, +30 d, then 0 or accounting |
| 9 inputs | Accounting file and factory logs hashed; issuer rule in the universe |
| 10 flagged | A name rule for test; the 6 by the on-chain symbols; the 4 "not found" in |
| 11 pre-reads | Disclosed above; known failures marked and reported apart |
| 12 window | The book needs no window; the universe face measure is window-free |
| 13 expiry | `PT.expiry()` on chain |
| 14 gate | Gate 1 window, simulated null, trimmed and leave-two-out, futility label |
| 15 coherence | Truth table; CLOSED on a bound, not a point |
| 16-29 | 16 F and E defined; 17 the 300 are after the non-dollar exclusion; 18 the sUSDe 5 / sUSDS 3 counts come from `pendle_census_summary.py`'s case-folded line (they reproduce); 19 snapshot; 20 deUSD has no series, sdeUSD does; 21 points; 22 Ethereum; 23 sim inputs labelled; 24 forecast by bin; 25 direction; 26 runner never run on a universe market; 27 sources; 28 dates; 29 fee read on the code |

## Trials
One decided. Program trials before: 9,785,839 (`lab.registry.program_trials`, 2026-12-09).

## Inputs
At the freeze, the sha256 of:
- the census, the lists, the factory logs and the accounting file;
- `universe.csv`;
- `scripts/pendle_census_summary.py`, `scripts/run_pendle_pt.py` and `power_sim.py`.
