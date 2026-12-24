# FINDINGS: x_revclimb_v1 (R932), how GMX v2 traders climbed, what came before their entries, how long a climb lasts

- **Verdict: T1 NULL** (decisive at gate 0, on pre). T4 LOSS (gate 0). T2 and T3 are labels.
- PREREG `f5b61bc146c6e46be1118a1dd5174c88e7406fdc5e3dbb5cb09d6459ce33a04e`, frozen in `7b3e503d7` with F980-F984.
  Read once by `scripts/run_x_revclimb.py read`, marker `results/.read_started` (2026-12-24T04:52:03Z); every
  stage's output is in `results/` (`t1_pre.json`, `t4_model.json`, `t1_rep.json`, `t2.json`, `t2_events.csv`,
  `t3.json`, `t4.json`, `t4_weekly.csv`, `read_log.txt`, `inputs.json`).
- Policy model: `results/policy_model.json`, sha256
  `f97affe4c088a81515d2812367a332fcbf58cd1f7dcb13fc2e162243da9e1651` (`results/policy_model.sha256`), trained at
  04:52:28Z on rows before 2025-10-01 only, before any evaluation row was opened.

## Résumé pour le propriétaire
- **Combien de temps dure une ascension ?** Pas plus d'une semaine, et souvent même pas. Chaque semaine, on a pris
  les 100 comptes GMX avec la meilleure régularité de gains sur 8 semaines, et on les a comparés à des comptes qui
  leur ressemblent (même activité, même taille, même volatilité). La semaine suivante, ils ne font pas mieux que ces
  sosies : -0,04 écart-type (t -0,64) à 1 semaine, -0,09 (t -1,02) à 4 semaines, sur 2023-08..2024-09. Le test
  pouvait voir un avantage d'environ 0,18 écart-type par semaine ; il n'y a rien de cette taille. Les années
  2024-2025 et 2025-2026 donnent la même réponse à 1 et 4 semaines. Le "succès" mesuré sur 8 semaines est surtout de
  la chance, et il ne se prolonge pas.
- **Ce qu'ils font pendant leur montée.** Sur 861 montées vers le top 1 % (pre, formation et évaluation), 78 % du
  gain de prix vient de la **taille des positions** : ils sont plus gros au bon moment, dans le même sens. La
  direction générale du marché (bêta) n'explique que 16 %, le choix des marchés 1 % et le timing du sens 4 %.
  Pendant la montée, ils ajoutent plus souvent à une position déjà gagnante que leurs sosies (pyramide : 20 % des
  ajouts contre 1 %), mais ils ajoutent aussi plus souvent à une position perdante (25 % contre 11 %). Ils
  prennent plus de risque après une semaine gagnante que leurs sosies. Leur levier médian est d'environ 6x.
- **Comment ça finit.** 49 % des montées (420 sur 861) se terminent en moins de 13 semaines par une liquidation ou
  par une perte de plus de la moitié du capital. C'est le profil d'un pari à fort levier qui a réussi, pas d'une
  méthode.
- **Quelle information avant leurs achats ?** Un modèle qui lit l'état public du marché (rendements, volatilité,
  volume, funding, base, heure) prédit à peine quand ils achètent ou vendent : 2 % de mieux qu'une prédiction au
  hasard. La seule variable utile est le volume du marché : ils tradent quand tout le monde trade. Un signal
  ressort en 2024-2025 : des positions ouvertes 1 à 6 heures avant de gros mouvements imprévus, dans le bon sens, plus
  souvent que le hasard (p 0,001). Mais 90 % de ce gain vient de 5 montées seulement. C'est peut-être de
  l'information privée, ou de la chance concentrée sur quelques comptes ; ce n'est pas reproductible avec des
  données publiques, et nous ne la cherchons pas.
- **Peut-on copier la stratégie décodée ?** Non. La règle apprise sur les grimpeurs perd de l'argent après frais :
  -1,8 %/an à frais normaux, -9,6 %/an à frais doublés sur 2025-2026, contre +1,70 %/an net pour le Livret A.
