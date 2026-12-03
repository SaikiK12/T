# Critic report: R542 pick_costs_v1 PREREG (before the freeze)

Scope: `experiments/pick_costs_v1/PREREG.md`, `scripts/run_pick_costs.py`, `tests/test_pick_costs.py`, `coins.csv`,
`entries.csv`, cross-checked against `experiments/carry_reselect_v1/cache/engine/daily.csv` and `trades.csv`, and
`engine/src/spread.rs`. Nothing was fetched, no snapshot exists (`experiments/pick_costs_v1/` has no `snapshots/`), no
PREREG.sha256 sidecar exists yet. The 7 unit tests pass (`PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m unittest tests.test_pick_costs`, OK).

## Findings (ordered by how much they change the verdict)

| # | path:line | quote | problem | fix |
|---|---|---|---|---|
| 1 | PREREG.md:88-95 | `SHA_SCRIPT scripts/run_pick_costs.py` | Inputs block holds placeholders, not sha256. `check_inputs` (scripts/run_clockflow.py:40-50) compares them to real hashes, so `fetch` raises before any pass. | Fill real hashes of the final files as the last edit before `freeze()`; re-hash after any later edit. |
| 2 | scripts/run_pick_costs.py:224, 271 | `check_inputs(LANE / "PREREG.md")` | `lab/prereg.py:28-37` (`verify`, the frozen-spec check) is never called, so editing PREREG.md after the freeze is not caught. | Call `prereg.verify(LANE / "PREREG.md")` first in `main()` for every command. |
| 3 | run_pick_costs.py:63-80, 90; tests 17-25 | `bp is the walk over all shown depth`; test `assertAlmostEqual(bp, 100.0)` with `assertFalse(filled)` | A thin leg is priced on the depth it shows and kept. The true cost of the unfilled part is larger, so thin books are understated, the very books this lane is for. PREREG:46 says the same ("the walk over all shown depth is used and the leg is flagged unfilled") and `unfilled_share` (run:243) is never used in a verdict. Hyperliquid's l2Book shows few levels per side (not checked here), so this bites harder there. | Drop unfilled legs as UNMEASURABLE for their entries (count them), or price the unfilled remainder at a stated penalty. Report the unfilled share per book beside each verdict. |
| 4 | run_pick_costs.py:117-126, 158-161, 169-172 | `return {"error": str(ex)}` | A failed HTTP call returns an error dict; `ob.get("bids", [])` then stores an empty book with no error count. Likewise a failed contract/meta call (146-148) leaves every coin "missing". Nothing counts errors per pass. | Count error responses per pass; refuse the pass (not save it) if the meta call fails or any book call errors. |
| 5 | run_pick_costs.py:205 | `med = t.groupby(["venue", "coin"]).cost_bp.median()` | Median skips NaN, so a coin measured in one of three passes gets a value. PREREG:47 says "the median of its three passes". | Require three valid passes (or at least two, flagged) before a coin gets a cost. |
| 6 | run_pick_costs.py:98; test 43-44 | `if v in TAKER_BP` | A Binance leg is silently skipped, so an entry is priced on one leg. PREREG:48-49 says "Entries with a missing leg are dropped and counted." The code and the PREREG disagree, and the test codifies the code. NW_2026_HL's book cost would be a one-leg figure, about half the book's leg cost, and biased low. | Drop such entries (counted) or label NW_2026_HL's number as a one-leg lower bound in the PREREG text. |
| 7 | PREREG.md:70-72 | "taken down by the median of three passes and by 190-514 entries a book" | Entries share coin costs. Effective N is the distinct coins: 96 (NW_GH) and 173 (R275_BEST) in `entries.csv`. Three passes inside about an hour are one liquidity regime (PREREG:77-78). | Bootstrap over coins for an interval on each book cost; state the effective N; drop the "entries" argument. |
| 8 | PREREG.md:67 | "The coins here are mid-cap alts listed on both venues." | Not true. R275_BEST's 514 entries include BTCUSDT, ETHUSDT, SOLUSDT, BNBUSDT and others (17 entries in a large-cap list; `entries.csv`). The 10-25 bp prior was written for alts. | Correct the prior; split the book cost by coin size and report both. |
| 9 | PREREG.md:50-51 | "A €2,000 stake at leverage 1 puts $170-330 on each leg of a K = 3 book" | Engine leg notional is capital/(2K) (`spread.rs:415`; cost × legs / 2K). For K = 3 that is about one-sixth of capital, about $380 at an assumed 1.15 USD per EUR (FX not checked). For R275_BEST (K = 20) it is about $58. The $170-330 range matches no book here. | Size each book at its own stake/(2K). Keep $1,000 only as a stress size. |
| 10 | PREREG.md:51 | "$1,000 is the lab's standard book-walk size" | No path given. | Cite the file or delete the claim. |
| 11 | PREREG.md:63; run_pick_costs.py:243 | "the 7.5 bp Gate fee are reported, not decided" | Gate is one of the two legs of every NW_GH and R275 entry, so +2.5 bp on Gate adds about +1.25 bp to the book cost. The cash margin for NW_GH at $1,000 is 23.0 bp, and the decided verdict uses the favourable 5 bp. The fee source is marked "page UNVERIFIED" (`research/intake/fee_map_20261116_venues.csv:14`), yet PREREG:80-81 presents both as known. | Decide on the adverse 7.5 bp, or report both verdicts in the reading table as a pre-registered sensitivity, and label the fee unverified. |
| 12 | PREREG.md:16-23 | "its turnover and the cost that zeroes them" from `daily.csv` at 1x | Thresholds use in-sample gross. R275_BEST is the best book chosen over the whole window (`carry_reselect_v1/FINDINGS.md:73-74`), and the universe was fixed after reading R275 (FINDINGS:114-115). The lab's own out-of-sample shrink (0.48 for the fixed R275 rule, FINDINGS:73-74; 0.556 pooled, FINDINGS:59) takes R275's cash level to 1.3 bp and NW_GH's to 9.2 bp (recomputed below). | Add a haircut column (shrink 0.5 and the lab's 0.556 and 0.37) and decide the verdict on the haircut column, fixed now. Say which column the verdict uses. |
| 13 | PREREG.md:22-23 | pooled R275 "Break-even 47.9 / Cash 26.2" | The pooled figure hides the year. Per-year cash levels for R275_BEST are 46.1 (2024), 11.5 (2025), 26.0 (2026). For NW_GH: 21.1 (2024), 26.8 (2025). A CLEARS_CASH on the pooled rule can hide a year below 12 bp. | Compute the verdict per year and report the worst year. Require CLEARS_CASH in every hold year for that label. |
| 14 | PREREG.md:58; 16-18, 74 | "book cost < the cost that leaves the bill rate" | The cost is today's snapshot (2026-12-03). The threshold is the 2024-2026 gross. A CLEARS_CASH compares a present cost with a past gross, so it says nothing about a past pick's money. PREREG:74-75 says the FINDINGS will say "today's books", but the reading rule does not. | Add to the reading rule what each verdict allows and does not allow (see the Caveats list below). |
| 15 | PREREG.md:61; 76 | "more than half the book's entries dropped" → UNMEASURABLE | Below half dropped, the verdict is made on survivors. PREREG:76 says delisted coins were likely the thinnest. A CLEARS verdict with 49% of entries dropped is allowed and biased. | CLEARS verdicts need dropped share ≤ 10%, or impute dropped entries at the worst measured cost and report both. |
| 16 | PREREG.md:28 | "on 56 + 54 coins" | `entries.csv` gives 56 unique coins in 2024 and 50 in 2025 for NW_GH (the 2025 label is gate+hyperliquid L14d th20% K5). Also checked: 106 and 84 entries, 190 total; 514 for R275_BEST; 6.0-day median hold for the 2024 K3 book. | Correct to 56 + 50. |
| 17 | run_pick_costs.py:57, 186; `entries.csv` header | `book,year,strategy,coin,long,short` | The engine books legs on entry and exit days (`spread.rs:373, 388, 408`). Entries are filtered on entry date, so the cost is weighted by entry year while the threshold uses legs by day. Exits after the window: 3 of 106 NW_GH 2024 entries; 20 of 152 R275_BEST 2024 entries. `entries.csv` has no dates, so the weighting cannot be audited from the file. | Write entry date, exit date and `forced` into `entries.csv`. Weight each leg-side by its own date (entry or exit) to match the threshold's window. |
| 18 | run_pick_costs.py:256-257 | `json.dump(res, open(LANE / "results" / "summary.json", "w")` | `run()` overwrites results on every call. PREREG:12-13 says "then `run` once", and nothing enforces it. | Refuse if `results/summary.json` exists, as `lab/prereg.freeze` does for the sidecar. |
| 19 | PREREG.md:12-13 | "`--pass 1`, `--pass 2`, `--pass 3` with at least 30 minutes between pass starts" | The 30-minute gap is the only time spread. One hour is one regime, a gap the design calls adequate. | Space the passes over at least two sessions (US, EU, Asia), record the hour, and say the verdict covers one day if they are not. |
| 20 | PREREG.md:58 (and bill at 63, 67) | "CLEARS_CASH ... 4.13%" | The 4.13% is the lab's US T-bill hurdle (`scripts/run_carryhurdle.py:9, 53`), not cited here. A French EUR account's cash alternative is a different rate. | Cite the bill and its currency, and say the comparison is to a USD T-bill. |
| 21 | run_pick_costs.py:148, 165 | `hl_live = {... } if isinstance(hm, dict) else set()` | If the Hyperliquid meta call fails, every HL leg is silently "missing" for that pass. Same risk for Gate's contract list (146). | Refuse the pass if either meta call fails (same fix as row 4). |
| 22 | PREREG.md:45 (fee) | "Hyperliquid 4.5 bp" | The fee map row (`fee_map...csv:7`) is the tier-0 taker with volume conditions. The owner's tier is not stated. | State the tier assumed; the 4.5 bp is a base-tier figure. |

