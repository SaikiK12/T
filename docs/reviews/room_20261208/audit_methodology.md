# Research methodology audit, 2026-12-08

Prefix: MT. Auditor: Haiku room member. Scope: which written rules are enforced by code, recurring lessons, multiple
testing, costs, look-ahead. Read-only; nothing else written under the repo.

## Scope and what I checked / did not check

Checked (opened or grepped in this session):
- `AGENTS.md` (hard rules and working rules), `CLAUDE.md` (not re-grepped for line numbers, so no line-cited quote
  from it), `docs/QUANT_PLAYBOOK.md`, `docs/GATES.md`, `registry/refresh_queue.csv` (Q12, Q13, Q14), the newest
  entries of `docs/LESSONS.md` (headers L066-L094 and the tail of 250 lines), the head of `docs/reviews/open_questions.md`.
- Enforcement code: `lab/__main__.py` (integrity command), `scripts/check_research_integrity.py` (lines 143-320),
  `lab/prereg.py` (whole file), `lab/registry.py` (lines 40-100), `scripts/precommit_guard.py` (whole file),
  `scripts/lab_board.py` (grep only), `scripts/registry_haircut.py` (head), `lab/inference.py:41`,
  `templates/lane/PREREG.md` (lines 38-70), `.github/workflows/checks.yml:36-38`, `tests/` (file names).
- Greps: haircut and DSR users; flat cost constants in `lab/` and `scripts/`; forward shifts (`shift(-`, `i + 1`,
  `"future"`) in `lab/`; `prereg.verify(` callers; `forecasts.csv` users; `best_year` users; `2x` and `DSR` mentions in
  `experiments/*/FINDINGS.md` (git-tracked, 262 files, journals excluded).
- Counts from `registry/rounds.csv`: 326 rows, 6 rows with blank `trials` (R143, R144, R180, R181, R183, R184), raw
  trial sum 9,785,839.

Not checked:
- I did not run the test suite, `python -m lab integrity`, or `scripts/registry_haircut.py` to completion (it stops on
  a missing scipy, see MT06).
- I did not read `registry/forecasts.csv`, any PREREG body or any FINDINGS body in full; "2x" and "DSR" counts are
  file-level greps, not reads.
- I did not open `experiments/*/journal/`, `data/*/reserved/`, `forward_status`, or any `paper_ledger/` file. Per the
  coordinator's message, I quote no performance number from the Gemini-agent docs, and I did not compare them.
- I did not verify the "3x" half of the cost rule (grep counted only "2x").
- The three `scripts/run_*.py` files that lack a `verify(` call were not named.
- `CLAUDE.md` line numbers were not obtained, so I cite its rules by section only.

## Part 1: rule-by-rule enforcement table

