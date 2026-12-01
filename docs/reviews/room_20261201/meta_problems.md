# Eleven problems in how the lab chooses, tests, reads and acts

- **Date:** 2026-12-01. **Role:** room member (methods), one report. Read-only on the repo.
- **Scratch** (not in the repo): `/tmp/claude-0/-home-user-T/a4c99094-0eba-54d5-9f6a-3abc85cabed2/scratchpad/audit1.py`,
  `audit2.py`, `audit3.py`. Commands run: `scripts/base_rates.py`, `scripts/score_forecasts.py`.
- **Not opened:** `experiments/*/journal/`. No recursive grep over `experiments/`.
- **Ranking:** value to finding a net gain real money can match, first. All values are assumed ranges in EUR a year
  unless marked. Hours are my estimates.

## What I measured (the numbers the problems rest on)

| Measure | Value | Source |
|---|---|---|
| FINDINGS files | 250 | `experiments/*/FINDINGS.md` (my count) |
| Verdicts as the lab's reader sees them | 38 pass, 114 fail, 98 other; pass share 25% | `scripts/base_rates.py` (run 2026-12-01) |
| Lanes whose verdict line has both a pass word and a fail word | 15 read as "other" | my scratch `audit2.py` (not in the repo) |
| Family pass share, old reader vs token reader | flow 17% → 8%; micro 0% → 25%; infra 75% → 100%; xsec 23% → 16%; overall 25% → 22% | `audit2.py` |
| Forward lane directories (`*_fwd`) | 41; 4 have a FINDINGS file | `ls experiments/*fwd*`, my count |
| Carry FINDINGS with a forward-named lane | 0 of 44 | `audit3.py` |
| Forecast rows | 33 (14 resolved, 1 void, 18 pending) | `scripts/score_forecasts.py`; `registry/forecasts.csv` |
| Brier on the 14 resolved | 0.153; references 0.142 (leave-one-out), 0.122 (in-sample), 0.250 (always 0.5) | `scripts/score_forecasts.py` |
| PREREG files | 308 | `ls experiments/*/PREREG.md` |
| Rounds registry | 314 rows: NULL 128, PENDING 114, PARTIAL 48, CONFIRMED 13, DATA_PASS 11 | `registry/rounds.csv` (my count) |

## The problems (ranked)

### M1. Paper fills and the validity filter may overstate the net of every maker or passive card
- **Hypothesis:** the net measured on paper fills is at least 20% above the net on fills that a real order would get.
  **Opposite:** the paper net is within 10% of an order-by-order worst-case fill.
- **Why not known:** the lab knows the bias exists, but has not measured it. `docs/reviews/open_questions.md` row C1
  asks whether a resting order cuts KuCoin's cost, not whether the sample is biased. The lab's own note: "The fill
  fraction of 0.9986 was the visible trace" (`docs/LESSONS.md`, L073). Its playbook marks the check as
  "not built (L073, R498)" (`docs/QUANT_PLAYBOOK.md` item 31).
- **Mechanism:** an unfilled order needs a mid at t0 + 60 min to be valid. Quiet contracts lose that mid. The unfilled
  orders are the costly ones. So validity keeps the good rows (L073: 1,451 valid rows of about 1,900-3,800 orders).
- **Data:** `experiments/gatefill_fwd/` (FINDINGS held; per-order rows: unverified, I did not locate the file).
  `experiments/passive_kraken_fwd/PREREG.md` (forward, registered 2026-11-20).
- **Cheapest experiment:** recompute R498's maker saving with each unfilled order priced at its worst available quote
  at t0 + 60 min (or the last trade before it), and keep the invalid rows. Compare the mean saving with the original.
- **Kill result:** the mean saving stays positive at 2x costs and keeps at least 80% of its original size.
- **Value if true (assumed):** protects the December stake's net of €40-50 a year (`docs/reviews/december_decision_20261125.md:24`,
  "about **€40-50 a year**"); at €10,000 the same bias is worth €200-400 a year. Range €40-400 a year.
