# Critic report: R547 stockperp_gap_v1 PREREG (room 2026-12-07)

Critic: Haiku 5.5 room critic. Scope: `experiments/stockperp_gap_v1/PREREG.md` (mtime 18:39), `scripts/run_stockperp_gap.py` and `tests/test_run_stockperp_gap.py` (both 18:36, after the table in the PREREG was written), plus the files the brief lists.

Not read: anything under `data/kraken_hist/reserved/`, any `journal/` folder, the contents of `data/hip3list/`. No MCP tool was called. Checks run: `unittest tests.test_run_stockperp_gap` (7 tests, OK); sha256 of the non-data inputs; `scripts/base_rates.py --family carry`; schema of one non-reserved Kraken file (`data/kraken_hist/open/funding/PF_XAUUSD.parquet`: `t` int64, `rate`, `rate_usd`).

## Verdict

Not ready to freeze. The arithmetic and most of the code are right. Five items block the freeze: the GATES conflict (single-lane read of an undeclared sample), a false "no lane has read this" claim (the open set was read by R525), stale input hashes (the runner refuses to run), the read-once guard, and a placebo and prediction that do not carry the decision. Fix them in the order below.

## A. Must fix before the freeze (in order)

1. **The sample is not in GATES and the read is by one lane.** `docs/GATES.md` has no Kraken reserved sample (grep "kraken" returns nothing). Its rules say "spent in scheduled batches, never by a single lane" (GATES.md:36) and "Each sample is read once per batch" (GATES.md:71-73). The PREREG claims "read 1 of 4 of Kraken's reserved sample" (PREREG.md:5; RESERVED.md:3-4), but the GATES reads table (GATES.md:80-82) has no Kraken row. Fix: either add the Kraken reserved sample to GATES with its batch schedule and a batch PREREG that lists every candidate, or make this lane use only the non-reserved data and move the reserved read to a batch. The room cannot decide this; the owner or GATES must.
2. **False claim: "No lane has read Kraken's stock-perp funding" (PREREG.md:25-27), and the open set "may have been read" (PREREG.md:41-43).** R525's universe (`experiments/gap_breadth_v1/symbols.csv`, RUNNING, 2021-01..2026-09) already lists Kraken PF_ contracts with a Binance perp: AMD (line 49, PF_AMDUSD), EWY (274), INTC (371), MU (491), NBIS (498), PLTR (569), SKHY (656), SNDK (667), XAG (809). These are the open-set names of this PREREG, so the open set is not unseen and a PASS there is not new evidence. Fix: state the overlap with the row and line numbers, label the open set "read by R525", and drop the "may have been read" wording. The reserved names (AAPL line 9, AMZN 50, COIN 186, CRCL 195, GOOGL 319, HOOD 350) have an empty Kraken column in that file, so the reserved set does look unseen. Check XAU and the other reserved names too (not checked here).
3. **Input hashes are stale; the runner refuses to run.** PREREG table (lines 124-125): `scripts/run_stockperp_gap.py` = 84ab3163..., `tests/test_run_stockperp_gap.py` = 620b3ae2.... Current files: runner = 5100ea41e32b46f0e1110e5192a269030f774d0e0d843a76c84da2d73e139649, test = f11796b2ed5f74ce7eb26646d3c8c1e11cfa92ba8458f3dd7819a0bd82e8e8e0. The other eight hashed inputs match. `check_inputs` (scripts/run_xfund_bfx.py:61-63) would SystemExit. Fix: refresh the two rows after the final code is written, and re-run the check before the freeze.
4. **The read-once guard is not safe.** `run()` checks only `results/report.json` (`scripts/run_stockperp_gap.py:199-200`) and writes it at the end (line 229). A crash after the first `load` (line 213 onward) leaves no report, so a rerun reads the reserved sample again. Fix: create `results/.read_started` with exclusive create (O_EXCL) before the first `load`, and refuse if it exists.
5. **The EUR placebo does not decide anything.** PREREG.md:21 says "xyz charges no interest term on FX, so the design predicts no gap there". On the xyz side that is right (reader, section 2a: interest "0 for EUR, GBP, JPY and KRW"). On the Kraken side the design gives EUR gap = -Kraken premium (reader, section 1a: funding "from the average premium ... NO interest term"), so the prediction "within +/-2%/yr" (PREREG.md:86) is a guess that a Kraken FX premium can break for reasons unrelated to the floor. Given R533's NULL (`experiments/mechanism_placebo_v1/FINDINGS.md:1-3`; LESSONS L069: "the floor cannot be told apart from Kraken with seven venues"), the only within-venue test is the contrast. Fix: pre-register the decision contrast, mean(non-FX gap) minus mean(EUR gap), with its sign and size prediction, and state the EUR prediction as -E[Kraken premium on EUR].
6. **Dividends are a cash flow inside Kraken's funding, and the PREREG is silent.** Reader section 1c: "We realize this economic value via a discrete funding rate payment" and "a payment from short position holders to long position holders at the time of the cashflow event ex-date". The C1 long-Kraken leg therefore receives dividends on ex-dates, which flatters C1 for dividend payers (AAPL, META, AMZN has none, etc.). This is favourable to the hypothesis and is not in the mechanism. Fix: pre-register the ex-date rule (exclude those settlements from the decision and report them separately), and find the ex-dates from a non-reserved source.
7. **The forecast prior is misused.** `scripts/base_rates.py --family carry` prints "carry: pass rate 0.55 ... -> implied prior 1.00" (16 pass, 13 fail/null, 22 other). The 0.55 is a PASS share, which already includes power and alpha. PREREG.md:97-98 uses it as the prior pi in pi*power + (1-pi)*alpha, and the script's own inversion at power 0.5 gives pi = 1.00, so the number cannot be a prior under that formula. The family is also the wrong one: `carry_tradfi` shows 2 of 7 decided (29%), `xsec` 14%. Fix: pick the family before reading (the closest is the design-gap family R507-R525 on tradfi/stock names), write pi with its source, and compute P(PASS) with the power of the four-check conjunction, not the p-test alone (see P1).
8. **The gap prediction (+3 to +8%/yr) has no derivation and conflicts with the lab's own measurement.** PREREG.md:85. xyz pays 0.5*(P + clamp(r-P, +/-c)) (reader 2a). That equals 0.5*r (5.48%/yr) only while |r-P| <= c. Outside that, the premium enters. The clamp c is unresolved in the reader (0.0003 default in 2a, 0.0005 on the Hyperliquid core page in 2c). Kraken's rate is its own premium, so the gap = xyz - Kraken premium. The PREREG also quotes R475's xyz funding of +10.11%/yr on the names it held (PREREG.md:22-24, registry R475), which is a selected sample (trailing 28-day >= 12%/yr) and is not reconciled with +3 to +8. Fix: write the formula with c and units, give the conditional prediction "gap = 5.48 - E[P_k]" if unclamped, and reconcile with R475 by path:line.
9. **Funding cadence and unit are asserted, not checked.** PREREG.md:16-17 "the held data are hourly settlements"; PREREG.md:49 "t, rate: the hourly relative rate". The reader (section 1a) says Kraken's example "divides the 1-hour premium by 8" (multiplier n = 8), and section 1b says "every 8 hours" (conflict, unresolved). `funding_gap` (runner line 187) and the books scale each daily sum of stored rates by 24 settlements, so an 8-hour or per-premium unit is an 8x error on the Kraken leg. The Kraken manifest (PREREG.md:50) is not in the hash table. Fix: cite the manifest line that records the cadence, hash it, and pre-register the assert: settlements per day >= 20 on >= 90% of days for both venues, else UNREADABLE, with the rate column (`rate`, not `rate_usd`) named.
10. **Missing files fail open, and K is not adjusted.** `load_daily` returns None on OSError (runner lines 56-57, the file-missing branch); `K = len(keys)` (line 213) is unchanged. A missing pair is silently dropped from the book, the capital is still spread over K, and `funding_gap` gives None (lines 179-183). Fix: assert every file in the PREREG table exists and is non-empty before any read, and assert that the number of non-None series equals K.
11. **GOLD_GLD is in the decided set and is not the same underlying.** PREREG.md:38-39 pairs PF_GLDXUSD (an ETF token, GLD) with xyz:GOLD (spot-gold basis). GLD carries an expense ratio and a NAV basis. The return-correlation guard (30 days, 0.9) does not test level or basis. Fix: move it to reported, or pre-register a basis check and say which pair it replaces (PF_XAUUSD against xyz:GOLD is the cleaner gold pair; not checked here).