## Checks that passed

- **Thresholds (check 1).** My recomputation from `daily.csv` matches the PREREG to rounding (table below).
- **Engine 1x cost.** The implied cost per leg-side in the daily file is exactly 7.0 bp on every non-zero row (309,416 rows). The PREREG only writes "0.0007" (PREREG:26). Say "7 bp" in the text.
- **Book weighting (check 2).** The engine books 2 leg-sides on entry (`spread.rs:388`), 2 on exit (`:373`), and 2 per still-open pair at the end (`:408`). Every entry therefore has 4 leg-sides with equal notional 1/(2K). The mean over entries of the mean of its two legs is the right weighting, provided the coin costs are right. Forced exits (`forced` flag, 0.7-2.2% of entries here) are charged the same as normal exits by the engine, so the same weighting applies. The window mismatch (row 17) is the only weighting error.
- **Walk sign and units (check 3).** Buy cost is `vwap/mid − 1`, sell cost is `1 − vwap/mid`, both positive when the taker pays. Gate's size × quanto multiplier is base units, and Hyperliquid's `sz` is coins, so notional = price × qty is right in both. Probe of a two-level book: `walk_bp([(100.5,2.0),(120,1000)],1000,100,'buy')` = 1549.6 bp, which matches a hand check (vwap 115.50 on a $1,000 order). Not checked: the Gate multiplier against the live API.
- **Verdict logic (check 4).** Each verdict is reachable: CLEARS_CASH below 23.0, CLEARS_ZERO between, FAILS at or above 30.9, UNMEASURABLE above half dropped. Boundary: cost exactly at the cash level falls to CLEARS_ZERO, consistent with `cost < cash`.
- **Hold windows.** `hold_window` for 2026 ends 2026-10-01 (run_pick_costs.py:48), matching R541's last row.
- **Gate's `quanto_multiplier` and HL depth** are not checked live (no calls were allowed).