- **Ce que ça change pour vous :** rien à investir. Regarder les meilleurs traders ne donne pas une stratégie
  rentable à reproduire ; leur montée ressemble à un pari à fort levier gagné, suivi souvent d'une chute. Votre
  argent reste en cash.

## T1 (decisive at gate 0, on pre): weekly re-selection persistence (`results/t1_pre.json`)
- **Design as frozen.** 53 selection weeks for h = 1 (w = 7..59) and 50 for h = 4 (7..56); eligible accounts per
  week 222-749 (median 659); 20,277 accounts in the pre matrix (pre volume >= 10,000 USD); every top slot got its 5
  controls (5,300 of 5,300 at h = 1; 5,000 of 5,000 at h = 4).
- **Decisive cells (sd units, outcome clipped at +-10):**

  | h | weeks | mean D (top - controls) | NW se | t | one-sided p | Holm p | TOP | CTRL |
  |---|---|---|---|---|---|---|---|---|
  | 1 | 53 | -0.040 | 0.062 | -0.64 | 0.739 | 1.000 | -0.153 | -0.113 |
  | 4 | 50 | -0.085 | 0.083 | -1.02 | 0.845 | 1.000 | -0.292 | -0.207 |

  Both means are negative, so T1 is NULL; the lower-tail Holm p is 0.31, so it is not a REVERSAL either.
- **Power, realized.** The NW se came out 2.5-3 times the placebo median (0.062 against 0.024 at h = 1; 0.083 against
  0.028 at h = 4), above even the placebo maximum (0.033, 0.046): the top group's outcomes are more dispersed than
  random groups'. Realized MDE80 is 0.18 sd units (h = 1) and 0.24 (h = 4), not the PREREG's 0.07-0.10. The
  one-sided 95% upper bounds are +0.064 (h = 1) and +0.054 (h = 4): an edge above about 0.06 sd units a week over
  look-alikes is ruled out at 95%; a smaller one is not.
- **Longer horizons (L2, pre):** h = 13 D -0.073 (t -0.89); h = 26 D -0.246 (t -3.00): by 26 weeks the top does worse
  than its look-alikes. Raw TOP is negative at every horizon (-0.15, -0.29, -0.43, -0.78 sd units).
- **USD view (L1, pre):** h = 1 D -780 USD (t -0.45), h = 4 +4,242 USD (t 0.76).
- **Replications (L3, gate 0; `results/t1_rep.json`):**

  | segment | h = 1 D (t) | h = 4 D (t) | h = 13 D (t) | h = 26 D (t) |
  |---|---|---|---|---|
  | formation 2024-10..2025-09 | -0.053 (-0.57) | -0.031 (-0.22) | -0.162 (-2.85) | -0.145 (-4.70) |
  | evaluation 2025-10..2026-09 | -0.029 (-0.50) | -0.113 (-1.13) | +0.055 (0.26) | +0.271 (2.90) |

  Only evaluation h = 26 is positive with t > 2 (one-sided p 0.004, Holm p 0.064 across the 17 label hypotheses).
  It comes from the controls falling faster (CTRL -0.55) than the top (-0.28), both negative.
- **Persistence curve and half-life** (per later week k = 1..26; fit a rho^(k-1); 1,000 block-bootstrap draws):

  | segment | excess sd: a, rho, half-life (95% CI) | raw sd: a, half-life | excess USD: half-life (95% CI) |
  |---|---|---|---|
  | pre | a -0.053, rho 0.852, **0 weeks** (0-10.0) | a -0.102, 0 | 0 (0-4.7) |
  | formation | a +0.151, rho 0.552, **1.2 weeks** (0-2.0) | a -0.117, 0 | 2.2 (0-4.9) |
  | evaluation | a +0.088, rho 0.958, 16.2 weeks (0-86.6) | a -0.194, 0 | 12.5 (6.1-18.9) |

  A half-life of 0 means the fitted excess starts at or below 0 (frozen rule: a <= 0). On pre the first-week excess
  is +0.058; weeks 2-6 are -0.003 to -0.148, and 15 of weeks 2-26 are negative (mean over 26 weeks -0.017). The evaluation excess curve is small (k = 1..4: +0.015, +0.079, +0.018,
  +0.007) and decays slowly; its CI spans 0 to 87 weeks, so it is not determined. In USD, the evaluation top earns
  +3,700 to +6,500 USD a week more than its controls in weeks 1-16, falling to about 0 by week 23; in its own sd
  units the excess is near 0, so the USD gap is a size effect.