- **Cost:** 6-8 hours (the per-order data is the cost).
- **Overlap:** C1 partly (the KuCoin passive question). Not a duplicate: C1 asks about the saving, M1 asks whether the
  saving is measured on a fair sample.

### M2. Netting cost-killed books into one book may clear costs that each book missed alone
- **Hypothesis:** an equal-weight or risk-weighted net of the cost-killed books has a 1x net t of at least 2 and a 2x net
  above zero. **Opposite:** the killed books share one cost and one payer, so the net is no better than the best single one.
- **Why not known:** each kill was read alone. `docs/reviews/open_questions.md` row S1: "R531 FINDINGS (the filter won only
  at 3x, by trading less)". `docs/LESSONS.md` L070: "R193's book had t 0.18". No row nets the killed books.
- **Mechanism:** if the killed books pay from different venues and different rules, their costs add less than their
  edges. Each cost is paid per book, so the net t rises with the number of books at the same level of cost.
- **Data:** daily net series of the killed rounds, where held: R193, R337, R353, R531 (per `registry/rounds.csv`; file
  paths unverified). The design-gap books are already netted in `experiments/gap_breadth_v1/results/pair_daily_net_1x.csv`
  (cited in `docs/reviews/open_questions.md` row Q26).
- **Cheapest experiment:** take daily 1x and 2x nets of the 5 to 10 killed books with held data, equal-weight them, and
  compute the NW t by year. No new fetch.
- **Kill result:** NW t below 1 at 2x, or the net is driven by one year.
- **Value if true (assumed):** €100-1,000 a year at €10,000 scale; probability low (about 0.1, my guess, not a base rate).
- **Cost:** 8-12 hours.
- **Overlap:** Q26 (correlations, already answered for the gap books); not the same question.

### M3. Time to evidence: a forward lane takes months, so the lab learns slowly and cannot choose between many ideas
- **Hypothesis:** a registered forward lane needs at least 6 months from registration to its first decided read. **Opposite:**
  most lanes decide within 3 months once the data is on hand.
- **Why not known:** no file tallies the registration-to-decision time. The row that shows it: `experiments/tltcarry_fwd/FINDINGS.md`
  line 3: "The futility read is due on 2027-02-13 and the final read on 2027-05-15." Of 41 forward directories, 4 have a
  FINDINGS file (my count). One (`flow72_fwd`) was abandoned before any forward statistic.
- **Mechanism:** a forward read needs real days. A replay on held history gives the same question in one run, but the lab
  uses the replay only as warm-up (`experiments/mexc_fwd/PREREG.md`: "2026-10-01..19 computed for warm-up and reported as `replay`").
- **Data:** the PREREG dates (`Date registered` lines) and the FINDINGS dates, all held.
- **Cheapest experiment:** tabulate registration date, first read date and verdict for all 41 forward lanes. Then, for
  each lane, the number of days a 2 t-stat would need at the measured effect (the power number CLAUDE.md asks for).
- **Kill result:** median registration-to-decision below 3 months, or the power table shows most lanes could have
  decided by a replay on held data.
- **Value if true (assumed):** €0-200 a year in faster kills and keeps. The main value is the rate of learning.
- **Cost:** 3 hours.
- **Overlap:** none in the register.

### M4. The family reader (`scripts/base_rates.py`) classifies verdicts badly, so every family prior moves
- **Hypothesis:** at least three families move by more than 5 points of pass share when verdicts are read from their
  token. **Opposite:** the reader gives the same ranking of families under any reasonable reading.
- **Why not known:** `scripts/base_rates.py` line 27: `PASS = re.compile(r"\b(PASS(ES|ED)?|SURVIVES?|REPLICATES|CONFIRMED)\b", re.I)`.
  The word "passed" matches `PASS` + `ED`. The docstring says: "A line naming both a pass and a fail word counts as 'other'."
  Example: `experiments/chartxm_v1/FINDINGS.md`, verdict line: "**Verdict: NULL.** None of the 14 books passed discovery
  (2001-2012)." It counts as "other", not as a fail.
