# PREREG: pendle_pt_fix_v1 (R551). R549's frozen rule with the exit valued in each market's unit

**Status: frozen 2026-12-09 from draft 5, registered as R551.** **Not a test:** a seen-data
correction of R549 (ARTIFACT, `experiments/pendle_pt_v1/FINDINGS.md`). Everything is R549's frozen rule
(`experiments/pendle_pt_v1/PREREG.md`, sha256 09bbd60d…, and `scripts/run_pendle_pt.py`) except one step: the unit
in which the exit value is read. Draft 3 was read by a critic (`docs/reviews/room_20261209/critic_r551_draft.md`, 5
blocking items), and draft 4 by a second pass (`docs/reviews/room_20261209/critic_r551_draft4.md`, 4 blocking
items); this draft answers both (tables at the end).

## What was seen before this freeze (all of it)
- **R549's run** (FINDINGS, "What was seen"): the printed headline (PROMISING, n 203, Y_book 1.45 × 10¹³, the null's
  percentiles), the index, decimals and exit value of the eight largest and five smallest positions, and the count
  of mis-scaled markets. The by-year table and any corrected yield were never computed. R549's `markets.csv` is on
  disk, so R551's verdict is nearly computable from it: this round is a correction, not a test.
- **My first fix** (`I = raw / 10¹⁸ × 10^(SY decimals − asset decimals)`) was run on two matured markets outside the
  universe, xSolvBTC (market `0x02972d8f…`) and RLP (`0x3f94391a…`). It valued both PTs at 0, where R549's code gave
  V / A_exit = 1.00 and 0.997. Nothing of the universe was valued with it.
- **A conservation check** at the latest block on ten universe markets (two per decimals type) and the two outside
  ones (`prefreeze/conservation_20261209.txt`, script beside it). It reads the SY each YT holds against the SY it
  owes, and what one declared whole PT (10^PT decimals raw units) redeems to now: 0.9987 S*USDT, 1.0 aEthUSDT,
  0.8446 sDAI, 42.42 fUSDC, 0.8414 ctsUSDe, 1.0 ctUSDe, 0.8563 mMEV, 0.8615 mEDGE, and **10⁻¹⁰ xSolvBTC and
  7.77 × 10⁻¹³ RLP**. That is the current state of ten universe SYs after expiry, which is outcome-adjacent: all ten
  redeem normally today. Their exit values at the frozen read (+1 h) were not computed.
- **The unit of every market with a book entry**, from entry reads and decimals only:
  - draft 3's measurement (`prefreeze/entry_units.csv`, by `prefreeze/entry_units.py`);
  - this draft's (`prefreeze/units_by_market.csv`, by `prefreeze/units_by_market.py` with the runner's own
    `entry_reads`, `decimals_k` and `choose_k`).

  Neither makes or uses an exit read. The SY decimals come from R549's cached reads (`raw.tar.gz`), the PT decimals
  and every entry read from `prefreeze/entry_cache.tar.gz`. Counts are below.
- **The entry block.** On 90 entry times with both a DefiLlama and a Blockscout block in the caches, the two agree
  exactly (the critic's count); DefiLlama's block lags its timestamp by 0-13 s.

## The change
- **Pendle's arithmetic is in raw units** (verified source of the deployed YT
  `0xce63379420e19005cf8cfcde412aca4d0ae10dc4` on Blockscout, compiler 0.8.24, copied to `source/`; R549's PREREG
  quoted the same functions from `main`, sha d390a356…, at other line numbers):
  - `_pyIndexCurrent` sets `PMath.max(IStandardizedYield(SY).exchangeRate(), _pyIndexStored)`
    (`source/PendleYieldToken.sol:391`);
  - `_redeemPY` pays `syToUser = SYUtils.assetToSy(indexCurrent, amountPY)` (`:343`);
  - `assetToSy` is `(assetAmount * ONE) / exchangeRate` with `ONE = 1e18` (`source/SYUtils.sol:5,16`);
  - the SY standard says "exchangeRate * syBalance / 1e18 must return the asset balance of the account"
    (`source/IStandardizedYield.sol:96`).
- **The raw identity holds on every type** (conservation file): the SY each YT holds covers the PT it owes, 1.00-1.41
  on all twelve markets.
