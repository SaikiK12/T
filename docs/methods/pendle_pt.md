# Dossier: Pendle principal tokens (PT) held to maturity

Started 2026-12-09 (rule 16), for register row GE2 and method M508. Sources read: Pendle's PT page (quoted below,
checked by me on 2026-12-08), the room's reader (`docs/reviews/room_20261208/reader_pendle_pt.md`), the only paper
found (arXiv 2610.34930, read in its data and trading sections), and the lab's M508 probe (`registry/methods.csv:415`).

## 1. The instrument, from Pendle's own page
- "Upon maturity, PT can be redeemed at 1:1 for the accounting asset, which appears in brackets at the end of each PT
  name." And: "PT is redeemable 1:1 for the accounting asset, NOT the **underlying asset." Its value will "match the
  value of accounting asset on maturity when redemption is enabled"
  (https://docs.pendle.finance/pendle-v2/ProtocolMechanics/YieldTokenization/PT, fetched 2026-12-08).
- So a PT is a zero-coupon claim on the SY's accounting asset. The page is silent on what happens when the asset
  loses value or redemption is paused. The reader's inference, not a source: PT has no protection of its own and takes
  the asset's loss. That is the risk the question is about.
- Price and yield: with τ years to maturity, PT price in the accounting asset P = (1 + implied APY)^(−τ). The paper
  writes the same relation (arXiv 2610.34930, §3). The swap fee and the on-chain `lnImpliedRate` were not found on a
  fetched page.

## 2. The question and the mechanism
- **Question.** Does a stablecoin PT bought on the agent's filter (liquidity ≥ $2.5m, implied ≥ 8% a year, ≥ 30
  days left; `scripts/live_paper_trader.py:371`) and held to maturity earn more than the stake's break-even (5.55% a
  year, 1.52 bp a day), net of the issuers that fail?
- **Who pays.** YT buyers pay PT holders a fixed rate for the floating yield and the points. A stablecoin PT at 10-24%
  when T-bills pay about 4% carries a spread: points demand, or the price of the issuer's default risk, or both.
- **Barrier.** None: anyone can buy PT. So the spread should be fair pay for the default risk unless points demand
  pushes it higher. Only the realized outcomes of all markets, failures included, can tell.
- **Fermi, assumed.** At 12% locked and 4% cash, the excess is 8% a year. An issuer that fails once in ten market-years
  with a 50-80% loss costs 5-8% a year. The two are of the same size, which is why the sign is open.

## 3. What the field and the lab know
| Source | What it gives | Limit |
|---|---|---|
| arXiv 2610.34930 (Jia et al., Oct 2026): 340 Ethereum markets, Jan 2024 to Jan 2026 | Data "via an automated pipeline interfacing with the Pendle V2 REST API" (§3); a PT buy-and-hold benchmark, median ROI 2.9% on the 181 markets where its own model wins (App. A.4) | The API's universe (survivors), "zero-slippage execution", and B&H reported only on a subset chosen by another strategy. Not an answer to this question |
| M508 probe, 2026-11-11 (`registry/methods.csv:415`) | Ethereum's factories created 668 markets; 160 are unlisted; 48 of those still have Pendle history; 112 return 404, incl. PT-sdeUSD-11DEC2025 | Counts only, no rates or returns read |
| Recorder from 2026-12-08 (`scripts/record_pendle_pt.py`, branch `claude/pendle-data`) | Every active market daily, with PT and asset USD marks and the full listing | Forward only. On 12-08 `markets/all?isActive=false` gave 772 markets on all chains, against 840 expired in M508's probe of 11-11. The endpoints may differ, so whether the list shrinks is not established; the daily listing will show it |
| Reader's incident list (`reader_pendle_pt.md` §3) | Stream xUSD (2025-11), Elixir deUSD (2025-11), Usual USD0++ (2025-01), Resolv USR (2026-03), Ethena's Binance print (2025-10-10) | Mostly news and summaries; no PT loss figure from a primary source |

## 4. The ladder
1. **Rung a, listed markets only (an upper bound).** Each matured stablecoin market from the API, bought on the filter's
   first day and held to maturity, valued at its accounting asset's USD price at maturity. Survivors only, so a FAIL
   here closes the question, and a PASS does not.
