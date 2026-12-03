# Critic report: R544 maker_seconds_v1 (room 20261203)

**STEP 0.** The lab has these 259 orders at 5-minute-candle level only (R543, `experiments/maker_latency_v1/FINDINGS.md`) and
has read the limit-fill mechanics (`docs/reviews/room_20261203/reader_limit_fills.md`). `seen_rounds.py --pages "executions"`
lists that reader, `kraken_incidents.md` and five other pages; I read the list, not those pages. No print-level test of
these orders is in the lab, so "new to the lab" holds for the data.

The files changed on disk during the review (PREREG now a 0-trial measurement lane; script verdict is MEASURED; 6 tests
OK). I reviewed the current versions. Dataset facts computed here: 259 targets, 60 coins, 82 days, **254 unique
(coin, day) windows**; mean saving of the targets at lat 0 +28.2 bp, at lat 5 -192.4 bp, drop 220.6 bp per target,
sum/N = 4.616 bp (`run_maker_seconds.py targets`; `load_targets()` on `rows_h6.parquet`).

## Findings, ranked by severity

| # | path:line | quote | problem | fix |
|---|---|---|---|---|
| 1 | experiments/maker_seconds_v1/PREREG.md:54-56 and :46-51; scripts/run_maker_seconds.py:132 | "It gives a stale target its lat-5 cost (a miss), which overstates its cost" | The split's "stale" part is each stale target's full a-b, so it carries the miss value that the PREREG disowns. At the prior median s = 0.31 the stale part is about 1.4 bp with the miss value (s x 4.62) and about 0.2 bp if a stale order's lat-5 value were a taker's 0. The PREREG reads this split (:65-69), so the swing is read. | Give stale targets both values, report the stale part under each, and read only what holds under both. |
| 2 | scripts/pilot_kraken_orders.py:58; scripts/run_maker_seconds.py:175 | `if len(els) < 1000 or not token:` | A short page that still carries a continuation token ends the window as complete (capped False). Truncation is silent. | Stop only when the token is absent or the page is empty; check the count; dedupe execution uids (the probe's `quality()` counts them). |
| 3 | scripts/pilot_kraken_orders.py:28-42, :54 | `els = body.get("elements") or []` | An HTTP 200 error body becomes an empty, complete window. An empty window counts as "lost", and only trips INCOMPLETE above 10% (run_maker_seconds.py:202). A few silent empties bias the lost part and the recovery down. | Raise when `elements` is absent. Record NO_DATA per target, exclude it from numerator and denominator, report its count. |
| 4 | scripts/run_maker_seconds.py:191 | `(res / "started.json").write_text(...)` (before the reads at :192-199) | A failure after this line (receipt mismatch, missing file, parse error) burns the single read with no output. | Write started.json only after all 254 receipts pass and classify finishes. |
| 5 | PREREG.md:27-28, :31; scripts/run_maker_seconds.py:79 | `"stale": bool(pre) and thr(pre[-1][1])` | No print in the five minutes before t0 means not stale. The PREREG never reports the share with zero pre-prints, though the script computes `pre_prints`. The stale prior "40-80%" (PREREG:80) has no measured basis. | Report the zero-pre-print share. Before the freeze, ground the prior in held data: the t0-5 min trade5m candle close against L (R513's `trade5m`, `scripts/run_passive_kraken.py:149`). A longer pre-window must be decided now, since the fetch is after. |
| 6 | scripts/run_maker_seconds.py:86 | `return (not c["stale"]) and c["through_prints"] > 0 and c["last_through_s"] >= lat_s` | Check 2. A bot arriving at t0+l while the last print before l is already through L is marketable and fills at once. With no through print after l it is counted "lost" (:132). This understates the keep. | Count a marketable arrival as kept, or report it as its own part: last print before t0+l strictly through L. |
| 7 | scripts/run_maker_seconds.py:107-108, :202; scripts/run_maker_latency.py:66 | `through = (lo < limit) if sgn == 1 else (hi > limit)` | Check 1. The "exact" claim holds for R543's candle-low fills. Nothing checks that candle lows agree with the prints for the 12,376 orders; only the 259 targets' disagreement is counted (:202). Also the curve at l=0 is not R543's +4.91: stale and no-print targets get b, so curve(0) = 4.91 - (stale + lost at 0). The PREREG has no lat-0 reproduction. | Gate: per fetched window, candle low vs min print in [t0, t0+300 s); above a set share, INCOMPLETE. Assert and report curve(0) = R543 lat-0 saving minus stale(0) minus lost(0). |
| 8 | PREREG.md:51; scripts/run_maker_seconds.py:132 | `**lost**: not stale, and no through print from t0 + 5 s: what latency costs.` | "lost" mixes latency (prints before t0+5 s, none after) with no-print windows (data disagreement), and at l=0 holds everything without a print. The label "what latency costs" overclaims. | Split lost into latency and no-print; read the latency part only. |
| 9 | PREREG.md:65-69 | `A large stale part: ... R514 (live quote) is the only valid measure.` | "Large" and "mostly" have no thresholds; the 2.31 bp yardstick survives only in the forecast (:86). "Only valid measure" overclaims: R514 is unread and has its own design limits. | Freeze thresholds before the freeze (e.g. kept part's 95% lower bound above 2.31 bp = "large"; stale part's bound above a set share). Drop "only valid". |
| 10 | PREREG.md:107-108 | ``SHA scripts/run_maker_seconds.py`` | The fetch imports `pilot_kraken_orders.py` (page, get, PAUSE), the R513 loader and `run_clockflow`; the tests are not hashed. An edit to the paging helper changes the data without changing the hash. | Hash every file the fetch and run import, plus `tests/test_maker_seconds.py`. |
| 11 | PREREG.md:76-79 | `so most of R543's drop is not a latency cost in that model` | (a) The reader (`docs/reviews/room_20261203/reader_latency_cost.md:118`) says the model's benchmark "assumes the decision price equals the bid", the very effect R543 suspects, so the 1.2-1.6 bp prior mixes the two. (b) A 15-minute point above the formula's ceiling shows the model cannot fit that point, not that the drop is not latency. | Present the formula as a bounded prior with its benchmark caveat. Remove the "most of the drop" sentence. |
| 12 | PREREG.md:80-82 | `given one, the market was already through the limit for 40-90% of the 196 and 0-30% of the other 63` | The 196/63 split (first trade past L at t0) is a different event from the stale rule (pre-t0 print past L). Reproduced: 196 targets carry 3.37 bp/order, 63 carry 1.25 bp (open vs half-spread, from rows). It informs no stale prior. | Ground the stale prior as in row 5, or label the 196/63 split as a separate prior. |
| 13 | PREREG.md:88 | `Written to registry/forecasts.csv the same hour.` | No R544 row exists; the last rows are F098-F103 (R543). | Write the forecast rows before the freeze, or delete the sentence. |
| 14 | PREREG.md:21 | `about 250 windows on 60 coins and 82 days` | Computed: 254 unique windows. | State 254. |
| 15 | tests/test_maker_seconds.py:16-58 | six tests, none on paging | No test for a short page with a token, for the MAX_PAGES cap, for a marketable arrival (row 6), or for the candle/print gate (row 7). | Add these tests before the freeze. |
| 16 | PREREG.md:16-17 | `A probe of one window on 2026-12-03 (PF_SANDUSD, 2026-09-15 00:00 UTC) returned three executions` | A pre-freeze Kraken API read, disclosed. Low risk, but outside the fetch rule. | Confirm the window is not one of the 254; keep the probe output in the record. |

## Answers to checks 1-6

**1. The "exact" claim.** Correct for non-targets. Fill status is nested in latency: a lat-5 fill (a candle or print at or
after t0+300 s) is also a fill at every l below 300 s, and the saving depends only on the fill (run_maker_latency.py:71,
74). So orders never filled, orders filled at lat 0 and lat 5, and orders filled only after t0+300 s all keep one saving
at every l. The only changing class is the first-candle fill with no later fill, which is exactly the 259 targets. The
gap is data, not logic: the claim is about R543's candle fills. Row 7 gives the gate.

**2. classify() and kept().** Windows are right: pre is [t0-300 s, t0) (:76), win is [t0, t0+300 s) (:77), through is
strict (:75), and the equality case is tested. The stale rule uses only the 5-minute pre-window and reads no print as
not stale (:79). Using the last through print at or after l is right for a resting order that arrives before the market
is through L. It is wrong for a marketable arrival (row 6).

**3. curve().** The MultiIndex assignment `s.loc[keep] = a.loc[keep]` aligns by index and handles an empty keep (tests
and run agree). Daily means run over all orders, NW lag 5, and the recovery is s - b. Matching: the mark is mark1h open
at t0 (:57), hs_bp is from `coin_table()` (:56), and k = 1 (:59), as in R543 (run_maker_latency.py:65). The targets'
drop sums to 4.616 bp per order, matching the PREREG's 4.62. The lat-0 point is the exception (row 7).

**4. 5 s, 2.31 bp, the stale rule.** The 5 s latency is an assumption, now handled by a split at 0, 5 and 30 s and a curve
at all latencies: proportionate. The stale rule is a weak proxy for the decision price on thin coins (rows 2-3 of the
pre-mortem); R514 has book snapshots (`docs/reviews/open_questions.md`, FINDINGS.md:53-54) that could test it. The
threshold 2.31 bp is no longer in any verdict. "Net of the decision-price effect" is gone from the PREREG, but the
"large"/"only valid" wording (row 9) still overclaims.

**5. Forecast.** Recomputed with the stated priors (200,000 draws, seed 544): stale share median 0.31 (10-90%
0.20-0.45), P(s > 0.5) = 0.03; kept part at 5 s median 2.46 bp (1.88-3.16), P(kept > 2.31) = 0.62; P(lost > stale) =
0.105. All match the PREREG. The inputs are the problem, not the arithmetic: the stale prior has no basis (rows 5, 12),
and the kept part weights each target equally, while per-target drops are 213 bp (the 196) and 245 bp (the 63). The
weight is roughly right, not exact.

**6. Fetch.** Window [t0-300 s, t0+300 s) (:175). The paging stop rule truncates silently (row 2). MAX_PAGES 30 sets
`capped`, which counts as bad (:202). Pauses: 0.35 s per window (:177) and per page (pilot :60). Receipts are sha256 of
the local file, written after each window (:178-179): an integrity check, not provenance from the API. A crash mid-write
can leave truncated JSON, which the run would fail on loudly, not silently. API errors: `get()` retries 4 times with 2 s
sleeps, then raises (pilot :39-42); the loop stops, finished windows stay, and a re-run resumes. Silent error bodies are
row 3. Reads: only the executions endpoint, only the 254 windows; no funding, no order endpoint. Dates come from R543's
rows (the FINDINGS window ends 2026-11-15); I did not check the largest target date against 2026-11-16.

## What I could not check
- The Kraken response shape and the continuation semantics: no API call was allowed. Whether `before` is exclusive is
  not known; classify filters by time, so it is harmless.
- Whether trade5m candle lows equal the minimum print in each window (needs the fetched data). I did not read
  `run_passive_kraken.py:143-155` in full (candle construction).
- The Moallemi-Saglam Corollary 1 formula: I used the reader's transcription (`reader_latency_cost.md:42`), not the paper.
- `newey_west_t` internals, `check_inputs` and `prereg.verify`.
- The five other seen_rounds pages (listed only), the probe window's identity, and the largest target date.
- Whether the lab's forecast rows will be written before the freeze (row 13).

Priority before the freeze: rows 1, 2, 3, 4, 5, 6, 7 (gate), 9, 10 and 15.
