# Fourth critic of R550's draft 4 (Haiku room, 2026-12-09), with my checks

The critic's report as returned (it wrote nothing under the repo; its hand cases are in the session scratchpad).
My checks follow it.

---

## Critic 4 of R550 draft 4 (2026-12-09): report

Scope: read DRAFT.md, scripts/run_stable_failure.py, tests/test_run_stable_failure.py, and critic3's report. Ran the 17 tests (`.venv/bin/python -m unittest tests.test_run_stable_failure`): all OK. Hand cases in `/tmp/claude-0/-home-user-T/a4c99094-0eba-54d5-9f6a-3abc85cabed2/scratchpad/critic4_r550/` (cases.py, caseA.py, caseB.py). No probe, journal, reserved or paper_ledger file opened; no run/probe executed; nothing written under the repo.

### 0. Critic3's "Change" claims, checked in code

| Change claimed | In code? | path:line and quote | Verdict |
|---|---|---|---|
| Constancy judged in the window | Yes | run_stable_failure.py:117-118 `window = sorted(d for d in px if start <= d < end)` and `constant({d: px[d] for d in window})`; test L112-116 passes | OK |
| parse_supply raises without a history key | Yes | :74-75 `if rows is None: ... raise ValueError(...)` | OK |
| Empty or non-dollar body | Listed, not refused | :76-82 gives `{}`; :246 `no_history = [...]`; :268 `"no_supply_history": no_history` | OK as a design choice (but see item a11) |
| Coin address format | Yes | :41 `EVM = re.compile(r"0x[0-9a-f]{40}")`; :252-254 `r["address"] = a if EVM.fullmatch(a) else ""` | OK |
| Book address format | NOT checked | :233-239 `load_book_addresses` has no regex, only `.lower()` | MINOR (see a10) |
| Run refuses a book that matches no coin | Yes | :312-313 `if s["book"]["n"] == 0 and not any(r["book"] ...): raise SystemExit(...)` | OK |
| `n_stale_quote_entered` | Renamed, counts entered coins only | :265 `stale = sum(1 for r in entered if r["last_quote"] and ...)` | MINOR (a13) |
| `ust_bound_applied` | Present, but the top-level value is always False | :269 `any(r["censor"].startswith("bound") for r in recs)` with `compute` called at :311 with bound=False; the real flag is in `sensitivity.ust_bound` (:316) | MINOR |
| Failure-day wording, carried days, single-print exception | Text matches code | DRAFT:100 vs :159-160; DRAFT:101-103 vs :139-141 and :156-157 | OK |
| by_year main only | Yes | :217-228 uses `_days_main` and `fail_main` only | OK |
| Cash as a table, not a sensitivity | Yes | :317 `s["h_star_cash"]`; sensitivities only at :314-316 | OK |
| Shared gecko_id tested | Yes | :303-305 refusal; test_run_stable_failure.py:202-207 | OK |
| 49 symbols without the mock | Verified | base_map.csv: 62 rows, 53 base addresses incl. mock, 52 excl., 49 symbols excl. mock (the only mock row is asset USDG, base Mock-USDG) | OK |

### a. DRAFT rules against code