- **L4 BTC beta (pre, h = 1):** D on BTC's next-week return: intercept -0.055 (NW t -0.93), beta 0.76 (t 0.49).
- **L6 clip +-3:** h = 1 +0.008 (t 0.17), h = 4 -0.021 (t -0.30). **L7 top 50:** h = 1 -0.014 (t -0.18), h = 4 -0.053
  (t -0.60).
- **Label family Holm (17 hypotheses):** the smallest adjusted p is 0.064 (evaluation h = 26); none below 0.05.

## T2 (labels): climb anatomy and mentality (`results/t2.json`, per event `results/t2_events.csv`)
- **Events:** 861 (pre 270, formation 393, evaluation 198). Attribution covers 825 events with at least one mapped
  market (pre 256, formation 378, evaluation 191).
- **Attribution of the climb's price pnl** (pooled shares of P; P = 109.9 M USD over 127.3 M USD of frame mtm pnl,
  residual 17.4 M for fees, funding, impact, unmapped markets and positions opened before the span):

  | segment | BETA | SELECTION | TIMING_SIGN | SIZING | P (M USD) | residual (M USD) |
  |---|---|---|---|---|---|---|
  | pre | -6% | 4% | 19% | 83% | 30.1 | 11.0 |
  | formation | 16% | 15% | -6% | 75% | 56.9 | 0.4 |
  | evaluation | 47% | -37% | 11% | 79% | 22.9 | 6.0 |
  | all | 16% | 1% | 4% | 78% | 109.9 | 17.4 |

  SIZING (more size in the hours that paid, with the same sign) dominates in every segment; Holm-adjusted Wilcoxon
  p is below 1e-25 for SIZING in each segment. BETA follows the market: negative in pre, 47% in the falling
  evaluation year (short holders). The decomposition is exact (tested in `tests/test_revclimb_labels.py`).