## B. Row-by-row checks

### 1. Code correctness

| # | Where | Issue | Evidence | Sev | Fix |
|---|---|---|---|---|---|
| C1 | runner 199-200, 229 | Read-once guard leaks on a crash (A4) | `if (res / "report.json").exists(): raise SystemExit` | HIGH | Exclusive sentinel before first load |
| C2 | runner 47-49, 54 | Cutoff filter `t < CUTOFF_MS` keeps only rows with t < 2026-11-16 00:00. Units: Kraken funding `t` is int64 and the fetcher writes ms (`scripts/fetch_venue_history.py:72-77, 107-109`). If a reserved file used seconds the filter would pass everything. Assert it. | `read` filter; the test uses synthetic ms only | MED | Assert `t` is ms on the files (schema or first-row magnitude), add a test |
| C3 | runner 118-122 (interval) and the window | A 4h xyz bar opened 2026-11-15 20:00 ends at the cut instant, so the last interval (day 11-15 to 11-16 00:00) uses the 11-16 00:00 close. This is a boundary instant, not a forward row. Sufficient vs R479 (R479 starts 2026-11-16, its first marks are at 16:00 NY, PREREG.md:55 and registry R479). | `nd` = day of 2026-11-16 + 1; replay runs to nd-2 | LOW | State it in the PREREG |
| C4 | `DesignBook.entries` 107-122 | Both legs fixed at index 0 (Kraken) and 1 (xyz); no sign filter, by design. Eligibility goes through `Universe.candidate`: identity guard (corr >= 0.9, 20 obs, 30 days, `lab/xfund.py:110-150`) and 14-day windows (`Daily.window`, `lab/xfund.py:83-87`, requires funding from day d+1-l). Checked: correct. | | OK | |
| C5 | `Daily.last_fresh` (`lab/xfund.py:69, 81`) | "Dead" is set when a pair's leg has no fresh bar after the last fresh day of the whole series, not on a stale day in the middle. Mid-series stale days are credited zero gain and not dead. The PREREG's wording "dead" should say so. | `int(fr[-1])` | LOW | Reword |
| C6 | blowout cooldown 101, 111 (new since the table) | Cooldown of LOOKBACK days after a blowout or dead exit. The PREREG text is updated (PREREG.md:64). Re-entries add round trips the cost estimate does not count (D10). | test `test_design_book_cooldown_after_blowout` passes | MED | Recount costs (D10) |
| C7 | `summarize` 137-138 | `first` = first day held (post-entry count); n counts all days from then, including flat days. Matches PREREG "counted from the first day a pair is held". | | OK | |
| C8 | `summarize` 145, 152-153 | Costs: each trade is charged 4 x cost (2 legs x 2 sides); `by` and daily net divide by 2K. Checked: consistent with `net = (gross - cost*legs)/(2*slots)` (`lab/xfund_v2.py:214-215`). | | OK | |
| C9 | `summarize` 153 | The leave-two-out mean subtracts the two coins' P&L from the sum and keeps the denominator len(x). That is "those two coins earned zero, their capital idle", not "the mean without the two pairs". Probably the intent; say so. | `(x.sum() - by[top].sum()) / len(x)` | LOW | State the definition |
| C10 | `summarize` 139-141, `newey_west_t` (`lab/stats.py:5-24`) | NW t (lag 10, Bartlett) and one-sided p = sf(t): correct. Trimmed mean via `sps.trim_mean(x, 0.10)`: correct. | | OK | |
| C11 | `funding_gap` 187 | Multiplies the mean of daily sums of stored rates by 36500 (%/yr). Correct only if the stored rate is the paid hourly rate (see A9). | | MED | A9 |
| C12 | `load` 64-80, `load_daily` 52-61 | Missing file -> None, silent (A10). Empty trades, empty rows, and all-None universes are handled: `run_book` 88-90, `summarize` 128-129, `decide` 168-170. No crash path found on the tested cases. Untested: missing file, zero held pairs, all-None series. | | MED | A10 and new tests |
| C13 | `tests/test_run_stockperp_gap.py` | 7 tests, all synthetic (OK). None covers the cut at a bar that spans it, a missing file, K = present-series count, the NW p against an independent calculation, or the ex-date rule. | | LOW-MED | Add them |
| C14 | `scripts/run_xfund_bfx.py:55-64` `check_inputs` | Refuses a changed input. Hash table stale for two rows (A3). | | HIGH | A3 |

