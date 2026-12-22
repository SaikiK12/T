# Pending power: which open rounds can decide, by when, and which bots to stop (2026-12-22)

**Question.** The registry holds 151 open rows (verdict PENDING or status RUNNING), and `params.csv` lists 67 forward or bot-read
lanes. For each lane: how many units it has at its read date, the smallest effect it can detect there (MDE), its power
at the in-sample effect and at half of it, and the date power reaches 80%. Then which to keep, extend, run wider,
treat as monitors, or stop, and what the two reads that already passed (R510, R527) leave for their next looks.

**Answer in brief.**
- **Of 79 lane-books with a frozen rule to power, only 4 can decide on time: KEEP.** These are R474 `tltcarry_fwd`,
  R530 `xyzbal_fwd`, and the two December fast reads R521 and R523 (cheap reads of existing journals, at their PREREGs'
  own power of 0.70 and 0.74). Seven more reach 80% later: EXTEND. Eight could decide by their read date with 1.1-2.9x
  the units on more venues: ACCELERATE. 32 are monitors and 26 are kill candidates. The 86 open rows without a forward
  rule are mostly old lanes that already ran: 68 have FINDINGS, and 18 never ran or wrote no verdict.
- **The planning effect is half the in-sample effect.** At the in-sample effect itself most carry lanes look fine:
  R278 B 0.99, R279 A/B 1.00, R509 0.99, R512 0.95. At half, none of them reaches 0.80 by its read (0.39-0.76). The
  lab's decisions therefore hang on whether forward effects shrink, and in-sample effects picked from many cells
  usually do.
- **R510's pass moves the money question to R509's look 1 (90 scored days, about 2027-02-17).** R510's 30 days are
  R509's first 30. Conditional on their sum (+1.19%), look 1 passes with probability:
  - 0.74 at R508's in-sample 6.65 bp/day and 0.22 at half, with the pre-freeze sd of 18 bp/day;
  - 0.99 at half with the sd that the look itself implies (7.3 bp/day).
  - At zero drift on the 60 new days, it still passes with probability 0.17 (look's sd) or 0.01 (pre-freeze sd).
- **R527's verdict is final, and its 30-day read for the money mapping is already settled.** It passes with
  probability 0.98 even if the 10 new days have zero drift, because the t of 5.18 at 20 days carries it. It adds almost
  no evidence beyond what was read on 2026-12-15.
- **The clearest kill candidate is the hourly `claude-flow-paper.yml`.** It costs 238 runner-min a day and ticks 17
  lane-books of 10 rounds. None can decide: at their in-sample Sharpe, power by the read is 0.07-0.50 (0.04-0.12 at half), except
  R451's 0.95/0.90 at the effect (0.46/0.37 at half). The 5 h 45 min `claude-clock.yml` (1,896 runner-min a day,
  63% success) exists mostly to keep that bot, R371 and the weekend tickets on time. It also dispatches the carry bot
  at 00:31 and 02:31 UTC for R509/R512, so it can be slimmed but not deleted outright.
- **Dead bots.** 11 lanes have had no journal commit for more than 3 cadences, all local loops or daemons whose writer
  was lost about 2026-11-05..10. They are R224, R266, R268, R270, R272, R355, R364, R369, R406 and R413, plus R404,
  whose window ended by design. No GitHub workflow is dead by the rule (3 missed cron fires and more than 3 observed run
  intervals since the last live run). `claude-d-macro-release-fwd.yml` (R754) exists only on the campaign branch, and
  a schedule fires only from the default branch, so that monitor is not running.

These are recommendations; the owner decides. No workflow was edited and no bot was stopped.

## 1. Inputs and method
- **Rows.** Every registry row with verdict PENDING or status RUNNING (`registry/rounds.csv`, this branch, 151 rows),
  plus the lanes the bots still read after a NULL (R442, R444) and the hourly `quant-*` runtime lanes (R420, R422,
  R428, R429). The task catalog and lane list in `lab/operations.py` are covered row for row; a test checks this.
- **Parameters** (`pending_power_20261222/params.csv`, 79 rows, file:line per row) come only from each lane's PREREG,
  FORWARD.md or the `lab/operations.py` lane rule:
  - the read: n and date, the t threshold, and an earlier look's pass and futility bounds;
  - the effect, from the PREREG's own in-sample numbers or gate-0 FINDINGS;
  - the sd, also pre-freeze, as the daily sd, or the long-run sd that an in-sample NW t implies.
- **Journals only for process health.** `count_units` reads only date, book, kind, late and status columns from the
  bots' branch (`origin/claude/yo-9a1k5w`). It refuses any other column; a test checks the refusal on `net`, `pnl` and
  `fund_book`. For R510 and R527 I read only their FINDINGS and the `docs/reviews/december_reads/` JSON on the
  default branch. I read no other forward PnL.
- **Power** (`scripts/pending_power.py`, `seq_power`): the lane's t is a Brownian path with drift effect / long-run sd,
  read at each frozen look. It passes at the first look whose t clears the bound, stops at a futility bound
  (usually "FAIL if the mean ≤ 0"), and otherwise continues. The design effect (`deff`) is 1 unless the FINDINGS state
  the long-run sd: R441 0.159, R443 1.60, R445 1.48. The MDE and the 80% date use the final look alone
  (`lab.power.mde`, `lab.power.sample_size`). R512's sequential monitor uses `lab.power.crossing_table`, the
  `lab.anytime` rule simulated on 400 paths.
- **Classes.** These are the brief's classes, with these thresholds:
  - KEEP: power ≥ 0.80 at the planning effect by the read;
  - EXTEND: 80% later, by 2028-06-30;
  - ACCELERATE: not KEEP, but at most 4x the units on more venues would decide by the read, as a new lane;
  - MONITOR-ONLY: none of the above;
  - KILL-CANDIDATE: a monitor ticked hourly or costing ≥ 30 runner-min a day (its share of the workflow), or a NULL
    lane that a bot still reads.
- **Dead.** A lane is dead when it has had no journal commit for more than 3 of its cadences. A workflow is dead when 3
  cron fires (from its schedule on the default branch) have passed since its last successful or still-running run, and
  more than 3 of its observed run intervals. GitHub starts this repository's scheduled runs late and drops some
  (`claude-clock.yml` header, lines 2-4).
