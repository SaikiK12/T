# Critic of R553 lst_discount_v1 before the freeze (Haiku, 2026-12-09)

A Haiku critic read the draft PREREG, `scripts/run_lst_discount.py` and `tests/test_run_lst_discount.py`. It ran
`power` and the tests, not `run`. Its report is below, verbatim. My checks and actions follow it.

## Report

CRITIC REPORT: lst_discount_v1 (PREREG, runner, tests). Nothing written under /home/user/T. Ran `power` (output
matches PREREG table) and `tests.test_run_lst_discount` (9 tests OK). The one-shot `run` was not run.

BLOCKING

1. **check_data opens the sealed window.** scripts/run_lst_discount.py:214-215 hashes every file in the folder:
   `have = {str(x.relative_to(folder)): hashlib.sha256(x.read_bytes()).hexdigest() for x in sorted(Path(folder).rglob("*")) if x.is_file()}`.
   data/lst_1h/raw/ holds WBETHETH-1h-2026-11-18.zip and BNSOLSOL-1h-2026-11-18.zip (ls confirmed). check_data runs
   at :300 and :309, so both sealed files are read. PREREG:53-54 says "The runner never opens a file dated 2026-11-18
   or later." That is false. Fix before freeze: skip names dated >= SEALED_FROM in the byte hash, and check only their
   presence and name against the provenance, or reword the PREREG.

2. **The Inputs table is empty and cannot be filled after freeze.** PREREG:182-186 has no rows.
   run_lst_discount.py:202-203 raises "no input hashes in the PREREG", so run would refuse. lab/prereg.py:18-25
   freeze() only hashes the file, and verify() (lab/prereg.py:28-38) refuses any later edit. Nothing in the code fills
   the table, so the rows must be written before freeze(). Decide which files are frozen (the runner and test are the
   obvious ones, and the runner's own hash then blocks any later fix to it).

MINOR

3. **Fair window is not the Gemini rule, and the PREREG says it is.** Runner:34 says "as in the Gemini code" and :76
   uses `range(LOOKBACK, len(t1))` (from hour 168). Gemini five_family_extension_lab.py:137 `if idx < 24: return 0.0`
   and :139 `lo = max(0, idx - lookback)` use partial windows from hour 24. The pilot's Method
   (lst_discount_count_20261208.md:97) also says "from hour 24 on". PREREG:67 says "no quote before hour 168". Name
   this as a deviation or change the code.

4. **Look-ahead: none found.** fair_by_hour :77 uses c1[k-168:k] (closes k-168..k-1). The hour re-price (:88-96)
   uses last_c from earlier minutes only (last_c is updated at :108-109, after the minute). The entry-minute ask (:101)
   uses cl[i] but is live from i+1, and the `elif` at :102 blocks a same-minute exit.

5. **Fill realism matches the spec.** :97 `v[i] > 0`, :98 `lo[i] < order`, :102 `hi[i] > order`, strict throughout.
   Entry and exit cannot share a minute. Blind spot (PREREG:130-137 covers it only partly): a first trade of a minute
   already through the bid fills at the bid.

6. **Window is correct.** END_MS :31 is 2026-11-18T00:00 (checked). load_klines :57 skips names >= "2026-11-18"
   (string test checked: "2026-11-17" kept, "2026-11-18" skipped, "2026-10" kept). :67 applies t < END_MS. The only
   leak is finding 1.

7. **Timestamps are correct.** _ms (:50) divides values > 1e14 by 1000. Files are microseconds
   (1793491200000000 = 2026-11-01). No header rows. The 1m "no gaps" claim (PREREG:60-61) is a loader record;
   simulate() does not check minute gaps.

8. **Arithmetic is correct.** Net = gross − 2·fee (:244). daily_pnl telescopes (:133-149), and the test passes.
   t = s/(sd√n) (:157), SE (:167), bp_day = s/days (:166). If s <= 0, best_year_share is NaN (:164), which fails
   row_pass through the bp gate too. TAIL is 2025-10-09..10-17 (checked). in_tail overlap (:118-119) is correct.
   window_days (:221) removes 8 tail days. Small mismatch: window_days starts the day after the first fair hour's day,
   so trips entering on that day are in the net sum (:240) but not in the denominator or the daily marks. The daily
   sum therefore does not equal the trip net in compute(). Negligible, but the PREREG should not claim it does.

9. **Gate values match.** BAR 0.39 (:37), T_CRIT 2.50 (:38), BEST_YEAR_MAX 0.60 (:39), MIN_TRIPS 10 (:40), the four
   RULES (:42-43), and decide on 1x only (:271). PREREG:104-108 agrees.

10. **Power table matches the code.** I ran it: 15/15 0.21/0.00; 30/15 0.41/0.63; 45/10 0.41/0.60; 60/8 (sd 15)
    0.44/0.66; 30/5 0.14/0.00; 100/3 0.27/0.16. The PREREG header says "sd 13" while row 60/8 uses sd 15 (:114, :122).
    sd 13 comes from taker trips at -15/-3, and maker trips at -30/0 may differ.

11. **PREREG claims against the pilot.** Taker range 0.16 to 0.48 and 15-20 bp range -0.78 to +0.11 match pilot
    Table 2. The 5.4 and 8.1 episodes a year match. The maker bound +0.27 matches the addendum. P(PASS) =
    0.25·0.6 + 0.75·0.05 = 0.19 and PPV 0.80 are arithmetically right.
    - PREREG:150 "37 → 8 episodes a year" is wrong: pilot Table 1 counts partial calendar years (2023 about 7.5
      months, 2026 about 10.5 months), so they are not per year.
    - PREREG:106 says "Bonferroni over 4 rows at α 0.05". One-sided 0.05/4 gives z ≈ 2.24, so 2.50 is stricter.
      Label it as a choice.

12. **Test coverage gaps.** No test for load_klines file-skipping, the microsecond conversion, check_data, or the
    sealed-day check. The unit tests do cover the fill rules and the daily sum.

13. **Edge case in write().** If `trips` is empty, `trips[0]` at runner:272-275 raises after `.read_started` (:304)
    is created. That burns the one run with no output. Guard it.

14. **Not checked.** The micro base rate (0 of 6, Laplace 1/8 printed as 0.12) was not re-run. The 1m minute-gap
    claim was not recomputed.

## My checks and actions
- **1 (blocking): verified and fixed.** `check_data` read the bytes of the two 2026-11-18 hourly zips. A new
  `sealed(name)` function now drives both the loader skip and the data check, and a sealed file is matched by name
  only. A test patches `Path.read_bytes` to fail on any sealed name and passes. Both data folders pass the new check.
- **2 (blocking): verified and fixed.** The Inputs table is filled at the freeze.
- **3: verified** (`five_family_extension_lab.py:137-139`). Named as a deviation in the PREREG; the code keeps full
  windows.
- **8: verified and fixed** before this report arrived. `window_days` now starts on the first fair hour's day.
- **10, 11: wording fixed** in the PREREG.
- **12, 13: fixed.** There are three new tests (sealed names, microseconds, the data check), and `write` handles an
  empty trip list.
- **5: no change.** A trade below the bid means the resting bid was hit first (price priority), so a fill at the bid
  is right.
- **14: I re-ran the base rate:** micro 0 pass, 6 fail or null, Laplace 0.12 (`scripts/base_rates.py --family micro`).
