# Critic report, R536 locked_carry_alts_v1 (FINDINGS.md, critic round 536)

Scope: FINDINGS.md (working tree, including the uncommitted section "A check added after the run"), PREREG.md, DEVIATIONS.md, run.log, post.log, results/summary.json, results/calendar.csv, results/locks.csv, scripts/run_locked_carry_alts.py, scripts/run_locked_carry_alts_post.py, scripts/run_locked_carry.py (engine), registry/rounds.csv, registry/forecasts.csv, experiments/locked_carry_v1/FINDINGS.md and results/summary.json. Git log and sha256 were read for run order and input hashes. I did not open any journal folder and did not run the runners. I could not read data/coinm_1h or data/spot_1h (outside my list), so the post-hoc section's numbers are unverified.

## ERRORS

Direction: F = favourable to the verdict or a cleaner story; N = neutral.

1. **FINDINGS, "What it says", first bullet: "No lock on the three decided coins earned less than the T-bill it gave up."** Unqualified. It holds at 2x only.
   - Source: results/summary.json, rules with hurdle 0.03: locks_below_tbill_3x = BNB 4, XRP 3, SOL 2. The 1x count is 0 for all three.
   - by_year_3x: SOL 2026 = -0.18; BNB 2023 = -0.15; XRP 2023 = -0.34. Years ahead at 3x: BNB 5/6, XRP 5/6, SOL 2/3.
   - The FINDINGS table gives only the 2x lock count. The PREREG ("Reported, not decided") promised each lock against the T-bill paid at 1x and 3x. Direction: F.

2. **FINDINGS, table "Numbers at the 3% hurdle" and "What it says": the average is presented with no concentration.** The PREREG pre-mortem 2 says the half-of-years check "guards against one year carrying a coin". It does not measure size, and the FINDINGS never reports how much of the excess one year carries.
   - Source: results/summary.json by_year_2x, h=3%. Summing the cumulative calendar-year values (my approximation, additive):
     - BNB: 2021 = 17.46 of about 31.0 total, so about 56%. Excluding 2021 the annualized excess is about 2.3 %/yr against the reported 5.32.
     - XRP: 2024 = 11.55 of about 22.2 total, so about 52%. Excluding 2024 it is about 1.9 %/yr against 3.78.
     - SOL: 2024 = 2.21 of about 4.2 total, so about 50%.
   - The FINDINGS gives "+3.4% to +5.3% a year" and "episodic" without these numbers. Direction: F.

3. **FINDINGS, "A check added after the run" (uncommitted in the working tree; not in commit 982ff463, which made the verdict commit at 13:14:59; FINDINGS mtime 13:15:59).** Four problems.
   - (a) "SOL 2024-12-27: 4.54% → 6.48% on 177 trades" is listed among thin-bar locks, but results/locks.csv gives that lock entry_trades = 37 (contract SOLUSD_250627, entry 2024-12-27 09:00). The 177 must be a later bar. As written, a reader takes it as an executable entry bar. Direction: F.
   - (b) "4 persisted" is judged on the entry bar and three further hours. That is a weak test of a stale print. The text does not say so. Direction: N.
   - (c) Conclusion "Both 2026 locks on XRP and SOL look like stale prints… That strengthens 'nearly closed in 2026'." It removes two thin 2026 locks but keeps XRP 2026-02-05 (106 trades, entry excess 6.15%, locks.csv) and BNB 2026-08-22 (668 trades, entry excess 3.02%). The "nearly closed" headline is then argued from the post-hoc subset. Direction: F.
   - (d) Its figures come from data/coinm_1h, which I could not read. Unverified. Also added after the verdict was committed, which the FINDINGS does not state.

