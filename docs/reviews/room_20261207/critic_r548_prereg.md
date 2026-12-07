# Critic report: R548 housepair_fwd PREREG (before freeze)

Reviewed: `experiments/housepair_fwd/PREREG.md`, `scripts/run_housepair.py`, `tests/test_run_housepair.py`.
Read: R446's PREREG, `scripts/run_dexvault.py`, `scripts/run_xperp_carry.py` (summary, decide, LOOKS), `lab/stats.py`,
`lab/prereg.py`, `scripts/run_xfund_bfx.py` (check_inputs), `docs/reviews/approach_yield_20261203.md` §6,
`docs/reviews/room_20261203/house_mix.py` (run, `-I`, prints only), gate-0 outputs of `experiments/dexvault_v1/results/gate0/`,
`.github/workflows/claude-xperp-reads.yml`, registry rows R446 and R447.
Not read: forward data, `forward_status`, `journal/`, the data branch. The unit test was run and passes (2/2).
Disclosure: a keyword filter over `registry/rounds.csv` printed status and verdict cells of other vault-named rows
(R450, R454, R455, R484 and others). I did not read their notes.

Scratch scripts (gate-0 only): `/tmp/claude-0/-home-user-T/a4c99094-0eba-54d5-9f6a-3abc85cabed2/scratchpad/boot.py`,
`.../boot2.py`, `.../boot3.py`. Their outputs are quoted below.

## 1. Code (`scripts/run_housepair.py`)

