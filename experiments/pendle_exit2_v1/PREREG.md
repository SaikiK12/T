# PREREG: pendle_exit2_v1 (R554). A second exit price for R551's 29 unpriced PT exits: on-chain DEX quotes

Registry: R554

**Status: frozen 2026-12-09 from draft 2, registered as R554.** Draft 1 was read by a Haiku critic
(`docs/reviews/room_20261210/critic_r554_draft.md`, 5 blocking items); answers at the end.
R551 (`experiments/pendle_pt_fix_v1`, OPEN) named the decisive missing observation: "A second exit price for the 29
unpriced exits … It replaces both the zeros of reading 1 and the par defaults of reading 2" (its FINDINGS, "What
would decide it"). This round reads that price and applies R549's frozen decision to it. Nothing else changes.

## What the lab already holds (seen before this freeze)
- **R551's FINDINGS, `summary.json` and `markets.csv`** (read in full). The 29 unpriced book exits are known by name,
  with R551's two readings: reading 1 puts them at 0, reading 2 at the accounting value A_exit × exchangeRate / I
  (0.973 to 1.001 of A₀), or par on the 11 whose asset has no price either. Their exit status in R551 is "no price":
  R549's DefiLlama call for the yield token's price at expiry + 1 h (`searchWidth=12h`) answered nothing.
- **Baseline reproduced** from `markets.csv` with R549's `summarise`: reading 1 −14.358867, reading 2 +0.838242,
  OPEN, null q95 on reading 1 2.7553, q05 on reading 2 −1.6481 (equal to R551's `summary.json` to the last digit;
  `test_r551_totals_reproduce`).
- **The three candidate sources**, checked on instruments that are not book positions:
  - GeckoTerminal's pool OHLCV answers "only data from the past 180 days with Public API" (USDC/WETH pool,
    2026-12-09): it would cover 5 of the 29 exits (expiries after June 2026). Rejected.
  - CoinGecko's public `market_chart/range` answers "limited to … the past 365 days" (USDC): 14 of the 29 at most,
    and it needs a coin id per token. Rejected.
  - The archive node `eth.drpc.org` answers `eth_call` at block 20,000,000 (USDC `totalSupply`). On-chain state has
    no date limit: chosen.
- **The quote code paths, on pools that hold no book token,** at block 20,000,000: Uniswap v3 USDC/WETH 0.05%
  (QuoterV2: 1,000 USDC → 0.26145 WETH), Uniswap v2 USDC/WETH (0.26102 WETH), Curve 3pool (1,000 DAI → 999.90 USDC
  and 1,000.79 USDT); the v3 pool before its creation (block 12,000,000) gives no quote; a revert answers HTTP 200
  with `{"code": 3, "message": "execution reverted"}`.
