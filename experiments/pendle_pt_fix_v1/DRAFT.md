# PREREG: pendle_pt_fix_v1 (R551). R549's frozen rule with the exit valued in each market's measured unit

**Status: draft, not frozen (DRAFT.md; the freeze copies it to PREREG.md).** A seen-data correction of R549 (ARTIFACT, `experiments/pendle_pt_v1/FINDINGS.md`),
not a blind test. Everything is R549's frozen rule (`experiments/pendle_pt_v1/PREREG.md`, sha256 09bbd60d…, and
`scripts/run_pendle_pt.py`) except one step: the unit in which the exit value is read.

## What was seen before this freeze (all of it)
- **R549's run** (FINDINGS, "What was seen"): the printed headline (PROMISING, n 203, Y_book 1.45 × 10¹³, the null's
  percentiles), the index, decimals and exit value of the eight largest and five smallest positions, and the count
  of mis-scaled markets. The by-year table and any corrected yield were never computed.
- **My first fix** (`I = raw / 10¹⁸ × 10^(SY decimals − asset decimals)`) was run on two matured markets outside the
  universe, xSolvBTC (market `0x02972d8f…`) and RLP (`0x3f94391a…`). It valued both PTs at 0, where R549's code gave
  V / A_exit = 1.00 and 0.997. Nothing of the universe was valued with it.
- **A conservation check** at the latest block on ten universe markets (two per decimals type) and the two outside
  ones (`prefreeze/conservation_20261209.txt`, script beside it). For each it reads the SY the YT holds against the
  SY it owes, and what one PT redeems to now. That is the current state of ten universe SYs after expiry, which is
  outcome-adjacent: all ten redeem normally today. Their exit values at the frozen read (+1 h) were not computed.
- **The unit of every market with an entry** (`prefreeze/entry_units.csv`, made by `prefreeze/entry_units.py`
  with the runner's own `entry_units`): entry-time reads only (the index, previewRedeem and the yield token's price
  at the entry block, and the asset's price at entry). No exit read enters it. Its counts are below.

## The change
- **Pendle's arithmetic is in raw units** (verified source of the YT `0xce63379420e19005cf8cfcde412aca4d0ae10dc4`
  on Blockscout, compiler 0.8.24, copied to `source/`):
  - `_pyIndexCurrent` sets `PMath.max(IStandardizedYield(SY).exchangeRate(), _pyIndexStored)`
    (`source/PendleYieldToken.sol:391`);
  - `_redeemPY` pays `syToUser = SYUtils.assetToSy(indexCurrent, amountPY)` (`:343`);
  - `assetToSy` is `(assetAmount * ONE) / exchangeRate` with `ONE = 1e18` (`source/SYUtils.sol:5,16`);
  - the SY standard says "exchangeRate * syBalance / 1e18 must return the asset balance of the account"
    (`source/IStandardizedYield.sol:96`).
- **The raw identity holds on every type** (conservation file): the SY each YT holds covers the PT it owes, ratio
  1.00-1.41 on all twelve markets.
- **But what a raw asset unit is worth differs by contract.** R549 valued one PT as W = ratio / (raw / 10¹⁸) × p,
  which is right when the index means "asset per SY" in whole tokens.
  - Midas (mMEV, mEDGE: SY 18, PT 6), Flux fUSDC (SY 8, PT 6) and Concrete sUSDe (SY 27, PT 18) follow the standard:
    the index is in asset base units, so W is 10¹², 10² and 10⁹ times the value.
  - xSolvBTC (SY 18, PT 8) and RLP (SY 18, PT 6) do not: their index is normalised to 10¹⁸, so W is right and a
    decimals rule breaks them. The RLP market's PT supply reads 4.09 × 10¹⁰ "whole" PTs.
  - So no decimals field says which convention a contract follows.