| Rule (source) | Enforced by | Proposed check |
|---|---|---|
| Freeze before any statistic (AGENTS.md hard rule 1) | Hash only: `lab/prereg.py:28-35` `verify`, called by 252 of 255 tracked `scripts/run_*.py` (grep, `verify(`); `scripts/check_research_integrity.py:294-300` checks sidecar hash. **Freeze-before-result ordering: NOT ENFORCED** (MT02) | Compare first git commit of `PREREG.sha256` with first commit of any result file (`FINDINGS.md`, `results/`) per lane |
| Frozen files never edited (rule 2) | Sidecar hash, `lab/prereg.py:31-35`; `check_research_integrity.py` HASH_MISMATCH | Adequate for the hash; add git-order check (MT02) |
| Registry row per round with trial count (AGENTS.md:37) | `check_research_integrity.py:163` allows blank trials; `lab/registry.py:100` counts blank as 0 | Require non-empty `trials` for any status other than PLANNED (MT05) |
| Read a result against `program_trials()` (AGENTS.md:38) | `lab/registry.py:98-100` returns raw sum (9,785,839); used as `program_trials=` in scripts such as `scripts/run_cde_carry_screen.py:135`; the template calls the raw sum "bookkeeping" (`templates/lane/PREREG.md:48-49`) | A lane-family effective count (`lane_families.csv` plus Bonferroni), returned beside the raw sum (MT07) |
| Cost sensitivity 1x/2x/3x in every FINDINGS (AGENTS.md:39) | **NOT ENFORCED.** 245 of 262 tracked FINDINGS contain "2x" (grep); no check reads FINDINGS for multiples | FINDINGS lint: require lines for 1x, 2x and 3x in every DONE lane (MT09) |
| Forecast section: family pass share, pi, power, P(PASS), PPV (CLAUDE.md step 4) and template `templates/lane/PREREG.md:52-59` | **NOT ENFORCED.** No code finds "Forecast" or "pre-mortem" (grep of `scripts/`, `lab/`). `registry/forecasts.csv` is read by `scripts/lab_board.py:180` and `scripts/score_forecasts.py`, never required per round | Integrity FAIL for a non-PLANNED PREREG with no `## Forecast` numbers and no `forecasts.csv` row whose round id matches (MT01) |
| Break-even and power before the freeze (CLAUDE.md step 4; L009, L012) | **NOT ENFORCED.** The template has no break-even section; only "Power at the decided look." (`templates/lane/PREREG.md:56`) | Template section plus integrity FAIL when empty (MT01) |
| Pre-mortem, five lines (CLAUDE.md step 4) | **NOT ENFORCED.** No match for "pre-mortem" in `scripts/` or `lab/` | Same section check as above (MT01) |
| Multiplicity: all variants and lane count (template `templates/lane/PREREG.md:47-50`) | Free text. `lab/registry.py:98` is the only counter | Fill-in check, and an effective count (MT07) |
| Haircut of winners: DSR / Harvey-Liu-Zhu (playbook item 6) | `lab/inference.py:41` `dsr()` exists; `scripts/registry_haircut.py` runs over `registry/live_claims.csv`. In FINDINGS, only 4 of 262 mention deflated, DSR or Harvey. The haircut script fails here on a missing scipy (`lab/formulas.py:30`) | Run haircut in CI; require a haircut line in every FINDINGS that names a t-stat (MT06) |
| Supply of chances per year, by-year table, best-year share (CLAUDE.md step 4; L003, L077) | Partial. `best_year` appears in several scripts (e.g. `lab/screen.py`, `scripts/run_minflow.py`), not in any integrity check | Integrity WARN when a FINDINGS has a t-stat and no by-year table (MT10) |
| Seen-before search before writing a PREREG (CLAUDE.md "How I approach", item 0; L070-L072) | `scripts/seen_rounds.py` exists and has `tests/test_seen_rounds.py`; not in `.github/workflows/checks.yml` or any hook. PREREG "Samples already seen" is free text (`templates/lane/PREREG.md:64`) | Integrity FAIL unless "Samples already seen" names a seen_rounds run date (MT08) |
| precommit_guard before every commit (CLAUDE.md rule 3; L068) | `scripts/precommit_guard.py` is tested (`tests/test_precommit_guard.py`) but **not wired**: `.git/hooks` holds only samples, `core.hooksPath` unset, not in CI (MT03) | Install a git pre-commit hook or CI job that runs it |
| `python -m lab integrity` before intake or queue commits (AGENTS.md) | Wired in CI (`.github/workflows/checks.yml:38`). Metadata only: no costs, forecasts, FINDINGS checks | Add the checks in MT01, MT05, MT09 to this command |
| Unit tests before committing `lab/` (AGENTS.md:41) | Not checked here (no hook seen); not run by me | Verify CI runs `unittest discover` on `lab/` changes |
| Reserved samples need a frozen token (GATES.md) | `lab/panel.py:16` `RESERVED_TOKEN = "RESERVED-2020-READ"`; enforcement in `load_panel` not read by me | Not checked |
| Flat cost not used for a venue with a higher measured fee (playbook item 11; Q3, Q12) | **NOT ENFORCED.** Flat tuples in `lab/carrylane.py:46`, `scripts/run_gap_breadth.py:36`, `scripts/run_carry_meta.py:43`, `scripts/run_xfund_listing.py:56`, `scripts/run_levcarry.py:60` (MT04) | Venue cost table with source and a check that cost >= venue fee at run start (MT04) |
| Look-ahead: no future shifts in lab (CLAUDE.md "Make"; playbook item 25) | `grep shift(-` over `lab/` returns nothing. Day-start and candle-open checks are per lane (L088, Q11), not general | Loader contract test (MT11) |

