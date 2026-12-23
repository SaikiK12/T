# Dynamic rules against the static carry rule: R630 gate-0 screen, NULL0 for all four (2026-12-23)

## Résumé (français)
- **La question du propriétaire :** une règle « dynamique » (qui apprend en continu) bat-elle la règle statique du
  carry (R275 : moyenne sur 14 jours, entrée à 5 %/an, sortie à 2,5 %/an) une fois les frais payés ?
- **Quatre méthodes adaptatives choisies par les deux atlas**, avec les réglages par défaut de la littérature (aucun
  réglage sur nos données) : détection bayésienne de ruptures en ligne (Adams-MacKay, M1200), intervalles conformes
  adaptatifs (Gibbs-Candès, M1204), échantillonnage de Thompson non stationnaire chaque lundi (M1208), sélection lente
  sur 60 jours (Koijen-Moskowitz-Pedersen-Vrugt, M1239).
- **Résultat (frais 2x, dix paires de venues, 2021-2026, données déjà vues) : aucune ne passe.** Trois perdent nettement
  contre la règle statique (−0,73 à −0,97 pb/jour, t de −4 à −6). La sélection lente gagne +0,15 pb/jour (t 1,22, il
  faut 2,0) en divisant les allers-retours par trois ; son gain n'apparaît qu'à frais 3x et il s'inverse sur Kraken.
- **Pourquoi :** le carry perd son argent à l'entrée et en allers-retours (EDGESURVIVAL). Les méthodes qui « réagissent »
  (ruptures, intervalles) sortent plus souvent et paient plus de frais. Thompson explore au hasard alors que tous les
  écarts de funding sont visibles chaque jour : l'exploration ne rapporte rien et coûte −0,30 pb/jour.
- **La règle de R565 (seuils calculés) se réplique** sur une autre source de données et le moteur corrigé : +0,26 pb/jour
  (t 2,42), contre +0,23 publié.
- **Phase 2 non lancée :** aucun échantillon réservé n'a été lu. Prévisions F422-F425 (0,10 / 0,06 / 0,05 / 0,15) :
  toutes résolues 0.

## 1. Design (frozen before any statistic: `experiments/x_dynscreen_v1/PREREG.md`, commit 6c82a6360)
- Same books and data as R565 and R600: R565's 203 coins and its ten deciding venue pairs (G10: Deribit with Binance,
  Gate, Hyperliquid, KuCoin, and the six pairs among those four), `data/allvenue_funding` rows before 2026-10-01, engine
  `lab/xfund_v3.py` (dead-leg fix), 20 slots, 7/14/21 bp per leg per side. Kraken's four pairs are reported only.
- Gate 0 per candidate: (candidate − R275) at 2x > 0 with a month-clustered t >= 2.0, and the candidate's own 2x net
  above the 3-month bill (`lab.tbill.daily_from_discount`, 0.96 bp/day over these days).