- **What R549 got wrong, exactly.** R549's E = W_exit / A₀ with W = ratio / (raw / 10¹⁸) × p. One declared whole PT
  redeems to 10^(PT − SY decimals) × 10¹⁸ / raw SY, so W equals that value times 10^(SY − PT decimals) = 10^kd.
  - A **standard** SY (Midas mMEV and mEDGE: SY 18, PT 6; Flux fUSDC: 8/6; Concrete ctsUSDe: 27/18) gives its index
    in asset base units, so its A₀ is the price of one declared whole asset and W is 10^kd too large.
  - An SY that **normalises** its index to 10¹⁸ while its PT declares fewer decimals (xSolvBTC 18/8, RLP 18/6) makes
    W too large by the same 10^kd as a value per declared PT. But the pool, the entry price and A₀ then all refer to
    the SY's own 18-decimal unit, so W and A₀ are in the same unit and E = W / A₀ is right. R549's code was right on
    them because the unit cancels, not because W is right (critic a1). Their PT supply reads 1.5 × 10⁵ and
    4.09 × 10¹⁰ declared whole PTs.
  - So the unit k that W must be divided by is **one of two candidates, {0, kd}**, kd = SY decimals − PT decimals
    (the PT's decimals are the SY's `assetInfo` decimals, equal on all 203 book markets). With kd = 0 both
    conventions give 0. No decimals field says which convention a contract follows.
- **The rule (R551), in `choose_k`:**
  - **kd = 0: k = 0** ("no decimal gap").
  - **kd ≠ 0: the candidate is chosen by two entry-time reads:**
    - the value: the candidate nearest to log10(W_entry / A₀), with W read at the entry block exactly as R549 reads
      the exit and A₀ R549's asset price at entry;
    - the index: the candidate that puts the entry index I × 10^k nearest to 1 in log. An exchange rate of a dollar
      wrapper is of order 1 (0.02 for a Compound-style share, 100 for a $100 share), and the two candidates are at
      least 10² apart.
  - Both agree: that k. They disagree, or a read sits exactly midway between the candidates: **"ambiguous", the
    bound.** One only: that one. Neither (or decimals unread):
    **"units unread", the bound.** The bound is reading 1 = 0 (status "units unread") and reading 2 = the unitless
    accounting value A_exit × exchangeRate / I, or par when nothing was read.
  - **V = W_exit / 10^k** for every exit that went through W ("ok", "ok at +168h", "ok at +720h"). Reading 2's
    accounting value is a ratio of two reads on one scale and does not move.
  - **Price errors cannot flip k.** The candidates are 10² to 10¹² apart, so A₀ or a yield-token price must be off by
    10× or more to move the value's choice, and the index must then agree with it (critic a4, a7).
  - **A market with no entry** is outside the book. Only the universe's context statistics (`universe`, by-year
    `h_universe_v1`, `L_universe_v1`) read its value; it takes `choose_k` with the exit index in place of the entry's,
    so those context values change from R549's wherever the index is far from 1 (declared; the decision does not
    read them).
- **Draft 3's decimals fallback is withdrawn** (critic a2). For a normalised contract with a decimal gap and no price
  at entry, it gave E ≈ 10⁻¹², the rejected first fix. The index now decides that case
  (`test_normalised_index_with_no_price_at_entry_takes_the_index`).
