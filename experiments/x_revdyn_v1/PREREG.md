# PREREG: x_revdyn_v1, a weekly switch to the decoded strategy that is currently working, tested forward

Freeze with `lab.prereg.freeze()` before running anything. After that this file is never edited.

- **Registry id:** R933
- **Owner (single writer):** Kiro, REVERSE-3 track (branch kiro/rev3-dyn, worktree /projects/sandbox/wt-reverse3)
- **Date registered (UTC):** 2026-12-24
- **Owner request (2026-12-23 evening, French; campaign/briefs/REVERSE3.md):** top traders do not stay good, "and that
  is exactly where we come in: with strategy changes, a dynamic approach". Build a strategy that, each week, detects
  which decoded strategy is in expansion, allocates to it and drops it when it stops working; test it against the
  best fixed strategy and the after-tax Livret A with frozen rules on data not used to build it. Not copy trading.
- **Track ids:** round R933; forecasts F990-F994 (resolve rows F995-F999 at the reads); methods M1344-M1348.
- **Registry row:** R933 is appended in the freeze commit as REGISTERED / PENDING with the planned trials below (a
  forward lane, as R877-R926); the reads record their results in FINDINGS and the resolve rows.

## Question
Does the frozen meta-policy picked by the rule below, switching weekly among R930's decoded rule library, BETA and
cash, earn more at 2x retail costs over 2026-10-01..2027-06-29 than both the best static expert (chosen on data before
2026-10-01) and cash, with Newey-West t >= 2 on each difference? Gate 0 (seen windows, decides nothing alone) runs
every variant and benchmark on pre, formation and evaluation; its key contrast is the trader-informed detector
against plain strategy momentum: does watching the cohort in expansion tell which regime we are in beyond what the
strategies' own returns say?

## What the lab already knows (read for this file; not redone)
- `docs/methods/adaptive_policy.md`: R233 regime switching NULL; R600 weekly best-pair choice NULL on the sealed
  quarter; DYN1 / M600; R810 timing gauges NULL0. Dynamic choice among strategies has not paid in this lab so far.
- R930 (`x_revtop_v1`, NULL): the GMX top 100 were mostly one-side holders; their rule-library types were CARRY-short
  holders 24, TSMOM 23, BETA 15, BREAKOUT 12; no clone REPRODUCIBLE after costs and tax. R931 (`x_revhl_v1`, NULL).
- Literature (design only, not re-read in full): Herbster and Warmuth (1998), "Tracking the best expert"
  (Fixed-Share and its regret bound); Gupta and Kelly (2019) and Ehsani and Linnainmaa (2022), factor and strategy
  momentum; Sharpe (1992) returns-based style analysis; Newey and West (1987, 1994).

