# Critic 2 of R564's draft PREREG (Haiku, 2026-12-18), with my verdicts

**R564 stays a draft: not ready to freeze.** None of the fixes below is coded. They are due only if the owner buys the
data (3.38 USD for 2026), because the PREREG's own forecast is P(PASS) 0.01 (F228).

| Item | My verdict (2026-12-18, written before any fix) | Fix decided |
|---|---|---|
| B1, a PASS ignores the third leg's cost | true | PASS needs the three-leg net (`net1_3`): mean > 0, week t ≥ 2 |
| B2, the ES-direction diagnostic guards nothing | true | PASS needs \|week t of d × r_es\| < 2, else FRAGILE |
| B3, no null one level above the month guard | true | add quarterly shocks to the null; PASS also needs the month sign-flip p ≤ 0.05 on net |
| B4, the simulator is about 12% too noisy | true | normalise the weekly multiplier to an RMS of 1, then rerun the power table |
| B5, asynchronous closes could fake the effect | rejected | ES and NQ trade about a thousand times a minute, so a stale print at T does not touch an entry at T+1. The PREREG will say the decay cells are reported, not a guard |
| B6, the field check and the data pin are only prose | true | code both: price range per leg, no zero-volume bar, stamps on the minute start, manifest hashes |

Minor items accepted: release rows out of the fit too, and exclusions from 5 minutes before each release; "exact"
sign-flip only up to 16 months; 1,593 trades, not 1,610; the 2x line fails at rev 0.50 (2.31 − 2 × 1.46 < 0); "Both say
the same" is my generalisation to NQ against ES; mutations for the constants.

---

# Pre-freeze critic 2: R564 idx_residual_v1 (read-only)

Scope: experiments/idx_residual_v1/ (PREREG.md, run.py, test_run.py, power_sim.py, power_sim.txt, mutation_check.py).
Nothing written under /home/user/T. Checks were run on scratch copies in the scratchpad (pytest, the mutation harness with
a detail line per mutant, a realised-scale check of the simulator). No journal/, reserved/ or paper_ledger/ opened.

## Critic 1 fixes, checked in the code

- Item 1 (RTH fit): fixed. run.py:84-91 fit_rows keeps only 09:35-16:00 weekday returns; run.py:255 uses it for S.
- Item 2 (ZN): three-leg gross exists (run.py:154, run.py:163), but the gate is weak (B1).
- Item 3 (bias): partly. Placebo cells T+2 and T+5 exist (run.py:266-268) but are reported only, not gated, and are not simulated (B5).
- Item 5 (cost provenance): the 0.745 figure has a path (experiments/nq_absorb_v1/PREREG.md:84-86, quoted correctly).
- Item 6 (week clustering): fixed (run.py:167, run.py:204-206; ISO week code matches PREREG:100).
- Item 7 (releases): partly. Decision exclusions exist (run.py:42-43, run.py:94-103). The 663-row fit still contains
  release and FOMC minutes (M-2), and holds that cross a release are not excluded (M-3).
- Item 14 (simulator): rebuilt on a 1-minute path, marks by clock (power_sim.py:88), t(4) (power_sim.py:61). Still wrong in
  scale (B4) and asynchrony (B5).
- mutation_check: control first (mutation_check.py:68). Verified: 39 of 39 killed, all with "1 failed" in pytest (no
  collection or import errors). The "mutation 21 of 21" claim is gone. Unit tests: 27 passed (PREREG:80 is right).

## Q1. Code against the PREREG Rule and Decision (line by line)

Matches (no action):
- RTH decisions 09:35-15:50: run.py:40 `RTH = ("09:35", "15:50")`, applied at run.py:139-142. PREREG:87.
- Fit rows 09:35-16:00 weekday, OLS no intercept, 663 previous complete rows: run.py:41, run.py:115-119. PREREG:83-84.
- q = rank 1 + 0.9 x 662 of |residuals|: run.py:120-121, PREREG:85.
- Trade when |gap| >= q: run.py:137 `S.gap.abs() >= S.q`. PREREG:87.
- Exclusions 08:35-08:45, 10:05-10:15, 14:05-14:15 every day; 14:05-15:00 on FOMC days: run.py:42-43, run.py:94-103. PREREG:88.
- FOMC days: lab/sessions.py:29-35 (2021-2026 statement days; 2026 dates look like the Fed calendar). Static, no look-ahead.
- Sign and hedge: run.py:152-153 `d = -np.sign(sig.gap.values)`, `gross = d * (r["NQ"] - sig.b_es.values * r["ES"])`. PREREG:89.
- Entry T+1, exit T+6: run.py:143-144. PREREG:90.
- All three legs priced at entry and exit; roll inside hold drops: run.py:146-150. PREREG:91-92.
- Costs: run.py:49-51 and run.py:129, PREREG:93-98 match (2x and 3x scale both spread and fee).
- Week clustering, 60%, best month 40%, 2x > 0, 3x gross t >= 1 (run.py:211). PREREG:103-104 match, except the wording
  of the three-leg purpose (B1).