4. **FINDINGS, "What it says", "BNB's 2026 excess (+2.94%) comes mostly from a lock entered in September 2025, at +12.7%/yr over the T-bill."**
   - Source: results/locks.csv row BNB, hurdle 0.03, contract BNBUSD_260327, entry 2025-09-26 11:00, tau 181.88, excess_ann 12.69. The excess_ann column is the 1x excess at entry, not a realized return. The lock runs to 2026-03-27, so about 86 of its 182 days fall in 2026.
   - "Mostly" is consistent with my back-of-envelope: that lock's 2026 part comes to about 2.9 points net of the T-bill, against 2.94 for BNB 2026 at 2x. The Aug 2026 BNB lock adds about zero. So the substance holds.
   - But "+12.7%/yr" is the entry-time 1x figure, not what the lock paid in 2026. Direction: F (unit mix).

5. **FINDINGS, "rich in 2021 and 2024 … thin in 2022-2023 … the years of strong leverage demand".**
   - Source: results/calendar.csv share_ge_3 (1x). BNB: 2021 66%, 2022 0%, 2023 0%, 2024 19%, 2025 1.5%, 2026 0.7%. XRP: 2021 77%, 2022 25%, 2023 10%, 2024 86%, 2025 18%, 2026 0.1%. SOL: 2024 46%, 2025 3.8%, 2026 under 0.1%.
   - BNB 2024 at 19% is not "rich" beside 2021 at 66%. XRP 2022 (25%) is above XRP 2025 (18%). The thin-2022-23 pattern holds for BNB only. 2025 is thin for BNB and SOL as well.
   - "The years of strong leverage demand" is an attribution with no file behind it. The FINDINGS labels the section "my reading", but the attribution is stated as fact. Direction: F.

6. **FINDINGS, "The 0% and 6% hurdles are in summary.json. Every coin's excess at 2x is positive at all three hurdles."** True of the totals only. It omits the h=0 result for XRP.
   - Source: results/summary.json, XRP hurdle 0.0: locks_below_tbill_2x = 8 of 17; years_pos_2x = 4 of 6; by_year_2x 2023 = -0.72, 2026 = -0.05. SOL hurdle 0.0: 2 of 5 locks below T-bill at 2x.
   - The PREREG reports h=0 and 6% as "reported, not decided", so the omission is not a breach. But the summary's one-line verdict on hurdles is more favourable than the rows. Direction: F.

7. **FINDINGS, "The altcoin quarterlies paid the same kind of locked premium as BTC's, at a similar size."**
   - Source: results/summary.json, h=3%, excess_2x: BTC (R335 summary, primary row) 5.58; BNB 5.32; XRP 3.78; SOL 2.00. SOL is under half of BTC. "Similar size" holds for BNB and (history) LINK/LTC only. Direction: F (mild).

8. **PREREG-promised items the FINDINGS omits.** Direction: F (omission). Each is in the PREREG's "Reported, not decided" or "Null, power and supply" sections:
   - Calendar of the best offer: percentiles p10/p50/p90 and shares at 0, 6 and 10%. Only the share at 3% (1x) appears. calendar.csv has the rest.
   - Locks per coin and year. The PREREG says "the locks per coin and year are reported." The FINDINGS gives only totals. From locks.csv, 2025 had 4 entries at h=3 (BNB 09-26, XRP 03-28, XRP 09-26, SOL 08-23) and 2026 to September had 4 (XRP 02-05, SOL 06-09, XRP 08-20, BNB 08-22). Entries are limited by occupancy (a lock blocks the engine), so this is not a supply count, but the PREREG asked for it and it is absent.
   - By year at 1x and 3x, and at h=0 and 6%: only 2x at h=3 appears.
   - Per-lock against the T-bill paid at 1x and 3x (see error 1).

9. **DEVIATIONS item 1, committed heading (commit 7ab91ea0, 13:10:32) reads "written 2026-12-01 13:12 UTC, before any re-run".** A heading later than the commit time. It was corrected to 13:10 in commit 982ff463 (13:14:59), after the post run. Item 2 discloses the correction and cites a "file time 13:10:06", which I cannot verify (the current mtime is 13:13:44). The ordering that matters still holds from git: commit 7ab91ea0 (13:10:32, with the post script, mtime 13:10:11) precedes the post run (13:10:40). Direction: N (process weakness, disclosed).