2. **Rung b, every market the factories created.** The same rule on the 668 Ethereum markets (and other chains' factories),
   the unlisted ones rebuilt from on-chain events and state. This is the decisive rung. Its route is the scout's report
   (`docs/reviews/room_20261208/scout_pendle_onchain.md`).
3. **Rung c, forward.** The recorder's markets, bought on the filter and marked daily to maturity, with the exit cost
   read from the pool. It cannot see a tail in months; it checks the marks and the execution.
4. **Rung d, the issuer failure rate** (named 2026-12-09 by R549's power table; called "rung c" in a first note
   below and in self-review 6, renamed here so the two do not collide). The rate of durable depegs per issuer-year on
   the population of USD stablecoins that DefiLlama tracks, by mechanism. A book of 40-100 issuers cannot estimate
   it; hundreds can. It shares R549's outcomes, so it is read only after R549's run. The lab does not hold the data
   (`data/defillama/manifest.json` has only `perps`).

### Rung b's route, checked 2026-12-09 (scout's report, key claims re-run by me)
- **What I re-ran on the sources.**
  - **The market universe.** Blockscout's keyless `getLogs` on Pendle's five Ethereum factory addresses gives the
    full creation list. The addresses are from `deployments/1-core.json` in pendle-core-v2-public.
    - v1 returns 38 `CreateNewMarket` logs. The first log's timeStamp is 1669200563, which is 2022-11-23 10:49 UTC
      (saved in the scratch folder `verify_pendle/v1.json`). v4 returns 13.
    - The scout counts 38 + 56 + 13 + 335 + 257 = 699 markets, and my census script dedupes the same 699. M508
      counted 668 on 11-11.
    - The gap of 31 is not reconciled. Markets created since 11-11 may explain part of it. Nor is the scout's 177
      markets absent from both lists against M508's 160 unlisted.
  - **What the 404 says.** M508's row (`registry/methods.csv:415`) is right: 48 of its 160 unlisted markets have
    Pendle history and 112 return 404. An unlisted market (`0x01d143a7…`) returns 120 points of daily history.
    - The 404 body I read is `{"message":"market is unsafe",…}`, an API flag.
    - M508 did not keep its bodies, so whether all 112 of its 404s carry this flag is unknown. The census records each
      body.
    - The flagged markets are still the survivorship case. M508 already found them through the same factory logs,
      and already named the remedy (an archive rebuild). What the body adds is the API's own label, "unsafe".
    - In the scout's sample of 12 unlisted markets, 6 return history (one of them a single day) and 6 are flagged. That
      is too few to size the flagged share.
  - **The xUSD market whose history I read** (`0x577aff6d…`, PT-xUSD-25SEP2025) returns history from 2025-07-11 to
    2025-09-24.
    - Its list record gives the accounting asset as USDC (`0xa0b8…eb48`), with categories `stables` and `points`. It
      matured on 2025-09-25, before xUSD fell (1.26 on 11-02, 0.24 on 11-04, from the scout's DefiLlama read).
    - A rule that redeems at maturity and leaves the asset then took none of the November loss. A holder who kept the
      redeemed xUSD lost about 95%.
    - So the test's exit must be written: redeem at maturity and value at the accounting asset. The loss falls on
      positions open on the failure date.
- **What stays open.**
  - What "unsafe" marks: likely the failed or exploited markets, which are exactly the survivorship gap. It is
    unproven.
  - The archive RPC: eth.drpc.org answered an old-block `expiry()`, an immutable value. On 2026-12-09 I asked it for
    a mutable one, the LP `totalSupply()` of market `0x00b321d8…`, at three blocks. It answered about 11.95 M at
    `0x1390000`, about 12.6 M at `0x13a0000` (2024) and about 3,100 at `latest`. So the free archive serves
    historical state. Its rate limit is still unmeasured.
  - deUSD has no DefiLlama history. The PT-sdeUSD markets need the sdeUSD series, which exists.
- **The order.**
  1. A census: per market, its factory, PT, expiry and API status (200 or flagged). It needs about 700 calls at
     1 s and reads no return, so it is a frame, not a measurement.
  2. A PREREG for rungs a and b together, with the census as the frozen universe.
  3. On-chain state only for the flagged markets that matured after their asset's failure.

### The census, 2026-12-09 (a frame: no price, rate or return read)
`data/pendle_census/census_20261209.csv` (`docs/provenance/pendle_census.json`), from `scripts/pendle_census.py`. The
summary is `scripts/pendle_census_summary.py`, which applies the class rule below.

| | Markets |
|---|---|
| Created by the five Ethereum factories | 699 (none in two factories) |
| Listed by Pendle (`isActive` true or false), all with history | 522 |
| Unlisted, with history | 55 |
| Unlisted, 404 "market is unsafe" | 118 |
| Unlisted, 404 "Market with id … not found" (a second 404 meaning) | 4 |
| Stablecoin class (listed 300, unlisted 105), rule as revised after the second critic | 405 |
| Unclassed: no PT symbol came back, all 6 flagged "unsafe" | 6 |
| Stablecoin markets by expiry year: 2024 / 2025 / 2026 / 2027 | 32 / 157 / 171 / 45 |
| … of which flagged (404) | 3 / 34 / 28 / 9 |

The table counts every market the factories created, 2027 expiries included. The frozen universe (matured before the
read date) is a subset of it.

- **Against M508 (11-11):** 668 markets, 160 unlisted, 48 with history, 112 × 404. Today: 699, 177, 55, 122. Every
  count grew, which fits new markets. Whether the 112 are a subset of today's 122 is not checked: M508 kept no list.
- **The flag is not a verdict.**
  - The 74 flagged stablecoin markets include sdeUSD and USD0++. sdeUSD fell to 0.0027 on 2025-11-15 (the scout's
    DefiLlama read; M508: "paused and compensated"). USD0++ is in the reader's incident list for 2025-01, which
    has not been checked on a primary source.
  - They also include assets that are live today: sUSDe 5, sUSDS 3, USDe 2, USDS 1. sUSDe, USDe and sUSDS have
    active listed markets in the same lists file. What the census cannot tell is why those markets were flagged.
    Duplicates are visible: PT-sUSDE-29MAY2025 twice and PT-sUSDS-14AUG2025 twice, each pair created the same day.
    Wrong-SY markets are possible, and the CSV has no SY, TVL or reason to separate them.
  - Among the others are test or spam markets ("What????" 4, "PTEST" 3).
  - So the flag mixes failed assets with duplicates, test markets and markets Pendle never vetted. The bound in
    route (i) cannot treat every flagged market as a failure.
  - Nor can the PREREG look each asset up before the freeze: an asset's state at expiry is the outcome. The bound
    enters every flagged stablecoin market at the filter's floor (implied 8%, full stake). It values each one at run
    time with its accounting asset's USD price at expiry, so a healthy asset costs nothing and a failed one costs its
    loss.
  - An unlisted market's accounting asset is not in the API's lists. The PREREG fixes how it is read (the SY
    contract's asset info on the archive node, or the PT symbol) before any price is read.

### Design notes for the rung a+b PREREG (draft, not frozen, 2026-12-09)
- **Universe.** The census, frozen as a file hash: Ethereum, the five factories, expiry before the read date, and a
  stablecoin accounting asset.
  - A listed market is classed from its `categoryIds`. An unlisted one is classed from its PT symbol against a list
    written before any series is read.
  - **The rule, written 2026-12-09 before any series is read.**
    - A listed Ethereum market is a stablecoin market when its `categoryIds` contain `stables`. In the lists saved in
      `data/pendle_census/lists_20261209.json`, 301 of the 522 listed Ethereum markets do.
    - An unlisted market is one when the asset in its PT symbol (the text between `PT-` and the date) meets either
      test:
      - it equals the name of a listed `stables` market;
      - or it matches `USD|DAI|GHO|FRAX` in any case.
    - Euro and other non-dollar stables are out, because the stake's yardstick is cash in a dollar-pegged asset. This
      applies to listed markets too: stEUR carries `stables` and is out.
    - A `SY-` or `SY ` prefix in the PT symbol is stripped before matching, and names are compared without case.
      Before this fix (second critic, 2026-12-09), PT-SY-mMEV, PT-SY-mEDGE and PT-SY wstUSR were missed.
    - 76 listed stables carry no USD, DAI, GHO or FRAX in their name, so their peg rests on Pendle's label alone.
      Before the freeze, the 52 distinct accounting assets of the listed stables are named from their token records.
      That reads no price.
    - Markets left unclassed by both tests are listed by hand in the PREREG, each with its reason, before the freeze.
- **Rule.** The agent's filter on the first day it is met, then held to maturity.
  - The filter: liquidity ≥ $2.5m, implied ≥ 8%, ≥ 30 days left.
  - The history has `tvl`, not `liquidity`. TVL stands in for liquidity, and the PREREG names it as a proxy.
- **Return in USD, valued at what the holder receives** (corrected 2026-12-09, before any price was read).
  - At maturity one PT is worth one accounting unit, but only by the SY's own `exchangeRate`. Redeemed, it pays
    1 / exchangeRate_T yield tokens.
  - When an issuer fails, that rate can stay frozen. The xUSD SY (`0x9843…1b5e`) still reported 1.266 USDC per xUSD
    on 2026-12-09, while xUSD traded near 0.05 (the scout's DefiLlama read for 2025-12-01).
  - A value in accounting units, (A_T / A_0) / P_0 − 1, would show every such market intact: the failures the test
    exists to count would vanish from it.
  - So the exit value is V_T = (1 / exchangeRate_T) × Y_T, with Y_T the yield token's USD market price on the
    maturity day (DefiLlama). exchangeRate_T is read on the archive node at the maturity block. The return is
    V_T / (P_0 × A_0) − 1, with A_0 the accounting asset's USD price at entry.
  - When the yield token has no market price at maturity (deUSD has none on DefiLlama), its loss is total in the
    bound, and the market is listed by name.
  - P_0 = (1 + implied)^(−τ).
  - The swap fee at entry is assumed at 0.1-0.3% and reported at 1x/2x/3x. Redemption has no fee (assumed, to check on
    Pendle's page).
- **Flagged markets, two routes.**
  - **(i) Bound first.** Assume the rule entered every flagged stablecoin market whose asset failed before maturity, at
    the worst plausible point: implied 8%, the full stake, the asset's own loss.
  - **(ii) Rebuild.** Only if the book fails under (i), rebuild the implied rate and TVL daily from `readState` on the
    free archive node.
  - If the book clears the break-even even under (i), the question is answered without (ii).
- **Statistic.**
  - The excess per market-year over the stake's break-even (5.55% a year), as an overlay on idle cash.
  - Failures cluster by issuer (xUSD and deUSD each back several markets), so the bootstrap is a cluster bootstrap by
    issuer.
  - The by-year table comes first, with the largest issuer's share of the total.
- **Before the freeze.**
  - Count the qualifying markets per year (a count, no return).
  - Write the power, the family's base rate (carry), the pre-mortem and P(PASS) in `registry/forecasts.csv`.

### Draft 2, after the critic (2026-12-09; it supersedes the notes above where they differ)
The full text is `experiments/pendle_pt_v1/DRAFT.md`, and the critic with what I verified is
`docs/reviews/room_20261209/critic_r549_draft.md`. Three changes would each have moved the verdict.
- **The exit is Pendle's code, not the SY's rate.**
  - `PendleYieldToken.sol` (main, read 2026-12-09) redeems a PT at the index max(SY.exchangeRate(), pyIndexStored),
    which never falls (lines 403-406). It takes no fee from the holder (lines 353-362).
  - So V = previewRedeem ratio / index × yield-token price. The notes' 1/exchangeRate_T would have hidden any fall
    in an SY's rate (L101).
  - Paused SYs are tried again at +7 and +30 days.
  - Two readings: a missing price is 0 in the bound and the protocol's value in the generous reading.
- **An exact decomposition on the book's own markets:** Y_book = Y_promised − Y_loss. It replaces Y ≈ ī − h·L/τ̄,
  which mixed two populations, left out the fee and mixed compounding conventions.
- **A simulated null for the decision.** The cluster bootstrap passed 41% at a true yield on the bar (the peso
  problem). The null keeps the book's positions and draws issuer failures with the severity seen. At the bar its
  size is 0.01-0.06.
  - Power is low: 80% needs a true yield near 3 bp a day and about 100 issuers. The round is labelled a futility
    screen. It is still run because it replays the agent's own filter through the failures, which no source has
    done.
- **Next rung (d; first called c), named by the power table:** the issuer failure rate on a population of hundreds
  (DefiLlama's stablecoin series), which a book of 40-100 issuers cannot give.

### R549 and R551: the unit of the exit (2026-12-09)
- **R549 is an ARTIFACT** (`experiments/pendle_pt_v1/FINDINGS.md`). The exit value W = ratio / (index / 10¹⁸) ×
  price assumed the SY's index is "asset per SY" in whole tokens. Standard SYs give it in asset base units ("exchangeRate
  * syBalance / 1e18 must return the asset balance", `IStandardizedYield.sol`), so on 34 book markets W was 10², 10⁹
  or 10¹² too large.
- **No decimals field says which convention a contract follows.** xSolvBTC and RLP normalise their index although
  their PT declares 8 and 6 decimals (L103). Pendle's raw arithmetic stays consistent either way: on twelve markets
  the SY each YT holds covers the PT it owes (`experiments/pendle_pt_fix_v1/prefreeze/conservation_20261209.txt`).
- **The rule kept for this method:** measure the unit per market at the entry, k = round(log10(W_entry / A₀)), with
  the decimals k as a fallback where the entry cannot be priced. On 148 measured book positions the two agree;
  R551 (`experiments/pendle_pt_fix_v1/`) re-runs R549 with that one change.

### R551's rule as frozen, and its result (2026-12-09; supersedes the "rule kept" line above)
- **The rule as frozen** (`experiments/pendle_pt_fix_v1/PREREG.md`): k is one of two candidates, {0, kd} with kd = SY
  decimals − PT decimals. It is chosen by two entry reads, the value (log10 of W_entry / A₀) and the index (I × 10^k
  nearest 1). When the two disagree or tie, the market takes the bound. Draft 3's round(log10) with a decimals fallback
  was withdrawn after the first critic: on a normalised contract with no entry price it reproduced the rejected fix.
- **Guards, each with its blind zone written** (L104):
  - an E gate for gaps of 7 or more;
  - a sensitivity re-decision for gaps of 1 to 6;
  - a diff against R549's own statuses.
- **Result: OPEN** (`experiments/pendle_pt_fix_v1/FINDINGS.md`, after its critic).
  - Promised 2.76 bp a day. Reading 2 kept +0.84 at 1x; its bootstrap by issuer gives 90% −1.88 to +2.71, so it
    cannot be told from cash or the bar.
  - Filter-entered markets (143) kept +2.03 and flag-bound ones (60, delisted from the API) −2.55, so the sign turns
    on the delisted markets.
  - Reading 1 (−14.36) is mostly 29 exits with no price, valued at 0. Reading 2 puts 11 of them at par by default.
  - Priced losses: 6 positions on 4 issuers, all in the November 2025 wave.
  - No forward lane is earned (R552 not opened).
  - The deciding observation is a second exit price (an on-chain DEX quote) for the unpriced and flagged markets.
- **Rung status:**
  - a+b: OPEN at this filter for 2024-2026 Ethereum, the point under cash and the bar but inside the noise.
  - c (forward) not earned.
  - d (R550, the population failure rate) is done: see "Rung d" below; it measures another population.
  - e is new: select issuers by a hazard fitted on a population that holds what Pendle lists ("Rung d" below
    says why R550's is not it), then replay. Register row PT1.
- **What R549's null could not do:** with a small fitted failure rate, more than 5% of null draws have no failure, so
  the q95 is the promise itself. A next rung's null needs an upper tail that is not that point mass.

### R554: a second exit price for R551's unpriced exits (2026-12-10; a sibling session)
- **OPEN, R551 unchanged** (`experiments/pendle_exit2_v1/FINDINGS.md`, read by a critic before the freeze and after
  the run). On-chain DEX quotes priced 7 of the 29 exits; 22 stay unpriced.
- Reading 2 goes from +0.84 to −0.12 bp a day (90% −2.80 to +1.80). 98% of the drop is three quotes, each on one thin
  pool: fUSDC (E 0.118, its unit unchecked: the frozen anchor equals V), and Concrete's ctsUSDe and ctUSDe (0.51,
  0.60, probably one market). Keeping R551's values for those three gives +0.81 (post hoc).
- The source read a false near-total loss on 1 of 96 healthy calibration exits: it errs in the tail, toward a loss
  (L108).
- **Next rung:** Uniswap v4 quotes (174 of the 213 pools listed for the 29 are v4, unquoted), and an independent
  second quote for the three single-pool losses.

### Rung d: R550's population rate, set beside R551 (2026-12-09; outside R550's PREREG, which sets no money consequence)
| Quantity | Value | Source |
|---|---|---|
| Book class (R549's base coins, 33 measured), durable-failure rate per coin-year | main 2.69% (Poisson 0.3-9.7%); carry 3.99% | `experiments/stable_failure_v1/FINDINGS.md:78-79` |
| All 195 entered dollar coins | main 12.6% (8.9-17.3%); carry 13.7% | same, :80-81 |
| Loss a day at rate h and loss given failure L: h × L / 365 × 10⁴ bp | book main 0.37-0.72 (L 0.5-0.97); book carry 0.55-1.06; all coins 1.73-3.36 | computed here |
| R551's promised yield at entry (the filter book) | 2.76 bp a day | `experiments/pendle_pt_fix_v1/FINDINGS.md:19` |
| R551's realized shortfall on reading 2 | 1.92 net: 2.23 of losses less 0.31 of gains above par | `experiments/pendle_pt_fix_v1/FINDINGS.md:53` |

- **The book lost 3-6 times what the book class's rate predicts** (2.23 against 0.37-0.72 bp a day). The two are not
  like for like: R551's losses include partial ones (two YieldFi exits at 0.87) and weight by capital-days.
- **Why, read from the positions** (`experiments/pendle_pt_fix_v1/results/markets.csv`, v2 < 0.9). The priced losses
  are six positions on four issuers: Elixir sdeUSD (two, flag-bound), YieldFi yUSD and vyUSD, Yala YU, Stream xUSD.
  R550's book class holds one of them, deUSD, the base of sdeUSD. YU is in DefiLlama's list under an `ethereum:` prefix
  that the frozen mapping could not read. yUSD, vyUSD and xUSD are not in the list.
- **So R550 measures the listed dollar coins, not what a PT book buys** (leaning, p 0.7). A PT book buys wrappers and
  young yield-bearing dollars, and DefiLlama's stablecoin list mostly leaves them out. The book class's 2.7% is a rate
  for another population. The all-coin 12.6% is nearer the book's realized loss: at L 0.75 it costs 2.6 bp a day.
  The probability is in `registry/forecasts.csv` (F150).
- **Does the implied rate price the hazard?** Post hoc, on the 145 filter-entered rows of `markets.csv` (R551's book
  counts 143 such positions; the two-row gap is not traced here), by tercile of implied rate at entry (8.0-10.0%,
  10.0-13.8%, 13.8% up): 0, 2 and 2 priced failures. Four events cannot say.
- **What this changes for PT1 (rung e).** The hazard must be fitted on a population that holds what Pendle lists:
  Pendle's own underlyings with a price history (the GE2 recorder and DefiLlama's coins API by address), not the
  stablecoin list alone. The covariates to try first are the implied rate at entry, the issuer's age and wrapper
  versus base coin.

### R556: the failure rate of what Pendle's stablecoin PTs pay in (2026-12-10, a sibling session; merged 2026-12-14)
- **Result** (`experiments/pendle_hazard_v1/FINDINGS.md`, read by two critics): 11 failures in 89.5 coin-years of the
  146 yield tokens of R551's 349 markets, **12.3% per coin-year** (Poisson 6.1-22.0%). While the markets were open (the
  exposure a PT held to expiry bore): 7 in 46.8, **15.0%**. R550's book class gave 2.69%; DefiLlama's dollar coins at
  large 12.6%. F150, F156 and F157 resolved yes.
- **The four issuers that cost R551 money are all inside, priced and failing** (xUSD, sdeUSD, YU, yUSD and vyUSD), so
  rung d's question is answered: the population was the wrong token (L110).
- **Translated** (h × L / 365 × 10⁴, outside the measurement): 1.68-3.27 bp a day at the primary rate and 2.05-3.97
  at the live rate, for loss given failure L 0.5-0.97. Both bands contain R551's realized 2.23 bp a day of losses; at
  L 0.75 the live rate leaves −0.31 bp a day against R551's promise of 2.76, before gains above par.
- **Reading for the method:** on the measured hazard, a Pendle stablecoin PT book is paid about its failure risk. Rung
  e (choosing issuers by a fitted hazard) is the only rung left that could leave a margin, and its covariates have 11
  events to learn from. Five of the 11 are the November 2025 wave already in R551.

## 5. Not yet known
- The swap fee and price impact for a 2,000 € buy (pool liquidity is in the recorder).
- Which accounting assets have a USD price series that covers their failure (DefiLlama or an on-chain oracle).
- Whether a French retail client can use the front-end (the owner's access; rule 8).
