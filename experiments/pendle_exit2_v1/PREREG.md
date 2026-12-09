# PREREG: pendle_exit2_v1 (R554). A second exit price for R551's 29 unpriced PT exits: on-chain DEX quotes

Registry: R554

**Status: draft 1, to be frozen with `lab.prereg.freeze` after a Haiku critic reads it and the runner.**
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
  is Curve's sUSDe/sDAI pool: 1.1323 USD per sUSDe against DefiLlama's 1.1403 (−0.70%). 39 s for the position.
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
     aggregator could get at that block). V_dex = ratio / I × p_dex / 10^k: R551's formula with p replaced.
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
- **Pools the source cannot see:** GeckoTerminal's first page only (20 pools); pools it no longer lists; Uniswap v4,
  Fluid, Balancer, Ekubo and every other type are not quoted. A yield token traded only there stays unpriced.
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
- **What the verdict can practically never return:** PROMISING. Reading 1′ is at most reading 2′ position by
  position. The null's draws never exceed the promise (2.76), and its q95 sat at the promise in R551 and in every
  draw of the power simulation. Reading 2′ starts from 0.84 with the 29 at their accounting value; to pass 2.76 the
  29 would have to sell about 13% above their accounting value on average (1.92 bp / 0.52 bp per position at full
  weight / 29). The round can move R551 to CLOSED, or leave it OPEN.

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
1. A Haiku critic reads this draft and the runner; answers below; the Inputs table is filled.
2. Freeze with `lab.prereg.freeze`; registry row R554 (family vaults); forecasts F145 and F146.
3. One run: `python scripts/run_pendle_exit2.py run` (`resume` after a stop).
4. FINDINGS, numbers table first, by-year table before the headline; a second critic reads the numbers.

## Trials
One decided. Program trials before: 9,785,841 (`lab.registry.program_trials`, 2026-12-09).

## Inputs
The runner refuses to run if any of these changed (`check_hashes`).

| File | sha256 |
|---|---|