| Line | Issue | Evidence | Sev | Fix |
|---|---|---|---|---|
| 57-58 | The refusal is `today < FIRST_LOOK`, so a run on 2027-02-08 is allowed mid-day. The 90th day's HLP return (day end 2027-02-09 00:00) is then not yet known and is booked 0 and counted missing (`run_dexvault.py:130,140`). R446's own workflow is stricter: `if [[ "$today" > "$2" ...` (`claude-xperp-reads.yml`, look loop). | `if today < FIRST_LOOK:` | MED | Refuse unless `today > FIRST_LOOK`. Match the workflow's strict `>`. |
| 64 | `end = until or FIRST_LOOK`. A 180 run without `--until` silently reads 90 days, decides at 90, and writes to `look_2027-02-08`, overwriting that folder's report. A `--until` beyond data coverage books missing days as 0 (`run_dexvault.py:130,140`) and no coverage check exists. | `end = until or FIRST_LOOK` | MED | Derive `end` from the look (90 → 2027-02-08, 180 → 2027-05-09). Require `--until` at 180. Refuse if any book has missing days or `end` is past its last covered day. Refuse to overwrite `report.json`. |
| 33-37 | The inner merge and the missing flag are correct for R446's booking. A missing book is 0 and counted, so the pair day is 0.5 × the other book, which equals R446's rule. The PREREG text says only "missing when either is", which hides that it is counted at half weight. | `m = hlp.merge(llp, on="day", ...)`; `missing = (missing_h + missing_l) > 0` | LOW | Say in the PREREG: booked as 0 for the missing leg, counted in the statistic, flagged in `missing_days`. |
| 69-70 | Look logic matches `run_dexvault.py:196-197` and `run_xperp_carry.py` `decide`. `n` counts missing zero days as scored, as R446 does. | `look = max((k for k in LOOKS if n >= k), default=None)` | OK | Note "scored" includes missing days in the PREREG. |
| 60-62 | `check_inputs` is imported from `scripts/run_xfund_bfx.py:55`, not from `rx`. It parses the markdown table, so it works on this PREREG. The hashes it checks are only those in the table. The table omits `lab/prereg.py`, `scripts/run_xfund_bfx.py`, `scripts/record_dex_vaults.py` (the producer of the data this lane reads; R446 lists it) and `docs/GATES.md`. | `pairs = re.findall(r"\|\s*`([^`]+)`\s*\|\s*([0-9a-f]{64})\s*\|", text)` | MED | Hash the verifier code and the recorder too. Add `record_dex_vaults.py` and `docs/GATES.md` to the table. |
| 72 | Output folder has no overwrite guard. | `out.mkdir(parents=True, exist_ok=True)` | LOW | Refuse if `report.json` exists. |
| 129-130 (`reported`) | `daily.day.iloc[int(np.argmin(x))]` raises on an empty frame, e.g. `until` before the window start. | `np.argmin(x)` | LOW | Guard `len(daily)`. |
| (test) | The test covers the mean, the missing flag and the refusal at 2027-02-07 only. It does not cover the look boundary (2027-02-08 and 2027-05-09), the `until` default, the coverage check, the decision branches, or the `check_inputs` path. | `R.run("/nonexistent", today="2027-02-07")` | MED | Add tests for these before the freeze. |
| (unverified) | HLP daily return is a difference of `pnl` inside the `week` window (`run_dexvault.py:95-102`). That equals one day's return only if the window's pnl origin is fixed. A sliding window would give day D minus day D-7. R446's probe says only "each window's pnl starts at 0" (R446 PREREG:24-25). I could not check this on data. | `pb.pnl - pa.pnl` | MED | State the HL definition and the check (one day against the window's own cumulative series) in the PREREG or FINDINGS. |

Crash path: none found on the normal path. The `run()` order is correct: date, then `verify`, then `check_inputs`, then reads.

## 2. Statistics

| Line | Issue | Evidence | Sev | Fix |
|---|---|---|---|---|
| — | Hurdle 4.0% and NW lag 10 match R446 (`run_xperp_carry.py:34-35`; R446 PREREG:62-65). `decide` matches the PREREG's branches at 90 and 180. | `HURDLE_ANN = 0.04`, `NW_LAG = 10` | OK | — |
| PREREG:24-25 | A rebalanced 50/50 mean is not holding both deposits. Holding drifts the weights, and a daily 50/50 rebalance is not feasible: HLP has a 4-day lock-up (R446 PREREG:30) and each rebalance is a deposit or withdrawal. The statistic charges one round trip a year per vault, so the rebalanced book is free of its own cost. | "the mean of the two books' rows ... rebalanced daily" | HIGH | Define the book as buy-and-hold (weights drift, computed from the two deposits' values) or specify a rebalance rule with its cost, and state which one is decided. |
| 36-42 | The power figure "1.86 / 7 × √90 ≈ 2.5" is naive iid t. The statistic is NW lag 10, which on the same gate-0 2026 pair gives t 2.00 over 313 days, so about 1.07 at 90 days. The HLP gate-0 spread leg has lag-1 autocorrelation 0.83, so NW shrinks its t to 1.10. Scan (`boot2.py`): 224 overlapping 2026 90-day windows, EARNED share 0.14, median NW t 1.05, excess ≥ 3 pts 0.49. "Power to EARNED ... is taken as 0.4" is asserted, not computed. | "Power to EARNED at 90 days is taken as 0.4." | HIGH | Compute power by simulation with NW lag 10 on a forward-like HLP series (daily, not spread). Report the result as a range. Replace 0.4. |
| 37-39 | No-crash scenario uses 0.80 bp/day for HLP, which is §6's figure WITH the unchecked 2.1-day stub (+139.5 bp, "not checked"). §6 gives 0.33 without it. Pair without stub: (0.33 + 2.99) / 2 = 1.66 gross, 1.63 net, excess over 4% = 0.54 bp/day ≈ +2.0 pts. Even with 0.80: (0.80 + 2.99)/2 = 1.895 gross, excess 0.77 bp/day ≈ +2.8 pts, not "+3.1". | "HLP earns about 0.8 bp a day and the pair about 1.9: an excess near +3.1 points, t ≈ 1.1" | HIGH | Use 0.33 (or say the stub is in). Recompute to +2.0 / +2.8 with the correct arithmetic. The 3.0 EARNED threshold then sits above the no-crash level. |
| 14-15, 36 | Gate-0 figures match §6 and house_mix output: 2.97, 3.34, +2.8% (276 bp), 2.99, 70%, −5.35% (LLP 2025-10-11), +9.70%, +7.00%, 0.80 (with stub). Monthly corr LLP-HLP −0.25 matches house_mix. With n = 19 months that is t ≈ −1.1, p ≈ 0.3, and October 2025 drives it. | house_mix output: "LLP HLP -0.25" | LOW | Call it "one event, not significant" in the PREREG. |
| 9-16 | §6's 2.97 and 3.34 are gross of costs. The statistic is net. The cost is 0.027 bp/day per vault, so the difference is negligible, but the PREREG mixes the two. | house_mix does not subtract cost | LOW | Label gate-0 figures as gross. |
| 28-30 | The EARNED drawdown test (−5%) was never binding on gate-0 windows: 0 of 573 windows show a pair drawdown ≤ −5%. The worst pair day is −234 bp (2025-10-11). Pre-mortem 2 ("LLP may lose up to 5% ... the drawdown condition fails") does not follow: a −5.35% LLP day gives a −2.7% pair day, and LLP's gate-0 worst day was −6.73% (R446 notes, "worst day -6.73% (2025-03-03)"). | "LLP may lose up to 5% in a day" | LOW | Correct the pre-mortem: the drawdown fails only after about two such days, and the gate-0 worst is −6.73%. |

## 3. The PREREG's claims

| Line | Issue | Evidence | Sev | Fix |
|---|---|---|---|---|
| 10-16 | "+9.70% ... and +7.00% ... crash fortnights". §6 calls the Feb 2026 fortnight not a crash; its table names only the Oct 2025 event. | §6 row HLP: "One fortnight (to 02-04, +7.00%) makes 700 bp" | LOW | Say "one crash and one rally fortnight". |
| 36-39 | "HLP's level came from crash fortnights": the 2026 HLP level is mostly one rally fortnight (700 of 945 bp, §6). The pair's 2026 level (2.97) is LLP's level (2.99) with HLP added. | §6 row HLP | MED | Say that the 2026 pair level rests on one fortnight. |
| 41-42 | Prior: "0 of 2 decided passes, Laplace 0.25". The lab's rule for a P above its family base rate is to name the evidence that lifts it (CLAUDE.md step 4). The PREREG names one crash (one event). Rounds R450 and R484 are vault-type DONE/NULL rows that the PREREG does not cite (CLAUDE.md step 0). | "the vault family has 0 of 2 decided passes" | MED | Cite R450 and R484 with their results. Use the lab's base rate or justify 0.25. With power 0.14 the forecast is 0.25 × 0.14 + 0.75 × 0.05 ≈ 0.07. |
| 42 | "P(CONFIRMED at 180) ≈ 0.10": no arithmetic. The α of 0.05 is unsourced. | "P(CONFIRMED at 180) ≈ 0.10" | LOW | Write the arithmetic and the source of α. |
| 41-42 | Forecast arithmetic 0.25 × 0.4 + 0.75 × 0.05 = 0.1375 ≈ 0.14 is correct. | — | OK | Re-derive after the power fix. |
| 17-19 | "Seen: only R446's gate-0 outputs." §6 used J and G gate-0 (`jlphedge_v1`), the dYdX indexer, funding, and the LLP JELLY window; the registry notes for R446 and R447 were also read. | §6 table, Book column | MED | List every series seen. |
| 55 | "One" trial. §6 compared six books and combinations (LLP, HLP, J, G, HLP+LLP, all four equal, with dYdX unreconciled) over three windows. The pair is not the best 2026 candidate: LLP alone, 2.99, beats the pair, 2.97. Over 12 months HLP alone, 4.50, beats the pair, 3.34. The pair's case is risk, and the PREREG does not argue that. The trial count is an honest denominator only if it counts these comparisons. | §6 table; house_mix output "LLP ... 2.99", "HLP+LLP:2.97" | HIGH | Count the §6 comparisons (≥6 combinations, ≥3 windows) in the trial count, or deflate the look thresholds for selection. State why the pair beats LLP alone on risk, with the drawdown measured. |
| 55 | Program trials: the PREREG says 9,785,840 after R547. `lab.registry.program_trials` on `registry/rounds.csv` gives 9,785,838, and R547 has no row. | `program_trials 9785838` | MED | Recompute at freeze and cite the output. |
| 22-25 | Pair is the mean of two books on R446's data. Its decision is a function of R446's two decided books' daily rows. Two reads on one sealed series. | — | MED | State the relation to R446 in the PREREG. Say what R548 claims that R446 does not (the pair), and what happens if R446's books and R548 disagree. |

## 4. Leakage

| Line | Issue | Evidence | Sev | Fix |
|---|---|---|---|---|
| 17-19 | The PREREG says the author has not opened R446's weekly status reads, "which write to its own results folder". The workflow writes `experiments/dexvault_v1/results/forward_status` on the default branch each week (`claude-xperp-reads.yml`, dexvault line: `--out "experiments/$lane/results/forward_status"`; commit to the default branch). That folder exists in this checkout (name listed only, contents not opened). `run_dexvault.py:192-198` writes per-book excess and NW t in status mode. The forward days of R548 are the same data. | `experiments/dexvault_v1/results/forward_status` | HIGH | The PREREG must name the folder, its commit hash, and state that it was not opened. Better, freeze from a checkout that lacks it. Drop "Freeze ... before any forward day of either vault is read": the weekly workflow has already read them, by design. |
| 33 | Look dates coincide with R446's, so the lane's reads are not independent of R446's. | — | LOW | Covered in row 22-25 above. |
| (registration) | Whether to register: yes, but only after the power, multiplicity and leakage items are fixed. As written, R548 is a third read of one sealed series, with a power figure of 0.4 that the gate-0 data does not support (0.14 in 2026 windows), and with the selection not counted. | — | HIGH | Fix the MUST items below first. |

## MUST-fix before the freeze (in order)

1. **Leakage (Section 4).** `results/forward_status` exists in this tree and is written weekly to the default branch. Either freeze from a checkout that lacks it, or write its path, commit and an "unopened" statement into the PREREG. Drop "before any forward day is read".
2. **Power (Section 2, line 36-42).** Replace "taken as 0.4" and the naive t ≈ 2.5 with an NW-lag-10 power simulation on a forward-like daily HLP series. On the gate-0 2026 windows P(EARNED at 90) is 0.14, not 0.4, and the forecast becomes about 0.07.
3. **Stub and arithmetic (line 37-39).** Use HLP's no-crash level as 0.33 (the stub is "not checked"). Pair excess ≈ +2.0 pts, not +3.1.
4. **Book definition (line 24-25).** Daily rebalancing is not feasible and is not costed. Define the book as buy-and-hold, or specify a rebalance rule with its cost.
5. **Multiplicity (line 55).** Count the §6 comparisons (≥6 combinations, ≥3 windows) as trials or deflate the thresholds. State why the pair beats LLP alone, which on 2026 it does not.
6. **Look guards (run_housepair.py 57, 64).** Refuse on 2027-02-08 itself (use strict `>`). Derive `end` from the look and require `--until` at 180. Refuse if any book has missing days or `end` is past its last covered day. Refuse to overwrite `report.json`.
7. **Inputs (line 62-69).** Add `lab/prereg.py`, `scripts/run_xfund_bfx.py` (check_inputs), `scripts/record_dex_vaults.py` and `docs/GATES.md` to the hashed table.
8. **Trial count (line 55).** Recompute with `lab.registry.program_trials` at freeze (9,785,838 now, not 9,785,840). Give R547's row or drop the R547 reference.
9. **Seen list and prior (line 17-19, 41-42).** List every series used, cite R450 and R484, and justify 0.25 or use the lab's base rate.

## Nice-to-haves

- Correct "crash fortnights" for the Feb 2026 fortnight (§6 calls it a rally, not a crash). Say the 2026 level rests on one fortnight.
- Correct pre-mortem 2 (line 47-48): the drawdown fails only after about two −5% pair days; LLP's gate-0 worst is −6.73%.
- Say "missing booked 0 and counted" in the PREREG (line 24-25), as R446 does.
- Write the arithmetic for P(CONFIRMED at 180) and the source of α = 0.05.
- Describe the monthly corr −0.25 as one event (n = 19, p ≈ 0.3).
- Label gate-0 figures as gross of cost.
- Add decision-branch, look-boundary, `until`-default and `check_inputs` tests. Guard `reported()` against empty frames.
- State the HL window definition (fixed or sliding origin) and the check that differences equal one day's return.