### 2. Rule vs GATES.md

| # | Where | Issue | Evidence | Sev | Fix |
|---|---|---|---|---|---|
| G1 | PREREG 5, RESERVED.md 3-4 | Single-lane read of an undeclared sample (A1) | GATES.md:36 "never by a single lane"; GATES.md:71-73 | HIGH | A1 |
| G2 | runner 152; PREREG 73 | Trimmed mean is 10% of days each side (about 27 of about 268). GATES says "top and bottom 10 days removed". | GATES.md:29-30 | MED | State which, and use it |
| G3 | PREREG 73-75 | Test is NW normal p. GATES gate-1 text calls for a threshold "calibrated by simulation under a dependent null (block bootstrap)". The batch-2 rule (decide_reserved_batch2.py:62-68) uses NW normal p. | GATES.md:27-29 | MED | State that the batch rule governs, or change |
| G4 | PREREG (absent) | No cadence statement. GATES: "about every 2 weeks" per sample; no batch date for this lane. | GATES.md:73 | MED | Add the batch date and cadence |
| G5 | PREREG 66-68 | Costs are "assumed" (labelled correctly). R391 and R508 used 7 bp for stock-free books, so 15 bp here is a different cost basis. Not measured. | registry R391, R508 | LOW | Label as sensitivity |
| G6 | PREREG 77-78 | "What a PASS earns" does not label the execution mode (GATES.md:77 requires manual-web or API). | GATES.md:76-77 | LOW | Add the label |
| G7 | PREREG 45-46 | Overlap named for Kraken crypto (CRO, MNT are on Gate's reserved list, reserved_batch2 PREREG). They are not in the decided set; say so. | reserved_batch2 PREREG:45-46 | LOW | Name it |
| G8 | PREREG 111-112 | "Trials: two", but eight books are run and the decided set choice (GOLD_GLD membership, K, non-FX) is a fork. | runner 203-204 | LOW-MED | List the forks in the PREREG |

### 3. Design

| # | Where | Issue | Evidence | Sev | Fix |
|---|---|---|---|---|---|
| D1 | PREREG 21, 86 | EUR placebo: xyz side valid (reader 2a quote); Kraken side is -premium, not zero (A5) | reader 1a, 2a | HIGH | A5 |
| D2 | PREREG 25-27, 41-43 | Open set and "no lane has read" claim (A2) | gap_breadth_v1/symbols.csv:49,274,371,491,498,569,656,667,809 | HIGH | A2 |
| D3 | PREREG 38-39 | GOLD_GLD basis (A11) | PREREG 38-39 | MED | A11 |
| D4 | PREREG 66-68 | Costs: xyz taker 9.0 bp is from the reader's section 2e "0.090% taker ... my reading of the page's lowest-tier line, not a quoted pair". PREREG states it as fact. Kraken perp fee: "NOT FOUND" (reader 1f). Half-spread: assumed. | reader 2e, 1f | MED | Label as assumed; quote the byte-checked line before freeze (reader section 4 says the quotes are summaries) |
| D5 | runner 213; PREREG 63 | K = len(keys) = 11 for C1 decided set, consistent with "K = number of pairs". Consistent only if all 11 files are present (A10). | | MED | A10 |
| D6 | PREREG (absent) | Dividends (A6) | reader 1c | HIGH | A6 |
| D7 | PREREG 16-17, 49 | Funding cadence and unit (A9); the reader's "every 8 hours" conflict is not in the PREREG as a risk | reader 1a-1b | MED | A9 |
| D8 | PREREG 60-62 | Clamp c and Kraken premium (A8) | reader 2a, 2c | HIGH | A8 |
| D9 | `Book.interval` (`lab/xfund_v2.py:166-172`) | A day one leg has no fresh bar is credited zero gain (losses kept). With xyz 4h bars possibly non-fresh on weekends, this is one-sided against the book, and the unobserved count is not summarised (the field exists in trades, not in `summarize`). | `price = min(price, 0.0)` | MED | Report unobserved days per leg, and a symmetric sensitivity |
| D10 | runner 101, 111; PREREG 92 | Cost estimate "one round trip per pair" ignores blowout and cooldown re-entries. Each re-entry is 4 x 15 bp of a leg. The 30 bp of capital per cycle (K * 60 bp / (2K)) is per cycle, not per year. | | MED | Count round trips in the PREREG and report |
| D11 | PREREG 89-91 | "2.74%/yr on capital at 1x" equals the gross of both legs (1/(2K) each, sum 1) = capital. "Stake's leverage of 1.5" is not defined. | | MED | Define capital and leverage |

### 4. Power, break-even, forecasts

| # | Where | Issue | Evidence | Sev | Fix |
|---|---|---|---|---|---|
| P1 | PREREG 95-96 | Arithmetic checked: t(0.75 bp/day, sd 5-15 bp, n 250) = 0.79-2.37 (matches 0.8-2.4); power at z 1.96: 0.12-0.67 (matches "10-70%"); 0.35 is about t = 1.6. But that power is for the p-test alone; PASS needs all four checks. The mean 0.75 bp/day also sits at the middle of a band (+3 to +8%/yr gives 0.41-1.1 bp/day). | | MED | Power for the conjunction, across the gap band |
| P2 | PREREG 92, 96 | Day counts: "about 200 days" (cost) and "about 250 days" (power). Eligible days run from about 2026-02-20 (Kraken's first stock perps 2026-02-06 + 14 days) to 2026-11-15, about 268. | PREREG 57 | LOW | One number, from the window |
| P3 | PREREG 94 | C2 break-even: 60 bp / 30 days = 2 bp/day = 7.3%/yr; 14.6% at 2x. Checked. The 30-day hold is an assumption. R275's entry at 5%/yr is below break-even: say "C2 is likely cost-killed". | | OK | Note the hold assumption |
| P4 | PREREG 97-98 | The 0.55 pass share used as pi (A7). P(C1 PASS) = 0.55*0.35 + 0.45*0.025 = 0.204, arithmetic correct. | base_rates output | HIGH | A7 |
| P5 | PREREG 98-99 | P(C2 PASS) = 0.08, P(gap in band) = 0.45, P(EUR in band) = 0.6: no derivation. The C2 "short xyz > 70%" prediction (PREREG 87) is not in the forecast list. | | LOW-MED | Derive, or drop; register the C2 share |
| P6 | PREREG 101-109 | Pre-mortem #1 says "nothing to fix"; it names a fix that is the formula in A8. | | LOW | Write the fix |

### 5. Leakage

| # | Where | Issue | Evidence | Sev | Fix |
|---|---|---|---|---|---|
| L1 | PREREG 16-17, 49-50 | Properties of reserved files written without a non-reserved source: "hourly settlements", "fetched 2026-11-18 (manifest.json)". The Kraken manifest is not hashed. | | MED | Cite the source for each, hash the manifest |
| L2 | runner 47-49 | Cut at t < 2026-11-16 is sufficient for R479 (C3). `t` is ms for Kraken open files (int64, fetcher ms: `scripts/fetch_venue_history.py:72-77`). The schema of the reserved files was not read. | | OK (with C2) | Assert units |
| L3 | PREREG 84-99 | Predictions are numeric and written before the read. No post-read language found. Good. | | OK | |
| L4 | PREREG 41-43 | Open set has been read by R525 (A2). | | HIGH | A2 |

## C. Nice to have

- Add the sentinel and fail-closed asserts (A4, A10), the cadence assert (A9), and the ex-date rule (A6), each with a test.
- Report unobserved days per leg, and a symmetric sensitivity (D9).
- Report the count of round trips per pair (D10), and capital/leverage definitions (D11).
- Put the C2 short-xyz share in the forecast registry.
- Fix registry R533 status: it is REGISTERED in `registry/rounds.csv` but has a NULL FINDINGS (`experiments/mechanism_placebo_v1/FINDINGS.md`); the "R533 could not tell" sentence in PREREG 13-14 is correct, the row is stale.
- R508 (Kraken + Hyperliquid, same design on crypto, RUNNING, registry R508) is pending; the prediction should be conditioned on it.
- Use the same trimmed-mean definition as GATES (G2).
- Name the GOLD alternative (A11).

## Files and lines

- `/home/user/T/experiments/stockperp_gap_v1/PREREG.md` (lines cited above)
- `/home/user/T/scripts/run_stockperp_gap.py` (lines cited above)
- `/home/user/T/tests/test_run_stockperp_gap.py`
- `/home/user/T/docs/GATES.md` (lines 27-30, 36, 71-73, 76-82)
- `/home/user/T/docs/reviews/room_20261207/reader_stockperp_funding.md` (sections 1a-1f, 2a-2f, 4)
- `/home/user/T/experiments/gap_breadth_v1/symbols.csv` (lines 49, 274, 371, 491, 498, 569, 656, 667, 809)
- `/home/user/T/experiments/mechanism_placebo_v1/FINDINGS.md` (lines 1-3); `/home/user/T/docs/LESSONS.md` L069
- `/home/user/T/registry/rounds.csv` (R475, R479, R391, R508, R525, R533)