- Gross-only verdicts LEAN, COST-DEAD, CONTINUATION need month p <= 0.05: run.py:215-221. PREREG:106-108 match.
- FRAGILE: run.py:213-214. PREREG:105 matches.

Mismatches:
- M-1 "exact" month sign-flip (PREREG:100). run.py:191-194: exact enumeration only when J <= 16 months; above that,
  20,000 random flips (`draws=20000`, seed 564). The 2022-2026 pull (about 59 months) would be Monte Carlo. MINOR (wording).
- M-2 release and FOMC rows stay in the fit window. run.py:84-91 keeps every RTH row, including 10:00 and 14:00 minutes.
  PREREG:192 says "Fixed". Critic 1 asked for the 663-row rows to be excluded too. MINOR (it removes trades, it does not
  add them), but the "Fixed" claim is wrong.
- M-3 holds that cross a release are not excluded. The exclusion starts after T (run.py:99-102). A decision at 09:55
  has entry 09:56 and exit 10:01, which contains the 10:00 release; the same for 13:55 on FOMC days and 14:00. One mark
  a day on release days. MINOR; PREREG:88 does not state it.
- M-4 "about 46 weeks a year" (PREREG:100). A year has about 52 ISO weeks. MINOR.
- M-5 the three-leg gate (run.py:211 `and t3 >= 1.0`) uses gross3 before cost, not net1_3. PREREG:104 says the gate is
  "so the gain is the residual's, not an unhedged ZN bet". See B1.
- M-6 the ES-direction diagnostic (run.py:279-283) is printed, not gated. decide (run.py:199-221) never reads it.
  See B2.
- M-7 the field check and the data pin (PREREG:74-78) are not in run.py. The only freeze check is check_frozen
  (run.py:224-229), which hashes PREREG.md. Nothing checks bar stamps, price units, zero-volume minutes, or the
  data manifest sha256. See B6.

## Q2. Look-ahead

No look-ahead found in the decision path.
- fit_rows (run.py:84-91): a row is kept or dropped from its own timestamp only.
- signals (run.py:115-123): the window is `idx[k - window:k]` (run.py:116), strictly before T. The gap uses y[t] (the
  return ending at T, closed at T; run.py:110-112, 122).
- price_at (run.py:65-74): the bar must end at or before T (`end = start + 1 min`, `direction="backward"`) and be within
  5 minutes (run.py:72-73).
- trades (run.py:132-169): entry price P at T+lag (run.py:143, 145). Costs use the entry price (run.py:158-161). The
  sizing never uses a future price.
- Selection on the future (MINOR): run.py:149-150 drops a trade whose entry or exit price is missing. Availability at
  T+6 is only known at T+6, so the sample drops thin exits. Little effect at ES and NQ; ZN is thinner.
- load (run.py:239-240): files are concatenated and deduplicated without a sort. merge_asof will refuse unsorted keys,
  so this fails loudly rather than silently. MINOR.

## Q3. power_sim.py

- Calls the runner's own code: fit_rows, signals, trades and decide (power_sim.py:92-94). Confirmed.
- T+1 entry on a 1-minute path: P holds one price per minute with bounce (power_sim.py:82-87), trades reindex it at
  T+1 (run.py:145). Not filled at T's price. Confirmed.
- Marks: `marks = P[P.index.minute % 5 == 0]` (power_sim.py:88). Checked: 79 marks a day, 09:30 to 16:00, first and last
  correct, aligned every day.
- Reversal profile: prof[0] sits on the minute T to T+1 (power_sim.py:75-78, docstring 9-10). Consistent with the
  docstring.
- B4 (scale, BLOCKING for the stated numbers): the weekly multiplier `wk = exp(N(0, 0.35))` (power_sim.py:69) has
  E[w^2] = exp(2 x 0.35^2) = 1.28. Realised RMS of the 5-minute residual innovation with label sd 2.7 is 3.01 bp
  (40 seeds; analytic 3.05), so the "sd 2.7" rows are about 12% too wide and the "sd 5.5" rows about 6.2. Effect: the
  cost is a smaller share of the residual than labelled, so PASS and FRAGILE are optimistic at the stated size, and
  the break-even reversion at true 2.7 is about 12% above the table's. Fix: normalise wk by sqrt(mean(wk^2)).