- **The rule (R551):**
  - W_t = ratio_t × p_yield,t / I_t, R549's formula, read at block t with R549's functions.
  - **k = round(log10(W_entry / A₀))**: W read at the entry block, A₀ R549's asset price at entry. "measured" when
    |log10(W_entry / A₀) − k| ≤ 0.3, "ambiguous" otherwise (still used, and counted).
  - **V = W_exit / 10^k** for every exit that went through W (status "ok", "ok at +7d/+30d"). The exit's other
    values do not move: reading 2's accounting value A_exit × exchangeRate / I is a ratio of two reads on one scale.
  - **No W at the entry** (a read reverts or is missing, or no price at entry): k falls back to the decimals rule,
    k = SY decimals − PT decimals (the PT's decimals are the SY's `assetInfo` decimals). Every measured book market
    followed it (148 of 148, 27 of them non-zero; table below). The measured k wins where both exist, and the run
    counts where they differ (`n_measured_differs_from_decimals_book`).
  - **A market with no entry** is outside the book. Only the universe's context statistics (`universe`, and the
    by-year `h_universe_v1`, `L_universe_v1`) read its value, so it takes the decimals k ("no entry; decimals").
  - **With neither** (no W at entry and a decimals read missing): the unit is unknown. Reading 1 is 0 (status "units
    unread"); reading 2 is the accounting value, or par if nothing was read.
  - **Why not the bound for every unmeasured market.** 55 of the 203 book positions have no W at the entry, mostly
    because DefiLlama has no yield-token price that day (32) or no asset price (18). The bound would set 55 exits to
    0 for a missing price, not for a missing unit, and decide the verdict by data coverage.
  - **A request that fails at the entry** (not 200 after the retries) stops the run, and `resume` asks again. A
    transient error is not a loss. Blockscout answered 429 under load on 2026-12-09, so the entry block comes from
    DefiLlama's `block/ethereum/{ts}`, which gave Blockscout's block on all three times checked.
- **Why at the entry.** The pool prices a PT in raw asset units through the SY. At the entry the market passed the
  filter (TVL ≥ $2.5m, implied ≥ 8%), so one asset unit valued through the SY and the asset's own price can differ
  only by the unit and the SY's small premium or discount. A power of ten cannot come from economics there: it would
  need the SY worth over 3.16 times, or under a third of, its asset on a day its market traded normally. The unit is
  fixed at the entry, so a loss at the exit stays whole (`test_a_failure_after_entry_is_kept`).

## Units seen before the freeze (entry reads only; `prefreeze/entry_units.csv`)
Made on 2026-12-09 by `prefreeze/entry_units.py` with the runner's `entry_units` before the fallback existed, so its
"units unread" rows are the ones that now take the decimals. The 203 book positions (type 0, with an entry):

| SY / PT decimals | Measured at entry | k measured | Not measurable at entry | Decimals k |
|---|---|---|---|---|
| 18 / 18 | 106 | 0 (all) | 34 | 0 |
| 6 / 6 | 15 | 0 (all) | 14 | 0 |
| 18 / 6 | 25 | 12 (all) | 6 | 12 |
| 27 / 18 | 2 | 9 (all) | 0 | 9 |
| 8 / 6 | 0 | none | 1 | 2 |

- Measured and decimals k agree on all 148 measured positions. None is "ambiguous": |log10(W_entry / A₀) − k| has
  median 0.000, 99th percentile 0.007 and maximum 0.079 (a factor of 1.2).
- Why the 55 are unmeasurable: no yield-token price at entry 32, no asset price at entry 18, no index at entry 5.
- The 7 non-zero fallbacks (Midas mHYPER and mAPOLLO, Almanak alUSD, Makina DUSD ×2, Aarna atvUSDC, Flux fUSDC):
  their issuers' other markets were measured at the decimals k where they exist (Midas 12). An RLP-like contract
  among them would get k too large and read as a near-total loss; FINDINGS lists their E one by one.

## Unchanged from R549 (its PREREG, cited by section)
- **Universe:** `universe.csv`, a byte copy of R549's (same sha256 d5ad4111…).
- **End to end before the freeze** (L102, L103): `run_pendle_pt_fix.run` on a scratch lane holding only the two
  outside markets (xSolvBTC, RLP), through the extraction, the patched record, `compute` and `summarise`. Both units
  were measured at k = 0 where the decimals said 10 and 12, and both PTs came out at par against their asset at exit
  (V / A_exit 1.002 and 0.997). No universe market was valued.
- **Data, history, the exit reads, the pause waits, the two readings, the marks:** R549's "Data" and "The exit"
  sections. Every R549 response is re-read from its cache (`experiments/pendle_pt_v1/results/raw.tar.gz`, extracted
  into `results/raw/`), never asked again; only reads R549 lacks go to the network: the entry reads above and the
  +7 d price of a hit that R549 did not see as a hit.
- **The book rule, the cost, the return, the statistics:** R549's sections of those names.
- **The decision:** R549's truth table and null (`decide`, `null_draws`, seed 549), unchanged: PROMISING on reading
  1, CLOSED at this rung on reading 2, CLOSED (promise) when Y_promised < 1.52, otherwise OPEN.
- **Power:** R549's table. The change cannot add power; it removes a unit error.

## Forecast
None is written. R549's per-market exit values sit in its `markets.csv`: correct on the ~290 markets of equal
decimals, readable by anyone, and its extremes were read. Any probability now would not be blind, so it is not
scored (CLAUDE.md step 4 asks forecasts of tests, and this is a correction).

## Pre-mortem: it failed because…
1. **A unit set wrong at the entry** erased or invented a loss: an SY already 3.16 times off its asset on its entry
   day. Check: the "ambiguous" count (none before the freeze), and each such market by name in FINDINGS.
2. **A decimals fallback on an RLP-like contract** turned a sound exit into a near-total loss (E near 10⁻¹²).
   Check: the 7 non-zero fallbacks' E listed one by one; an E below 10⁻⁶ is a unit, not a default.
3. **A second unit error** in the ratio or the prices. The ratio is previewRedeem(10^SY decimals) / 10^token
   decimals (whole tokens per whole SY), checked on the conservation markets (aEthUSDT 1.185, sDAI 1.184); prices
   are DefiLlama's per whole token.
4. **R551 differs from R549 in more than the unit:** a cached read missing, so asked again. Check: the run counts no
   new exit read for book positions (R549 cached all 203: 174 "ok", 29 "no price").
5. **DefiLlama's entry block** differs from Blockscout's. It only sets the unit, rounded to a power of ten, so a block
   off by minutes cannot change k.

## What could invalidate it
- Everything under R549's "What could invalidate it".
- An SY whose unit changes during the market's life (an upgrade that changes the exchangeRate convention).
- The entry anchor A₀ (DefiLlama) for a mispriced or missing asset: no A₀ means "units unread".

## Order (at the freeze)
1. A Haiku critic reads this draft, the runner and its tests.
2. Freeze with `lab.prereg.freeze`; a REGISTERED row R551.
3. One run: `python scripts/run_pendle_pt_fix.py run` (`resume` after a stop).
4. FINDINGS with the by-year table first, the unit counts and every "ambiguous" market. A critic reads it before
   the owner.

## Trials
One decided. Program trials before: PENDING.

## Inputs
The runner refuses to run if any of these changed (`check_hashes`).

PENDING