| Item | Verdict | path:line and quote | Fix |
|---|---|---|---|
| Entry: first day supply >= $10m | OK | :113 `start = next((d for d in sorted(supply) if supply[d] >= entry and d < end), None)` | none |
| Exposure = quoted days only; no quote breaks the main run | OK | :142-143 `if p is None: # no quote: not exposure, and the run breaks` | none |
| Measured: >=2 quoted days in window, non-constant | OK | :118 | none |
| 7 consecutive days, across year ends, dated at run start | OK | :146-150 `run += 1`, `run_start or d`, `fail_day = run_start` | none |
| Carry: up to 7 carried days, count toward the run | OK | :139-141 `elif reading == "carry" and prev is not None and carried < CARRY_DAYS` | none |
| Carry case: one 0.5 print then 6 missing days | Carry fails, main does not | scratch case H: fail_main 0, fail_carry 1, fail_day 2025-02-01 | none |
| Exposure strictly before the run's first day | OK | :159-160 `days = [x for x in days if x < stop or (x == stop and keep_stop)]`; scratch case I: 100 days, fail 2025-04-11 | none |
| Quote stop: last quote >30 d before END; below 0.90 is a failure dated there | OK | :132 `stop_quote = last if (end - last).days > STALE_DAYS`; :157-158 `if px[stop_quote] < thr: ... = 1, stop_quote`; 30 d is not stale | none |
| Quote stop, otherwise censored, last quote is last exposure day | OK | :159 `keep_stop`, :163 `rec["_days_main"], rec["exit_main"] = days, stop` | none |
| Window constancy | OK | :117-118 (fixed since draft 3) | none |
| UST bound: counts failure on 2022-05-11, exposure from entry | Code OK, text wrong | :122-127 `if fd and start <= fd < end` and `years_main=yrs`; scratch case D: entry 2021-01-01 gives 495 assumed days (years_main 1.356). DRAFT:147 says "adds at most about 2 days of exposure" | MINOR: say the bound adds one failure and all assumed coin-years from UST's entry to 2022-05-11. The 2 days is only the date uncertainty. |
| UST constant zero means unmeasured | Holds only if the whole window is constant | :97-98 `constant(px)`; DRAFT:97 "UST's set zero is constant, so UST is unmeasured". If any non-zero print sits in the window, UST is measured and fails on its zero run's start date. The draft has no branch for this. | MINOR: state the branch, or check constancy at the freeze by a count, not a value |
| Address: "0x" + 40 hex, lower-cased, others counted | Coin side OK | :252-255 | none |
| Book side: base addresses in EVM form | Not checked | :233-239 no regex; base_map.csv has no non-EVM base_addr (checked), but the code would not refuse one | MINOR: assert `EVM.fullmatch` on base_addr |
| Book: a chain is compared | Not compared | :255 `r["book"] = int(bool(r["address"]) and r["address"] in book)`. A same-hex token on another chain matches. base_map `chain` column holds asset names, not chains (checked). | MINOR: state it, or compare chain |
| Coin body without a history key refuses; with empty rows lists | OK | :74-75, :246 | see a11 |
| No supply history: shadowing | Silent when the first key is empty | :70 `for key in ("tokens", "totalCirculating", "history")` breaks on the first list, even `[]`. Scratch case E: `{"tokens": [], "totalCirculating": [...]}` gives `{}`, no refusal. Listed in no_supply_history, so not invisible, but its data is ignored. | MINOR: take the first non-empty list, or refuse when two history keys exist |
| Unquoted coin-years: "A censored coin's days after its last quote ... are counted nowhere" (DRAFT:105-106) | FALSE for fresh coins | :164-165 `span = (stop - start).days + ...` and `unquoted_years = max(0, span - len(days))`: for a censored coin with stop=END, trailing days ARE counted. Scratch caseA: last quote 11 d before END gives unquoted 526 days (includes the trailing 11); last quote 31 d before END gives 516 with the trailing 31 excluded | BLOCKING (B1) |
| Stale coin (last quote >30 d) counting in n_stale_quote_entered | Misses coins whose quotes end before their entry | :265 uses `last_quote`, which is set only from the window (:120). Scratch caseB: entry 2025-06-01, last quote 2025-01-31, n_stale_quote_entered = 0 | MINOR: take last quote over all prices |
| Known failures by DefiLlama id | OK | :35-36, :259-262 | see c |
| A known id that is not peggedUSD shows "not listed" | Misleading | :259-262 `if i in by_id else "not listed"` | MINOR: print the peg |
| Two coins share a gecko_id: refuse | OK | :303-305 | none |
| Missing coin file: refuse | OK | :299-302 | none |
| A 429 is retried and never cached; a failed request is listed | OK | run_pendle_pt.py:71-97 (429 retried with backoff, returns after 4 tries); :386-389 writes only on 200 and lists failures | none |
| Estimates: failures / coin-years, bootstrap over coins (seed 550, 10,000), Garwood | OK | :172-179, :188-205, :31 `B_BOOT, SEED = 10_000, 550` | none |
| h* formula and table values | OK | :46-48 `365.0 * (y - bar) / (1e4 * l)`; recomputed: 5.0/3.3/2.6, 9.3/6.2/4.8, 14.5/9.6/7.5 (DRAFT:48-50 match); h_star_band 2.56%-14.45% (:318) | none |
| Cash alternative raises each h* by 1.5-2.9 points | OK | 365 x 0.39 / (1e4 x L): 2.85 pts at L=0.5, 1.47 at L=0.97 | none |
| "Inside/above/below the h* range" for the rate | Ambiguous, and unit mismatch | DRAFT:156 "set against the h* table above, in words"; DRAFT:40-42 h* is "per issuer-year"; DRAFT:109-111 "the unit is the coin ... Two coins of one issuer count twice"; :47 docstring "per issuer-year"; :141-144 estimates are per coin | BLOCKING (B2) |
| Freeze: runner and base map hashed | Not in the draft; not enforced | :294 `check_hashes(prereg)` checks only `| path | sha256 |` rows of the PREREG. :310 `book = load_book_addresses(lane / "base_map.csv")` reads it with no hash. The test lane (test L198) hashes only the script. DRAFT:113-114 "The map is frozen" has no hash. | BLOCKING (B3) |
| Probe digest over *.json | OK | :346-352 | none |