## Findings

| id | sev | path:line | quote | problem | fix | hours |
|---|---|---|---|---|---|---|
| MT01 | critical | templates/lane/PREREG.md:57 | "P(PASS) = pi·power + (1 − pi)·alpha" | Forecast, break-even, power and pre-mortem are required by the template and CLAUDE.md step 4, but no code reads them. `scripts/check_research_integrity.py:170` only warns on a missing digest. A lane can be frozen with an empty forecast; the forecasts log (`registry/forecasts.csv`) is not required to match a round. | Integrity FAIL for non-PLANNED PREREGs whose "Forecast" section has no numbers or whose round has no `forecasts.csv` row; parse "Power" and "break-even" lines. | 4 |
| MT02 | critical | lab/prereg.py:19 | "Refuses to overwrite: a frozen spec is never re-frozen." | The hash proves the spec did not change after the sidecar. Nothing proves the sidecar came before the results. Freeze-before-run (AGENTS.md rule 1) rests on author discipline. `check_research_integrity.py` contains no git-order comparison. | For each lane, compare the first commit of `PREREG.sha256` with the first commit of FINDINGS or results (`git log --diff-filter=A`); FAIL if results come first. Record the freeze commit in the registry row. | 3 |
| MT03 | high | scripts/precommit_guard.py:4 | "This guard runs before every commit:" | The guard is documented as run before every commit but is not wired anywhere (no hook, no CI step). Its only enforcer is its own test. Its shrink rule (under 10%) would not catch the L094 stale-copy erasure if the file did not shrink that much. | Install `.git/hooks/pre-commit` (or `core.hooksPath`) that runs the guard and `python -m lab integrity`; add a CI job that fails if the guard fails. | 1 |
| MT04 | high | registry/refresh_queue.csv:13 | "so a flat 7 bp is below the fee for any Gate leg taken by taker" | Q12 is the open record of the flat cost being below Gate's 7.5 bp taker fee. The same flat tuple is in five run scripts and the v1 forward carry lanes (`lab/carrylane.py:46`, Q6). Lessons L089 and Q12 are the same failure: a flat cost reused beyond its venue. No check connects a cost constant to a venue fee. | A venue cost table (`lab/config.py`) with each fee's source path; a runner assertion that `cost >= fee_taker` for each leg's venue; FAIL otherwise. Re-run the five lanes at measured cost before the 2027-01-20 read. | 4 |
| MT05 | high | scripts/check_research_integrity.py:163 | `if row["trials"] and not re.fullmatch(r"[0-9]+", row["trials"]):` | A blank `trials` passes. Six rows are blank (R143, R144, R180, R181, R183, R184), and `lab/registry.py:100` sums blanks as 0, which understates the program count used in every program_trials read. | FAIL on a blank `trials` for any status other than PLANNED; backfill the six rows from their FINDINGS or mark them with an explicit count. | 1 |
| MT06 | high | lab/formulas.py:30 | "import scipy.optimize as spo" | The haircut script (`scripts/registry_haircut.py`, playbook item 6) cannot run in this environment (`ModuleNotFoundError: No module named 'scipy'`), and it is not in CI. Only 4 of 262 tracked FINDINGS mention DSR, deflated or Harvey. `lab/inference.py:41` `dsr()` is never called from FINDINGS. | Add scipy to `requirements-test.lock`; run `registry_haircut.py` in CI; FINDINGS lint asks for a haircut line whenever a t-stat is reported. | 2 |
| MT07 | high | templates/lane/PREREG.md:49 | "The raw program sum is bookkeeping, not an effective independent-test count" | AGENTS.md:38 says to read results against `program_trials()`, which returns the raw sum (9,785,839 over 326 rows, `lab/registry.py:100`). The template says that sum is not a count of independent tests, but no function returns the effective count. Per-family counts exist only in `registry_haircut.py`. | Add `lab/registry.effective_trials(family)` built on `registry/lane_families.csv`; print both numbers beside each t-stat in FINDINGS. | 3 |
| MT08 | high | templates/lane/PREREG.md:64 | "Samples already seen by any parent/search: ___." | The seen-before search (L070-L072, L080) is a free-text field. `scripts/seen_rounds.py` exists with tests, but it is in no CI job. L085 and L080 show readers and I re-deriving what was already read. | Integrity FAIL unless a new PREREG's "Samples already seen" line cites a `seen_rounds.py` output file; wire `seen_rounds.py` into `lab integrity`. | 3 |
| MT09 | medium | AGENTS.md:39 | "Report cost sensitivity (1x, 2x, 3x) in every FINDINGS." | 245 of 262 tracked FINDINGS contain "2x" (grep); no check requires 1x, 2x and 3x lines together. The rule is enforced by memory. | FINDINGS lint: each DONE lane names 1x, 2x and 3x costs with numbers; WARN then FAIL after a grace date. | 2 |
| MT10 | medium | lab/screen.py (best_year) | (grep: `best_year` in `lab/screen.py` and five scripts) | L003 and L077 say read the by-year table and the best-year share before the headline. The check is not automated; the share is computed ad hoc in scripts. | A `lab/inference.by_year_share(returns)` function used by the FINDINGS template; integrity WARN when a t-stat appears with no by-year table. | 2 |
| MT11 | medium | docs/LESSONS.md:144 | "A fill rule in three lanes counted trades from before the order" | L088 is the second loader convention (after L010/L011: day start, candle open). Q11 and L088 were fixed lane by lane; no general loader contract test compares one window of candles with raw trades. | A test in `tests/` that, for each venue loader, checks the first bar's open against the previous trade price on a fixed window, and fails on mismatch. | 4 |
| MT12 | medium | registry/refresh_queue.csv:14 | "can pass return correlation >= 0.9" | Q13: the identity guard is correlation only (`lab/carrylane.py:47` `CORR = (30, 0.9, 20)`; `lab/xfund.py:139` `corr_min=0.9`). A price-level or currency mismatch passes (SKHY vs SKHX, L093). | Add a level check (price ratio within a band, quote currency equal) beside correlation in the same guard; unit test with the SKHY/SKHX pair. | 2 |
| MT13 | medium | scripts/run_weekend_reopen.py:48 | "COST_BP = 12.0" | Hard-coded per-rule round-trip costs (`scripts/usdtmint_rule.py:33` `UNIT_COST_BP = 10.0`; `scripts/eventdrift_rule.py:26` `UNIT_COST_BP = 12.0`; `lab/config.py:13` "flat per trade, as hypermine COST"). Each has a source comment, none is checked against a fee table. | Same venue cost table as MT04; a rule module imports its cost from it. | 2 |
| MT14 | medium | templates/lane/PREREG.md:48-49 | "Program trials so far: ___." | The template asks for a count that the registry already holds, but it is typed by hand. | Auto-fill the count from `registry.program_trials` at freeze time, written into the PREREG before the sidecar. | 1 |
| MT15 | medium | refresh_queue.csv:15 | "but their funding files keep hourly rows of 0" | Q14: dead-market funding rows (zeros after trading stopped) are read as free legs. `lab/freshness.py` exists (`state()` at line 49) but I did not verify it covers funding rows with no price. | Freshness rule: a funding row counts only when the same market's price file has a bar within 24 hours; test on the cash, flx and km markets. | 2 |