- **Mechanism:** a NULL with prose "passed discovery" leaves the fail count and joins "other". Fails drop out of the
  denominator. Infra and micro are small, so one line moves them a lot.
- **Data:** the 250 FINDINGS files (held). My scratch reader (`audit2.py`) reads the token after "Verdict:".
- **Cheapest experiment:** two readers (the current one and a token reader), each lane hand-checked on its verdict line
  for a sample of 40; agreement rate; then the family table under both.
- **Kill result:** the family shares agree within 5 points for all families with at least 10 decided lanes.
- **Value if true (assumed):** €0-100 a year, indirect: it sets the prior on every PREREG P, and the family choice.
- **Measured so far (my scratch run, not a repo fact):** flow 17% → 8%, micro 0% → 25% (small n), infra 75% → 100%,
  xsec 23% → 16%, overall 25% → 22%. Carry stays about 60-65%.
- **Cost:** 3 hours.
- **Overlap:** none. Related: the family labels themselves (`registry/lane_families.csv`: infra holds 39 lanes, 33 of
  them "other"), a labelling question I did not test.

### M5. The carry prior comes from in-sample passes; no forward carry lane has been decided
- **Hypothesis:** the forward pass rate of carry is below half of the in-sample rate (the 60% in `base_rates`).
  **Opposite:** forward carry passes at about the in-sample rate.
- **Why not known, partly:** `scripts/base_rates.py` docstring: "The family's historical pass rate is an upper bound on P(pass)
  for a new test: many past passes were in-sample and failed their confirmations." `docs/LESSONS.md` L003: "In-sample passes
  are mostly their early years." The docstring calls the rate an upper bound, but no check tests it. By lane name, none
  of the 44 carry FINDINGS is a forward lane (`audit3.py`).
- **Mechanism:** the in-sample pass rule was chosen on the same history. Its passes carry a selection bias that a
  forward read does not share.
- **Data:** the 18 carry passes (held FINDINGS), and the forward data already recorded for the carry books
  (`experiments/xfund_fwd/` from 2026-10-22; `experiments/xfund5_fwd/` from 2026-11-11, per their PREREG lines).
- **Cheapest experiment:** re-run each of the 18 carry pass rules on the forward days already held, with the rule frozen
  as written. Count how many keep their sign.
- **Kill result:** at least half keep their sign with t above zero (then the prior is close to right).
- **Value if true (assumed):** €0-100 a year, indirect: it lowers the prior on every new carry test. It also shows
  whether the 60% is a bias.
- **Cost:** 4 hours.

### M6. The calibration verdict flips with the resolution rule, not only with the forecasts
- **Hypothesis:** the statement "the forecasts are worse than the base rate" changes sign under a plausible resolution rule.
  **Opposite:** no plausible resolution rule moves the Brier by more than 0.01.
- **Why not known, partly:** `docs/reviews/open_questions.md` row Q25 gives the first score. `docs/LESSONS.md` L056-L057
  set the ledger. Neither tests the resolution choices. `registry/forecasts.csv` line 22, F021: "PARTIAL: U 1x net t
  0.95 below the 1.0 bar", resolved as 0. Line 24, F023: "the extractor scored 1 on the register row's shorter wording",
  resolved as 0 by the stricter PREREG wording.
- **Mechanism:** with n = 14, one row moves the Brier a lot. My arithmetic (not a rerun): the Brier sum is 0.153 × 14 ≈ 2.14.
  Flipping F023 to 1 gives 0.196. Flipping F021's PARTIAL to 1 gives 0.139. Both flips give 0.181. So the 0.142 reference is
  crossed by a single choice.
- **Other faults in the ledger:** F016 and F036 are the same R530 forecast written twice (`registry/forecasts.csv` lines 17
  and 37). F005-F007 are three forecasts on one read (O7b), so they are not independent.
- **Data:** `registry/forecasts.csv` (held).
- **Cheapest experiment:** write the resolution rules first (PARTIAL, wording, duplicates, correlated rows). Score with each.
  Add a bootstrap interval for the Brier at n = 14.
