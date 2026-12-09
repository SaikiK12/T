# Critic of R551 draft 3 (Haiku room, 2026-12-09)

The room's report as returned, verbatim below the line. What I verified myself before acting on it:
- a1, a2: confirmed by my own algebra and the conservation file; the fallback was the rejected first fix for a
  normalised contract with no price at entry. Draft 4 replaces it (`choose_k`).
- a3: the SY decimals are in R549's archive (the critic extracted only the entry cache, so it saw none). Read again:
  atvUSDC `0x4e2c49b5…` is SY 18 / PT 6 / asset 6 / token 18 (not 16); xUSD (entry_units.csv:190) is 6/6/6/6, kd 0.
- d: a reverting `eth_call` on eth.drpc.org answers HTTP 200 with `{"error":{"code":3,"message":"execution
  reverted"}}` (checked 2026-12-09).
- b, e, g, h: answered in draft 4's table; the code changes are tested.

---

CRITIC REPORT, R551 (pendle_pt_fix_v1). Verdict: BLOCKING as drafted.

Scope. I re-read the current versions. The draft and runner changed while I worked (a decimals fallback was added,
files stamped 15:47-15:49), so this review covers the fallback version. I read: DRAFT.md, scripts/run_pendle_pt_fix.py,
tests/test_run_pendle_pt_fix.py, scripts/run_pendle_pt.py, the R549 PREREG and FINDINGS, source/*.sol,
prefreeze/conservation_20261209.txt, prefreeze/entry_units.csv, prefreeze/entry_cache.tar.gz (extracted to the
scratchpad), and data/pendle_census/accounting_20261209.csv. I did not open results/, journal/, reserved/ or
paper_ledger/. No network calls. The 12 fix tests pass.

Recount checks that match the draft: book 203 = 148 measured + 32 (no yield-token price) + 18 (no asset price) + 5 (no
index); measured k: 0 x121, 12 x25, 9 x2; max residual 0.0787, median 1e-5; universe PT decimals equal accounting
asset_decimals on all 55 unmeasured rows.

(a) Units rule. BLOCKING.
1. The draft's "W is right" for xSolvBTC and RLP is contradicted by its own file. DRAFT.md:37-38 says "xSolvBTC (SY 18,
   PT 8) and RLP (SY 18, PT 6) do not: their index is normalised to 10¹⁸, so W is right". The arithmetic
   (SYUtils.sol:16 `(assetAmount * ONE) / exchangeRate`; PendleYieldToken.sol:343) gives whole SY per whole PT =
   10^(PT-SY) * 1e18 / idx_raw. conservation_20261209.txt:14 reads "1 PT -> 1e-10 SY" for xSolvBTC and :15 "1 PT ->
   7.769e-13 SY" for RLP. So R549's W overstates those two by 10^10 and 10^12. mMEV at :12 ("1 PT -> 0.8563 SY") is the
   k=12 case, which is correct.
2. The measured rule is right for a different reason. When 10^k = W_entry/A0, the draft's E = V/A0 equals
   W_exit/W_entry. The unit cancels, and k=0 is correct for normalised contracts because the entry formula equals A0,
   not because W is right.
3. The fallback breaks that. run_pendle_pt_fix.py:120-122 sets k = SY - PT, so E = (W_exit/W_entry) * 10^r with
   r = log10(W_entry/A0) - kd. For an RLP-type contract r is about -12, so E is about 1e-12 and R is about -1. Because
   PT decimals equal asset decimals on all 55 rows, the fallback is exactly the first fix's map (DRAFT.md:11-13
   "valued both PTs at 0"), which the draft rejected.
4. The same contract gets two answers. tests:76-81 gives k=0 for an RLP-like contract with a price at entry. :83-90
   gives E near 1e-12 for the same contract with no price at entry. The unit then depends on DefiLlama coverage that
   day.
5. The "148 of 148" agreement (DRAFT.md:76) says nothing about the fallback's case. The 27 non-zero measured rows sit
   in the 18/6 and 27/18 base-unit groups. No normalised contract with a decimal gap is among the measured rows.
6. The "Decimals k" column (DRAFT.md:70-74) cannot be traced. The entry cache holds no SY decimals() read for any book
   market (0 of 203), yet cached previewRedeem calls use 10^sy_dec with exponents 18 (168), 6 (27), 27 (2), 8 (1). Two
   rows look wrong. entry_units.csv:169 (atvUSDC 0x4e2c49b5, asset 6, I = 1.016e-10): under the base convention this
   needs SY 16 (kd 10), not SY 18 (kd 12), since 18 would mean about 102 asset per SY, so E is off by 100x.
   entry_units.csv:190 (xUSD, asset 6, I = 1.249, normalised-looking, grouped as 6/6 with kd 0): if its SY has 18
   decimals, kd is 12 and the known failure reads as a 1e-12 loss.
7. Price errors are not economics. An A0 or yield-token price off by 3.16x at entry moves k by one and scales V by 10
   for the life of the position. The filter (implied at least 8%) selects the signature of a discounted PT, so
   DRAFT.md:58-62 does not cover the selected population.
8. The threshold lets a 2x (factor 0.3) error pass silently, and the ambiguous band reaches 3.2x. The observed max of
   0.079 makes this minor in practice.
9. The rule can be decided by one artifact. top_trim removes one positive outlier but not a negative one, and
   units_suspect_book lists suspects without gating the verdict.
Fix: drop the fallback; derive the convention from the raw index against 10^(asset-SY) after reading SY decimals; use
the unrounded W_entry/A0 (or E = W_exit/W_entry with cost W_entry); withhold the verdict if any book exit has
|log10 E| > 3; report the bound and fallback verdicts side by side for the 55 positions.

(b) Runner vs R549. BLOCKING for the unimplemented check and the population. Differences beyond units, against
run_pendle_pt.py:578-593: (i) the hit test widens from `== "ok"` to startswith("ok"), so "ok at +7d/+30d" hits get a 7d
read; (ii) a new status "units unread"; (iii) reading 1 is 0 for units-unread markets, which is conservative for
PROMISING; (iv) reading 2 changes for ok exits. Pre-mortem 4 promises a count of new exit reads, but no counter exists.
R549's cache stores only 200s, so every non-200 history, exit or price read is asked again, and each can now succeed
and change the book. The decimals reads are also new. Fix: count and list every network read not in the archive, and
diff hist_status and exit_status against R549's markets.csv before any verdict.

(c) Monkeypatching: OK. compute() resolves market_record and MCOLS as module globals at call time, so the patch takes
effect. summarise() reads only fields the fix sets. summary.json is written twice, which is harmless.

(d) strict(): MINOR. It stops only on status != 200. DefiLlama 200 with empty coins is not stopped, which is correct.
But the a0 read is not wrapped: a 429 on the entry asset price gives a0 None, units_how "decimals (no asset price at
entry)", v1 1.0. The docstring claim "A revert is a 200" is unverified. Cache mixing is OK: keys are sha256(url|data),
the reads are immutable, and the two tars extract into the same raw/ with identical content on shared keys.

(e) DefiLlama block: OK. In the cache, 90 timestamps have both DefiLlama and Blockscout blocks, and all 90 agree
exactly. DefiLlama's lag is 0-13 s over 152 responses. The only guard is timestamp <= ts. Add a max lag (60 s) and
count entries where the block is missing.

(f) Disclosure: MINOR. Missing from "What was seen": the xSolvBTC and RLP redemption values, which contradict the
text; the source of the decimals table; the 90-timestamp block check. The forecast skip's reason "would not be blind"
is wrong: R549's markets.csv is on disk, so R551's verdict is nearly computable. Either label it "not a test" or write
P(PROMISING). Also disclose that the R549 PREREG cites PendleYieldToken.sol main (sha d390a356..., lines 403-406) while
source/ is the deployed YT (sha 53b8f614..., lines 343 and 391).

(g) Tests: MINOR. All 12 pass. Missing tests that matter, in order: (1) a 429 on the entry asset price must stop the
run; (2) a normalised contract with a decimal gap and no price must not take the decimals; (3) previewRedeem reverting
at entry; (4) an ambiguous unit with k != 0; (5) an ok +7d/+30d exit rescaled; (6) block_at returns a block with
timestamp > ts gives None; (7) an end-to-end run() on a fake archive; (8) strict on a 4xx and on a non-200 eth_call.

(h) Other. BLOCKING: the Inputs table is PENDING, and the runner refuses to run without it. It must include
run_pendle_pt.py, universe.csv, results/raw.tar.gz, prefreeze/entry_cache.tar.gz, the runner, tests and
conservation_check.py. MINOR: DRAFT.md:105 cites "sDAI 1.184" as the ratio, but conservation :6 gives ratio 1.0 and
1.184 is the index. Python round() ties to even.

| Item | Verdict | One-line fix |
|---|---|---|
| a1 units rule: "W is right" for xSolvBTC/RLP | BLOCKING | Correct the claim; base the unit on E = W_exit/W_entry with cost W_entry. |
| a2 decimals fallback on normalised contracts | BLOCKING | Remove it, or classify convention from the raw index vs 10^(asset-SY). |
| a3 untraced decimals; atvUSDC :169 and xUSD :190 | BLOCKING | Archive the SY and PT decimals reads, regenerate the table, check :169 and :190. |
| a4 price-driven k flips; rounding | BLOCKING | Use the unrounded W_entry/A0 and withhold the verdict if any book exit has |log10 E| > 3. |
| b runner vs R549; unimplemented new-read check | BLOCKING | Count every read not in the archive; diff against R549 markets.csv before the verdict. |
| c monkeypatch | OK | None. |
| d strict() on the a0 read; revert status | MINOR | Wrap the a0 read; verify one revert call returns 200. |
| e DefiLlama block | OK | Add a 60 s max lag and count missing blocks. |
| f disclosure; forecast skip | MINOR | List the conservation output and the decimals source; "not a test". |
| g test coverage | MINOR | Add the 8 tests, starting with the 429 on the asset price. |
| h inputs; sDAI mislabel; gate on suspects | BLOCKING | Fill the Inputs table; fix the sDAI line; gate units_suspect_book. |