### b. Blind zones (DRAFT:177-192)

| Item | Verdict | path:line and quote | Fix |
|---|---|---|---|
| Quotes stop <30 d before END after <7 sub-threshold days: main counts survival | Real | :145 `days.append(d)` for every quoted day; :155 no quote-stop check unless stale | none |
| Coin not listed / no gecko_id / before $10m / run <7 d / no supply rows / wrapper near par | Real | :113, :250, :146-150, :246 | none |
| Last quote still >=0.90 during fall | Real | :157 | none |
| False alarm: single print as last quote | Real | :156-158; case H confirms carry false alarm | none |
| "Cannot return": price rows cover 2,166 days | Stated, but a failure before the first price row is invisible | Not in the failures list | MINOR: move to "cannot see" |
| MISSING: a quote gap inside a sub-threshold run (main restarts the count) | Real | :142-143 `run, run_start = 0, None`. Scratch caseB (in cases.py B): 10 sub days, 1 missing day, 7 sub days: fail_main 0, fail_carry 1 | MINOR: add |
| MISSING: one print >=0.90 inside a run resets it, both readings | Real | :151-152 `else: run, run_start = 0, None`. Repricing near 0.90 (USD0++ type) never fails | MINOR: add |
| MISSING: NaN price | Real | `NaN < thr` is False, so it resets the run (scratch case C: NaN on 2025-01-04 gives fail dated 2025-01-05, not 01-01). json.loads accepts NaN. | MINOR: refuse NaN, or add as blind zone |
| MISSING: constant feed at any value is unmeasured, not a failure | Real | :97-98; only UST is named | MINOR: add |
| MISSING: supply halt with par price | Real by design (:137 reads price only) | pre-mortem 4 says "halts are not counted" but blind zones do not | MINOR: add |
| MISSING: quotes end before entry | Real | scratch caseB: unmeasured, coverage count 0 | MINOR: add with a13 fix |

No false blind zones found.

### c. "Answers to the third critic" (DRAFT:221-238) and "Answers to the second critic" (DRAFT:195-218)

| Item | Verdict | path:line | Fix |
|---|---|---|---|
| 1 constancy | OK | :117-118; test L112-116 | none |
| 2 empty or non-dollar body | OK as listed | :246, :268; the shadowing in a11 | none |
| 3 address format | OK on coin side; book side unchecked | :252-255; :312-313 | assert book format |
| failure-day wording, carried days, single print | OK | DRAFT:100-103 matches :139-141, :156-160 | none |
| trailing unquoted days "counted nowhere" (DRAFT:229) | FALSE for fresh coins | :164-165, caseA | B1 |
| UST bound "~2 days" (DRAFT:230, 147) | WRONG in substance | :122-127, case D | MINOR |
| UST bound `ust_bound_applied` "says whether the bound fired" | Only in sensitivity | :269 vs :316 | MINOR |
| by_year main only; cash a table; n_stale rename | OK | :217-228; :317; :265 (stale issue, a13) | none |
| 50 symbols vs 49 | Inconsistent inside the draft | DRAFT:207 "50 distinct symbols" (second-critic row) vs DRAFT:120 and :234 "49". Excluding the mock it is 49. | MINOR: fix row 207 |
| Test count and content | OK | 17 run, all OK | none |
| Second-critic row 27: `tokens` key checked | Key list in the draft is wrong | DRAFT:71 says history keys include `chainBalances`; code keys are `tokens`, `totalCirculating`, `history` (:70). A body with only chainBalances refuses (:74-75), so it is safe, but the draft text does not match. | MINOR: align the text |
| Second-critic row 36: coverage on failure dates | OK | :259-262 | none |

### d. New findings the third critic missed