- B5 (asynchrony and decay, BLOCKING): the sim has no asynchronous prints (ES and NQ update in the same minute), no
  release shocks, no weekly mean shock, and no T+2 or T+5 cells. The decay cells the PREREG reports (run.py:266-268)
  have no power or false-alarm numbers.
- Marks and reversal fine; the sim's null uses monthly shocks only (power_sim.py:32, 70).

## Q4. Hand checks

- Gaussian tail: 2.7 x phi(1.645) / 0.05 = 2.7 x 0.10311 / 0.05 = 5.57, PREREG:57 "5.6 bp" matches.
- Cost, NQ: (0.745 + 0.603) / 27,000 x 1e4 = 0.4993 bp, PREREG:53 "0.50" matches.
- Cost, ES: 1.3 x (0.25 + 0.2412) / 6,900 x 1e4 = 0.9255 bp, PREREG:54 "0.93" matches.
- Total: 0.4993 + 0.9255 = 1.4247 bp, which rounds to 1.42. PREREG:54 says "about 1.43", from the rounded addends. MINOR.
- SE check: 2.7 / sqrt(1700) = 0.065 bp (critic 1 item 3). PREREG:66-67 says "about 0.1 bp" from the week-clustered
  table (0.09-0.21). Consistent.
- Power table: all nine rows of PREREG:126-134 match power_sim.txt:4-12 exactly (every value).
- Sentences against the table:
  - "1,610 primary trades in 225 days" (PREREG:60). Table trades are 1592-1595. MINOR (wrong number).
  - "0 of 150 under each of the three nulls (one-sided 95% bound 2%)" (PREREG:136). Rows 4, 5, 11 have PASS and FRAGILE
    at 0.000. 3/150 = 2%. Correct.
  - "gross verdicts: 1.4% (sd 2.7)" (PREREG:137). Row 4: COST-DEAD 0.007 and CONTINUATION 0.007, i.e. 1 + 1 draws
    = 2/150 = 1.3%. MINOR.
  - "3.4% (monthly regime shocks)" (PREREG:137; also registry/forecasts.csv F229 note). Row 5: 0.007 + 0.027 = 1 + 4
    draws = 5/150 = 3.3%, and power_sim.txt:13 gives 0.033. MINOR.
  - "4.0% (sd 5.5)" (PREREG:137). Row 11: 0.020 + 0.020 = 6/150. Correct.
  - "25.3% ... 3.3%" (PREREG:138). power_sim.txt:13. Correct.
  - "2.7% at 0.50, where FRAGILE takes 97%" (PREREG:139-140). Rows 9. Correct.
  - "(the 2x line fails)" (PREREG:140). The table has no breakdown of which FRAGILE condition fails. Unverified. MINOR.
  - "FRAGILE starts near 0.35 (51%)", "0.25 gives PASS 17% and FRAGILE 82%" (PREREG:140-142). Rows 8 and 12. Correct.
  - "0.35 front-loaded nets -0.61 bp (COST-DEAD 100%)" (PREREG:141). Row 10. Correct.
  - "0.35 nets about 0 at 1x" (PREREG:58-59). Row 8 gives +0.25, and 0.25 gives -0.21. Zero is near 0.31. Close enough. MINOR.
- Forecast F228 (PREREG:152): "0.02 x about 0.2". The first branch of the prior (rev >= 0.5 at sd 2.7) has PASS 0.027 in
  row 9; 0.173 is the sd 5.5 branch (row 12). The 0.2 is an unstated mixture. MINOR.
- F229: the note says 3.4%; the table gives 3.3%.

## Q5. mutation_check.py

- Control first: mutation_check.py:68 asserts the unmutated copy fails no test. Confirmed.
- Kill criterion: `returncode != 0` (mutation_check.py:64-65). Re-run on scratch: all 39 kills are "1 failed" in
  pytest's summary, so they are test failures, not collection or import errors. Confirmed.
- Remaining gaps (MINOR): no subprocess timeout (a hanging mutant stops the harness, it is not counted); no constant
  is mutated (WINDOW 663 run.py:36, PCT run.py:37, STALE run.py:38, RTH run.py:40, FIT run.py:41, EXCL run.py:42-43,
  t_bar and p_bar in decide); test_run.py does not pin WINDOW = 663 (its only 663 is the residual array, line 64).

## Q6. Paths to a false PASS or a false gross verdict

B1. Three-leg gate too weak. run.py:211 `and t3 >= 1.0`: the gate is the ZN-hedged gross before costs at t >= 1. The
    PASS itself uses the unhedged net1 at t >= 2 (run.py:211 `m1 > 0 and t1 >= t_bar`). A PASS can have net1 t >= 2
    with most of the t from the unhedged ZN leg, as long as gross3 keeps t >= 1. Net1_3 (run.py:163) is not gated.
    PREREG:104 claims "so the gain is the residual's, not an unhedged ZN bet", which the gate does not deliver.
    Fix: gate PASS on net1_3 with t >= 2, or on gross3 with t >= 2.