## Recomputed thresholds (check 1), from `daily.csv` at 1x, hold windows as in the PREREG

Annualised per day-count (days × 365 basis). Leg-sides per year per unit of capital = Σ legs/(2K) / days × 365.

| Book | Hold | Gross %/yr | Leg-sides/yr | Break-even bp | Cash bp | PREREG says |
|---|---|---|---|---|---|---|
| NW_GH (pooled 2024-2025) | 731 days | 16.08 | 52.06 | 30.9 | 23.0 | 16.08 / 52.1 / 30.9 / 23.0 (match) |
| R275_BEST (pooled 2024-2026) | 1004 days | 9.12 | 19.05 | 47.9 | 26.2 | 9.12 / 19.0 / 47.9 / 26.2 (match) |
| NW_2026_HL (2026) | 273 days | 23.67 | 40.56 | 58.4 | 48.2 | 23.67 / 40.6 / 58.4 / 48.2 (match) |
| NW_GH 2024 | 366 | 19.00 | 70.5 | 27.0 | 21.1 | not in PREREG |
| NW_GH 2025 | 365 | 13.15 | 33.6 | 39.1 | 26.8 | not in PREREG |
| R275 2024 | 366 | 11.12 | 15.2 | 73.4 | 46.1 | not in PREREG |
| R275 2025 | 365 | 6.48 | 20.5 | 31.6 | 11.5 | not in PREREG |
| R275 2026 | 273 | 9.94 | 22.3 | 44.5 | 26.0 | not in PREREG |