| Item | Verdict | path:line and quote | Fix |
|---|---|---|---|
| Unit mismatch: h* per issuer-year vs a rate per coin-year (B2) | BLOCKING | :47 "per issuer-year"; DRAFT:40 "per issuer-year"; DRAFT:110-111 "Two coins of one issuer count twice" | State the comparison is per coin, or compare the book class only (per base coin) and say so |
| "Inside/above/below" uses point or interval? (B2) | BLOCKING | DRAFT:156 | Say: point estimate against the band; intervals reported with their own position |
| Freeze hash table lacks base_map.csv and run_stable_failure.py (B3) | BLOCKING | :294, :310 | Add both rows to the PREREG hash table; add a test that refuses an edited base_map |
| Trailing unquoted days (B1) | BLOCKING | DRAFT:105-106 vs :164-165 | Either count trailing days to END for every censored coin, or to the last quote for every coin; write it |
| Mid-run gap (blind zone) | MINOR | :142-143, case B | add |
| NaN price resets runs | MINOR | :146-152, case C | refuse NaN |
| Carry-only failures "appear in the coverage" (DRAFT:154) | False | coverage (:259-263) lists only KNOWN ids and absent names; general carry-only failures are in coins.csv only (:326-329) | fix wording |
| Top-level `ust_bound_applied` always false | MINOR | :269 | drop it, or label it "main reading only" |
| First non-empty history key | MINOR | :70-73 | see a11 |

### Blocking list

1. **B1, unquoted coin-years.** DRAFT:105-106 says a censored coin's days after its last quote "are counted nowhere". For a coin whose last quote is within 30 days of END, the code counts them (:164-165 with stop=END; caseA: 526 vs 516 days). Two readers would compute different reported numbers. Fix: pick one rule, write it, and add a test for a fresh coin and a stale coin.
2. **B2, what is compared with h*.** h* is per issuer-year (:47; DRAFT:40-42). The rate is per coin-year (:141-144; DRAFT:109-111). "Inside/above/below" (DRAFT:156) does not say point or interval. Fix: state the unit of the comparison (per coin, with s=1 applied per coin, or the book class only) and compare the point estimate with the band.
3. **B3, frozen inputs.** `run` reads base_map.csv (:310) and the runner is checked only through PREREG rows (:294 `check_hashes`). The draft says "the map is frozen" (DRAFT:113-114) but no row hashes it. Fix: list base_map.csv and scripts/run_stable_failure.py in the PREREG's hash table and test a changed base_map.

Minor fixes, not blocking: a10 book address format assert; a11 first non-empty history key; a13 stale count over all quotes; a9 UST bound wording ("2 days"); the 50 vs 49 row (DRAFT:207); the chainBalances key text (DRAFT:71); blind zones listed in b (mid-run gap, repricing, NaN, constant feed, halts, quotes ending before entry); top-level `ust_bound_applied`; carry-only wording (DRAFT:153-154); the UST zero-series branch; the chain comparison of the book; the known-id peg display; the window end is exclusive (`d < end`, :117, :136), so 2026-12-01 is not counted, which the draft does not say.

Verdict: **NOT FREEZABLE** (three blocking items: B1, B2, B3). The draft-3 blocking items are fixed in code (constancy :117-118; empty-body listing; address check and refusal at :252-255, :312-313), but B1-B3 are new or were missed.

---

## My checks (2026-12-09)
| Item | Checked how | Result | Change |
|---|---|---|---|
| B1 unquoted days | Read the span: with stop = END the trailing days count, with a quote stop they do not | Confirmed: the draft's sentence was wrong for coins quoted within 30 days of the end | Draft 5 defines unquoted days as entry to exit; tests for a fresh and a stale coin |
| B2 unit of the comparison | Read `h_star`'s docstring and draft 4 | Confirmed: issuer-year against coin-year, and no point-or-interval rule | Both per coin-year (s = 1 per coin); the word is for the point estimate, interval ends placed beside it |
| B3 base map unhashed | My freeze script (session scratchpad, `freeze_r550.py`) already listed `base_map.csv` and the runner in the Inputs table | The code would have refused a changed map at the freeze, but the draft did not say so and no test showed it | Draft 5 names the Inputs; test `test_run_refuses_a_changed_base_map` |
| a10 book address format | Read `load_book_addresses` | Confirmed | Refuses a non-EVM base address |
| a11 empty first history key | Read `parse_supply` | Confirmed | First non-empty list; test |
| a13 stale count over the window only | Read `compute` | Confirmed | `last_any_quote` over all prices before the end |
| NaN price | `NaN < 0.90` is False | Confirmed | Not a quote; counted; test |
| UST bound wording, top-level flag, known id peg, carry-only wording, 50/49, key names, blind zones, window end, chain | Read code against draft | Confirmed | Draft 5 and small code changes |

21 tests pass (`.venv/bin/python -m unittest tests.test_run_stable_failure`).