- **One position, disclosed** (`prefreeze/format_check_20261209.txt`): sUSDe expiring 2024-12-26 (market
  `0xa0ab94de…`), a **priced** book exit, not among the 29. GeckoTerminal lists 20 pools, 4 quotes are read, the best
  is Curve's sUSDe/sDAI pool: 1.1323 USD per sUSDe against DefiLlama's 1.1403 (−0.70%). 39 s for the position
  (draft 1's `second_price`; draft 2 adds the zero guard, the anchor and the median, none of which binds there).
- **Power, from R551's data only** (`prefreeze/power_sim.py`, output beside it): with m of the 29 at E = 0.1 and the
  rest at R551's reading 2, R549's rule reads OPEN at m = 0, 2 and 4 and CLOSED at m = 6, 8, 10, 14 and 29 (six draws
  each, all agree). One severe loss costs about 0.47 bp a day of reading 2.
- **No price from the new source has been read on any of the 29.** The runner reads them once, after the freeze.

## The question, the mechanism and the barrier
- **Economic question:** what could a holder of each of the 29 PTs actually get at maturity?
- **Mechanism (copied from the primary record):** one PT redeems to 1/I SY with I = max(exchangeRate,
  pyIndexStored) (`experiments/pendle_pt_fix_v1/source/PendleYieldToken.sol:343,391`), the SY to `ratio` yield
  tokens (`previewRedeem`, R549), so the holder ends with ratio / I yield tokens and V = ratio / I × p / 10^k
  (R551, `scripts/run_pendle_pt_fix.py` docstring). R551 holds ratio, I and k for all 29 (ratio is 1.0 on all 29).
  What is missing is p, the price at which those yield tokens could be sold.
- **Second source:** the price at which the yield tokens sell on Ethereum DEX pools at R551's own exit block, read
  on chain. It is independent of Pendle's API and of DefiLlama's price of the yield token. It is not independent of
  DefiLlama for the token received (USDC, sDAI, …), valued at DefiLlama's price at the exit time, and DefiLlama's own
  price of the yield token, where it exists, may come from the same pools (so the calibration below is partly
  circular).

## The rule (`scripts/run_pendle_exit2.py`)
- **Records:** R551's `markets.csv` read as R549's `summarise` reads it (`load_r551`). R551's results are not
  re-run and not edited.
- **For every book position** (R549's `in_book`: an entry, asset type 0; 203 positions), at R551's exit block
  (`block`, the expiry + 1 h block for all 29):
  1. **Size:** q = 1,000 / (I × 10^k / ratio) whole yield tokens, the tokens whose accounting value is $1,000 with
     the asset at $1. From R551's own reads; no new price. `decimals()` of the token is read on chain (R549's
     `decimals`, at the latest block).
  2. **Pools:** GeckoTerminal's `/networks/eth/tokens/{yield token}/pools?page=1` (today's list, up to 20 pools).
  3. **Quotes**, for each listed pool of a quoted type, selling q tokens for each other token of the pool:
     - `uniswap_v3`: `token0`, `token1`, `fee` read at the block, then QuoterV2 (`0x61fFE014…B21e`)
       `quoteExactInputSingle` at the block, no price limit;
     - `uniswap_v2`, `sushiswap`: `getReserves` at the block, out = q·997·R_out / (R_in·1000 + q·997);
     - `curve`: `coins(i)` (uint256, else int128 argument) for i < 8 at the block, then `get_dy` (int128, else
       uint256 arguments) for each other coin.
     A call that reverts, or a pool without code at the block, gives no quote.
  4. **Value of a quote:** tokens out × DefiLlama's price of the token out at the exit time (R549's `price_at`,
     `searchWidth=12h`); a token out without a price gives no quote. p_pool = value / q, in USD per whole yield token.
  5. **The second price** p_dex is the best p_pool over the quoted pools (what a holder selling $1,000 through an
     aggregator could get at that block). V_dex = ratio / I × p_dex / 10^k: R551's formula with p replaced. A quote
     of 0 tokens out is no quote.
  6. **Unit anchor (L103):** the best quote is divided by the accounting price I × 10^k / ratio (`anchor`, listed per
     position). Where R551 chose the unit by the index alone (fUSDC k 2, atvUSDC k 12, DUSD k 12 among the 29), the
     new price counts only with the anchor in [0.1, 10]; otherwise "unit unresolved" and R551's readings are kept.
     Elsewhere the unit is R551's measured one (or the only candidate, with no decimal gap) and any anchor counts.
  7. **Sensitivity, not deciding:** reading 2′ with the median quoted pool in place of the best
     (`y_median_pool_v2`); the census of GeckoTerminal dex ids over the listed pools (`dex_census_book`, `_29`).
- **The readings with the second price** (R549's names, so its `summarise` reads them unchanged):
  - **reading 1′** (`v1`): DefiLlama's price where R551 had one (174 exits, unchanged), else V_dex, else 0;
  - **reading 2′** (`v2`): DefiLlama's where R551 had one, else V_dex, else R551's reading 2 (accounting value or par).
  - The 174 priced exits keep R551's values: the DEX quote read there is the calibration only.
- **The decision: R549's frozen truth table, called as it is** (`rp.summarise` → `decide`, null seed 549, 10,000
  draws): PROMISING on reading 1′ above the null's q95 with top-trim and leave-two-out at the bar 1.52; CLOSED on
  reading 2′ below the null's q05, or a promise below the bar; otherwise OPEN.