Haircut sensitivity (gross × shrink; legs unchanged), from the lab's own shrink values in `carry_reselect_v1/FINDINGS.md`:

| Book | shrink | Break-even bp | Cash bp |
|---|---|---|---|
| NW_GH | 1.00 (PREREG) | 30.9 | 23.0 |
| NW_GH | 0.556 (pooled NW-t) | 17.2 | 9.2 |
| NW_GH | 0.37 (iid-t) | 11.4 | 3.5 |
| R275_BEST | 1.00 (PREREG) | 47.9 | 26.2 |
| R275_BEST | 0.556 | 26.6 | 4.9 |
| R275_BEST | 0.48 (fixed rule, FINDINGS:73-74) | 23.0 | 1.3 |

The 2024 NW pick's 1x net is 14.07%/yr and 2x is 9.13%/yr, as the PREREG says (PREREG:26-27). Matches the engine's net column.

## Caveats the FINDINGS must state (missing from the PREREG text)

- A CLEARS_CASH means: at the snapshot taken, the median taker cost on those coins at the stated size was below the level that leaves the in-sample gross above the bill. It does not mean the pick made money. The gross is in-sample and hindsight-selected (rows 12, 14).
- It does not cover Binance legs (not measured; 451 from this host), capacity, the funding leg's timing, or costs at the moments of forced exits (volatility, not a snapshot).
- It does not cover 2024-2025 costs, which may have been lower or higher; the reading is today's.
- Survivorship: dropped entries are the thinnest (row 15).
- The one-hour time window (row 19).
- The two-leg NW_2026_HL figure is a lower bound (row 6).

## Missing tests (check 6)

1. `prereg.verify` is called and a mutated PREREG.md is refused.
2. A partial-depth (unfilled) leg is dropped or penalised, not priced on its shown depth. (Test 23-25 currently asserts the opposite.)
3. `fetch` parsing: Gate sizes × `quanto_multiplier`; HL `sz`; an error response refuses the pass.
4. `coin_costs`: median over three passes; NaN handling; a coin in one pass is flagged.
5. `book_cost` with a Binance leg drops the entry (test 43-44 asserts the opposite).
6. `hold_window("2026")` and entry on 2026-10-01 (excluded), entry on 2025-01-01 (in 2025).
7. `run()` refuses a second run (no guard exists).
8. A cross-check: book cost from a synthetic book against an engine-style net at known costs (validates the weighting).
9. `mid_mismatch` ignores a coin with only one venue (currently implicit).

## What I could not check

- Live Gate and Hyperliquid APIs: contract multipliers, book depth (Hyperliquid's l2Book level count), the meta endpoints, Gate's fee. No network calls were made, per the room rules.
- The FX rate (1.15 USD per EUR is assumed for row 9).
- The reading chain page (`docs/reviews/reading_chain_20261203.md`) and the Kraken note (`recost_20261130.md`) were not opened, so the "Kraken 15-20 bp" and the "Step 2, the scale" citations are unverified.
- Whether `lab/venues.table()` maps the coins correctly (the mid check is the only guard; I did not run it).
- The 4.13% bill's source beyond the carry scripts' comments.
- The top-coin list in PREREG:31 (1000PEPE, LDO, SEI, REZ, VVV, MAVIA) was not recomputed.
- Whether `daily.csv` rows match the engine binary (I used the file as written).

## Verdict on the design

Do not freeze as written. Rows 1-3 and 6 are blockers: the inputs are placeholders, the freeze is not enforced, thin legs are understated, and the Binance skip is silent. Row 9 (sizing) and row 12 (the unshrunk threshold) change the reading. With the lab's own haircut, R275_BEST's cash level is about 1 bp and NW_GH's about 9 bp, so the prior's 10-25 bp range would mostly FAIL the cash test. The P(CLEARS_CASH) forecasts (0.45, 0.55) were written against the unshrunk thresholds and should be recomputed.