- Hyperparameters: BOCPD hazard 1/30; ACI gamma 0.005 (0.05 secondary); Thompson discount 0.95 a week
  (Garivier-Moulines at one break per 25 weeks); 60-day window (90 secondary). Hurdle 4 bp/day = a 56 bp round trip at
  2x over 14 days (R600's convention).
- Power before the freeze, from R565's published daily nets: MDE 0.30 bp/day for a book that overlaps R275 like R565's
  band, about 1.0 for an unrelated book.

## 2. Results (G10, 66 months; `experiments/x_dynscreen_v1/FINDINGS.md`)
| Rule | − R275 at 1x | at 2x | at 3x | own net 2x | legs a pair-day | mean hold | gate 0 |
|---|---:|---:|---:|---:|---:|---:|---|
| R275 static control | | | | 1.38 | 2.14 | 32 d | |
| C1 BOCPD exit / re-entry | −0.61 | **−0.97 (t −6.33)** | −1.34 | 0.41 | 4.20 | 13 d | NULL0 |
| C2 adaptive conformal hold | −0.71 | **−0.73 (t −5.36)** | −0.76 | 0.65 | 2.28 | 12 d | NULL0 |
| C3 discounted Thompson, weekly | −1.17 | **−0.88 (t −4.02)** | −0.59 | 0.50 | 0.50 | 34 d | NULL0 |
| C4 slow selection, 60 d | −0.11 | **+0.15 (t 1.22)** | +0.40 (t 3.21) | 1.53 | 0.68 | 103 d | NULL0 |
| C4b 90 d (secondary) | −0.32 | −0.04 | +0.25 | 1.35 | 0.52 | 136 d | |
| C3CTL weekly 14-d mean (R600-style) | −0.67 | −0.58 (t −3.30) | −0.49 | 0.80 | 1.63 | 17 d | |
| R565 band rule on v3 | +0.10 | +0.26 (t 2.42) | +0.42 | 1.64 | 1.23 | 48 d | |

bp of capital a day. Kraken pairs (7 months, reported): band +1.56 (t 4.29), C2 +0.53 (t 0.76), C4 −2.83 (t −4.49).

## 3. What each result says
- **Change detection (C1) is the wrong tool for this payer.** A Gaussian model of known sd sees a new run in almost every
  spike of a heavy-tailed gap. Each declared run whose shrunk mean is under the hurdle closes a pair: turnover doubles,
  the mean hold falls from 32 to 13 days, and the loss holds in every year and on every pair. A Student-t
  (unknown-variance) BOCPD is the untested variant; given EDGESURVIVAL's falling hazard, its prior is low too.
- **Coverage is not profit (C2).** ACI's realized miscoverage was 0.095-0.102 against 0.10 on every G10 pair: the
  guarantee works. But a 90% lower bound of a week's payment is far below zero for most of R275's pairs (median quantile
  21-77 bp over 7 days), so the rule holds 7 pairs instead of 17. A calibrated interval answers a question the book does
  not need answered.
- **Exploration is worthless under full information (C3).** Every funding gap is public every day; the bandit's reason
  to explore (unseen arms) does not exist. Sampling cost −0.30 bp/day (t −2.81) against the same weekly book run on the
  plain mean. Weekly decisions themselves cost −0.58 against R275's daily rule, which is R600's NULL seen from another
  side.
- **Slow selection (C4) is a cost lever, not a signal.** It cuts turnover by 68%, as KMPV report for carry1-12, and its
  gain grows with cost (−0.11, +0.15, +0.40). On Kraken, where gaps are wide and short-lived, it loses 2.83 bp/day. At
  the Kraken-Hyperliquid book's measured costs (18 and 7.6 bp a side) this is not a rule to switch to.
- **What survives is what R565 already found:** stop paying to leave on slow pairs, read fast on fast pairs. Both are
  static choices of speed and threshold per venue type. None of the four online learners adds to them.

## 4. Forecasts against outcomes
| Id | Candidate | P(PASS0) | Outcome |
|---|---|---:|---|
| F422 / F426 | C1 BOCPD | 0.10 | 0 (t −6.33) |
| F423 / F427 | C2 conformal | 0.06 | 0 (t −5.36) |
| F424 / F428 | C3 Thompson | 0.05 | 0 (t −4.02) |
| F425 / F429 | C4 slow 60 d | 0.15 | 0 (t 1.22) |

Brier score 0.0097 over the four. The miss in kind: three candidates were not near-misses but clear harms (HARM0 noted,
t <= −4), worse than the forecasts' reasoning implied.

## 5. Checks and limits
- Tests (`tests/test_x_dynscreen.py`, 15): BOCPD against the atlas recursion and a known break, ACI coverage on an iid
  series, Thompson tracking a switched best arm under bandit feedback, the 14/60/90-day window arithmetic, the net's
  units, and a no-lookahead test (future prices and funding replaced by noise) for all nine books.
- Second source for the control: R275 here against R565's published fixed book on the same days, daily correlation
  0.96-0.99 on nine of ten pairs; gate+kucoin 0.49 (1.40 against 1.92 bp/day), not investigated.
- Implementation reading, decided on synthetic data before the run: an entry must satisfy the book's own hold rule
  that day (else the engine's exit-then-entry order reopens a pair it just closed). Two bugs found and fixed before the
  run (ACI frozen when alpha_t left (0, 1); BOCPD overflow on empty run lengths), both tested.
- Not checked: the allocator-coverage half of M1204 (row set PARTIAL); discounted UCB (M1208's alternative); BOCPD with
  a heavy-tailed model; any tuned variant (they would need a fresh sample); margin transfers and venue failure.
- All days were seen before (R275, R565, R600). Six trials against 9,786,585 program trials.

## 6. Files and how to rerun
- Lane: `experiments/x_dynscreen_v1/` (PREREG, PREREG.sha256, FINDINGS, `results/decision.json`, `daily.csv.gz`,
  `trades.csv.gz`, `inputs.csv` with 1,982 file hashes).
- Code: `scripts/run_x_dynscreen.py` (`run` once; `dry` on a synthetic universe); tests `tests/test_x_dynscreen.py`.
- Registry: R630 (NULL, 6 trials); F422-F429; methods M1200, M1208, M1239 TESTED and M1204 PARTIAL, rid R630.
- The run is locked by `results/.read_started`; a rerun is a new lane with a new id.