- **Kill result:** the Brier changes by less than 0.01 under all rules and the interval excludes the reference.
- **Value if true (assumed):** €0-50 a year, indirect. The lab's calibration claim is the basis of M5-style priors.
- **Cost:** 1-2 hours.

### M7. Only a small share of registered tests carry a written probability in the ledger
- **Hypothesis:** the ledger holds a written P for fewer than 20% of the registered tests, so the calibration scores only
  the tests that were chosen to be forecast. **Opposite:** most PREREG files hold a P that the ledger simply did not copy.
- **Why not known:** `CLAUDE.md`, "Forecast before the freeze": "Every written probability goes into `registry/forecasts.csv`
  the same hour." The rule is written. Nothing tests it. There are 308 PREREG files (`ls experiments/*/PREREG.md`) and 33
  forecast rows. A name-match heuristic finds no ledger row for 273 of the 308 (heuristic, unverified).
- **Mechanism:** a selection in what gets written down. The calibration then describes the chosen tests, not all tests.
- **Data:** the 308 PREREG files (held).
- **Cheapest experiment:** grep each PREREG for a probability line (a "Forecast" section); compare with the ledger by hand
  on a sample of 30.
- **Kill result:** under 20% of PREREGs have a written P (then the ledger is selective), or over 80% have one that is
  missing from the ledger (then the ledger is incomplete). Both results are useful; only a middle result is inconclusive.
- **Value if true (assumed):** €0-50 a year, indirect.
- **Cost:** 2-3 hours.

### M8. The December stake may be too small for the research spent on it; the lab does not log hours
- **Hypothesis:** the research hours spent on the stake's card exceed the value of its net by a factor of at least 3 at
  stake size, and the factor falls below 1 at €10,000. **Opposite:** the value of the research is mostly in later stakes
  and cards, so the spend is justified.
- **Why not known:** `docs/reviews/december_decision_20261125.md` line 22: "**On €2,000 that is about €65 a year.**" Line 24:
  "the figure is about **€40-50 a year**." `docs/reviews/self_review_20261130.md` line 82: "The December stake is €2,000."
  The lab does not record hours. The only proxy is git commit time (not hours).
- **Mechanism:** value is linear in capital; research is roughly fixed in hours. So the break-even stake is a fixed number.
- **Data:** the December note's numbers (held); git commit times (held); the hours are unverified.
- **Cheapest experiment:** the break-even stake = (hours of research per year × value of an hour to the owner) ÷ (net
  yield on capital, after costs). Fill it with the note's 3.3% a year over cash and the real-cost correction.
- **Kill result:** break-even below €2,000 (then the stake is worth its research), or above €10,000 (then the lab needs
  bigger capital before more research).
- **Value if true (assumed):** 20-60 hours a year of research redirected, or the same hours used for a card with more
  capacity. Money value €0-200 a year.
- **Cost:** 2-3 hours.

### M9. The new choice table has never been checked against a naive pick
- **Hypothesis:** the choice table (value × P ÷ cost, `CLAUDE.md` step 2) picks cycles that move money at least twice as
  often as a naive pick (the next open row). **Opposite:** the naive pick does as well.