- **Run:** `python scripts/pending_power.py --fetch-runs` on 2026-12-22. It refreshes `workflow_runs.csv` (1,678 runs,
  the last 100 of each `claude-*`/`quant-*` workflow, REST `gh api` only), then
  `python scripts/pending_power.py --now 2026-12-22T05:20:00+00:00`. Outputs are `table.csv` (165 rows), `bots.csv`
  (34 workflows) and `next_looks.csv` (15 rows).

## 2. What the earlier draft got wrong (fixed here; `tests/test_pending_power.py`, 27 tests)
| Problem in the WIP commit 67a7f2c0c | Effect | Fix |
|---|---|---|
| It crashed on R555 (an effect and the PREREG's power, but no sd) | no table at all | the PREREG's own power is used and labelled |
| Every `lab/operations.py:203-226` cite pointed into the LABELS dict, not the lane's rule | sources not checkable | cites moved to the `Lane(...)` lines 142-186; a test checks each cite names its round |
| R441-R449's 90-day look was treated as a pass at t 2.5 | It counted a chance to pass that does not exist, since EARNED only continues and CONFIRMED needs NW t ≥ 2.5 at 180 (e.g. `experiments/dexvault_v1/PREREG.md:70-76`) | no pass at 90; a futility stop at excess < 0 |
| Two looks combined with `max()`, futility looks ignored | understated power where a lane passes early, overstated it where it can stop early | `seq_power` simulates the frozen looks; tests against the bivariate normal and the closed form |
| A shared workflow's whole cost was charged to each lane | every carry lane looked costly (65 min/day each) and became a kill candidate | the cost is split between the lanes a workflow serves (from params and the workflow's own R-ids) |
| R221/R225 cadence 1 h; they write once a day | false DEAD | 24 h |
| Dead workflow = old last success | the Sunday-only tickers and throttled crons looked dead | the cron and observed-spacing rule above |
| Lane-level deff ignored a stated long-run sd | R441's NW t divides by 0.055%/day, not 0.138% | deff 0.159 (and 1.60 for R443) |
| R463/R530 effect cite pointed at `reflection_20261125_power.md:142-147` | the cited lines hold no power numbers (the values were right) | `:105-121`, where the per-weekend table and the bootstrap power are; a test checks it |
| No power statement from the PREREGs was carried | no check of the model | `prereg_power` column (27 rows), compared in section 3 |

A control run of the 6 source tests on the WIP `params.csv` fails 2 of them (one failure, one error): the cites, and
the 90-day look.

## 3. Summary tables
**Classes.** Lane-books with a frozen rule (79): KEEP 4, EXTEND 7, ACCELERATE 8, DECIDED 2 (R510, R527), MONITOR-ONLY
32, KILL-CANDIDATE 26. Registry-only rows (86): DECIDED 68 (FINDINGS present, the PENDING verdict field never
updated, 2 of them ABANDONED), MONITOR-ONLY 18 (never run or no written verdict). Per row: `table.csv`.

**Forward and bot-read lanes** (power at the in-sample effect / half / planning effect; effects in the lane's units,
from `params.csv`: bp/day for carry, annual Sharpe for flow books with sd 19.105 = √365, per-event signal-to-noise
for the notice lanes):