## Recurring lessons (same failure twice or more, LESSONS.md entries)

| Failure | Entries | Code check now prevents a third time? |
|---|---|---|
| Power, break-even or sizing arithmetic done after the freeze, or against the mechanical size | L009, L012, L018, L079, L081, L086 | No. The template has the sections (`templates/lane/PREREG.md:56`); nothing reads them (MT01). L086's error-bar rule is not checked. |
| Loader convention: day start, candle open, bar times | L010, L011, L015, L088 | Partly. Q11 and per-lane unit tests exist; no general loader test (MT11). |
| Flat or wrong cost reused for another venue or book | L089, Q12 (queue) | No. MT04 and MT13. This is the second instance, and the check is not built. |
| A test or comparison on the wrong instrument or level; a guard that checks only correlation | L093, Q13 | No (MT12). |
| A "blocked for data" or "closed" claim contradicted by data already held, or a premise not checked | L080, L082, L084 | No. The sidecar hash (L084) holds, but it does not check the held-data premise. |
| The seen-before search skipped, or repeated from memory | L067, L070, L071, L072, L080, L085 | No. `seen_rounds.py` is not in CI (MT08). |
| Silent overwrite or a stale copy erasing notes | L019, L068, L094 | Partly. The guard exists (MT03) but is unwired, and L094 happened after it was written. |
| One season or one year carrying the headline | L003, L077, L094 | No. MT10. |