- **Why not known:** `CLAUDE.md` step 2: "Then choose, **with proof, not habit**." `docs/LESSONS.md` L074 (header: "Do you
  have proof that what you are doing is the next logical step? No"). The lab has no backtest of its own choices.
  `docs/reviews/self_review_20261130.md` table, column "Money decision changed?": "no" in 11 of 13 cycles; the other two
  are partial (cycles 8 and 13).
- **Mechanism:** a rule chosen by reflection may pick the same work as habit. Scoring it needs the naive pick written
  beside it each cycle.
- **Data:** the self-review table (held); the open register (`docs/reviews/open_questions.md`, held).
- **Cheapest experiment:** retro-score the last 13 cycles against the naive pick (the register's first open row). Count
  money-relevant outcomes for each. Then score the next 10 cycles forward.
- **Kill result:** the same outcomes under both policies in the retro score.
- **Value if true (assumed):** €0-100 a year, indirect (better choice of tests).
- **Cost:** 3 hours for the retro score; 10 cycles to score forward.

### M10. The critic's catches are biased by which part of a page it reads
- **Hypothesis:** a critic who reads the numbers table first finds more accepted ERRORs per page than one who reads the prose
  first. **Opposite:** the order does not matter.
- **Why not known:** `docs/reviews/self_review_20261130.md` line 48: "**Direction: 25 of 30 accepted errors with a direction
  (83%, range 76-85%) leaned favourable.**" Line 67: "First drafts still lean favourable." The lab has a numbers-first
  rule (`CLAUDE.md`, habit "Numbers before narrative"). No test of its effect on the critic.
- **Mechanism:** a critic that reads prose first accepts the story and checks fewer numbers.
- **Data:** the audit files in `docs/reviews/room_20261130/` (held).
- **Cheapest experiment:** the next six pages, alternately read by a critic in table-first and prose-first order. Count
  accepted ERRORs per page.
- **Kill result:** no difference after six pages. **Power is low:** only a large effect will show, so a null is weak.
- **Value if true (assumed):** €0-200 a year, indirect (fewer wrong money claims).
- **Cost:** 4-6 hours.

### M11. The lab's breadth may be variations on a few payers, not new payers
- **Hypothesis:** at least 60% of the decided rounds share a payer with an earlier round. **Opposite:** most decided rounds
  carry a payer of their own.
- **Why not known, partly:** `docs/LESSONS.md` L031 (header: "The outside view, measured: payers pass, patterns do not").
  `docs/reviews/self_review_20261130.md` line 14: "rule payers on thin venues pass 11 of 17, the rest 1 of 23." Neither
  counts variations of one payer across the 314 rounds. `CLAUDE.md` says "Count the chances before falling in love"
  but does not count payers.
- **Mechanism:** a rule tested on a new coin or a new threshold is the same payer. It adds a trial and no new chance.
- **Data:** `registry/rounds.csv` (held); `registry/lane_families.csv` (held).
- **Cheapest experiment:** tag each decided round by its payer (from its title and notes), count distinct payers, and
  check the count in the register's "Change the scale" lens.
- **Kill result:** distinct payers above 60% of decided rounds.
- **Value if true (assumed):** €0-50 a year, indirect (redirects the breadth sweep).
- **Cost:** 3-4 hours.

## The three to run first

1. **M1 (paper fills and the validity filter).** It is the only problem on the list that touches the money the
   December stake is meant to measure. It runs on data already in the repo, so the cost is hours, not weeks. If the
   paper net overstates the real one by a large share, every maker and passive card needs a rewrite before the stake
   reads its first result.
2. **M4 (the family reader).** It is cheap (3 hours), and every PREREG's probability uses the family prior. If the
   prior moves by 5-25 points on the reader's choice, the lab's written P values are not stable. The fix is to read
   the verdict token, and the check is hand-labelling 40 lanes.
3. **M6 (resolution sensitivity).** It is 1-2 hours. One forecast row decides whether the lab's calibration beats
   its reference. Writing the resolution rules before the next scoring removes a choice the lab makes after seeing
   the result.

After these: M3 (time to evidence), which sets how many ideas the lab can test a year.

## Limits and unverified points

- The token reader in `audit2.py` is my scratch version. It is not a repo fact, and it is not checked by hand.
- The forward-lane count (41 directories, 4 with FINDINGS) is my count from `ls`. The name match for forward lanes is
  a heuristic.
- The 273 unmatched PREREGs in M7 come from a name heuristic. Unverified.
- The hours in M8 are not in the repo. The git proxy is unverified.
- "Sharpe 8.5" (CLAUDE.md, lens "Change the scale") has no file cited here. Unverified.
- Value ranges are my assumptions, not measured.
- I did not open `experiments/*/journal/`. The per-order files for M1 were not located.
