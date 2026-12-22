# Truth math: how many independent trials, how much in-sample effects shrink, how good our forecasts are (2026-12-22)

**Résumé pour le propriétaire.**
- **Essais effectifs.** Les 9,79 M d'essais bruts valent 187 à 248 000 essais indépendants (13 000 au centre). Pour
  un maximum, le compte utile est 4,8 à 13,5 fois plus grand (63 000-177 000) : la barre de Bonferroni d'un livre
  quotidien passe de t 5,73 à 4,8-5,0. Pour les grilles, la barre brute reste juste (placebo-max de R386).
- **Faux nuls candidats :** R411 (BTC), R600, R601, R288 (binance+lighter), R276 (168 h). R600, R601 et R800 ont déjà
  échoué sur des données neuves ; pour les autres, il ne reste que des données forward.
- **Rétrécissement :** sur 10 paires carry, l'effet relu vaut 0,18 fois l'effet in-sample (IC 95 % 0,05-0,30), pas
  la moitié. R509 : 1,8 pb/jour attendu après R510, P(pass) 0,08 à 90 j et 0,17 à 180 j ; sous la barre de mise
  (1,52) une fois le coût réel d'une mise compté.
- **Calibration :** Brier 0,176 sur 122 prévisions contre 0,241 pour le taux de base (27 % de mieux), bien calibré.

Code `scripts/truth_math.py` (17 tests in `tests/test_truth_math.py`), outputs `docs/reviews/truth_math_20261222/`;
`python scripts/truth_math.py --boot 2000` (seed 20261222, 3 min). Committed files only, no lane, no forward P&L of mine.

## 1. Effective number of trials (K_eff)
**What is counted.** `lab.registry.program_trials()` (`lab/registry.py:98-100`) sums `trials`: **9,786,570** here,
99.6% from five grid mines (R192 8.32M, R195 644k, R185 338k, R386 304k, R182 139k). `lab.inference.dsr`
(`lab/inference.py:41-51`) wants independent trials and defaults to all; `lord_plus` (`:176-199`) ignores correlation.

**Within rounds** (`within_rounds.csv`): 14 rounds commit every cell's daily series. Per round: participation ratio
PR = (Σλ)²/Σλ² of the cell correlations, and ONC clusters (Lopez de Prado: k-means on sqrt((1−ρ)/2), silhouette t).

| Round | Family | Series | Mean abs ρ | PR | ONC | PR / N |
|---|---|---|---|---|---|---|
| R565, R568, R600, R601 | carry | 3, 5, 6, 6 | 0.83, 0.42, 0.41, 0.39 | 1.3, 2.6, 2.5, 2.7 | 2 each | 0.42-0.51 |
| R525, R526, R602 | carry | 12, 14, 30 | 0.21, 0.65, 0.23 | 5.0, 1.9, 8.3 | 3, 2, 2 | 0.42, 0.14, 0.28 |
| R651, R289; R300, R349 | calendar; xsec, micro | 3, 40; 12, 57 | 0.04, 0.30; 0.39, 0.28 | 3.0, 4.8; 3.7, 7.3 | 2, 4; 2, 2 | 0.99, 0.12; 0.31, 0.13 |
| R229, R800, R290 | charts | 4, 8, 60 | 0.83, 0.66, 0.10 | 1.3, 1.7, 17.0 | 2, 4, 13 | 0.32, 0.21, 0.28 |

**Scaling:** PR = 0.81 N^0.60 (log residual sd 0.43, n 14), ONC = 1.35 N^0.27 (sd 0.47). Rounds without series are
extrapolated with a 90% prediction band: the five mines get PR 17,050 [1,304, 243,044], five orders of magnitude
beyond the largest measured round (60 series).

**Across rounds** (`across_rounds.csv`): d = the PR of all cells of a family's rounds together over the sum of their
PRs. Carry 0.49 (7 rounds, 76 series; the rounds re-test the same pairs, mean |ρ| between rounds 0.14), calendar
0.71, charts 0.87; the other 12 families use the median, 0.71. `lane_families.csv` has 15 families with trials, the floor.