10. **Post script, "the only change".** The DEVIATIONS and the post script's docstring say the one change is the empty-year percentile. The implementation is `L.np.percentile = _safe_percentile`, a process-wide monkeypatch of numpy, not a change to the calendar function. Its effect on decided rows is nil, as the run comparison shows (point 3 of the verification below). Direction: N.

11. **registry/rounds.csv row R536 is still "REGISTERED,PENDING" (working tree and HEAD).** FINDINGS says DATA_PASS and forecasts.csv F060 resolves it. R335's row is DONE/DATA_PASS. Direction: N (bookkeeping).

## WEAK POINTS

A. **SOL's per-coin USEFUL is fragile; the lane verdict is not.** My rough subtraction from locks.csv (2x: gross − 0.5% − T-bill over tau, summed over SOL's four h=3% locks, divided by the 2.13-year window) gives about 1.8 %/yr against the engine's 2.00. Remove the 37-trade lock of 2024-12-27 and it drops to about 0.95, below the 1.0 bar. Both thin locks removed gives about 0.92. This is not a rerun: the engine would lock the next offer, which I cannot see without the data. The FINDINGS says SOL's case is "the weakest" but still writes "each USEFUL". The lane verdict needs only one listed coin, and BNB (about 4.8 without its one thin lock) and XRP (about 3.4 without its five) hold up in the same rough subtraction. So DATA_PASS does not depend on SOL.

B. **"SOL 3 of 3 years ahead" counts 2026 at +0.07 (2x).** At 3x 2026 is -0.18. The count uses a strict >0 rule on a rounding-level year. The rule passes either way (2 of 3 needed).

C. **"In an hour when the offer was almost never there (under 0.1% of 2026 hours)."** The calendar share is unconditional over the year. It says nothing about the hour of entry.

D. **The "stale futures print" reading.** The FINDINGS says the hourly close "can be minutes older than spot's" (What could invalidate it, item 1). No file measures close age. The SOL 2026 lock's entry gross (0.74%) is small, and the lock contributes about 0.07 points to SOL's excess, so the reading does not move the 2x numbers much. The FINDINGS does not say this.

E. **Lenient verdict.** DATA_PASS needs any one of three coins to be USEFUL, with a 1%/yr bar and a half-of-years count. The lane has no null distribution (PREREG: "no power") and no test statistic. The forecast P(DATA_PASS) = 0.55 was therefore close to a sure pass for this rule, so F059 (resolved 1) says little about the lab's forecasting. The FINDINGS does not discuss this. The forecasts.csv timestamp is a date only, so I cannot confirm F059 was written before the run.

F. **The CLAUDE.md Harvey block rule.** The PREREG says the block rule is "not engaged" because no money moves. The rule as written concerns passes, not money. This lane has no t-statistic, so the floor cannot be computed; the FINDINGS should say that rather than skip it. The offer board and "a forward paper design needs its own PREREG" are consistent with a second forward period, but the FINDINGS does not make that link.

G. **Cost model.** The 1x cost of 25 bp is "spot taker 10 bp in and out, futures taker 5 bp" (PREREG). That sums to 25 bp only if the futures settlement at expiry carries no fee. The FINDINGS does not state this assumption, and it lists the settlement only as "not measured".

H. **Baseline reproduction.** The PREREG says the six R335 BTC/ETH rules "equal R335's results/summary.json" under spot from data/spot_1h and a refetched T-bill. No output of that reproduction is in the lane's files. The R335 summary values quoted in the FINDINGS do match results/summary.json (BTC h3%: 11 locks, 68%, 6.08/5.58/5.08, 5 of 6). The claim that the trade-count filter "changed nothing" there is unverifiable.

I. **By-year table units.** Header "Excess over the T-bill by year, 2x costs (%; 2026 to September)". The values are cumulative calendar-year returns, not %/yr. 2026 covers nine months. Read against the 3%/yr hurdle, they mislead. The header should say so.

J. **The post-hoc section is in the working tree, not committed, and sits under the verdict.** Its header says "decides nothing", which is right. But it changes the reading of the 2026 offer, and the verdict commit does not include it.