## Top 5 (ordered by value: what breaks money, truth of results, or the lab's rules first)

1. **MT02, freeze order.** Without a git-order check, the freeze rule (AGENTS.md rule 1) is an honour system. Fix:
   compare the sidecar's first commit with the first result commit per lane. 3 hours.
2. **MT04, flat costs.** Q12 shows one lane whose cost is below the venue's fee, and five scripts share the same
   tuple. Fix: venue cost table plus a runner assertion. Re-run the affected lanes before their reads. 4 hours.
3. **MT01, forecasts and break-even.** Required by CLAUDE.md step 4, unchecked. Fix: integrity FAIL on an empty
   forecast section. 4 hours.
4. **MT07 and MT06, multiplicity.** `program_trials` is the raw sum the template calls bookkeeping, and the haircut
   script cannot run here. Fix: an effective count plus a scipy requirement and a CI run. 5 hours together.
5. **MT03 and MT05, wiring and blank counts.** The guard is unwired; six rows have blank trial counts. Fix: a
   pre-commit hook and a FAIL on blank `trials`. 2 hours.

## Top 10 methodology fixes, each with its enforcing check

1. Freeze order: git-order check of `PREREG.sha256` against the first result commit (`lab integrity`). [MT02]
2. Venue cost table with source; runner asserts cost >= venue taker fee (`lab/config.py`, runner start). [MT04, MT13]
3. Forecast section and `forecasts.csv` row required per non-PLANNED round (`check_research_integrity.py`). [MT01]
4. Break-even and power section, filled with numbers, required in the PREREG template and checked the same way. [MT01]
5. Non-blank `trials` required; blank rows backfilled (`check_research_integrity.py:163`). [MT05]
6. `effective_trials(family)` beside the raw `program_trials` (`lab/registry.py`). [MT07]
7. scipy in the lock, `registry_haircut.py` in CI, and a FINDINGS lint for a haircut line on each t-stat. [MT06, MT09]
8. Seen-before check: a PREREG's "Samples already seen" must cite a `seen_rounds.py` output, run in CI. [MT08]
9. Pre-commit hook plus CI job running `precommit_guard.py` and `lab integrity`. [MT03]
10. Loader contract test: first bar open against previous trade on a fixed window, for every venue loader (`tests/`). [MT11]

## Enhancements (not broken, worth building)

- A by-year and best-year-share function used by FINDINGS (MT10); the scripts already compute it ad hoc
  (`best_year` in `lab/screen.py`).
- Level and currency guard for the carry identity check (MT12; `lab/xfund.py:139` corr_min).
- A decay monitor for the forward lanes with a stop (playbook item 14, "not built as a monitor").
- Freshness for funding rows on dead markets (MT15; `lab/freshness.py`).
- Auto-fill of program trials at freeze time (MT14).
- The playbook's "not built" items 5, 16, 28 and 31 (placebo in every carry PREREG, crowding, family stop rule,
  validity-selection check) have no check. Playbook item 31 is the one that matches L073.
- The three unnamed `scripts/run_*.py` files without a `verify(` call: list them and add the call or a reason.
