# Third critic of R550's draft 3 (Haiku room, 2026-12-09), with my checks

The critic's report as returned (it wrote nothing under the repo; its scratch cases are in the session scratchpad).
My checks follow it.

---

Scope and limits: I did not open results/probe/, journal/, reserved/, paper_ledger/ or the pendle results, and I did not run `run` or `probe`. So the real-data numbers in item 3 (coverage by id, by_year, the rates, the sensitivities on the probe) cannot be produced by me; they need the freeze. Checks I did run: the 13 unit tests (all OK); hand-built coin cases (scratch: /tmp/claude-0/-home-user-T/a4c99094-0eba-54d5-9f6a-3abc85cabed2/scratchpad/critic_r550c/cases.py, cases2.py); a full synthetic lane with a frozen PREREG in the same scratch folder (pipe.py, pipe2.py), which ran `sf.run` end to end; base_map.csv (not sealed) for the book class.

### 1. Answers table (draft 3, "Answers to the second critic")
| Item | Verdict | Line / quote | Fix |
|---|---|---|---|
| 5 quote stop 30 d, below 0.90 failure, else censored | OK | L131 `stop_quote = last if (end - last).days > STALE_DAYS`; L154-157; L165-166. Test: 31 d stale censored, last exposure day = last quote (OK); 30 d is not stale (OK) | none |
| 6 each reading ends at its own failure | OK | L153 `stop = rec[f"fail_day_{reading}"] or end` | none |
| 7 envelope withdrawn | OK | `estimate()` L207-214 has no envelope | none |
| 8 measured = 2 quoted days and not constant | BLOCKING | L97 `constant(px)` and L117 use the WHOLE series, not the window. Case: pre-entry 1.0, window 0.0 after entry gives measured=1, fail_main=1 on the entry day, exposure 0.0. The DRAFT says a constant series is unmeasured (L74, L87) | L117: `constant({d: p for d, p in px.items() if start <= d < end})`; add a test |
| 10-11 quoted days only | OK | L141-142 (no quote: run breaks, day not added); tested | none |
| 12 missing coin file refuses | OK | L293-296; test passes | none |
| 13 UST bound | MINOR | L122 `if fd and start <= fd < end`: if fd is before UST's entry the bound is silently a no-op (pipe test: ust_bound unchanged). Also L126 puts the 495 assumed days into `_days_main` | assert the bound fired; keep the assumed days out of by_year or label them |
| 14-16 book by address, Mock-USDG out | OK | L232-238, L250-251. Checked: 62 rows, 53 distinct base, 52 without the mock (the mock is the row asset USDG, base Mock-USDG) | none |
| 17 known failures by id | OK | L35-36 | none |
| 18-20 unit is the coin | OK | keyed by id L250-254 | none |
| 21-22 counts | MINOR | "50 distinct symbols" counts Mock-USDG. Without it: 49 | wording |
| 24-25 NaN guard, strict JSON | OK | L202-203 guard; L327-335 clean(); L322 allow_nan=False. Strict JSON parse passed on the synthetic run | none |
| 27 `tokens` key checked | BLOCKING | L69-74 raise only when NO key is present. An empty list (L76 loop yields {}) and a body whose rows lack peggedUSD (e.g. only peggedEUR) pass silently. Synthetic run: "empty tokens list" and "tokens with only peggedEUR" both ran, the coin vanished from n_entered and from n_unmeasured, no refusal | raise when the parsed dict is empty; the draft's "no history refuses" then holds |
| 29 one clean probe | OK | not checkable by me (sealed) | none |
| 30-35 blind zones | MINOR | not written: a coin that stops quoting during its fall with the last quote below 0.90 but less than 30 days before the end. Hand case: 6 sub-threshold tail quotes, last quote 20 d before end: main counts those 6 days as survival and does not fail; carry fails at run start | add to blind zones |
| 36-37 coverage, unmapped share | OK | L255-259 coverage; L269-270 unmapped | see item 4 on coverage |
| 38 second event class withdrawn | OK | no code | none |
| 39 "inside the h* range" | OK | h_star_band (L310) = [0.02559, 0.14454]: 2.6% to 14.5% (OK). Table cells recomputed by hand (OK) | none |
| 40 price reads disclosed | OK | text, not code | none |
| 41-46 attribution, prior, sources, rounding | OK | text | none |
| 47 13 tests | OK | 13 run, all OK; the list omits the shared-gecko refusal, which is untested | add a test |

### 2. coin_record, line by line
| Item | Verdict | Line / quote | Fix |
|---|---|---|---|
| Entry (first day supply >= 10m before END) | OK | L112 | none |
| Measured | BLOCKING | see 1 (L97, L117) | window constancy |
| Unmeasured branch and unquoted span | OK | L120-128 | none |
| Main loop: no quote breaks the run, not exposure | OK | L141-142; gap case: main 5 + gap + 2 gives no failure, as written | none |
| Carry bridges up to 7 days | OK | L139 `carried < CARRY_DAYS`: at most 7 carried days, then the run breaks (L141). Carried sub-threshold days extend a run (the 3 + 4 carried case reached 7 on day 106) | write in the DRAFT that carried days count toward the run |
| Failure exposure on the run's first day | MINOR | L144 appends the day, L146-148 set fail_day = run_start, L159 keeps days `x < stop`. So run_start and after are NOT exposure (test: 100 days, years 0.274 OK). The DRAFT says only "ends at its own failure, on the run's first day", which is ambiguous | write "exposure = days strictly before the run's first day" |
| Quote stop, stale > 30 d | OK | L131, L154-158, L165-166; tested | none |
| Single-print quote-stop failure vs the 7-day rule | MINOR | L156-157 fails the main reading on one print. Stale case: 3 final quotes at 0.5 gives main fail dated the last quote (2026-10-31) and carry fail dated last-2 (2026-10-29). The DRAFT's failure rule (L88-89) says 7 consecutive days and does not carve out the stop rule | add the exception to the failure definition |
| Censored at quote stop counts the last quote as exposure | OK | L158, L163; 31 d case: last exposure day = 2026-10-31 = last quote | none |
| Unquoted coin-years | MINOR | L163-164 span stops at `stop`, so for stale coins the days from the last quote to END are reported nowhere (31 d case: unquoted 0.0). Fresh coins do count their trailing days (30 d case: 0.079) | count trailing days consistently |
| UST bound | MINOR | see 1 (L122, L126) | assert; label |