## Data (sha256 pinned; the read refuses on a mismatch)
| input | sha256 |
|---|---|
| docs/provenance/rev3_gmx_20261224.json (every file of data/rev3_gmx_20261224, combined d5ed8ae2...) | 4a3fa48cde1e18746094be342a37e29b5043eef48af1487aa3a7f06ee3241dba |
| docs/provenance/binance_1m.json (BTC/ETH 1m zips behind market/state_hourly) | 66f271759783afc3df8aedce82dd181a401390f0c2e7b305763fea8c65a63bbf |
| docs/provenance/allvenue_funding.json (Binance hourly funding) | 8d9c23fc1c9485f7627dce7f62511581fb597b6c337a673c3910599a1fb773eb |
| lab/rev3data.py (grid, panel, top 1% ranking) | 50e92737c18a38828de5befd1026a0d333e1bf1c377b25e53b68f891936719af |
| scripts/rev3_data.py (the expert and market builds of the gate-0 inputs) | 8271e835dc86014421a78d5f7557e27ef650d408e3433824bad534cf148fa8fb |
| lab/revdyn.py (this lane's frozen meta-policies, selection, verdict, guards) | d8757a9d80e2313a2bf0f8491dd1cb49f70701b578f2eadae1b24c8b4b0c1e19 |
| lab/revtop_clone.py (R930, frozen: rules, clone_leg, costs) | 891e17162a3147ab6457e8c1d3a04be67d3ec43557c565f457eade6dcef7db0f |
| lab/revgmx.py (R930, frozen: indexer units) | dd1efa21ef3e49f0035714352b0efd1233fe6df52a4a98653b6f4c24ac6e5488 |
| scripts/rev3_fwd.py (forward fetch and one-shot read) | 46d77812e86cc84742a76d858caede075d055b603019d02b9d72cdb1dd1b7ef4 |
| scripts/rev3_power.py (power, dispersion only) | 75294ffd1145667066f87374651e10836cd0764943554a2983847b41ab1b8e58 |
| tests/test_revdyn.py (known-answer tests, synthetic forward window) | bd8ee075d4bdb342e2442dc68be543ad435a3c994dbfa8d93b53675e4828948a |
| experiments/x_revdyn_v1/power.json | 171ff3a51c452db209955cfa62344ba8cae5bb9eb8056c43dfeda777a771e0bc |

- **Gate-0 inputs** (held, `data/rev3_gmx_20261224`, read only with pyarrow filters): `experts/weekly_expert_returns.parquet`
  (165 grid weeks x 12 experts x cost 1x/2x/3x), `market/state_hourly.parquet`, `panel/weekly_accounts.parquet`,
  `cohorts/top1pct_membership.parquet`. The read checks each against `docs/provenance/rev3_gmx_20261224.json`.
- **Experts (12, none fitted to data):** R930's rules TSMOM_1d, TSMOM_7d, TSMOM_30d, MR_1h, MR_1d, CARRY, BASIS,
  BREAKOUT_20d, CASCADE_FADE (`lab/revtop_clone.py`), BETA_LONG, BETA_SHORT, on an equal-weight BTC + ETH book at
  1x notional per leg, decided at the bar close and filled one bar later (1-hour delay), 4.5 bp of notional per side
  x {1, 2, 3} on every position change (Hyperliquid tier 0), Binance funding (a long pays); and CASH at 1.13 bp a day.
  LISTING_SHORT is not built (no alt prices before 2024-08; REV3-DATA open point 3).
- **The learned climber policy** (R932 T4, trained on formation climbers at R932's read) enters only as a gate-0
  label variant in evaluation (+POLICY). It is not in the forward expert set: its model file does not exist at this
  freeze, so its hash cannot be pinned here.
- **Forward data (fetched by `scripts/rev3_fwd.py fetch` on or after 2027-06-30T01:00Z into
  `data/rev3_fwd_20270630/`, every response sha256-hashed in `fetch_log.jsonl`, at most 2 requests a second per host):**
  data.binance.vision monthly zips 2026-09 (the check month, before the cut) to 2027-06 for BTCUSDT and ETHUSDT: USD-M
  1h klines, spot 1h klines, USD-M fundingRate; GMX v2 Arbitrum indexer (Subsquid, the query of `scripts/rev3_data.py`)
  `periodAccountStats` for the 39 forward weeks and the window starting 2027-06-30T00:00Z (its start fields give the
  last week's end state). Fallback if the indexer is gone: raw Arbitrum logs, by a new script that must first
  reproduce the indexer's evaluation frames within 1% for 99% of accounts; its use is labelled in FINDINGS.
- **Check of the forward builder before the freeze:** `rev3_fwd.expert_weeks` on the held hourly state reproduces the
  held expert file on all 165 grid weeks (largest absolute difference 4.4e-16 at 1x, 2x and 3x; only differences were
  printed; `tests/test_revdyn.py`).

## Windows and the data cut
- **Gate-0 grid (REV3-DATA):** 165 weeks. Scored weeks for every variant: pre 26-60 (2024-01-30..2024-10-01, 35
  weeks; the first 26 weeks are the burn-in of TID26), formation 61-112 (52), evaluation 113-164 (52, to
  2026-09-30T00:00Z). Pooled gate-0 weeks: 26-164 (139). Seen windows: formation and evaluation were read by R930 as
  yearly aggregates of trader pnl; no expert return was summarized before this freeze (power.json holds dispersions
  only).
- **Forward window (T-FWD, decisive):** 2026-10-01..2027-06-29 (2026-10-01T00:00Z to 2027-06-30T00:00Z exclusive),
  39 weeks: 38 of 7 days from 2026-10-01 and a last week of 6 days (2027-06-24..2027-06-30).
- **Read date:** the forward fetch and read run only on or after 2027-06-30T01:00Z (`lab/revdyn.READ_FROM_S`), once.
- The day 2026-09-30 is in neither grid (as at gate 0); the forward state starts from the held hourly state (signals
  continue from 2023-06-01) and the held weekly panel (trailing ranking windows).
- **Bounds:** gate-0 reads keep rows before 2026-10-01 only; forward bars with open in [2026-10-01, 2027-06-30),
  funding settled up to 2027-06-30 00:00Z, frames whose windows start in the forward grid. No row after 2027-06-30.

## Meta-policies (6 variants, simplicity order; `lab/revdyn.py`)
A weight row W[t] (12 experts, sum 1) is decided from weeks < t only and held over week t.
1. **SM4**, 2. **SM13** (strategy momentum): 1/3 on each of the 3 experts with the largest trailing 4 (13) week sum of
   net returns at the run's cost level (ties by expert order).
3. **FS_Q**, 4. **FS_M** (Fixed-Share, Herbster and Warmuth 1998): losses (B - clip(g, -B, B)) / 2B with B = 0.10 per
   week; W[0] uniform; W[t+1] = (1 - alpha) v + alpha / 12, v proportional to W[t] exp(-eta loss_t). Rates from the
   theory bound for T = 52 weeks and m switches: alpha = m / (T - 1), eta = sqrt(8 ((m + 1) ln 12 + (T - 1) H(alpha))
   / T). FS_Q: m = 4 (alpha 0.0784, eta 2.017); FS_M: m = 13 (alpha 0.2549, eta 3.131). Nothing set from data.
5. **TID13**, 6. **TID26** (trader-informed detector): the cohort at t - 1 is the GMX trailing 13-week top 1%
   (`cohorts/top1pct_membership`; forward weeks: the same rule, `rev3data.top_sets`). Its weekly return is the
   equal-weight mean of clip(return on max capital, -1, 1) over its members with a finite value. W[t] = style weights
   (b >= 0, sum b = 1, ridge 1e-6 x mean diagonal of F'F; SLSQP from uniform) of that return series over weeks
   t-L..t-1 (L = 13, 26) on the experts' gross 1x weekly returns. Fewer than ceil(L / 2) valid cohort weeks: all CASH.
   No fills are needed, so it runs in every window.
- **Switching costs:** each week, c x 4.5 bp x sum over non-cash experts of |W[t] - W[t-1]| (no netting across
  experts, so moving weight from one expert to another pays both sides; conservative), on top of the experts' own
  costs; the first decision starts from all CASH. An undefined row (burn-in) holds CASH.
- **Benchmarks:** BEST_STATIC = the non-cash expert with the best net Sharpe at the run's cost over the gate-0 scored
  weeks before the window (formation: 26-60; evaluation: 26-112; forward: 26-164; pre: none, so pre reports EW and
  CASH only); EW = 1/12 on every expert (constant weights, no switching cost); CASH.

## Gate 0 (seen windows; decides nothing alone)
- Every variant and benchmark on pre, formation and evaluation at 1x, 2x and 3x: annualized net Sharpe (weekly x
  sqrt 52), simple %/yr, after-tax %/yr (x (1 - 0.314) when positive) against Livret A 1.70%/yr, against cash
  (1.13 bp/day) and the stake bar (1.52 bp/day), NW t (lag 4) of each difference with BEST_STATIC, EW and CASH,
  switching turnover per year, BTC beta (weekly net on BTC's weekly return).
- **Key contrast (label):** the best TID variant against the best SM variant, pooled weeks 26-164 at 2x: difference of
  weekly net, NW t.
- **+POLICY (label, evaluation only):** each variant with R932's learned climber policy added as a 13th expert (its
  evaluation weekly returns from R932's T4 run at the same costs).
- GMX fee sensitivity (label): costs at 6 bp per side (c = 1.333).
- Gate-0 command (a later step writes `scripts/run_x_revdyn.py` per this file and `lab/revdyn.py`, unedited):
  `cd /projects/sandbox/wt-reverse3 && OMP_NUM_THREADS=1 nice -n 10 .venv/bin/python scripts/run_x_revdyn.py gate0`.
  It calls `lab.prereg.verify` first, checks the table above, refuses if `results/.gate0_started` exists, and
  writes `results/gate0.json` with the keys `selected` (the variant) and `best_static_forward` (the expert) among its
  results; the forward read compares both with its own recomputation.

## Selection rule (frozen)
- One variant goes forward: the highest pooled net Sharpe at 2x costs over gate-0 weeks 26-164 (139 weeks); a tie
  within 1e-9 goes to the earlier variant in the order SM4, SM13, FS_Q, FS_M, TID13, TID26 (the simplest).
  `lab/revdyn.select_variant`. The forward read recomputes it from the held inputs (`revdyn.decide`); it must equal
  gate-0's printed choice, else the read stops before its verdict and reports the mismatch.
- BEST_STATIC for the forward: the non-cash expert with the best pooled net Sharpe at 2x over weeks 26-164.

## T-FWD (decisive, forward)
- **Series:** over the 39 forward weeks at 2x costs: META (the selected variant, its state carried from the gate-0
  history, switching costs charged from week 164's weights), BEST (BEST_STATIC's forward weekly net), CASH (1.13 bp a
  day x days).
- **Rule (`revdyn.tfwd_verdict`):** PASS iff mean(META - BEST) > 0 with Newey-West t (Bartlett, lag 4) >= 2.0 and
  mean(META - CASH) > 0 with NW t >= 2.0. REVERSAL (label) iff the t against BEST is <= -2.0. Otherwise NULL.
- **Labels:** META at 1x and 3x; every other variant forward at 2x; after-tax %/yr against Livret A; BTC beta.
- **Commands (refuse before 2027-06-30T01:00Z; the read also refuses a second run, marker
  `experiments/x_revdyn_v1/results/.fwd_read_started`):**
  `cd /projects/sandbox/wt-reverse3 && .venv/bin/python scripts/rev3_fwd.py fetch` (repeatable; exits 3 while a
  monthly zip is not yet published), then `.venv/bin/python scripts/rev3_fwd.py read` (preflight: every fetched
  file, the held files against their provenance, and the 2026-09 check month rebuilt from the new zips equal to the
  held hourly closes within 1e-9 and funding within 1e-12 on 99% of hours; a failed preflight exits 3 and writes
  nothing). It writes `results/forward.json` and prints the verdict.
- **Reserved series** (rows added to `research/discovery/radar/denylist.csv` in this freeze commit): GMX account
  frames and fills (all accounts), and Binance BTCUSDT and ETHUSDT price and funding, 2026-10-01..2027-06-30.

## Power (`scripts/rev3_power.py` -> `power.json`; dispersion only)
- sd of weekly differences at 2x on weeks 0-112: pairwise expert differences median 9.0% (quartiles 7.9-10.6%), EW
  minus an expert median 6.2% (5.4-7.3%), an expert minus cash median 7.0%.
- With 39 forward weeks, MDE80 (one-sided 2.5%) of the difference in annualized Sharpe is 3.3; in money it is about
  147%/yr against BEST (EW-like spread) and 168%/yr against CASH. T-FWD can pass only on a very large edge; a NULL
  is weak evidence and is reported so. It is kept decisive because the brief makes it the frozen forward test and
  because it is cheap; a NULL cannot rule out edges below an annual Sharpe of about 3.3, and for those it works as a
  monitor (`UNIT_RULES` section 4).

## Multiplicity
- **Decisive family:** T-FWD, one hypothesis with two parts (intersection-union, size at most about 2.3%).
- **Trials for the R933 row:** gate 0: 6 variants x 3 windows x 3 costs = 54; +POLICY 6 x 3 costs = 18; forward: 6
  variants x 3 costs = 18. Planned total 90 (benchmarks are not counted as hypotheses). Post hoc variants are added.
- **Program trials so far:** 9,789,146 (`registry.program_trials('registry/rounds.csv')`, 2026-12-24).

## Forecast (outside view, written before the freeze)
- **Family pass share** (`scripts/base_rates.py --family portfolio --power 0.2`): 0.10 (8 decided). The lab's dynamic
  lanes R233, R600 and R810 are NULL.
- **Prior pi = 0.03** for an edge as large as the MDE (annual Sharpe about 3 over the best static expert); power 0.8
  at it. P(PASS) = 0.03 x 0.8 + 0.97 x 0.01 = 0.034 (the two-part rule's size is below 2.3%). Under 10%: the test is
  still worth running because it is cheap, automatic and its forward window is untouched; it answers the owner's
  question with frozen rules.
- **Forecasts (registry/forecasts.csv, in the freeze commit):**
  - F990 R933-TFWD: T-FWD PASS. p = 0.03.
  - F991 R933-SEL: the selection rule picks a TID variant. p = 0.30.
  - F992 R933-G0-TIDvsSM: at gate 0 the best TID variant's pooled net Sharpe at 2x beats the best SM variant's. p = 0.45.
  - F993 R933-FWD-CASH: the selected meta-policy's forward mean at 2x is above cash (sign only). p = 0.40.
  - F994 R933-G0-EVAL: at gate 0 the selected variant beats evaluation's BEST_STATIC at 2x (mean difference > 0). p = 0.45.

## Evidence lineage and admission
- Canonical method ids: M1344 (Fixed-Share over a fixed rule library with theory-set rates), M1345 (strategy momentum
  among strategies), M1346 (trader-informed regime detector: returns-based style mix of the cohort in expansion),
  M1347 (frozen selection rule and forward weekly switching test with switching costs), M1348 (learned climber policy
  as an expert, gate-0 label). Parents: M600 (DYN1), R233, R600, R810; R930 (rule library), R932 (policy).
- `docs/GATES.md` sha256 e7dd02fa43747598959838677cb413578ce8f7cfee59704bd20e4fdfca15a926. Met: a frozen forward
  window with a dated one-shot read, costs at 1x/2x/3x with switching charged, an 80%-power calculation (showing low
  power), a dependent-null estimator (NW). Not met: leave-two-coins-out (two coins only). No across-family selection
  control: gate-0 contrasts stay exploratory. Not a money gate; no order, key or money.

## Stop rules
- One gate-0 run and one forward read. No new expert, variant, rate, lookback, cost rule, window or selection rule
  after this freeze; anything else is post hoc and labelled. If the forward data cannot be fetched, the lane reports
  DATA_GAP (never PASS). A NULL is recorded with the same care as a PASS.