**Program K_eff** (`families_keff.csv`): central Σ_f d_f ΣPR; low d_min x the PR/ONC lower bands; high the upper, d = 1.

| | Low | Central (PR) | Central (ONC) | High | Raw |
|---|---|---|---|---|---|
| K | 187 | 13,150 | 664 | 248,213 | 9,786,570 |
| Bonferroni t (one-sided 5%; Holm's first step) | 3.46 | 4.48 | 3.79 | 5.07 | 5.73 |
| t a 2,078-day book needs for DSR 0.95 | 4.39 | 5.58 | 4.79 | 6.24 | 6.96 |

**Max-statistic check** (`maxstat.csv`): a null of the max t gives the count that makes Bonferroni exact, ln 0.95/ln Φ(q95).

| Null | Tests | Null q95 | iid-normal q95 | K / tests | K / PR |
|---|---|---|---|---|---|
| R288 reality check, 6 carry books | 6 | 2.00 | 2.39 | 0.37 | no series |
| R289 OPEN block | 24 | 2.66 | 2.86 | 0.55 | 4.8 (PR 2.75) |
| R349 minute flow | 57 | 3.28 | 3.12 | 1.73 | 13.5 |
| R386 atlas_tape placebo, 300 replicas | 398,896 | 5.25 | 5.15 | 1.67 (median 0.56) | no series |
| R276 / R282 factor reports, max abs t | 18 / 27 | 4.94 / 5.49 | 2.98 / 3.11 | 3,648 / 47,265 | |

- **The PR counts redundant variance, not the count a maximum needs:** it understates that 4.8-13.5x. Scaled, the
  central is **K ≈ 63,000-177,000** (Bonferroni t 4.80-5.00; DSR t 5.94-6.17 at 2,078 days).
- **R386, the one mine with a null maximum, gets no relief:** rare-trading cells are nearly independent, and t's on
  few clusters have heavy tails. R276/R282 overlap horizons, so their t's must be read against their own RC null.
- **What it changes:** the raw count is too strict for daily HAC-t books by about 0.7-0.9 in t; for grid cells it
  is about right.

**Best historical results** (`best_results.csv`, 30 rows). DSR is the lab's formula with null variance 1/T; it
reproduces R800's 0.16.
- **Pass at every K:** R288 gate+lighter (t 7.62), R437 best (8.73), R438 (9.63, 8.50), R439 (8.71), the framework
  book (10.2), R282's IC (10.1; its book has NW t 0.68). **Only at the low K (187):** R190 discovery (3.80), R391
  (3.90), R437 R390 A (3.48), R483 R279 A/B (4.45, 3.74), R800 timing (4.30), R269 (3.81). **Fail everywhere:** R191
  (2.07), R190 validation (2.82), book B's holdout (2.70), R553 (0.83), R510's net_book (2.96 over 30 days).
- **Set-level claims** (`set_level.csv`). R185's replication (47.6% vs 9.1%, 2,673 CGE) has iid z 69 and R195's has
  z 449. They fail at the raw count only if the replication events have a design effect above 146 and 6,143.

**Candidate false nulls: fail at raw K, pass at the central (13,150)**, then checked at the corrected 63k-177k.

| Result | Still passes at 63k-177k | Unseen data left |
|---|---|---|
| R411 BTC DVOL−RV30, NW t 5.50 (4.56 Hansen-Hodrick) | t 5.50 yes, 4.56 no | Forward only. Each day needs 30 more days of RV |
| R600 lead cell, history, t 5.05 | yes (DSR 0.70-0.78 no) | None: sealed quarter read (−7.0% excess, t −1.25) |
| R601 A lead, history, DSR 0.93 → 1.00 | yes | None: sealed quarter read (−2.1% excess). Forward from 12-01 |
| R288 binance+lighter, DSR 0.89 → 0.99 | yes | R391 read the long tail: PASS, +2.48%/yr. Forward only |
| R276 bn_fund_3d 168h (DSR 0.80 → 0.99), 72h t 4.94 | 168h yes; 72h at 63k only | Forward only. Its RC null (4.94) already decides |
| R800 P net 2x, DSR 0.70 → 0.97 | t yes, DSR 0.90-0.94 no | None: W3 read (alpha t −2.50); the timing part stays 0.64 |
| R510 look-1 fund_book, t 4.54 over 30 days | no | Yes: R509's journal continues to its 90/180-day looks |

R600, R601 and R800 already had their one look at unseen data, and it was negative; R288's long tail passed at a
third of its in-sample size. Lower multiplicity revives none of them.

## 2. Empirical shrinkage
**Pairs** (`shrink_pairs.csv`). 19 in-sample claims and their first read on data the claim had not used, from
committed FINDINGS, PREREG and december_reads lines. Each SE is backed out of the quoted t.
- **Carry:** R190→R191 5.9 → 1.2 %/yr; R275 C14→R286 10.05 → 2.86; R288 rehearsal→R391 7.31 → 2.48; R275
  GLT→R392 14.87 → 0.73; R525→R535 7.47 → 0.82; R600 and R601 leads → sealed quarter (excess) 12.97 → −6.96 and
  23.28 → −2.08; R508→R510 look 1 6.65 → 3.97 bp/day; R520 and R524 in R527's look 1 (fund) 1.24 → 0.50, 1.43 → −0.01.
- **Pattern:** R265 C01 3.24 → −3.45 %/event; R300 C17 and M319 on 2020 36.6 → 86.2 and 64.6 → 56.5 bp/day; R800
  W1→W3 alpha 7.38 → −5.28; R290 j* 6.39 → −2.13; four batch-1 rows with in-sample t < 2.
- **Not yet usable:** R553→R555, R521 and R523 have no published read with numbers.

**Model.** forward_i ~ N(β·IS_i, se_i² + τ²·IS_i²), by maximum likelihood. τ is a share of the in-sample effect, so
pairs in %/yr, bp/day and bp/event share one fit. Intervals come from a 2,000-draw pair bootstrap.
The errors-in-variables version (true IS t θ_i ~ N(μ, ω²), reported N(θ_i, 1), read N(βθ_i, v_i + τ²)) gives the
decay of the true effect; with μ ≈ 6.3 and ω ≈ 2.0 for carry, the reported t is reliable and the two βs agree.

| Set | n | β (reported IS) | 95% CI | τ | Median ratio | EIV β (true effect) |
|---|---|---|---|---|---|---|
| Carry/structural, IS t ≥ 2 | 10 | **0.18** | 0.05 to 0.30 | 0.12 | 0.16 | 0.16 [0.05, 0.29] |
| Carry without R510 | 9 | 0.16 | 0.05 to 0.28 | 0.10 | 0.11 | 0.14 |
| Carry without the long-tail reads (capacity) | 8 | 0.21 | 0.02 to 0.32 | 0.04 | 0.16 | 0.21 |
| Pattern, IS t ≥ 2 | 5 | 0.21 | −0.64 to 1.28 | 0.93 | −0.33 | 0.15 |
| All claims, IS t ≥ 2 | 15 | 0.15 | −0.06 to 0.31 | 0.21 | 0.11 | 0.14 |
| lane_scan best cell per lane, discovery → validation/holdout | 8 | 0.54 | −0.00 to 1.18 | 0.46 | 1.02 | 0.52 |

lane_scan cells are all pattern, read inside the lab's seen years (book B's re-reads count once). Atlas CGE (R185,
12,984 gross cells): validation mean over discovery mean 0.47, not fitted.