### 3. Computed items
| Item | Verdict | Result / line | Fix |
|---|---|---|---|
| Book class by base address | BLOCKING (format) | load_book_addresses gives 52 base addresses, all 0x + 40 hex (OK). The code lower-cases coin addresses (L250) and does no format check or prefix strip. Synthetic: an address written as "ethereum:0x4c9e..." ran with no refusal and matches nothing. The DRAFT says the three coin files' address format was checked but never writes it. Also the 52 includes one address that appears only in a depth-1 row (wrapper) | write the observed format in the DRAFT; in code assert `0x[0-9a-f]{40}` (or strip a chain prefix) and refuse when the book matches zero |
| Type-0 claim | MINOR | DRAFT L99-100 says "type-0 accounting assets"; load_book_addresses has no type filter (base_map has no type column). The 2 slpUSDC LP rows share base USDC with fUSDC, so no effect here | wording or add the type column |
| Known-failure coverage by id | OK in code, not checkable by me | L255-259. A known id that is not a peggedUSD coin shows as "not listed", which hides a peg mismatch | print the peg for each known id |
| Refusals: missing file | OK | tested | none |
| Refusals: shared gecko_id | MINOR | L297-299 SystemExit, untested | add test |
| Refusals: body with no history | BLOCKING | see 1 (item 27) | fix parse_supply |
| by_year | MINOR | L217-228: main only, so carry-only failures are not in the year table; bound days counted as coin-years | say so, or add carry columns |
| strict-JSON clean() | OK | synthetic summary.json parsed with parse_constant raising: OK | none |
| Sensitivities: entry_1m, threshold_095, ust_bound | OK | keys present in the synthetic run; L306-308 | none |
| "cash instead of 1.52" listed as a sensitivity | MINOR | L309 prints only the cash h* table, not a rate | say it is a table, not a sensitivity |
| n_stale_quote_listed | MINOR | L261 counts only entered coins (last_quote is set only inside the window). The DRAFT says "listed coins" | count all listed coins with quotes |
| Denominator and failure counts | OK | estimate() counts each coin at most once per reading, so failures = failing coins | none |

### 4. Draft vs code, both ways
- Draft says the run refuses a body with no supply history: code does not refuse the empty or no-peggedUSD body (see BLOCKING above).
- Draft says the run refuses a shared gecko_id: code does (L297-299), not tested.
- Draft says the sensitivities are the cash bar: code gives a table only.
- Code writes coins.csv and summary.json: not in the draft, add a line.
- Draft says R549's Y range is 2.2-3.5: R549 PREREG L309-312 says "Y_promised between 2.2 and 3.5"; the 2.8 midpoint is the draft's own, label it.
- Draft's UST date 2022-05-11 is the latest start the reader allows ("starts by 2022-05-11"); using it adds about 2 days of exposure. Negligible, say so.
- The draft's prior (1.3-6.7%) is not in R549; fine as an assumed prior, mark it so.

### Blocking list before freeze
1. L117 (and L97): constancy over the window, not the whole series; add a test.
2. L69-81 parse_supply: refuse an empty tokens list and a body with no peggedUSD row; add tests.
3. Coin address format: write it in the DRAFT and assert it in code; refuse when the book matches zero addresses.

Then add the minor fixes (failure-day wording, carry counting, trailing unquoted days, single-print exception, UST bound assert and label, by_year carry note, gecko test), and run a fourth read.

Verdict: not freezable. Fix the three blocking items, then a fourth read, and freeze.

---

## My checks (2026-12-09)
| Item | Checked how | Result | Change |
|---|---|---|---|
| 1 constancy over the whole series | Read `coin_record`: `constant(px)` took the whole series | Confirmed | Constancy in the window; test `test_constancy_is_judged_in_the_window` |
| 2 empty or non-dollar body | Read `parse_supply`: an empty `tokens` list returns {} | Confirmed | Reported in `no_supply_history` rather than refused: such a coin cannot enter, and a refusal would stop the whole run for one listed coin. A body with no history key still refuses. Test `test_no_history_and_other_chain_addresses_are_reported` |
| 3 address format | Read `compute`: no format check | Confirmed | Only "0x" + 40 hex is used; others counted in `n_address_not_evm`; `run` refuses a book with no match. Tests for both |
| Trailing unquoted days | Read the span: it stops at the exit | Confirmed as a definition, not a bug | Defined in the DRAFT: entry to exit |
| `n_stale_quote_listed` counts entered coins only | Read the line | Confirmed | Renamed `n_stale_quote_entered` and counted over entered coins |
| 50 symbols include the mock | Recounted `base_map.csv`: 62 rows, 53 base addresses, 52 without the mock, 49 symbols | Confirmed | DRAFT says 49 |
| UST bound silent | Read: a no-op when the date is outside the window | Confirmed | `ust_bound_applied` |
| Single-print quote stop, carried days, failure-day wording, by_year main only, cash a table, outputs, 2.8 midpoint, UST date | Read the code against the DRAFT | Confirmed | Wording in draft 4 |

17 tests pass (`.venv/bin/python -m unittest tests.test_run_stable_failure`).