B2. ES bet not gated. PREREG:162-163 (pre-mortem 2): "the ES-direction diagnostic is printed". run.py:279-283 prints
    it. decide (run.py:199-221) does not read it. A PASS can happen with a significant ES move in the trade's direction
    (a hedge-ratio error). Fix: a PASS needs the ES-direction t below 2 in absolute value, or the ES move is removed
    from net.

B3. Month guard tested at its own level (CLAUDE.md step 4, L118). The gross month sign-flip (run.py:215) is checked
    against monthly shocks (power_sim.py:32; PREREG:102, 138, 176). L118 says the guard's false-alarm rate is simulated
    one level above the level it blocks on, which for a month guard is quarterly. The 3.3% is therefore not the rule's
    number. Also, PASS and FRAGILE come before the month gate (run.py:211-214, before 215), so a PASS needs no month
    sign-flip at all. Its guards are the 60% and 40% month rules, measured only at monthly sd 0.15 (150 draws, 0 PASS).
    Fix: simulate quarterly shocks; apply a month sign-flip to net1 before PASS.

B4. Simulator scale (see Q3). The "sd 2.7" rows are about 3.0 bp realised. Re-run the table after normalising wk.

B5. Asynchrony and decay. A lagging leg (ES or ZN) catches up 1-2 minutes after NQ's print. The gap at T then shrinks
    toward zero, and the catch-up makes a gross that is positive in the trade's direction. Entry at T+1 takes only part
    of it. The sim has no asynchrony, and the T+2 and T+5 cells are reported but not gated (PREREG:113-115) and not
    simulated. PREREG:161 says "the T+2 and T+5 cells show whether the gross decays as a reversion must"; no rule
    reads them. Fix: simulate asynchronous prints; gate PASS and LEAN on the decay profile (gross at T+2 >= 0.6 of T+1,
    or a stated rule).

B6. Field check and data pin not coded (PREREG:74-78; run.py:224-229). A run on any data proceeds. Fix: code the
    field checks and the manifest sha256 check in run.py before the freeze, or record that they were run by hand.

M-8 (MINOR, verdict-neutral): entry price is the last print before T+1 (run.py:65-74, 143-145). It was known at T+1,
    but an order sent at T+1 fills later. PREREG:90-91 says so. Direction not established.
M-9 (MINOR): costs use all-session NQ spread (0.745 points) and fixed points across years (run.py:49). For 2022-2025
    the bp cost is larger (NQ was near 12,000). Conservative, so no false PASS, but it can turn a true LEAN into COST-DEAD.
M-10 (MINOR): holidays and half-days (run.py:103-104, weekdays only). PREREG:193-194 says "no calendar is needed",
    which is an overclaim: thin half-day prints are not stale.

## Q7. Wording

- PREREG:192 "Fixed: decisions just after 08:30, 10:00, 14:00 ... are skipped". Fit rows are not excluded (M-2) and holds
  across releases are not (M-3).
- PREREG:162-163 "the ES-direction diagnostic is printed" (in a pre-mortem that presents it as a guard). See B2.
- PREREG:113-114 "a gross that does not fall with the delay is a price artefact". No rule uses it.
- PREREG:74-77 "Field check before any outcome ... Only the checks' pass or fail is printed." Not in code (B6).
- PREREG:100 "exact month sign-flip" (M-1); "about 46 weeks a year" (M-4).
- PREREG:104 "so the gain is the residual's, not an unhedged ZN bet" (B1).
- PREREG:139 "(the 2x line fails)" (unverified, see Q4).
- PREREG:36-37 "Both say the same: between near-substitutes on CME and its ETF, pressure clears within a second." Takahashi
  is cited for S&P E-mini impulse responses; the cross-asset claim for NQ-ES residuals is a generalisation. I did not
  re-read either paper. Not checked here.
- PREREG:65-66 "2026 quoted 3.38 USD, 2022-2026 quoted 18.59 USD" are not checked (no quote file in the folder).
- PREREG:3-6 "found seven blocking items": the critic's table has seven BLOCKING rows, its text says eight. MINOR.

## Verdict

Not ready to freeze. Before the data arrive: fix B1 (gate on net1_3), B2 (gate on the ES-direction t), B3 (quarterly
shocks; month sign-flip on the PASS), B4 (normalise the simulator's scale and rerun the table), B5 (asynchrony and a
gated decay profile), and B6 (code the field check and the manifest pin). Then correct the MINOR wording in Q4 and Q7.
