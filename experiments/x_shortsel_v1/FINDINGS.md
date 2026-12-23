# FINDINGS: x_shortsel_v1 (R877), does R275's carry book earn more on coins whose only EU-regulated short is Kraken's perp (H-SCARCE, M1260)?

PREREG `0d8e4c28` frozen in 89d50898b after the power step and before any statistic linking D, |D| or a book's P&L to
`only_k`. Seen data only (every row before 2026-10-01, filtered at read time in pyarrow). Run once:
`scripts/run_x_shortsel.py run` -> `results/summary.json`, `daily.csv`, `coin_month.csv`. Post hoc (labelled):
`scripts/x_shortsel_posthoc.py` -> `results/posthoc.json`. Power: `power.json`. Known-answer tests:
`tests/test_x_shortsel.py` (6).

## Verdict
- **Registry row R877: RUNNING / PENDING.** The decisive test T2 is forward (2026-10-01..2027-06-29, read on or after
  2027-06-30T01:00Z). The numbers below are gate 0 and decide nothing alone.
- **T1, money at gate 0: FAIL0.** At 14 bp per leg, the `only_k` book (25 coins at the January 2026 status, K 5) earns
  **+1.09 bp/day** of capital more than the all-coins book (106 coins, K 19), SE 1.76, t 0.62. In 2026-07..09 the
  difference is **+0.18 (t 0.15)**. The rule was: > 0 with t >= 2 and an `only_k` net > 0.