**Reading.** Carry claims keep about a fifth of their in-sample size on new data: halving overstates them about
2.7x. Pattern claims mostly go to zero or below; their β cannot be told from zero. Part of the carry loss is regime
(R600, R601 and R535 read the low-funding autumn of 2026), part capacity (R391 filled 5.3 of 20 slots); dropping the
capacity reads moves β only to 0.21.

**R509 and R510** (`r509_r510.csv`; `lab.power`, sd 18 bp/day, crit 2.5). "Given R510" conditions on the 30 days
already booked in R509's journal (+119 bp), as `pending_power` did; this reproduces its 0.74 and 0.22.

| Expected effect, bp/day | R509 90-day look, given R510 | 180-day look, given R510 | Over cash (1.13) | Over the stake bar (1.52) |
|---|---|---|---|---|
| In-sample 6.65 | 0.74 | 0.99 | +5.52 | +5.13 |
| Halved 3.33 | 0.22 | 0.53 | +2.20 | +1.81 |
| β 0.18: 1.23 [0.36, 2.01] | 0.05 [0.02, 0.09] | 0.09 [0.03, 0.20] | +0.10 | −0.29 |
| Posterior: carry β without R510, then R510's look 1 (3.97 ± 1.34): 1.81 ± 0.68 | 0.08 | 0.17 | +0.68 | +0.29 |