- **Behaviour, medians over all events** (climb / own pre-climb / own follow-up / matched controls' climb weeks):

  | measure | climb | pre-climb | follow-up | controls |
  |---|---|---|---|---|
  | leverage (size / collateral) | 5.9 | 5.0 | 7.2 | 6.8 |
  | concentration (Herfindahl) | 0.955 | 0.962 | 0.932 | 1.000 |
  | pyramiding (adds into winners, share of increase fills) | 0.20 | 0.14 | 0.21 | 0.01 |
  | martingale (adds into losers) | 0.25 | 0.33 | 0.25 | 0.11 |
  | disposition (loss / gain holding time) | 0.67 | 0.95 | 0.79 | 0.82 |
  | house money (log volume change after a gain week) | -1.09 | -0.42 | 0.00 | -2.97 |
  | fills per active week | 7.4 | 6.3 | 8.0 | 5.0 |
  | closed positions per active week | 1.3 | 1.0 | 1.75 | 2.2 |

  Holm-significant contrasts (within segment, two-sided Wilcoxon): against controls, climbers pyramid more (all
  three segments), add more to losers (pre, formation), raise volume more after gain weeks (pre +2.06, formation
  +1.40), close fewer positions per active week (all three) and trade more fills (formation +2.25). Against their own
  follow-up, they close fewer positions (pre, formation) and use less leverage (pre -0.22). Against their own
  pre-climb (seasoned climbers): cut losers relatively faster (pre, disposition -0.37), trade more (formation).
  No disposition effect in the Odean sense (ratio below 1: losers are held shorter than winners).
- **Blow-up base rate** (liquidation or a drawdown above 50% of the climb's largest max capital within 13 weeks):
  420 of 861 = **48.8%** (Wilson 45.5-52.1%); drawdowns 310, liquidations 340. Pre 44.1%, formation 58.5%,
  evaluation 35.9% (160 of 198 evaluation events have a full 13-week follow-up; on those 36.9%). New climbers 56.5%,
  seasoned 42.6%. On the 823 events with a full follow-up: 49.6%.

## T3 (labels): the information set (`results/t3.json`)
- **Entry-state model** (hour x symbol rows of climb windows; label buy / sell / none):
  formation 1,520,406 rows (359 accounts, 11,689 fill hours), evaluation 869,328, pre 1,179,360.

  | model | CV skill (formation, GroupKFold 5 by account) | CV AUC buy vs sell | OOT evaluation skill / AUC | OOT pre (backward) skill / AUC |
  |---|---|---|---|---|
  | logistic | 0.0165 | 0.577 | 0.0155 / 0.574 | 0.0215 / 0.603 |
  | boosting | 0.0202 | 0.580 | 0.0084 / 0.571 | 0.0214 / 0.590 |

  Skill = 1 - log-loss / log-loss of the class-frequency model. The public state explains about 2% of the entry
  log-loss; the buy-versus-sell AUC is 0.57-0.60.
- **What information:** permutation importance (log-loss increase, held-out folds) puts `z_log_volume` first for
  both models (0.0011 logistic, 0.0007 boosting), then the 24-hour funding mean, the 30-day return and the hour of
  day, all an order of magnitude smaller. Standardized logistic coefficients: buys rise with volume (+0.14), after
  4-hour falls (-0.07) and when funding is low (-0.07); sells rise with volume (+0.10) and after 4-hour rises
  (+0.06). Climbers trade when the market is busy and lean slightly against the last 4 hours.
- **Pre-jump positioning** (increase fills 1-6 h before unscheduled 4-sigma hours, 237 BTC and 220 ETH jump hours on
  the grid; null: 1,000 circular shifts of each event's fill times inside its climb window):

  | segment | events with fills | fills before jumps | pooled Q (numerator / sum abs climb pnl) | p pooled | correct-sign pairs | p count |
  |---|---|---|---|---|---|---|
  | pre | 245 | 313 | 0.010 | 0.229 | 226 | 0.046 |
  | formation | 324 | 779 | 0.157 | **0.001** | 482 | 0.004 |
  | evaluation | 154 | 1,382 | 0.017 | 0.310 | 590 | 0.365 |

  In formation, entries ahead of unscheduled jumps earned 9.0 M USD, 15.7% of the climbers' absolute climb pnl, more
  than any of 1,000 shuffles. **Concentration (post hoc check, labelled):** 5 events (5 accounts) hold 90% of that
  numerator and the largest one 38%; 95 events have a positive numerator and 60 a negative one. Reading: entries
  ahead of unscheduled news beyond chance, carried by a handful of accounts. That is consistent with private
  information or with a few lucky large bets; public data cannot reproduce it, and the lab does not pursue it.
  Pre and evaluation do not show it.
- **Candidate event 2025-10-10:** the first unscheduled BTC jump hour that day opened at 15:00Z (r_1h -1.2%). Of 200
  climber accounts whose event spans cover it, 74 held BTC/ETH exposure at its open, net **-57.0 M USD (short)**,
  and -56.1 M six hours earlier: the short book was already in place; it was not opened in the 6 hours before (3
  increase fills, 0.10 M long and 0.01 M short). Descriptive only.

## T4 (gate 0): the decoded strategy as a strategy (`results/t4.json`, `results/t4_weekly.csv`)
- **Model:** 1,520,406 formation climb-hour rows x 2 symbols after dropping 196,458 rows with a missing feature
  (`z_log_volume` is missing on 6.7% of hours in weeks 49-112); classes short 133,382, flat 1,177,136, long 209,888;
  lbfgs converged in 14 iterations.
- **Strategy:** position P(long) - P(short) per symbol, 1-hour delay, Binance funding, equal-weight BTC + ETH at 1x per
  leg; turnover 172 a year (evaluation).

  | window | 1x %/yr (NW t) | 2x | 3x | GMX 6 bp | gross 1x | BTC beta | verdict |
  |---|---|---|---|---|---|---|---|
  | evaluation 2025-10..2026-09 (gate 0) | -1.8 (-0.42) | -9.6 (-2.24) | -17.3 (-4.08) | -4.4 | +6.1 | 0.08 | **LOSS** |
  | formation (in sample) | -7.3 (-1.24) | -15.3 | -23.3 | -10.0 | +0.8 | 0.02 | LOSS |
  | pre (backward out-of-time label) | -4.3 (-0.65) | -15.8 | -27.3 | -8.1 | +5.6 | -0.03 | LOSS |

  Against cash (1.13 bp/day) the evaluation 1x net is -5.9%/yr; against Livret A after tax (1.70%/yr) it is
  -3.5 points. The policy earns +6.1%/yr gross on evaluation, and costs at 4.5 bp per side x 172 turns a year take
  it all.

## Costs (1x, 2x, 3x)
- T4 above at 1x/2x/3x and GMX's own fee. T1-T3 are measured on traders' own net mtm pnl (their fees paid); a cost
  multiplier does not apply to them.

## Forecasts (resolve rows in `registry/forecasts.csv`)
- F985 resolves F980 (T1 PASS, p 0.35): **0**, T1 NULL.
- F986 resolves F981 (pre excess half-life <= 4 weeks, p 0.55): **1**, the frozen fit gives 0 weeks (a -0.053 <= 0:
  no positive excess to decay); CI 0-10.0.
- F987 resolves F982 (T4 REPRODUCIBLE, p 0.05): **0**, LOSS.
- F988 resolves F983 (pre-jump beats its null at p < 0.05 in at least one segment, p 0.20): **1**, formation p 0.001
  (90% of it from 5 events).
- F989 resolves F984 (blow-up base rate >= 20%, p 0.35): **1**, 48.8%.

## Trials and registry
- R932 row: DONE / NULL, **130 trials**. Planned 102; added: T2's third contrast (climb vs follow-up, listed in the
  Tests line but not in the count) 24, the T4 GMX-fee row 3, the post hoc pre-jump concentration check 1. Program
  trials before this row: 9,789,236 (`registry.program_trials`).
- Methods M1339-M1343 appended as TESTED (R932).

## Disclosures and deviations
- **The read ran in three processes, as one read.** The first process (04:52:03Z) wrote `t1_pre` and `t4_model`
  and then stopped without an error message while running `t1_rep` (a background process; the cause was not
  established; nothing was written for `t1_rep`). `resume` (04:56:04Z) recomputed `t1_rep` and wrote `t2`, then crashed at the end of `t3` in the
  descriptive 2025-10-10 block (`rc.exposure` returns three values; the code unpacked two). The one-line fix is the
  only code change after the read started; `resume` (05:07:21Z) recomputed `t3` from the start (seeded and
  deterministic) and wrote `t4`. No score, group, control rule, outcome, clip, horizon, window, feature, model
  setting or cost changed; no result was printed before its stage file was written except the fold-progress lines.
  `results/read_log.txt` and `campaign/locks/REV3-READ/r932_read.log` hold the timeline.
- **Unspecified settings, chosen at the read:** permutation importance uses one permutation per held-out fold (5 per
  feature group, seed 20261224); the hour-of-day pair is permuted jointly. HistGradientBoosting keeps sklearn 1.8
  defaults for the rest, including early stopping on a 10% validation split. A T3 label is the sign of the hour's
  summed direction x size; the hour's features are those of the bar closed at the hour start. T4 holds 0 where a
  feature is missing.
- **Fill coverage:** rows are used only inside each event's span [e-25, e+13]. A position opened before e-25 with no
  change inside the span is invisible until its first change; this goes into the attribution residual (13.7% of
  climb mtm pnl overall). Disposition uses the first fill seen in the span as the opening time.
- **Attribution market rule:** a market enters an event's attribution only if its Binance symbol has prices for the
  whole climb window and at least 168 of the 720 hours before it (for the beta); other markets go to the residual.
- **Base rate:** evaluation events after week 151 have a truncated follow-up (38 events); the rate on full
  follow-ups is shown beside it.
- **Seen windows:** formation and evaluation were read by R930 as yearly aggregates; everything here on them is gate
  0. Pre is fresh. Regime: formation rose and evaluation fell; BTC betas are reported where they apply.
- Not checked: the HGB fit against a fit on hour-level aggregated rows; the pre-jump result against another jump
  threshold (not pre-registered).