- **M1260's own falsifier (MENDELEEV2) is not triggered at gate 0.** The `only_k` book beats `not_only_k` by +3.37
  (t 1.65), and the selector-form |D| gap has t 4.68. But that |D| cell is circular (R895's P4 was known), and the
  difference to the book that already holds those coins (the all book) is what matters for money.
- **T3a, mechanism (scarcity beyond thinness): NULL.** The `only_k` gap in coin-month |mean D| is +8.93 bp/day
  (t 4.68) without controls. With the month's log Kraken and HL USD volume it falls to **+3.17 (t 1.54)**, while
  log Kraken volume carries -2.26 bp/day per log point (t -4.20). Most of the gap is thinness.
- **T3b, incremental value: NULL.** Next-month carry in the rule's direction on the rule's own signal plus `only_k`:
  `only_k` **+1.53 (t 1.13)**; the rule's signal (|trailing 14-day D|) +0.20 per bp/day (t 4.25).
- **T3c, decay: fitted.** The monthly |mean D| gap went from 15.7 bp/day (January) to 7.2 (September); half-life
  **7.8 months** (lambda 0.089 per month, SE 0.041, lambda/SE 2.16). By quarter, the book difference was -2.69, +5.12
  and +0.18 bp/day (t -0.68, +1.65, +0.15).
- **Plain answer:** restricting the carry to the coins where Kraken is the only regulated short did not earn more
  in a way we can tell from luck (+1.09 bp/day, t 0.62), and in the last three seen months the advantage was +0.18
  bp/day, about zero. These coins are where the carry's money is, but R275's rule already finds them.

## T1: books at gate 0 (bp/day of book capital, week-clustered t in brackets; 273 days 2025-12-31..2026-09-29)
| book | coins | K | 1x (7 bp) | 2x (14 bp) | 3x (21 bp) | 2026 only, 2x | 2026-07..09, 2x |
|---|---|---|---|---|---|---|---|
| all | 106 | 19 | 6.39 (6.76) | 5.94 (6.24) | 5.49 (5.72) | 5.96 (6.25) | 3.69 (3.76) |
| `only_k` (January status) | 25 | 5 | 7.52 (3.75) | 7.03 (3.47) | 6.54 (3.19) | 6.85 (3.37) | 3.87 (2.47) |
| `not_only_k` | 81 | 15 | 4.04 (8.34) | 3.66 (7.41) | 3.28 (6.47) | 3.74 (7.71) | 3.66 (4.17) |

| difference, 14 bp unless stated | whole | 2026 only | 2026-07..09 |
|---|---|---|---|
| `only_k` minus all (**gate 0**) | **+1.09 (0.62)** | +0.89 (0.50) | **+0.18 (0.15)** |
| `only_k` minus all at 7 / 21 bp | +1.13 (0.64) / +1.04 (0.59) | | |
| `only_k` minus `not_only_k` (M1260's rule) | +3.37 (1.65) | +3.10 (1.52) | +0.22 (0.16) |
| `only_k` minus volume-matched (label, M1276) | +2.52 (1.16) | +2.18 (1.01) | +0.22 (0.11) |
| `only_k` at 21 bp minus all at 14 bp (label, M1276) | +0.59 (0.33) | +0.42 (0.23) | -0.36 (-0.30) |

- Every book filled all its slots on every day (held share 1.00), so the net per deployed capital-day equals the
  net per capital-day (5.94 / 7.03 / 3.66 at 14 bp).
- The forward universe on seen data (11 coins at the September status, K 2; look-ahead, its membership is September's):
  10.25 / 9.71 / 9.17 bp/day at 1x / 2x / 3x (t 2.75 / 2.58 / 2.41).
- The volume match is imperfect: matched coins average log Kraken volume 11.16 against 10.45 for `only_k` (about
  twice the volume). The thinnest `only_k` coins have no equally thin control.
- Hurdles: cash 1.13 bp/day, the stake bar 1.52. Every book clears both at 3x costs in sample. That is R508's known
  in-sample level, not the selector's increment.

## T3: coin-month labels (961 coin-months, 107 coins, 2026-01..09; month FE, coin-clustered CR1)
| cell | `only_k` b | SE | t | n / clusters |
|---|---|---|---|---|
| \|mean D\| ~ only_k (selector form, circular) | +8.93 | 1.91 | +4.68 | 961 / 107 |
| \|mean D\| ~ only_k + log Kraken vol + log HL vol (mechanism) | **+3.17** | 2.06 | **+1.54** | 935 / 105 |
| robustness: mean daily \|D\|, no controls / volume controls | +19.83 / +8.88 | 4.07 / 3.98 | +4.88 / +2.23 | |
| T3b: carry on s14 + only_k (winsorized D) | **+1.53** | 1.35 | **+1.13** | 959 / 107 |
| T3b robustness: raw D | +1.23 | 1.74 | +0.71 | |

- In the mechanism cell, log Kraken volume is -2.26 (t -4.20) and log HL volume +0.51 (t 1.18).
- The robustness cell on mean daily |D| keeps t 2.23 with the volume controls. Daily |D| includes the day-to-day
  swings of funding, which are wider on `only_k` coins; the carry book earns the persistent part (the monthly mean),
  where the controlled gap is not significant. This cell is reported and does not decide.
- Monthly |mean D| gap, `only_k` minus others (bp/day): 15.7, 9.2, 11.3, 5.2, 5.6, 7.9, 9.1, 8.1, 7.2 (January to
  September).

## Post hoc (labelled; `results/posthoc.json`)
- R275's all-coins book attributed to coins (the attribution sums to the book's net exactly): the 25 `only_k` coins
  are 24% of the universe, 44% of the book's pair-days and **59% of its net** at 14 bp (Q1 68%, Q2 60%, Q3 32%).
  Seven of the ten coins that earned most are `only_k` (NEIRO, BOME, BRETT, MELANIA, BIO, CFX, TRB); the others are
  KAITO, GOAT and ZK.
- So the rule already concentrates on these coins when their gap pays, and drops them when it closes. A universe
  restriction adds concentration (K 5 instead of 19), not information.

## Data and checks
- Funding: `panel_funding_hourly`, Kraken and Hyperliquid (main dex), guard pass, rows < 2026-10-01 filtered in pyarrow;
  every settlement hourly. Kraken starts 2025-12-17 09:00; no earlier Kraken funding is held, so the seen window has
  no out-of-time part (the circularity trap): T1 and T3 are in sample, and T2/T2b are the out-of-time tests.
- Prices and volumes: the pool's daily bars. They equal KRAKENIMPACT's separate fetch of each venue's own 1d candles
  on every coin-day of 2026-01..09 (Kraken 106 coins, 28,690 coin-days; Hyperliquid 105, 28,341; close and volume
  identical). R862's `vol_usd` is the same bars (correlation 1.0), so it is not an independent source. No independent
  provider was checked.
- Parity with R508: R508's table (111 coins, K 20) rebuilt from the pool earns 6.15 bp/day at 1x over the 273 common
  days against R508's committed 7.19 (daily correlation 0.88). R508 used a separate Kraken fetch (kraken_hist) and
  started on 2025-12-08, so it held different pairs in the first weeks. All comparisons here use one data set and one
  code path for every universe.
- Not measured: Kraken's real costs on thin coins (R510 measured 18 bp per Kraken leg-side, against the 7-21 bp per leg
  charged here; the cost-asymmetry cell is the only proxy); funding of delisted Kraken contracts (survivorship of
  R508's table); Kraken margin for CAKE, MELANIA, MNT and W in 2026-08..09 (R895's second-source caveat).

## T2 (decisive, forward) and the data it needs
- **Rule (frozen):** `only_k` at the September 2026 status (11 coins: BOME, BRETT, CAKE, CATI, CFX, CHILLGUY, MELANIA,
  NEIRO, RSR, SUPER, W; K 2) minus all (106, K 19), R275's rule unchanged, decisions 2026-10-01..2027-06-29, 14 bp per
  leg. PASS if the difference > 0 with week-clustered t >= 2 and the `only_k` net > 0. T2b: coin-month |mean D| on the
  frozen dummy, 2026-10..2027-06, SUPPORTED if b > 0 with t >= 2.
- **Power:** MDE80 4.6 (uniform 11-coin sets) to 6.0 bp/day (thin sets). T2 can only confirm a strong selector, one
  that earns about twice the all book; at 2 bp/day it is a monitor (power 0.15-0.23). Gate 0 shows no such effect.
- **Read:** `scripts/run_x_shortsel.py forward --root <root>`, on or after 2027-06-30T01:00Z, once. It verifies the
  PREREG and splices the pool's seen rows (2026-08-15..09-30, for the 14-day lookback and the 30-day guard) to the
  root's rows from 2026-10-01. The known-answer test runs it end to end on a synthetic root.
- **Does the forward machinery keep the data? Yes, with one durability gap.** R509 (`scripts/forward_xfund_eea.py`,
  `lab.carrylane`) refreshes Kraken and Hyperliquid daily closes and hourly funding for every coin of R508's
  111-coin table, from `warm` 2026-10-01, into `data/xfund_eea_fwd/{kraken,hyperliquid}/{prices,funding}/`. That
  layout is the one `forward --layout carrylane` reads. But the root lives only in the GitHub Actions cache
  (`.github/workflows/claude-carry-paper.yml` restores and saves it on each run). Nothing commits it, and R509's
  journals keep book days and tickets, not per-coin funding. No new recorder was added.
- **For the orchestrator (not a blocker today):** (1) keep R509's tick running through 2027-06-30, since its last
  look is about 2027-05-18 and an unused cache is evicted after 7 days; (2) at the read, restore that cache in an
  Actions job and run `forward`; or (3) between 2027-06-30 and 2027-09-30, rebuild the same layout from the public
  APIs with `lab.carrylane` (Kraken's funding history serves one year). After 2027-09-30 the October 2026 Kraken
  funding is gone from the API.

## T4 (out-of-time label, designed in the PREREG, not run)
The orchestrator's correction (R569 reserves Kraken rows from 2026-10-01 only) allows bounded Kraken requests before
2026-10-01. The design is frozen: rebuild Kraken hourly funding as a + b x (mark/index - 1) from charts v1 1h mark and
spot candles, calibrated on 2025-12-17..2026-09-30 (INDEXGAP's data) and used only if the coin-day R2 >= 0.8; then run
T3a's two forms on 2025-06..12, with `only_k` rebuilt from listing dates. It was not run, to keep the gate-0 and
forward deliverables inside the unit's time. It is the only test that can break the circularity before 2027.

## Costs, hurdles, trials
- Costs at 1x / 2x / 3x are in every T1 cell. The cost-asymmetry cell (`only_k` at 21 bp against all at 14) leaves
  +0.59 bp/day (t 0.33), and -0.36 in 2026-07..09.
- Trials: 74 frozen (T1 27 + 18 + 15 labels; T2 1 + 4; T2b 1; T3 8), plus 1 post hoc (the attribution).
  `registry.program_trials()` was 9,787,168 before this row. Nothing passed. At this trial count, the +3.37 (t 1.65)
  against `not_only_k` is not evidence.
- Forecasts: F380 (T2, p 0.10), F381 (T1 PASS0, p 0.35; resolved 0 by F383), F382 (T3a mechanism, p 0.30; resolved 0
  by F384), F385 (T2b, p 0.30). F380 and F385 resolve at the read.

## What it implies
- **For CARRY_KHL:** keep R275's rule on all coins. A coin selector by regulated-short scarcity adds about 1 bp/day
  in sample (t 0.62), about 0 in the last three months, and concentrates the book on Kraken's thinnest and most
  expensive books.
- **For the mechanism:** the larger |D| on `only_k` coins is mostly a thin-book effect, as THINMM (R865) and INDEXGAP
  (R894) read it. Regulated-short scarcity adds +3.17 bp/day of |D| beyond volume, not significant (t 1.54).
- **For the edge's life:** the `only_k` |D| gap halves in about 7.8 months, and those coins' share of the book's net
  fell from 68% (Q1) to 32% (Q3). This agrees with SEGMENT's 6.1-month half-life of the carry's net (R883): the
  isolated thin coins that paid most are converging first.

## Checks run (on f91e04475)
- `tests.test_x_shortsel` 6 KATs OK (also `tests.test_x_shortcon`, `tests.test_doc_indexes`).
- Guards clean: `frozen_inputs_check`, `append_only_check`, `precommit_guard`, `catalog --check`, `carte --check`;
  `edge_table.py --check` matches after the rebuild.
- `lab integrity`: 1 error, the baseline SIDECAR_INVALID of `experiments/parting_v1` (another session's).
- Fast suite: 5,316 run, 1 failure (`tests.test_rule_check` 151 != 149, stale count present at BASE) and 2 errors
  (no `openssl`: `test_m090_capture`, `test_record_m090_content`), the known baseline.

## Note added by the orchestrator (2026-12-23): part of T2's forward window was seen by the lab before the freeze
The other session's R510 (`experiments/xfund_eea_fast/FINDINGS.md`) ran look 1 on 2026-12-19. It read R509's journal
for 2026-11-20..2026-12-19, the all-coin R275 book: a net of 3.97 bp/day of two-leg capital at 1x with measured costs.
This lane froze afterwards (2026-12-23). So the all-coin side of T2's comparison was partly seen by the lab for about
30 days of the forward window (2026-10-01..2027-06-29). The `only_k` split was not. At the read, report T2 on the
frozen window and, as a label, on 2026-12-20..2027-06-29.