R510 is decided (PASS): its fund_book t 4.54 is real evidence of carry, but the size that carries forward is about
1.8 bp/day, not 4. The carry audit puts a real stake 0.3-0.6 bp/day below the book (`carry_audit_20261222.md`),
leaving about 1.2-1.5: on expectation the early small stake clears cash but not the 1.52 bar.

## 3. Calibration
The lab scorer's own matching (`scripts/score_forecasts.py`, with renames and voids; `calibration.csv`):
- **Score:** 122 scored (166 written, 11 void). Brier **0.176** vs 0.237 in-sample base rate, 0.241 leave-one-out,
  0.250 always 0.5: 27% skill over leave-one-out. Murphy: reliability 0.005, resolution 0.063, uncertainty 0.237.
- **Hit rate against mean p, by bin:** < 0.1: 4% at 0.05; 0.1-0.2: 28% at 0.13 (too low); 0.2-0.3: 23% at 0.24;
  0.3-0.5: 30% at 0.37; 0.5-0.7: 63% at 0.57; ≥ 0.7: 78% at 0.78.
- **Against self-review 5:** its 0.153 was on 14 resolved and worse than its base rate; on 122 the ledger beats it.

## 4. Proposed amendments for the owner (I did not edit `lab/registry.py`, `docs/GATES.md` or `AGENTS.md`)
1. **Report a Bonferroni-equivalent count next to raw program trials** (raw stays the conservative bound): a daily
   book's HAC t at t 4.8-5.0 (K 63k-177k; DSR t about 6 at 2,000 days), a grid cell at its own placebo maximum.
2. **Every grid commits its null maximum** (placebo or reality check, as R386 did) and a series per cell where
   feasible: the mines hold 99.6% of trials and commit no series.
3. **Plan carry power at β = 0.18** (0.30 optimistic) instead of halving: a forward lane needs about (1/0.18)² ≈ 31
   times the days its in-sample t implies, so most carry forward lanes are monitors.
4. **No forward lane on a pattern claim before a reserved-sample read.**
5. **R509/R510: no early stake on expectation.** Keep paper to R509's 180-day look (P(pass) 0.17 at the posterior).
6. **Refit β at every read:** append one row (IS, IS t, read, read t) to `shrink_pairs.csv`.

## Not checked
- **The mine extrapolation:** PR and ONC come from 14 rounds of at most 60 daily series, extrapolated five orders of
  magnitude; only R386 has a null maximum; the 4.8-13.5x factor rests on two rounds. My ONC is a numpy port
  (k-means++ with silhouette), not cross-checked against sklearn (not installed).
- **Inputs.** T is assumed for R438, R483, R553 and R269 (DSR barely moves with T at a given t). Pair SEs come from
  quoted t's. R520 and R524 compare a forward fund_book with in-sample net books. R527's numbers are on
  `origin/claude/yo-9a1k5w`. I did not separate regime from decay.