- **The verdict is withheld** (`WITHHELD (…)`, the rule's verdict kept as `verdict_rule`) when:
  - **E gate:** a new exit price gives E = V_dex / A₀ outside [10⁻⁶, 10] (R551's window);
  - **calibration gate:** on the priced book exits where a quote exists, the median |p_dex / p_DefiLlama − 1| is above
    0.02, or fewer than 10 priced exits are quoted.
- **Every failed request stops the run** for `resume` (`get_paced`): any status other than 200, and an RPC error
  whose message does not say "revert" (a rate limit). Passes: GeckoTerminal's 404 (a token it does not list) and a
  revert. Every 200 is cached under `results/raw/` (R549's `cached`), archived as `results/raw.tar.gz`.
- **Outputs:** `results/summary.json` (R549's keys plus `exit2`: counts by status, calibration statistics and worst
  cases), `results/exit2.csv` (the 29, with R551's and the new readings, pool, dex, token out, pools listed and
  quoted), `results/calibration.csv`, `results/by_year.csv`.

## Blind zones (L104), written before the freeze
- **Pools the source cannot see:** GeckoTerminal's first page only (20 pools); pools it no longer lists; every type
  but `uniswap_v3`, `uniswap_v2`, `sushiswap` and `curve` (ids checked on GeckoTerminal's `/networks/eth/dexes`,
  2026-12-09): Uniswap v4, Fluid, Balancer, Ekubo, Maverick, PancakeSwap v3, Sushiswap v3 and the rest. A yield token
  traded only there stays unpriced. Curve pools are scanned to 8 coins; a metapool's underlying coins are not quoted.
- **The index-only anchor** cannot count a real loss below 10% of accounting on fUSDC, atvUSDC or DUSD: such a quote
  reads "unit unresolved" and keeps R551's readings (0 and the accounting value).
- **The best-of-pools choice can read high:** a thin or abandoned pool that no arbitrageur corrected after a failure
  quotes the old price, and the maximum picks it. Every new price is listed with its pool and dex in FINDINGS, and E
  with it. A small-size quote ($1,000) also overstates what a large holder gets.
- **The token out is valued by DefiLlama:** a token out that was failing at the same time carries its DefiLlama price.
- **The E gate** sees a unit error only when it moves E by more than 10× beyond [10⁻⁶, 10]; it cannot see a unit error
  that leaves E inside the window, and it raises a false alarm on a real total loss below 10⁻⁶ (a quote of 0 gives no
  price at all, not E = 0).
- **The calibration gate** reads the median: a minority of bad quotes passes, and it cannot see an error that only the
  failing tokens have (their DefiLlama price is the one missing). It can raise a false alarm when many pools are thin
  and $1,000 moves them more than 2%. It is partly circular: DefiLlama may price from the same pools.
- **The clock:** R551's exit block (+1 h). A failure after it, or a price that recovered after it, is not seen.
- **What the verdict can practically never return: PROMISING** (not in any scenario computed). Reading 1′ is at most
  reading 2′ position by position (`readings`). The null's draws never exceed the promise (2.76), and its q95 sat at
  the promise in R551, in every draw of the power simulation, and in the critic's three recomputations (R551's
  reading 1, the 29 at accounting, the 29 at 0.5). The q95 falls below the promise only when (1 − q0)^52 < 0.05, i.e.
  q0 above about 0.055. And to lift reading 2′ from 0.84 to 2.76 (1.92 bp) the 29 would have to sell about 12.6% above
  their accounting value on average (15.2 bp a day per unit of E on all 29, the critic's figure). The round can move
  R551 to CLOSED, or leave it OPEN.

## Forecast (Ioannidis), written to `registry/forecasts.csv` in the same hour
- Family base rate (vaults): 0 passes of 2 decided (`scripts/base_rates.py`, 2026-12-09); all families 19%.
- Prior on failures among the 29: R551 saw 6 priced failures among 174 priced exits (3.4%); a missing price feed is
  more likely on a failing token, so I take 10-15% of the 29 failed, three to four positions, with partial coverage
  by the pools.
- **F145, P(the verdict reads CLOSED) = 0.12:** CLOSED needs about five or six severe losses found among the 29
  (power simulation), at three to four expected failures with partial coverage.
- **F146, P(at least 15 of the 29 priced by the second source) = 0.45.**
- Not written as rows (the lane has five row ids, F145-F149, and each forecast needs a resolve row): P(PROMISING) about
  0.01 (above), P(WITHHELD) about 0.15 (a thin-pool calibration or an E gate). F147 and F148 resolve F145 and F146.

## Pre-mortem: it failed because…
1. **Most of the 29 stay unpriced** (pools on v4/Fluid, or none): the round then reports coverage, not an answer.
   Accepted: the count is reported, and the still-unpriced keep R551's readings.
2. **A stale thin pool sets the price** of a failed token near par. Check: each new price listed with its pool,
   dex and the number of pools quoted; a FINDINGS line on any price above its accounting value.
3. **A rate limit absorbed as "no quote".** Fixed: the strict get stops the run (test).
4. **A unit error in the quote** (decimals, k). Check: the calibration on the priced exits (same code, same units), the
   E gate, and each new E listed.
5. **The token out is the yield token's own issuer stable** (sUSDaf/USDaf), unpriced or failing together. Check: the
   token out is listed per position.

## What could invalidate it
- Everything in R551's and R549's "What could invalidate it", except the 29 zeros and par defaults this round
  replaces where it can.
- A DEX quote at +1 h is an executable price for $1,000, not what every holder got; redemption through the issuer
  (where open) could pay more or less.
- Today's pool list is not the list at the exit block: a pool created later gives no quote (no code at the block),
  but a pool that existed and was later delisted by GeckoTerminal is missed.

## Order
1. A Haiku critic reads this draft and the runner; answers below; the Inputs table is filled. (Done.)
2. Freeze with `lab.prereg.freeze`; registry row R554 (family vaults); forecasts F145 and F146.
3. One run: `python scripts/run_pendle_exit2.py run` (`resume` after a stop).
4. FINDINGS, numbers table first, by-year table before the headline; a second critic reads the numbers.

## Answers to the critic of draft 1 (`docs/reviews/room_20261210/critic_r554_draft.md`)
| Item | Answer |
|---|---|
| 1 zero output becomes a price | Guard in `quote_v2`; `second_price` skips raw_out ≤ 0 (test) |
| 2 dex ids unverified | Checked on GeckoTerminal's dex list; census in summary.json; blind zone widened |
| 3 units of fUSDC, eACRED | Anchor rule for index-only units; `acct` and `anchor` per position; eACRED has no decimal gap, so k 0 is its only candidate |
| 4 Inputs empty | Filled below |
| 5 wording, arithmetic | Rewritten with the recomputed figures |
| 6 best-of-pools bias toward OPEN | Median-pool sensitivity reported |
| 7 silent no-quote paths | An RPC body without result or error stops the run; GT 404s counted and re-asked by `resume` (not cached) |
| 8 Curve coins | Zero address stops the scan; 8-coin cap in blind zones |
| 9 tests | 5 added (18); `compute` is untested offline, the format check ran `second_price` end to end |

## Trials
One decided. Program trials before: 9,785,841 (`lab.registry.program_trials`, 2026-12-09).

## Inputs
The runner refuses to run if any of these changed (`check_hashes`).

| File | sha256 |
|---|---|
| `scripts/run_pendle_exit2.py` | d9913e8c50469b0269b2292f43f9880aeacdcb3f2c9c0b27cfb645800660cf9d |
| `tests/test_run_pendle_exit2.py` | 47875cdcc9ad0f359b41dc67c52c9c63b65e5ef7aa4cf0836fc8da6005bbd5eb |
| `scripts/run_pendle_pt.py` | 8677b625f0021bf97d362fc6cb45c76e59f8b4aa50fadda12bd63f3ab26b18a0 |
| `experiments/pendle_pt_fix_v1/results/markets.csv` | e70845a99b7b9e48078b9c8fc865f19fe3e4e34c1d9fddf49b4e9f543db2f0a4 |
| `experiments/pendle_pt_fix_v1/universe.csv` | d5ad4111e32a656f9d960aa5cea9818150dee95999609ffebe1e02c1d83b557f |
| `experiments/pendle_pt_fix_v1/PREREG.md` | 3c38c6c8a00119d53c947648a25f619b43b0eaa823ef6402bc57b6a47861834d |
| `experiments/pendle_exit2_v1/prefreeze/format_check_20261209.txt` | 238e4d2a0cfd99996218bc32d5502a590f4e7ff8f0a5b28125a27e1da8bf1708 |
| `experiments/pendle_exit2_v1/prefreeze/power_sim.py` | cc9a1e7aabcc98852270342dffc97fc05433646b01bc2d5c4a0ff5790d4137db |
| `experiments/pendle_exit2_v1/prefreeze/power_sim_20261209.txt` | f238960aee6265bd8d1cb02b0789bc41a945eab7737c4eeb9898c6951913438f |