K. **Stop rule.** The FINDINGS header says "One run", then describes a second (post) run. DEVIATIONS discloses it, so the header is only slightly misleading. The trials count (24) is the same either way.

## VERIFIED (no error found)

1. Every table number in FINDINGS matches results/summary.json, h=3%: excess 1x/2x/3x for all eight coins; years ahead at 2x; locks; share locked; locks below T-bill at 2x; entry-bar trade medians; entries under 50 trades; by-year at 2x for BNB, XRP and SOL. The BTC reference row matches R335's summary. The T-bill values 3.39 and 4.16 match.
2. The calendar share_ge_3 values quoted in the FINDINGS match results/calendar.csv at 1x for every coin and year quoted, including "under 0.1%" for SOL 2026 (0.0) and "under 1%" for BNB, XRP 2026.
3. run.log and post.log: the nine decided rows (BNB, XRP, SOL at 0, 3 and 6%) are identical as JSON. The run.log rows exclude by_year (it is not printed), so by-year for the decided coins comes only from the post summary.
4. Commit history: c74980a5 (13:09:09, PREREG frozen), run at 13:09:40, run.log written 13:09:45, commit 7ab91ea0 (13:10:32, DEVIATIONS item 1, run.log, post script), post run 13:10:40. The order is plausible from the file times and commits.
5. Hashes: the PREREG sha256 0a0bb704... matches PREREG.sha256 and the registry row. The frozen runner (796d9af4...), scripts/run_locked_carry.py (760bd29c...), lab/prereg.py, tests and provenance hashes match the PREREG's input list. The 170 inputs (153 coinm contracts, 8 spot, 1 macro, 2 provenance, 6 code) match the count.
6. The decision code (scripts/run_locked_carry_alts.py coin_verdict and lane_verdict) matches the PREREG Decision: excess_2x >= 1.0 and years_pos_2x >= ceil(n_years/2), per coin at h=3%; DATA_PASS if BNB, XRP or SOL is USEFUL.
7. The ADA crash: run.log shows the empty-slice warning and IndexError in summarize (run_locked_carry.py:177), and no ADA numbers are printed.
8. Trials: 24; 9,785,797 + 24 = 9,785,821.
9. "BTC had no lock in 2026 (registry/rounds.csv:151)": row 151 is R335, "2026 no lock" in its notes; summary by_year_2x 2026 = 0.0.
10. "Proposed, not started (experiments/locked_carry_v1/FINDINGS.md:130)": line 130 matches.
11. "R301 read these hours" and R406 RUNNING: rows exist as cited.
12. Forecast F059 P 0.55 and resolution F060 = 1: present in registry/forecasts.csv.
13. History coins earn 0 in 2026: their contracts end 2025-09-26; by_year 2026 = 0.0 for ADA, LINK, LTC, DOT, BCH.
14. "The offer … under 1% of hours in 2026 on all three coins": BNB 0.7%, XRP 0.1%, SOL 0.0 at 1x (calendar.csv).

## VERDICT

The arithmetic is sound. Every number I checked in the FINDINGS tables matches results/summary.json or calendar.csv, the run and post logs agree on the decided rows, the hashes and the run order check out, and the decision code matches the PREREG. The lane verdict DATA_PASS therefore follows from the frozen rule. The reporting does not match the files in several places, and each error runs the same way. The 3x lock counts (4, 3, 2 below the T-bill), the concentration of BNB's and XRP's excess in one year, the h=0 XRP rows and the calendar percentiles are all in the files and missing from the FINDINGS, and the "no lock below the T-bill" line is stated without its 2x qualifier. The post-hoc section adds a cleaner reading of 2026 on data I could not check and that is uncommitted. The "nearly closed" headline and the "leverage demand" attribution are readings rather than measurements. The per-coin SOL result is fragile on a rough recount, although the lane verdict does not rest on it. Before the owner reads this, the FINDINGS should add the 1x/3x lock counts, the year-concentration figures and the h=0 XRP rows, qualify the "no lock below" line, correct the "+12.7%/yr" unit, state the post-hoc section's status and its unverified data, and update the registry row.
