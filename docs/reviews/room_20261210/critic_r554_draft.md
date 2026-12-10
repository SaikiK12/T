# Haiku critic of R554 draft 1 (PREREG, runner, tests), 2026-12-09, before the freeze

Report as returned (the critic wrote nothing under the repo; scratch in /tmp/critic554). My checks follow.

BLOCKING
1. Zero-output quote becomes a price. scripts/run_pendle_exit2.py:136-138 `return [(out_tok, amt * 997 * r_out // (r_in * 1000 + amt * 997))]` has no `if v` guard (quote_v3 :126 and quote_curve :159 have one). second_price accepts p=0, and readings sets v1=v2=0. Reproduced in /tmp/critic554/zero.py. Fix: guard in quote_v2; skip p <= 0 in second_price.
2. Pool dex-id strings unverified, mismatches silent (`DEX_V3 = {"uniswap_v3"}`, `DEX_V2 = {"uniswap_v2", "sushiswap"}`). Fix: census of dex ids in summary.json; check ids against a real GT response before the freeze; blind zone.
3. Unit of two of the 29 unvalidated: accounting price I×10^k/ratio is fUSDC 0.0217 (k=2, index only), eACRED 1,101.6 (k=0, no gap), atvUSDC 102.7 (k=12; a sibling market's DefiLlama price 102.706 supports it). Fix: require an anchor or keep R551's reading, list as "unit unresolved"; print acct in exit2.csv.
4. Inputs table empty, so check_hashes refuses and the unchanged-rule claim has no enforcement. Hash run_pendle_pt.py, R551's markets.csv and universe.csv, prefreeze/*.
5. Blind-zone wording overstated: recomputed null under R551 reading 1, 29 at accounting, 29 at 0.5: q95 = 2.7553 = promise in all three (21-42% of draws at the promise). Say "not in any scenario computed"; q95 drops below the promise once (1-q0)^52 < 0.05, q0 > ~0.055. Arithmetic garbled: 1.92 bp / 15.2 bp per unit uplift on all 29 = +12.6% over accounting. State v1' <= v2' position by position.

MINOR
6. Best-of-pools lifts both readings from stale thin pools, biasing toward OPEN. Pre-declare a deepest-pool or median quote as a sensitivity.
7. Silent no-quote paths: eth_call returns None when a body has neither result nor error; GT 404 passes (a transient 404 becomes "pool list did not answer"); decimals None skipped silently.
8. Curve: MAX_COINS=8 truncates silently; zero-address coins not filtered.
9. Test gaps: zero output, Curve encoding/fallback, quote_v3 calldata, rate limit inside second_price, compute().
10. Verified OK: all 15 selectors match keccak-256; size, readings, gates, strict get, V formula, 0.997 v2 formula; PendleYieldToken.sol:343,391 citation. QuoterV2 address not verified offline.

## My checks and answers
| Item | Checked | Answer |
|---|---|---|
| 1 | Yes, the guard was missing | `quote_v2` returns no quote on 0; `second_price` skips raw_out <= 0; `test_zero_output_is_no_quote` |
| 2 | GT `/networks/eth/dexes` (2026-12-09) lists `uniswap_v2`, `sushiswap`, `uniswap_v3`, `curve` exactly; the USDC pool list showed `uniswap_v3`, `curve` | `dex_census_book` and `dex_census_29` in summary.json; blind zone lists pancakeswap-v3, sushiswap-v3, v4, Fluid, Balancer, Ekubo, Maverick |
| 3 | units_how of the 29: index-only on fUSDC (k 2), atvUSDC (k 12), DUSD (k 12); eACRED is "no decimal gap" (k 0 is the only candidate, R551) | Index-only units need the best quote within [0.1, 10] of the accounting price, else "unit unresolved" (R551's readings kept); `acct`, `anchor` in exit2.csv; test. eACRED's unit has no alternative, so no rule; its anchor is listed |
| 4 | Yes | Inputs table filled at the freeze |
| 5 | Agreed | Wording rewritten with the critic's figures (12.6%) |
| 6 | Agreed | `y_median_pool_v2` (median quoted pool) reported as a sensitivity; it does not decide |
| 7 | Body without result/error: fixed (strict stop, test). GT 404 is not cached, so `resume` re-asks; counted in `n_pool_list_404`. decimals None: an unpriced token out, counted out of `n_quoted` | as stated |
| 8 | Agreed | zero-address coin stops the scan (test); MAX_COINS in blind zones |
| 9 | Partly | tests added for zero output, v3 calldata, Curve zero coin, index-only anchor, median, RPC body; compute() is not tested offline (it needs the network; the format check ran second_price end to end) |
| 10 | QuoterV2 address verified live: it quoted USDC/WETH at block 20,000,000 (PREREG) | none |