| Class | Round, book | Lane | Read: n, date | MDE at the read | In-sample effect | Power at effect / half / plan | 80% power at plan | Bot (runner-min/day, lane share) | Health |
|---|---|---|---|---|---|---|---|---|---|
| KEEP | R474 A | tltcarry_fwd | 26, 2027-05-15 | 0.134 | 0.2788 | 1.00 / 0.83 / 0.83 | 2027-05-04 | claude-tltcarry (0) | last tick 2026-11-12 |
| KEEP | R521 A | xfund_dhl_fast | 45, 2027-01-06 | - | - | 0.70 (PREREG's own) | - | claude-december-reads (0) | - |
| KEEP | R523 A | gap_combo_fast | 30, 2026-12-23 | - | - | 0.74 (PREREG's own) | - | claude-december-reads (0) | - |
| KEEP | R530 A | xyzbal_fwd | 30, 2027-08-05 | 15.194 | 44.2 | 1.00 / 0.98 / 0.98 | 2027-04-05 | claude-xyzbal (1) | last tick 2026-12-21 |
| EXTEND | R278 C | xfund_fwd | 180, 2027-04-20 | 3.562 | 4.46 | 0.96 / 0.37 / 0.37 | 2028-01-25 | claude-carry-paper (5) | last tick 2026-12-22 |
| EXTEND | R285 book | xbook_fwd | 365, 2027-10-23 | 3.342 | 10.0 | 1.00 / 0.99 / 0.56 | 2028-06-17 | claude-carry-paper (5) | last tick 2026-12-22 |
| EXTEND | R440 A | xfund5_fwd | 180, 2027-05-10 | 5.729 | 7.40 | 0.97 / 0.39 / 0.39 | 2028-01-17 | claude-carry-paper (5) | last tick 2026-12-22 |
| EXTEND | R469 A | asiaclose_c | 55, 2027-02-01 | 114.001 | 88 | 0.61 / 0.24 / 0.24 | 2028-04-20 | claude-asiaclose-c (0) | - |
| EXTEND | R479 A | hip3carry_fwd | 26, 2027-05-15 | 0.092 | 0.1069 | 0.90 / 0.36 / 0.36 | 2028-05-09 | claude-hip3carry (0) | - |
| EXTEND | R512 A | xfund_eea3_fwd | 180, 2027-05-19 | 6.116 | 6.86 | 0.95 / 0.39 / 0.39 | 2028-03-24 | claude-carry-paper (5) | last tick 2026-12-22 |
| EXTEND | R514 A | passive_kraken_fwd | 60, 2027-01-20 | 5.672 | 4.91 | 0.70 / 0.26 / 0.26 | 2027-10-08 | claude-carry-paper (5) | last tick 2026-12-20 |
| ACCELERATE | R278 B | xfund_fwd | 180, 2027-04-20 | 1.171 | 1.73 | 0.99 / 0.51 / 0.51 | 2027-09-17 | claude-carry-paper (5) | last tick 2026-12-22 |
| ACCELERATE | R279 A | xfund_kc_fwd | 180, 2027-04-20 | 3.587 | 5.92 | 1.00 / 0.62 / 0.62 | 2027-07-14 | claude-carry-paper (5) | last tick 2026-12-22 |
| ACCELERATE | R279 B | xfund_kc_fwd | 180, 2027-04-20 | 3.014 | 5.69 | 1.00 / 0.76 / 0.76 | 2027-05-12 | claude-carry-paper (5) | last tick 2026-12-22 |
| ACCELERATE | R294 A | xfund_lt_fwd | 180, 2027-04-21 | 1.395 | 1.70 | 0.95 / 0.35 / 0.35 | 2028-02-20 | claude-carry-paper (5) | last tick 2026-12-22 |
| ACCELERATE | R355 A | settlehop_fwd | 80, 2028-03-02 | 24.666 | 29.8 | 0.93 / 0.37 / 0.37 | 2030-07-09 | local daemon (scripts/forward_settlehop.py) (-) | DEAD, last tick 2026-11-06 |
| ACCELERATE | R480 NATGAS | futroll_fwd | 12, 2027-11-13 | 1.099 | 1.29 | 0.91 / 0.37 / 0.37 | 2029-10-13 | claude-futroll + claude-futroll-recorder (1) | - |
| ACCELERATE | R509 A | xfund_eea_fwd | 180, 2027-05-18 | 4.483 | 6.65 | 0.99 / 0.52 / 0.52 | 2027-10-13 | claude-carry-paper (5) | last tick 2026-12-22 |
| ACCELERATE | R555 BNSOL | lst_fwd_v1 | 365, 2027-12-13 | - | 0.92 | 0.64 (PREREG's own) | - | claude-lst-fwd-read (0) | last tick 2026-12-10 |
| DECIDED | R510 A | xfund_eea_fast | 30, 2026-12-19 | - | - | - / - / - | - | claude-december-reads (0) | - |
| DECIDED | R527 A | gap_combo3_fast | 30, 2026-12-15 | - | - | - / - / - | - | claude-december-reads (0) | - |
| MONITOR-ONLY | R221 A | mexc_seq | 365, 2027-10-20 | 3.239 | 1.5 | 0.19 / 0.05 / 0.05 | 2045-06-08 | claude-flow-paper (22) | last tick 2026-12-22 |
| MONITOR-ONLY | R221 B | mexc_seq | 365, 2027-10-20 | 3.239 | 2.4 | 0.50 / 0.12 / 0.12 | 2034-01-30 | claude-flow-paper (22) | last tick 2026-12-22 |
| MONITOR-ONLY | R221 X2 | mexc_seq | 365, 2027-10-20 | 3.239 | 1.7 | 0.24 / 0.06 / 0.06 | 2041-04-23 | claude-flow-paper (22) | last tick 2026-12-22 |
| MONITOR-ONLY | R225 all | vt_fwd | 365, 2027-10-20 | - | - | - / - / - | - | claude-flow-paper (22) | last tick 2026-12-22 |
| MONITOR-ONLY | R278 A | xfund_fwd | 180, 2027-04-20 | 2.316 | 1.77 | 0.55 / 0.13 / 0.13 | 2030-03-09 | claude-carry-paper (5) | last tick 2026-12-22 |
| MONITOR-ONLY | R390 A | xfund_bg_fwd | 180, 2027-05-03 | 0.897 | 0.78 | 0.68 / 0.17 / 0.17 | 2029-06-13 | claude-carry-paper (5) | last tick 2026-12-22 |
| MONITOR-ONLY | R404 A | book_costs_v1 | -, - | - | - | - / - / - | - | claude-book-costs-recorder (3) | DEAD, last tick 2026-11-17 |
| MONITOR-ONLY | R415 acct | paperacct_fwd | 365, 2027-11-07 | 3.082 | 2.64 | 0.68 / 0.21 / 0.21 | 2032-04-19 | claude-carry-paper (5) | last tick 2026-12-22 |
| MONITOR-ONLY | R420 A | ops_takeover_v1 | -, - | - | - | - / - / - | - | quant-runtime (1) | - |
| MONITOR-ONLY | R422 A | paper_priority_v1 | -, - | - | - | - / - / - | - | quant-paper-priority (0) | - |
| MONITOR-ONLY | R428 A | participant_capture_v1 | -, - | - | - | - / - / - | - | quant-participant-runtime (0) | - |
| MONITOR-ONLY | R429 A | paper_quote_scope_v1 | -, - | - | - | - / - / - | - | quant-quote-runtime (1) | last tick 2026-11-08 |
| MONITOR-ONLY | R441 A | xperp_carry_v1 | 180, 2027-05-10 | 5.003 | 1.4 | 0.06 / 0.02 / 0.02 | 2052-01-13 | claude-xperp-reads (0) | last tick 2026-12-21 |
| MONITOR-ONLY | R443 A | xperp_hl_v1 | 180, 2027-05-10 | 12.536 | -3.0 | 0.00 / 0.00 / 0.00 | - | claude-xperp-reads (0) | last tick 2026-12-21 |
| MONITOR-ONLY | R445 A | hlspot_pm_v1 | 180, 2027-05-10 | 10.729 | 6.0 | 0.26 / 0.06 / 0.01 | after 2100 | claude-xperp-reads (0) | last tick 2026-12-21 |
| MONITOR-ONLY | R446 HLP | dexvault_v1 | 180, 2027-05-10 | 7.273 | 6.8 | 0.73 / 0.17 / 0.17 | 2029-02-12 | claude-xperp-reads (0) | last tick 2026-12-21 |
| MONITOR-ONLY | R446 LLP | dexvault_v1 | 180, 2027-05-10 | 19.091 | 6.65 | 0.09 / 0.03 / 0.03 | 2043-02-10 | claude-xperp-reads (0) | last tick 2026-12-21 |
| MONITOR-ONLY | R447 A | llpstake_v1 | 180, 2027-05-10 | 5.547 | 6.0 | 0.87 / 0.24 / 0.24 | 2028-07-19 | claude-xperp-reads (0) | last tick 2026-12-21 |
| MONITOR-ONLY | R449 G | jlphedge_v1 | 180, 2027-05-11 | 15.455 | 8.03 | 0.22 / 0.05 / 0.05 | 2034-03-03 | claude-flow-paper (22) | last tick 2026-12-22 |
| MONITOR-ONLY | R449 J | jlphedge_v1 | 180, 2027-05-11 | 41.819 | 18.08 | 0.15 / 0.04 / 0.04 | 2037-05-30 | claude-flow-paper (22) | last tick 2026-12-22 |
| MONITOR-ONLY | R453 A | flow_hlstock_mc_v1 | 365, 2027-11-12 | - | - | - / - / - | - | claude-xperp-reads (0) | last tick 2026-12-21 |
| MONITOR-ONLY | R454 all | hlpinv_v1 | 365, 2027-11-15 | 2.802 | - | - / - / - | - | claude-xperp-reads (0) | last tick 2026-12-21 |
| MONITOR-ONLY | R455 all | llpinv_v1 | 365, 2027-11-15 | 2.802 | - | - / - / - | - | claude-xperp-reads (0) | last tick 2026-12-21 |
| MONITOR-ONLY | R456 all | invcost_v1 | 365, 2027-11-15 | - | - | - / - / - | - | claude-xperp-reads (0) | last tick 2026-12-21 |
| MONITOR-ONLY | R457 L | usopen_dex_fwd | 500, 2028-11-12 | 82.857 | 62.7 | 0.56 / 0.18 / 0.18 | 2040-10-30 | claude-usopen-dex (1) | last tick 2026-12-21 |
| MONITOR-ONLY | R458 A | flow_hl_mc_v1 | 365, 2027-11-12 | - | - | - / - / - | - | claude-xperp-reads (0) | last tick 2026-12-21 |
| MONITOR-ONLY | R459 A | oilwknd_fwd | 40, 2027-09-14 | 70.770 | 102 | 0.96 / 0.54 / 0.31 | 2030-06-29 | claude-oilwknd (0) | last tick 2026-12-14 |
| MONITOR-ONLY | R482 NATGAS | xvroll_fwd | 12, 2027-11-13 | 0.730 | 0.77 | 0.84 / 0.30 / 0.30 | 2030-07-17 | claude-xvroll + claude-futroll-recorder (1) | - |
| MONITOR-ONLY | R498 A | gatefill_fwd | -, - | - | - | - / - / - | - | claude-gatefill (2) | last tick 2026-12-21 |
| MONITOR-ONLY | R520 A | xfund_dhl_fwd | 180, 2027-05-21 | 1.341 | 1.24 | 0.74 / 0.25 / 0.25 | 2029-03-13 | claude-carry-paper (5) | last tick 2026-12-22 |
| MONITOR-ONLY | R524 A | xfund_bfx_fwd | 180, 2027-05-24 | 1.357 | 1.427 | 0.86 / 0.26 / 0.26 | 2028-09-07 | claude-carry-paper (5) | last tick 2026-12-22 |
| MONITOR-ONLY | R754 T1 | d_macro_release_fwd_v2 | 32, 2027-12-20 | 98.357 | 3.46 | 0.03 / 0.03 / 0.03 | after 2100 | claude-d-macro-release-fwd (0) | - |
| KILL-CANDIDATE | R200 A | flow72_fwd2 | 90, 2026-12-29 | 5.723 | 1.0 | 0.07 / 0.04 / 0.04 | 2059-01-10 | claude-flow-paper (22) | last tick 2026-12-22 |
| KILL-CANDIDATE | R200 B | flow72_fwd2 | 90, 2026-12-29 | 5.723 | 2.4 | 0.21 / 0.08 / 0.08 | 2032-05-08 | claude-flow-paper (22) | last tick 2026-12-22 |
| KILL-CANDIDATE | R214 A | flow72_fwd3 | 90, 2027-01-18 | - | 1.0 | - / - / - | - | claude-flow-paper (22) | last tick 2026-12-22 |
| KILL-CANDIDATE | R215 A | mexc_fwd | 365, 2027-10-20 | 3.239 | 1.5 | 0.19 / 0.05 / 0.05 | 2045-06-08 | claude-flow-paper (22) | last tick 2026-12-22 |
| KILL-CANDIDATE | R215 B | mexc_fwd | 365, 2027-10-20 | 3.239 | 2.4 | 0.50 / 0.12 / 0.12 | 2034-01-30 | claude-flow-paper (22) | last tick 2026-12-22 |
| KILL-CANDIDATE | R218 X2 | mexc_fwd_sq | 365, 2027-10-20 | 3.239 | 1.7 | 0.24 / 0.06 / 0.06 | 2041-04-23 | claude-flow-paper (22) | last tick 2026-12-22 |
| KILL-CANDIDATE | R220 BIN | carry_fwd | 90, 2027-01-18 | 5.723 | 2.5 | 0.22 / 0.08 / 0.08 | 2031-12-20 | claude-flow-paper (22) | last tick 2026-12-22 |
| KILL-CANDIDATE | R220 MEXC | carry_fwd | 90, 2027-01-18 | 5.723 | 2.5 | 0.22 / 0.08 / 0.08 | 2031-12-20 | claude-flow-paper (22) | last tick 2026-12-22 |
| KILL-CANDIDATE | R224 A | mexc_costs | -, - | - | - | - / - / - | - | local forward loop (lab/operations.py R224) (-) | DEAD, last tick 2026-11-06 |
| KILL-CANDIDATE | R266 A | unlocks_fwd | 120, 2027-10-21 | 0.259 | 0.19 | 0.53 / 0.17 / 0.17 | 2034-04-05 | local forward loop (lab/operations.py R266) (-) | DEAD, last tick 2026-11-06 |
| KILL-CANDIDATE | R268 A | delist_fwd | 12, 2028-04-20 | 0.820 | 0.6 | 0.53 / 0.17 / 0.17 | 2038-01-20 | local forward loop (lab/operations.py R268) (-) | DEAD, last tick 2026-11-06 |
| KILL-CANDIDATE | R270 A | montag_fwd | 12, 2027-08-14 | 0.820 | 0.78 | 0.76 / 0.26 / 0.13 | 2035-08-20 | local forward loop (lab/operations.py R270) (-) | DEAD, last tick 2026-11-06 |
| KILL-CANDIDATE | R272 FF | announce_fwd | 12, 2028-10-21 | 0.878 | 0.56 | 0.40 / 0.11 / 0.11 | 2046-09-02 | local forward loop (lab/operations.py R272) (-) | DEAD, last tick 2026-11-06 |
| KILL-CANDIDATE | R272 PL | announce_fwd | 12, 2027-05-17 | 0.878 | 0.30 | 0.12 / 0.05 / 0.05 | 2046-06-03 | local forward loop (lab/operations.py R272) (-) | DEAD, last tick 2026-11-06 |
| KILL-CANDIDATE | R364 A | settlelit_fwd | 80, 2027-05-12 | 25.427 | 23.4 | 0.73 / 0.25 / 0.25 | 2029-05-07 | local daemon (scripts/forward_settlelit.py) (-) | DEAD, last tick 2026-11-06 |
| KILL-CANDIDATE | R369 A | eventlag_fwd | 8, 2026-11-25 | - | - | - / - / - | - | local recorders (REC_CPERPS; REC_LTRADES) (-) | DEAD, last tick 2026-11-05 |
| KILL-CANDIDATE | R371 M | usopen_fwd | 500, 2028-10-29 | 82.603 | 61 | 0.54 / 0.17 / 0.17 | 2041-06-28 | claude-usopen + claude-clock (215) | last tick 2026-12-21 |
| KILL-CANDIDATE | R406 A | lockcarry_fwd2 | -, - | - | - | - / - / - | - | local forward loop (lab/operations.py R406) (-) | DEAD, last tick 2026-11-10 |
| KILL-CANDIDATE | R413 A | boroslock_fwd | -, - | - | - | - / - / - | - | local forward loop (lab/operations.py R413) (-) | DEAD, last tick 2026-11-10 |
| KILL-CANDIDATE | R442 A | xperp_stock_v1 | -, - | - | - | - / - / - | - | claude-xperp-reads (0) | last tick 2026-12-21 |
| KILL-CANDIDATE | R444 A | hlspot_carry_v1 | -, - | - | - | - / - / - | - | claude-xperp-reads (0) | last tick 2026-12-21 |
| KILL-CANDIDATE | R448 A | flow_hl_v1 | 365, 2027-11-12 | 12.171 | 4.9 | 0.19 / 0.07 / 0.07 | 2051-07-13 | claude-flow-paper (22) | last tick 2026-12-22 |
| KILL-CANDIDATE | R451 A | flow_hlstock_v1 | 365, 2027-11-12 | 23.463 | 32.7 | 0.95 / 0.46 / 0.46 | 2028-12-03 | claude-flow-paper (22) | last tick 2026-12-22 |
| KILL-CANDIDATE | R451 B | flow_hlstock_v1 | 365, 2027-11-12 | 15.251 | 18.6 | 0.90 / 0.37 / 0.37 | 2029-07-21 | claude-flow-paper (22) | last tick 2026-12-22 |
| KILL-CANDIDATE | R463 A | xyzwknd_fwd | 30, 2027-07-15 | 31.572 | 38.0 | 0.92 / 0.43 / 0.43 | 2028-09-17 | claude-xyzwknd + claude-xyzwknd-tick + claude-clock (180) | last tick 2026-12-21 |
| KILL-CANDIDATE | R467 A | ltwknd_fwd | 30, 2027-07-10 | 36.164 | 33.6 | 0.75 / 0.30 / 0.30 | 2029-11-29 | claude-ltwknd + claude-ltwknd-tick + claude-clock (181) | last tick 2026-12-21 |

**Cross-check against the PREREGs' own power.** The `power_prereg` column of `table.csv` holds every power statement
a PREREG or gate-0 FINDINGS makes, with its file:line.

| Round, book | This model at the in-sample effect / half | The PREREG's or FINDINGS' own power statement |
|---|---|---|
| R221 A | 0.19 / 0.05 | 0.19 at Sharpe 1.5 (experiments/mexc_seq/PREREG.md:50-54) |
| R221 B | 0.50 / 0.12 | 0.35-0.73 at Sharpe 2-3 (PREREG:50-54) |
| R221 X2 | 0.24 / 0.06 | 0.19-0.35 at Sharpe 1.5-2.0 (PREREG:50-54) |
| R266 A | 0.53 / 0.17 | expected t 2.1 at 120 events (experiments/unlocks_fwd/PREREG.md:89) |
| R268 A | 0.53 / 0.17 | expected t 2.1 at 12 notices (experiments/delist_fwd/PREREG.md:84-87) |
| R270 A | 0.76 / 0.26 | expected t 2.7 at 12 notices, under 1 at 2026 level (experiments/montag_fwd/PREREG.md:87-90) |
| R278 A | 0.55 / 0.13 | 0.61 of 180-day windows (R275 2025-26; experiments/xfund_fwd/PREREG.md:142-147) |
| R278 B | 0.99 / 0.51 | 1.00 of 180-day windows (PREREG:142-147) |
| R278 C | 0.96 / 0.37 | 1.00 of 180-day windows (PREREG:142-147) |
| R279 A | 1.00 / 0.62 | 1.00 of 180-day windows, 0.85 of 90-day (experiments/xfund_kc_fwd/PREREG.md:168-173) |
| R279 B | 1.00 / 0.76 | 1.00 of 180-day windows, 0.96 of 90-day (PREREG:168-173) |
| R294 A | 0.95 / 0.35 | 1.00 of 180-day windows (experiments/xfund_lt_fwd/PREREG.md:180-186) |
| R355 A | 0.93 / 0.37 | 0.89 at +29.8, 0.55 at +18.8 (experiments/settlehop_fwd/PREREG.md:105-113) |
| R364 A | 0.73 / 0.25 | 0.71 at +23.4 (experiments/settlelit_fwd/PREREG.md:156-164) |
| R390 A | 0.68 / 0.17 | 0.69 of 180-day windows at the archive +2.75 bp/day, 0.33 at 2025-26 (experiments/xfund_bg_fwd/PREREG.md:142-148) |
| R415 acct | 0.68 / 0.21 | GAIN at 180 needs Sharpe near 3.2 (experiments/paperacct_fwd/PREREG.md:71) |
| R440 A | 0.97 / 0.39 | 0.55 of 180-day windows at +7.40, 0.87 at +4.48 2021-26 (experiments/xfund5_fwd/PREREG.md:147-153) |
| R446 HLP | 0.73 / 0.17 | expected t 2.2 at 90, 3.1 at 180 at 2026 level (experiments/dexvault_v1/FINDINGS.md:61) |
| R457 L | 0.56 / 0.18 | expected t 2.15 at 500 days (experiments/usopen_dex_fwd/PREREG.md:112-116) |
| R459 A | 0.96 / 0.54 | expected t 3.6 at the lead, 1.2 at a third (experiments/oilwknd_fwd/PREREG.md:100-103) |
| R463 A | 0.92 / 0.43 | 0.95 at the effect, 0.32 at half (bootstrap; docs/reviews/reflection_20261125_power.md:105-121) |
| R467 A | 0.75 / 0.30 | 0.79 at 10 bp cost, A+B (experiments/ltwknd_fwd/PREREG.md:143-148) |
| R469 A | 0.61 / 0.24 | about 0.60 if +88 bp persists (experiments/asiaclose_c/PREREG.md:62-66) |
| R509 A | 0.99 / 0.52 | 1.00 of 180-day windows at 1x (experiments/xfund_eea_fwd/PREREG.md:82-86) |
| R520 A | 0.74 / 0.25 | about 0.30 at look 1, 0.75 by 180 (experiments/xfund_dhl_fwd/PREREG.md:51) |
| R524 A | 0.86 / 0.26 | 0.77 at 90, 1.0 at 180 (experiments/xfund_bfx_fwd/PREREG.md:41-42) |
| R530 A | 1.00 / 0.98 | 1.00 at the effect, 0.92 at half (bootstrap; docs/reviews/reflection_20261125_power.md:105-121) |
| R555 BNSOL | (PREREG value used) | 0.64 |

- **At the in-sample effect the model agrees with the lanes' own calculations within about 0.05 on most rows.** These
  include R221, R266-R270, R278 A/B, R279, R355, R364, R390 (2021-26 windows), R463, R467, R469, R509 and R530.
- **R524 is lower here:** 0.86 against 1.0 in its PREREG. The PREREG used 2025-26 windows,
  this model R507's 2,078-day mean.
- **R440 is the largest gap: 0.97 here against 0.55 of R439's 2025-26 windows.** Those windows apply all three PASS
  conditions, and the drawdown guard binds (worst window −3.79% against −3%). Means also vary over time. R390's
  2025-26 windows (0.33) bind the same way (worst −5.19%).
- The model leaves out the drawdown guard. Where a book's in-sample drawdown came near −3%, as in R390 and R440, its
  power here is too high.
- **At half the effect, the model is near the bootstraps:** 0.43 against 0.32 for R463, 0.98 against 0.92 for R530.

**Workflows** (`bots.csv`; runner minutes from the last 100 runs; "lanes sharing it" counts the lanes in the table
and the round ids its file names):

| Workflow | Runner-min/day | Success share | Lanes sharing it | Classes of the lanes it ticks | On the default branch |
|---|---|---|---|---|---|
| claude-clock.yml | 1896 | 0.63 | 11 | KILL-CANDIDATE:3 | yes |
| claude-flow-paper.yml | 238 | 1.00 | 11 | KILL-CANDIDATE:11 MONITOR-ONLY:6 | yes |
| claude-xyz-books.yml | 194 | 1.00 | 7 | recorder, no lane in the table | yes |
| claude-carry-paper.yml | 65 | 1.00 | 12 | ACCELERATE:5 EXTEND:5 MONITOR-ONLY:5 | yes |
| claude-usopen.yml | 42 | 1.00 | 1 | KILL-CANDIDATE:1 | yes |
| claude-okx-recorder.yml | 38 | 1.00 | 0 | recorder, no lane in the table | yes |
| claude-ltwknd-tick.yml | 16 | 0.97 | 2 | KILL-CANDIDATE:1 | yes |
| claude-xyzwknd-tick.yml | 14 | 1.00 | 2 | KILL-CANDIDATE:1 | yes |
| claude-hlvaults-recorder.yml | 9 | 1.00 | 0 | recorder, no lane in the table | yes |
| claude-gatefill.yml | 5 | 1.00 | 2 | MONITOR-ONLY:1 | yes |
| claude-book-costs-recorder.yml | 3 | 1.00 | 1 | MONITOR-ONLY:1 | yes |
| claude-usopen-dex.yml | 2 | 1.00 | 2 | MONITOR-ONLY:1 | yes |
| quant-quote-runtime.yml | 2 | 0.71 | 2 | MONITOR-ONLY:1 | yes |
| claude-futroll-recorder.yml | 2 | 1.00 | 2 | ACCELERATE:1 MONITOR-ONLY:1 | yes |
| claude-xvroll.yml | 1 | 1.00 | 2 | MONITOR-ONLY:1 | yes |
| claude-xyzbal.yml | 1 | 1.00 | 1 | KEEP:1 | yes |
| claude-xyzwknd.yml | 1 | 1.00 | 2 | KILL-CANDIDATE:1 | yes |
| claude-ltwknd.yml | 1 | 1.00 | 2 | KILL-CANDIDATE:1 | yes |
| quant-participant-runtime.yml | 1 | 0.70 | 2 | MONITOR-ONLY:1 | yes |
| quant-runtime.yml | 1 | 0.70 | 1 | MONITOR-ONLY:1 | yes |
| quant-paper-priority.yml | 1 | 0.69 | 2 | MONITOR-ONLY:1 | yes |
| claude-oilwknd.yml | 1 | 1.00 | 2 | MONITOR-ONLY:1 | yes |
| claude-xperp-reads.yml | 1 | 1.00 | 14 | KILL-CANDIDATE:2 MONITOR-ONLY:11 | yes |
| claude-lst-fwd-read.yml | 1 | 1.00 | 2 | ACCELERATE:1 | yes |
| claude-futroll.yml | 1 | 1.00 | 1 | ACCELERATE:1 | yes |
| claude-december-reads.yml | 1 | 1.00 | 5 | DECIDED:2 KEEP:2 | yes |
| claude-hip3carry.yml | 0 | 1.00 | 3 | EXTEND:1 | yes |
| claude-tltcarry.yml | 0 | 1.00 | 1 | KEEP:1 | yes |
| claude-d-macro-release-fwd.yml | 0 | - | 1 | recorder, no lane in the table | no |

## 4. The reads that already passed, and their next looks (`next_looks.csv`)
**R510 `xfund_eea_fast`, look 1 PASS on 2026-12-19.** The 30 scored days gave fund_book NW t 4.54, net_book +1.19%
(t 2.96), and +0.87% with costs doubled. Sources: `docs/reviews/december_reads/R510_2026-12-19.json` and
`experiments/xfund_eea_fast/FINDINGS.md` on `origin/claude/yo-9a1k5w`. Look 2 runs only after NOT YET
(`experiments/xfund_eea_fast/PREREG.md:43`), so R510 is decided. The next frozen decision is R509's: NW t (lag 10) of
net_book ≥ 2.5 at 90 and 180 scored days, FAIL at 90 if the mean ≤ 0 (`experiments/xfund_eea_fwd/PREREG.md:66-67`).

| sd used | True mean from day 31 | P(PASS at 90) | P(PASS by 180) |
|---|---|---|---|
| pre-freeze 18 bp/day (R508; `xfund_eea_fast/PREREG.md:19`) | 6.65 (R508 in sample) | 0.74 | 0.99 |
| | 3.33 (half) | 0.22 | 0.55 |
| | 4.32 (R508's second half) | 0.36 | 0.79 |
| | 3.97 (look 1's own mean) | 0.31 | 0.71 |
| | 0 | 0.01 | 0.02 |
| look-1 implied 7.34 bp/day (sensitivity) | 6.65 / 3.33 / 4.32 / 3.97 | 1.00 / 0.99 / 1.00 / 1.00 | 1.00 |
| | 0 | 0.17 | 0.20 |

- The forward net was 2.4 times calmer than R508's in-sample net (7.3 against 18 bp/day). With the forward sd, the
  first 30 days already hold most of look 1's t. The look then mostly re-reads seen days, and its false-pass chance at
  zero future drift is 0.17, not 0.025.
- With the pre-freeze sd, look 1 is a real test, but it fails at half the in-sample level more often than it passes.
- Either way the 180-day look (2027-05-18) is the stronger test. 120 of its 180 days are unseen.
- The 2x-cost and drawdown guards are not modelled. At 30 days the 2x net was +0.87%, and the worst drawdown −0.25%
  against −3%.

**R527 `gap_combo3_fast`, look 1 PASS on 2026-12-15.** The combined fund_book had NW t 5.18 at 20 common days, and
the net_book t was 1.66. The pass is the Kraken + Hyperliquid pair's: Deribit's funding was 1.8%/yr and Bitfinex's
nothing (`experiments/gap_combo3_fast/FINDINGS.md`, default branch). The PREREG says a verdict is final. The money
mapping reads the same rule again at 30 common days (about 2026-12-25;
`docs/reviews/december_decision_20261125.md:138`).

| True drift on the 10 new days | P(t ≥ 3.0 at 30) |
|---|---|
| in sample (PREREG power 0.86 at 20 days) | 1.00 |
| half of it | 1.00 |
| look 1's own drift | 1.00 |
| zero | 0.98 |

The guard (cumulative net > 0 at 30) holds with probability 0.99 at zero drift. **The 30-day read is settled before
it runs.** It cannot be counted as a second independent read for stake 1. The component lanes' own looks remain:
- R520: 0.74 at its effect, 0.25 at half, by 180 days;
- R524: 0.86 and 0.26;
- R509: as above.

## 5. The ten most valuable decisions
Ranked by money and evidence at stake, times how soon and how cleanly the frozen rule can decide.

| # | Decision for the owner | Why (numbers from `table.csv` and `next_looks.csv`) |
|---|---|---|
| 1 | **Treat R509's 180-day look (2027-05-18) as the carry decision, and look 1 (2027-02-17) as mostly a re-read.** Keep R509 and its carry bot running. | Conditional on R510's 30 days, look 1 passes at 0.99 even at half the level with the forward sd, and at 0.17 with zero future drift. With the pre-freeze sd it passes at 0.22 at half. |
| 2 | **Do not count R527's 30-day mapping read as new evidence.** Decide stake 1 on R510, the owner's Kraken EEA access, and the mapping's other rows. | It passes with probability 0.98 at zero drift on its 10 new days. |
| 3 | **Let R200 read on 2026-12-29, then stop or thin the hourly `claude-flow-paper.yml`.** It costs 238 runner-min/day for 17 lane-books of 10 rounds. | R200 power 0.07/0.21 (books A/B) at the effect. R215/R218/R221: 0.19-0.50 by 2027-10, 0.05-0.12 at half. R448: 0.19. R220: 0.22. R214 and R225 are diagnostics. R451 needs R200's hourly on-time ticks: 0.95/0.90 at the effect, 0.37-0.46 at half. |
| 4 | **Slim `claude-clock.yml`** (1,896 runner-min/day, 63% success) to the carry dispatches at 00:31 and 02:31 UTC once 3, 5 and 6 are decided. | The other jobs it keeps on time are the flow bot, R371's daemon, the Sunday tickets and R404, whose window ended on 2026-11-18. R509/R512 need the carry dispatch for on-time days (its header, lines 15-17). |
| 5 | **Stop R371 `usopen_fwd`** (KILL-CANDIDATE; about 215 runner-min/day with its share of the clock). | Power 0.54 at the in-sample +61 bp a day by day 500 (2028-10-29), 0.17 at half; 80% at the plan only in 2041. |
| 6 | **Fold R463 `xyzwknd_fwd` and R467 `ltwknd_fwd` into R530 `xyzbal_fwd`, or stop them** (about 180 runner-min/day each, mostly the clock). | R463/R467: 0.92/0.75 at the effect and 0.43/0.30 at half by 30 traded weekends. R530 (KEEP): 0.98 at half, read about 2027-08-05, 3 traded weekends so far. |
| 7 | **Open a pooled carry lane (new id) on more independent venue pairs** under R275's frozen rule (section 7). | R279 B/A, R278 B, R509 and R294 need 1.1x, 1.5x, 1.8x, 1.8x and 2.7x their units for 80% at half the effect by the read. |
| 8 | **Close the dead local-loop lanes formally.** Record INCONCLUSIVE or underpowered at their PREREG deadlines, or re-home as new ids. R224, R266, R268, R270, R272, R364, R369, R406 and R413 have had no journal commit since 2026-11-05..10. | Even alive, the notice lanes had 0.12-0.76 power at the effect (0.05-0.26 at half). R266 wrote tickets on 5 days toward its 120 events. |
| 9 | **R512 `xfund_eea3_fwd`: plan the follow-up now** in case it does not cross by day 180 (2027-05-19). | Crossing share 0.95 at the in-sample 6.86 bp/day by day 180 (median day 64), 0.39 at half. 80% at half needs about 490 days (2028-03-24), a new id. |
| 10 | **R754: merge `claude-d-macro-release-fwd.yml` to the default branch or record R754 as a monitor without a bot.** | The workflow cannot fire from the campaign branch. Power at its 2x net effect is 0.03 (MDE 98 bp against +3.5); the PREREG calls it a monitor. |

Also on time and cheap, so left alone:
- R521's look 1 (30 scored days, due 2026-12-22) and look 2 (45 days, 2027-01-06), at PREREG power 0.67/0.73;
- R523's look 2 (30 common days, about 2026-12-23), at 0.88 in sample, though look 1 said NOT YET;
- R474 (2027-05-15, 0.83 at half).

## 6. Kill candidates and the workflows that run them
| Workflow (runner-min/day) | Kill-candidate lanes it ticks | Note |
|---|---|---|
| `claude-flow-paper.yml` (238), dispatched by the clock | R200 A/B, R214, R215 A/B, R218, R220 MEXC/BIN, R448, R451 A/B | Hourly. Monitors on the same workflow: R221 A/B/X2, R225, R449 G/J (daily). Stopping it ends R451, R453 and R458 too (R451 needs R200's on-time hours). |
| `claude-clock.yml` (1,896) | R371, R463, R467 (its share of about 172 min/day each) | It also serves R509/R512's carry dispatch: slim it, do not delete it. |
| `claude-usopen.yml` (42) | R371 | Weekday daemon. |
| `claude-xyzwknd*.yml`, `claude-ltwknd*.yml` (14-16 each) | R463, R467 | Sunday-only tickets. R530 covers the same weekends with more power. |
| `claude-xperp-reads.yml` (1, weekly) | R442, R444 (NULL at gate 0, still read) | Negligible cost. Drop the two reads from the list when the file is next edited. |
| local `python -m lab` forward loop and daemons (no runner) | R224, R266, R268, R270, R272, R364, R369, R406, R413 (dead since 2026-11-05..10) | Close formally (decision 8). R355 (also dead) is in section 7 instead. |

Monitors that cost almost nothing are not kill candidates and can run for the record. These are:
- the vault and spot lanes on the weekly `claude-xperp-reads.yml`: R441, R443, R445, R446 HLP/LLP, R447, R453-R456 and R458;
- R457, R459, R482, R498 and R520/R524 (R520's and R524's evidence is pooled by R527).

The hourly `quant-*` runtimes (R420, R422, R428, R429) are engineering captures with 0 predictive trials. They cost
1-2 min/day but fail about 30% of runs (`bots.csv`), a reliability question rather than a power one.

## 7. What to accelerate with breadth
Each item is a **new lane with a new id**. Frozen PREREGs are untouched. Breadth helps only with independent units:
R525 found pairs sharing a floorless venue correlate up to 0.94 (`experiments/gap_combo3_fast/PREREG.md:22-24`), so
count venues, not pairs.

| Source lane | Units needed for 80% at half the effect by the read | Breadth to add |
|---|---|---|
| R279 B `xfund_kc_fwd` (Binance + KuCoin, 5.69 bp/day) | 1.1x | the same 14-day rule on more KuCoin, Gate and MEXC pairs |
| R279 A (Gate + KuCoin, 5.92) | 1.5x | as above |
| R278 B `xfund_fwd` (Binance + MEXC, 1.73) | 1.8x | more floor-venue pairs |
| R509 `xfund_eea_fwd` (Kraken + Hyperliquid, 6.65) | 1.8x | Kraken thin coins hedged on more venues (Lighter, OKX EEA), and the other floorless venues (R527's design) |
| R294 `xfund_lt_fwd` (MEXC + Lighter, 1.70) | 2.7x | more Lighter pairs |
| R355 `settlehop_fwd` (+29.8 bp a hop; dead daemon) | 2.8x | the same hop on more venues, run by a GitHub workflow instead of a local daemon |
| R480 `futroll_fwd` (NATGAS +1.29% a cycle) | 2.9x | CL and BRENTOIL and other venues |
| R555 `lst_fwd_v1` (BNSOL quote, PREREG power 0.64) | not computable here (no sd) | the same quote on WBETH and other LSTs |

The structural part of the carry is the one that holds forward. FUNDMATH found Kraken → Hyperliquid at a 3 bp/day
design gap and Bitfinex → Binance the most structural (`docs/reviews/funding_math_20261222.md`). A pooled lane should
weight floorless-venue pairs, and its PREREG must compute power on the pooled series before freezing.

## 8. Not checked, and limits
- **Normal approximation.** The small-sample bias of a HAC variance and Student-t tails at 12 notices are ignored,
  both of which lower real power slightly. So are the extra PASS conditions: 2x > 0, drawdown, trimmed mean, excess
  ≥ +3 points, ticket agreement. Those can lower it a lot where the drawdown guard binds (R440, section 3).
- **deff = 1 for most lanes.** Where a PREREG states window-based power, it is in `power_prereg` or the note, and it
  can differ. R278 A: 61% of R275's 180-day windows reached t 2.5 (`experiments/xfund_fwd/PREREG.md:142-147`); this
  model gives 0.55 at the full effect. Time-varying means raise window pass rates.
- **The R510 sensitivity uses the sd implied by look 1's own t.** The user's brief sanctions reading R510's FINDINGS.
  That sd is still a forward estimate on 30 days, so the pre-freeze row is the primary one.
- **Workflow minutes** come from the last 100 runs of each workflow: about 2 days for the hourly ones and up to 6
  weeks for the others. The clock's overlapping chains make 1,896 min/day an upper-range figure.
- **The 86 registry-only rows** were classified by whether FINDINGS or results exist, not re-powered. Their PENDING
  verdict fields are a registry hygiene issue: the registry is append-only, so a fix needs appended rows.
- **R215/R218 and R221 are the same books.** R221's sequential rule decides them (`lab/operations.py:142-145`), so
  they appear twice.
- **R390's effect is R286's reserved read** (+0.78 bp/day, NW t 4.03 over 345 days). The PREREG uses that read for
  its expected t (`experiments/xfund_bg_fwd/PREREG.md:157`). The archive claims +2.75 bp/day over 2,078 days
  (PREREG:22) with a long-run sd of 21.0 bp/day implied by its NW t 5.96, inflated by the delisting blowups. At that
  level the model gives 0.26 (0.07 at half). Either way R390 is a monitor.
- **R514's projected read is not computed by the script.** `status.json` shows 10 scored of 30 calendar days, so 60
  scored days arrive about 2027-05, not 2027-01-20.