- **Guards against a second error** (critic a4, b):
  - **The verdict is withheld** ("WITHHELD", with the frozen rule's verdict kept as `verdict_rule`) when one of
    three gates fires:
    - **E gate** (`unit_suspect`): a book exit that went through W reads E above 10 (nothing real pays ten times its
      asset), or below 10⁻⁶ without the entry reads confirming its unit. Confirmed means W_entry / A₀ within 10× of
      10^k or, with no value read, the entry index × 10^k within 10³ of 1 (`anchored`). A wrong k with a gap of 7
      or more moves E by at least 10⁷, out of the window. A dead token whose unit was confirmed at entry is a real
      loss: it is counted (`n_dead_anchored_book`) and kept, not withheld (second critic, 4a).
    - **Small-gap sensitivity** (`flip_small_gaps`): with a gap of 1 to 6, a wrong k leaves E inside the window, so
      the E gate cannot see it (second critic, 1b and 4b: `choose_k(2, 1.5, 0.05)` agrees on a wrong 2). Every book
      exit through W with such a gap gets the other candidate, and R549's `summarise` decides again. A different
      verdict withholds. Before the freeze one book market has such a gap (Flux fUSDC, 8/6, k 2 by the index).
    - **Diff gate** (`diff_vs_r549`): the history status, entry time, entry how, or the exit status as R549's code
      gives it (before the unit, kept as `exit_status_r549`) differs from R549's `markets.csv` on a book row.
      Draft 4 mapped "units unread" to "ok", which would have flagged every unread unit whose R549 exit was "ok at
      +168h" (second critic, 2).
  - **Every request that reaches the network** is listed in `results/new_reads.csv` (the cache stores only 200s, so
    any of R549's non-200 reads would be asked again; each is visible there and in the diff).
  - **A failed entry read** (not 200 after the retries), the asset price at entry included, stops the run, and
    `resume` asks again: a transient error is not a loss. A revert answers HTTP 200 with an error body, and R549's
    `eth_call` reads it as None: `prefreeze/revert_check.py` (USDC's proxy, selector 0xdeadbeef) and its output
    `prefreeze/revert_check_20261209.txt` ("execution reverted", code 3).
  - **The entry block** comes from DefiLlama's `block/ethereum/{ts}` (Blockscout answered 429 under load), refused if
    its timestamp is more than 60 s before the entry time.
  - R549's stale-mark check runs on "ok" exits only, as in R549 (draft 3 had widened it).

## Units seen before the freeze (entry reads and decimals only; `prefreeze/units_by_market.csv`)
The 203 book positions (type 0, with an entry):

| SY / PT decimals | Positions | k by | k |
|---|---|---|---|
| 18 / 18 | 140 | no decimal gap | 0 |
| 6 / 6 | 29 | no decimal gap | 0 |
| 18 / 6 | 25 | value and index (agree) | 12 |
| 18 / 6 | 6 | index (no yield-token price at entry) | 12 |
| 27 / 18 | 2 | value and index (agree) | 9 |
| 8 / 6 | 1 | index (no yield-token price at entry) | 2 |

- None is ambiguous and none unread.
- The 7 index-only positions: Flux fUSDC (entry index 2.15 × 10⁻⁴, so 0.0215 USDC a share at k = 2), Aarna
  atvUSDC (1.016 × 10⁻¹⁰, so 101.6 USDC a share at k = 12; its SY reads 18 decimals, not 16 as the critic asked),
  Midas mHYPER and mAPOLLO, Almanak alUSD and Makina DUSD ×2 (1.00-1.02 × 10⁻¹², so about 1.0 at k = 12).
- On draft 3's 148 positions measured by value, |log10(W_entry / A₀) − k| has median 0.000, 99th percentile 0.007 and
  maximum 0.079.
- No book market is a normalised contract with a decimal gap: the outside markets (xSolvBTC, RLP) are the only ones
  seen. The rule covers them in the tests and on the end-to-end run.

## Unchanged from R549 (its PREREG, cited by section)
- **Universe:** `universe.csv`, a byte copy of R549's (same sha256 d5ad4111…).
- **Data, history, the exit reads, the pause waits, the two readings, the marks:** R549's "Data" and "The exit"
  sections. R549's responses are re-read from its archive and the entry reads from `prefreeze/entry_cache.tar.gz`.
- **The book rule, the cost, the return, the statistics:** R549's sections of those names.
- **The decision:** R549's truth table and null (`decide`, `null_draws`, seed 549): PROMISING on reading 1, CLOSED
  at this rung on reading 2, CLOSED (promise) when Y_promised < 1.52, otherwise OPEN; withheld as above.
- **Power:** R549's table. The change cannot add power; it removes a unit error.
- **End to end before the freeze** (L102, L103): draft 3's runner ran on a scratch lane holding only the two outside
  markets, through the extraction, the patched record, `compute` and `summarise`. Both were measured at k = 0 where
  the decimals said 10 and 12, and both PTs came out at par against their asset at exit (V / A_exit 1.002 and 0.997).
  Draft 4's runner is run the same way before the freeze.

## Forecast
None. This is not a test (above), so no probability is written or scored.

## Pre-mortem: it failed because…
1. **A unit chosen wrong.** Both entry reads agreed on a wrong candidate. Check: the E gate (gaps of 7 or more), the
   small-gap sensitivity verdict (gaps of 1 to 6), and the index-only positions' E listed one by one in FINDINGS.
2. **A second unit error** in the ratio or the prices. The ratio is previewRedeem(10^SY decimals) / 10^token decimals,
   whole tokens per whole SY: 1.0 for sDAI and ctUSDe, and 1.185 aEthUSDT per SY on the conservation file. The
   index is the other quantity (sDAI 1.184). Prices are DefiLlama's per whole token.
3. **R551 differs from R549 in more than the unit:** a read asked again. Check: `new_reads.csv` and the diff gate.
4. **A transient failure absorbed as a value:** every entry read is strict; the exit reads are R549's own.
5. **An SY whose convention changed** between entry and exit (an upgrade). Not checkable from these reads; the E
   gate catches a change of 10⁷ or more, not a smaller one.

## What could invalidate it
- Everything under R549's "What could invalidate it".
- An SY whose unit changes during the market's life.
- A wrapper whose share price misleads the index: for a standard SY the index picks kd only while the share is
  worth less than 10^(kd/2) asset units (10⁶ at kd 12, 10 at kd 2), and for a normalised SY it picks 0 only while
  the share is above 10^(−kd/2). Outside those, the index disagrees with the value and the market takes the bound;
  with no value read, it takes the wrong k. Before the freeze the index-only shares are 0.0215, 101.6 and 1.00-1.02
  (table above), inside both limits.

## Order (at the freeze)
1. The critic re-reads the draft and the runner (two passes before the freeze; answers below).
2. Freeze with `lab.prereg.freeze`; a REGISTERED row R551; lane family vaults.
3. One run: `python scripts/run_pendle_pt_fix.py run` (`resume` after a stop).
4. FINDINGS with the by-year table first, the unit counts, the index-only positions, `new_reads.csv` and the diff. A
   critic reads it before the owner.

## Answers to the critic of draft 3 (`docs/reviews/room_20261209/critic_r551_draft.md`)
| Item | Answer |
|---|---|
| a1 "W is right" | Rewritten: W is 10^kd too large on both conventions; on normalised ones A₀ is in the same unit, so E is right |
| a2 decimals fallback | Withdrawn; candidates {0, kd}, chosen by value and index; disagreement takes the bound; test added |
| a3 decimals traced | `units_by_market.csv` lists SY and PT decimals per market; atvUSDC's SY is 18 (read); xUSD is 6/6 (kd 0) |
| a4 price-driven flips | k only from {0, kd}, at least 10² apart; withheld gate on E outside [10⁻⁶, 10] |
| b new reads, diff | `new_reads.csv`; `diff_vs_r549` gates the verdict; R549's "ok"-only hit test restored |
| c monkeypatch | No change |
| d strict on A₀; reverts | A₀ read is strict (test); a revert is HTTP 200 (checked) |
| e block lag | 60 s maximum (test); the 90-time agreement disclosed |
| f disclosure, forecast | Conservation values, decimals source and block check disclosed; "not a test", no forecast |
| g tests | 17 tests: index without price, previewRedeem revert, disagreement, ok after a pause, A₀ 429, lag, diff |
| h inputs, sDAI | Inputs table filled at the freeze; sDAI's 1.184 is the index, named so |

## Answers to the second critic (draft 4; `docs/reviews/room_20261209/critic_r551_draft4.md`)
| Item | Answer |
|---|---|
| 1a agree cases | No change |
| 1b wrong k at gaps 2-6 survives both reads and the E gate | Small-gap sensitivity verdict (above); the claim that the E gate catches every wrong k is withdrawn; test added |
| 1c an exact tie picks 0 | A tie is "ambiguous", the bound (test) |
| 2 diff maps "units unread" to "ok" | The diff compares `exit_status_r549`, the status R549's code gave before the unit (test with "ok at +168h") |
| 2b R549 column types | Checked on R549's `markets.csv` before the freeze: `entry_ts` is an integer string on all 206 filled rows (143 empty); `hist_status` is "200" or "404" |
| 3 no-entry context values change | Declared above |
| 4a a dead token withholds the whole run | Below 10⁻⁶ withholds only when the entry reads do not confirm the unit; a confirmed dead token is counted and kept (test) |
| 4b the gate cannot see k off by 10²-10⁶ | The small-gap sensitivity verdict is that gate |
| 5 Inputs | Filled at the freeze, with R549's `markets.csv` and PREREG added |
| 6 revert check not archived | `prefreeze/revert_check.py` and its output |
| garbled wrapper sentence | Rewritten under "What could invalidate it" with the 10^(kd/2) limits |

Tests: 19 (`tests/test_run_pendle_pt_fix.py`), R549's 20 unchanged. End to end on the two outside markets with
draft 5's runner: k 0 by value and index on both (gaps 10 and 12), no unit suspect, and the diff gate fires as it
should, since neither market is in R549's `markets.csv`.

## Trials
One decided. Program trials before: 9,785,840 (`lab.registry.program_trials`, 2026-12-09).

## Inputs
The runner refuses to run if any of these changed (`check_hashes`).

| File | sha256 |
|---|---|
| `scripts/run_pendle_pt.py` | 8677b625f0021bf97d362fc6cb45c76e59f8b4aa50fadda12bd63f3ab26b18a0 |
| `scripts/run_pendle_pt_fix.py` | 850296bf24bd46ac9963584ef71edc5a237892b0901323a38bd4ec274ed867e7 |
| `tests/test_run_pendle_pt_fix.py` | e43c4566e8be2ff26588c2e1d99708a7bfc0883f49a85b4dd241a2d8a0b1001d |
| `experiments/pendle_pt_fix_v1/universe.csv` | d5ad4111e32a656f9d960aa5cea9818150dee95999609ffebe1e02c1d83b557f |
| `experiments/pendle_pt_v1/results/raw.tar.gz` | 9160ab04274229bcd506d7ba9accb60eaa12209ebf9c0f75e50fc3f8c94a92a3 |
| `experiments/pendle_pt_v1/results/markets.csv` | a38a0950c392bf9cf90a787f8d5a88ef91ad2ac7019287a7d7de35a352b1d5e7 |
| `experiments/pendle_pt_fix_v1/prefreeze/entry_cache.tar.gz` | 52eff96a9d01f164b2f4f93c2acb9aa7ae708e1d56e508a2527266a271337310 |
| `experiments/pendle_pt_fix_v1/prefreeze/units_by_market.csv` | 766f6aeafdd35a6dcd7c07452b98b213363b47444df5f8a722aff99020eb5c28 |
| `experiments/pendle_pt_fix_v1/prefreeze/units_by_market.py` | cac583dcfa81ddab9670ae222515a232ad1ede2e448a7fe0cd3c2bc019466850 |
| `experiments/pendle_pt_fix_v1/prefreeze/entry_units.csv` | 91accbcf93236e2a9f5eafaf6893c100fa30b2edc9f4ef9d4028cf5bdaa39a48 |
| `experiments/pendle_pt_fix_v1/prefreeze/entry_units.py` | 6ec840794795796bd9d2ece567d965489e0349345f7f322d5879b58500b1c8c4 |
| `experiments/pendle_pt_fix_v1/prefreeze/conservation_check.py` | 6181953d260eb24fe5e447417b40c87ae9645a4ea9d7b632338665cce2b22990 |
| `experiments/pendle_pt_fix_v1/prefreeze/conservation_20261209.txt` | 959aeaad8c219aa4d143819d8ad29fabfa0bbb186348e2d383abdfa54b77c7f4 |
| `experiments/pendle_pt_fix_v1/source/PendleYieldToken.sol` | 53b8f6144c4947029fd46e12a737cb2c902379f987acfae9bfcff440f6f424ea |
| `experiments/pendle_pt_fix_v1/source/SYUtils.sol` | 25af0a883e174b713a88296b97998bb323ab79356d65cb50f3c7adcef91158c3 |
| `experiments/pendle_pt_fix_v1/source/IStandardizedYield.sol` | 8cd77b9c8bd5f6c973ee12ce90010a76a1ab519c1c341af6f6618d5472398b04 |
| `experiments/pendle_pt_v1/PREREG.md` | 09bbd60d225b32e4c3ffdd7dd910756968ab339c27ed875752bbbe97d6949954 |
| `experiments/pendle_pt_fix_v1/prefreeze/revert_check.py` | 38592b59bab9291800c896ef2e3ee07c1b423c1bb691c9b4dbf8fc905bd41d6a |
| `experiments/pendle_pt_fix_v1/prefreeze/revert_check_20261209.txt` | 7903f0ac3ec3d31e6fcea7924d3310d5132478d262af258f11c10fd4fab537b6 |
