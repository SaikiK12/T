# Allocator v4: a decay prior on the carry's level, the netted tail on priced days, a transfer-freeze stress, EU-EU rows (2026-12-23)

## Résumé pour le propriétaire
- **Argent réel : toujours 100 % cash.** Tout ce qui suit est du papier, en euros après la flat tax de 31,4 %, contre
  l'échelle Livret A / LDDS / fonds monétaire. Ce sont des informations, pas des ordres.
- **Ce qui change, en mots simples.**
  - Jusqu'ici, le calcul supposait que le gain du carry Kraken + Hyperliquid reste au niveau mesuré. Deux études de
    décembre (STEPDECAY, SEGMENT) le voient fondre de moitié tous les 5 à 6 mois en 2026. Le calcul pèse maintenant les
    deux idées, « ça ne fond pas » et « ça fond de moitié en 5,6 mois ». Au départ, il leur donne autant de poids. La
    seule mesure hors échantillon de la moitié qui paie, le livre papier R510 (30 jours, 3,97 pb/jour), ressemble plus à
    « ça ne fond pas » : poids final 74 % / 26 %. Le gain attendu sur un an passe de 1,69 à 1,33 pb/jour.
  - Un bug corrigé. La queue de risque du carry était estimée sur 297 jours, dont 175 jours sans aucun prix (des zéros
    artificiels, avant juin 2026). Sur les 122 vrais jours, la liquidation du compte Hyperliquid à 2x arrive environ
    1,7 % des années au lieu de 0,6 %.
  - La moitié du carry qui paie (97 % du gain, des pièces qui échangent moins de 100 000 $ par jour sur Kraken) n'a
    **aucune preuve hors de 2026** : THINHIST (R925) n'a pas pu reconstruire son historique. Sa seule preuve hors
    échantillon reste R510.
- **Le tableau (Kelly sous contrainte, papier, contrôles d'aujourd'hui, réexécuté le 2026-12-23) :**

| Mise | v3 : poids, gain sur l'échelle, perte 1 an sur 100 | v4 : poids | €/an après impôt | Gain sur l'échelle | Perte 1 an sur 20 | Perte 1 an sur 100 | P(battre l'échelle) |
|---|---|---|---|---|---|---|---|
| 2 000 € | 41 % @2x, +39 €, 15,5 % | 36 % @2x | 52 | +18 € | 3,3 % (67 €) | 14,8 % (296 €) | 69 % |
| 10 000 € | 42 % @2x, +218 €, 15,7 % | 37 % @2x | 284 | +114 € | 3,2 % (319 €) | 14,9 % (1 492 €) | 71 % |
| 25 000 € | 42 % @2x, +543 €, 15,7 % | 37 % @2x | 710 | +285 € | 3,2 % (797 €) | 14,9 % (3 731 €) | 71 % |
| 50 000 € | 41 % @2x, +1 038 €, 15,6 % | 36 % @2x | 1 376 | +539 € | 3,2 % (1 617 €) | 14,9 % (7 429 €) | 71 % |

- **Comment le lire.** Le gain sur l'échelle est à peu près divisé par deux à toutes les mises. Une année sur cent, la
  perte reste d'environ 15 % : c'est toujours la faillite d'Hyperliquid avec la moitié du carry dessus. Avec le LEP, à
  10 000 € : +88 € au lieu de +191 €. Le barbell (poche de 3,6 % à 1,5x) rapporte +3 € sur l'échelle à 10 000 €.
- **Gel des retraits pendant 28 jours** (comme Binance après son piratage d'octobre 2026). Pendant le gel, aucun
  virement ne peut rééquilibrer les deux comptes. Si le gel commence au pire moment permis par la règle de REBALANCE, le
  compte Hyperliquid est liquidé 0,6 fois sur 100 quand Kraken gèle, et le compte Kraken 0,9 fois sur 100 quand
  Hyperliquid gèle. La perte 1 an sur 100 ne bouge presque pas (+1 € à 10 000 €), car une liquidation de ce type coûte
  environ 2 % de la mise, bien moins qu'une faillite. Le coût moyen est d'environ 5 € par an.
- **Deux bourses européennes (Kraken + One Trading)**, à titre d'information seulement, car aucune voie EU-EU n'a
  encore passé de test. Avec le revenu vu en 2026, le calcul mettrait 59 % @2x, pour +77 €/an et une perte 1 an sur
  100 de 13,0 %. Avec la moitié de ce revenu, il resterait 100 % en cash.
- **À 50 000 €, si les coûts de taille doublent** (THINHIST : une jambe ferait 2,4 % du volume quotidien d'une petite
  pièce), le calcul reste 100 % en cash au lieu de +539 €.
- **Si tous vos contrôles passent**, le calcul choisit 31 % @3x à 10 000 € : +142 €/an (v3 : +322 €).

## What changed against v3 (`docs/reviews/allocator_v3_20261223.md`)
Defaults of `scripts/allocate.py run` (v3 kept as options): `--tail netted --venue-inputs review` as before, plus
`--level whole` (unchanged), `--tail-fit priced` (new default, M1315) and the decay mixture (new default, M1313;
`--no-decay-mix` gives v3's level model). New code: `lab/allocv4.py` (pure functions); wiring in `scripts/allocate.py`.
`lab/allocator.py` is unchanged. `scripts/frozen_inputs_check.py --list` showed no PREREG hashing `lab/allocator.py`,
`scripts/allocate.py` or `lab/rebalance.py` (rechecked 2026-12-23T16:35Z, before any edit).

At 10k, case a, the change from +218 to +114 EUR/yr splits as: the tail fix alone (no decay, v4 tail) gives +201
(-17), and the decay mixture takes the rest (-87). The row "v3 default" reproduces the published v3 output exactly
(42% @2x, +218, 1-in-20 2.2%, 1-in-100 15.7%, P(beat) 81%).

### 1. Level input (task 1)
CARRY_KHL's in-sample (IS) input, bp/day of two-leg capital at 1x, then the allocator's posterior after R510 (no decay):

| Level input | Window | IS effect ± se | Prior m ± s | Posterior m ± s | Mixture m ± s (weights F/D) |
|---|---|---|---|---|---|
| whole (default, published) | 2025-12-08..2026-11-15, 343 days | 6.65 ± 0.97 | 1.05 ± 0.81 | 1.69 ± 0.70 | 1.33 ± 0.86 (0.74/0.26) |
| current regime | 2026-06-02..2026-09-30, 121 days | 5.46 ± 1.30 | 0.86 ± 0.68 | 1.39 ± 0.61 | 1.04 ± 0.70 (0.65/0.35) |
| reference: seen daily rows | 2025-12-08..2026-09-30, 297 days | 7.35 ± 1.08 | - | - | - |

- The current-regime level comes from `experiments/xfund_eea_v1/results/daily.csv` net_1x, streamed and stopped at
  the first row on or after 2026-10-01 (`carry_daily`). Its se uses the published input's convention (sd / sqrt(n);
  the whole-window se is mean / iid t, `docs/reviews/truth_math_20261222/shrink_pairs.csv:9`). The NW (lag 10) se is
  1.13.
- **The posterior does not widen.** The brief expected that it would, with fewer days. In the empirical-Bayes prior,
  the variance is sd_beta^2 IS^2 + beta^2 se^2 + (tau IS)^2. The two terms in IS^2 shrink with the lower level, and
  the se term is small (beta = 0.158). So the prior sd falls from 0.81 to 0.68.
- **The default stays the whole window.** truth_math calibrated the shrinkage on whole-window IS effects. The date
  2026-06-02 was chosen after the decline was seen. Allocation with the current regime: +54 EUR/yr with the mixture,
  +130 with no decay.

### 2. Decay prior (task 2, M1313)
- **Two models of the level.**
  - F: no decay.
  - D: exponential decay, mu(t) = mu_0 2^(-t/H), with H = 5.6 months (170.4 days). That is the mean of STEPDECAY's
    post-hoc 5.1 months (R923, full months, CI 3.1-13.8) and SEGMENT's 6.1 (R883).
- **Time axis.** Day 0 is 2026-12-23. Under D, the IS mean is projected to R510's window (2026-11-20..12-19) by the
  ratio of the window means of 2^(-t/H) (`lab.allocv4.window_mean`). It is then shrunk with the same prior, updated
  with R510 (3.457 ± 1.353), and carried to the forward year [0, 365] by the factor 0.484.
- **Rule for the weights.**
  - Prior odds 1:1. The decay evidence (STEPDECAY, SEGMENT) is in-sample, in the same window as the level. The
    no-decay evidence (KRAKENHIST, half-life 43 months, CI 10.6-inf) is out of time but covers the liquid half only,
    3% of R508's return. THINHIST found no way to rebuild the thin half. Neither side has out-of-time evidence on
    the coins that pay.
  - R510 is the only out-of-time evidence on the paying half. Its marginal likelihood sets the posterior odds:
    Bayesian model averaging (Hoeting, Madigan, Raftery and Volinsky 1999).
- **Result.**

  | Model | Prior m | log marginal likelihood of R510 | Forward-year posterior m ± s |
  |---|---|---|---|
  | F | 1.05 | -2.537 | 1.69 ± 0.70 |
  | D | 0.45 | -3.574 | 0.31 ± 0.16 |

  The Bayes factor F:D is 2.82, so the weights are 0.738 / 0.262. Each scenario draws the model (its own uniform
  stream, seed + 4, so every other draw is unchanged), then the level from that model's normal posterior with the
  book's own z (`mixture_draw`).
- **Decision: the default changes to the mixture.** The v3 default treats decay as impossible, although two
  measurements see it. A "decay certain" default would ignore the one forward read, which argues against it. The old
  default is the first sensitivity row; the other decay rows follow it:

  | Row (10k, a) | Weights | Over ladder | 1-in-100 |
  |---|---|---|---|
  | v3 default | 42% @2x | +218 | 15.7% |
  | no decay, v4 tail | 40% @2x | +201 | 15.0% |
  | mixture (v4 default) | 37% @2x | +114 | 14.9% |
  | prior P(no decay) 0.25 | 34% @2x | +40 | 14.8% |
  | decay certain (H 5.6 months) | cash | 0 | - |

  The v2 rows "half-life 3.9 / 6.1 months" (m x decay_factor, no BMA) give cash and +28.
- **Calendar.** The R509 look-1 outcomes update both models: `implied_obs` recovers the read from v3's normal update
  and adds it on 2026-12-20..2027-02-17. At 10k: FAIL (p 0.04) 24% @2x +8; NOT YET (0.84) 37% +112; PASS (0.11) 41%
  +239. The outcome probabilities themselves are still v3's, computed on the no-decay posterior.
- **A double count is possible.** The shrinkage beta already discounts IS to out-of-sample effects on average, so D's
  projection adds decay on top of it.

### 3. Bug: the netted tail was fitted on 175 zero-filled days (M1315)
- **The bug.** `scripts/run_x_sizing.py:128,131` (`account_paths`) reindexes the hourly candles with
  `ffill().bfill()`. But `data/tail_evt_20261222` kraken_trade_1h (111 files) and hl_1h (107) start in 2026-06. So
  `experiments/x_sizing_v1/results/accounts_daily.csv` has R = X = 0 on all 175 days 2025-12-08..2026-05-31. v3's
  `netted_accounts()` fits SIZING's `cond_tail` on all 297 rows, and the zeros dilute the average daily exceedance
  frequency.
- **The fix**, in the allocator only (`netted_priced`; SIZING's files untouched; BOARD BUG line 2026-12-23T16:42:29Z):
  - Use the 122 priced days (2026-06-01..2026-09-30), one AR(1)-GARCH(1,1) filter per account.
  - Fit one GPD to the two accounts' pooled standardized excursions: 242 points, 24 above u, xi 0.40.
  - The two accounts hold opposite sides of the same coins, with a daily return correlation of -0.99.
  - Per-account fits on 122 days are unstable, with 12 exceedances each. Kraken gets xi -0.50, a bounded tail and no
    liquidation at any leverage. HL gets xi 0.63 and 12.1% a year at 2x.
  - net_share keeps all 297 days: positions are known on every day, only the prices were missing.

| P(liquidation) a year | 1x | 1.5x | 2x | 3x |
|---|---|---|---|---|
| v3 fit, Kraken / HL | 0.003 / 0.001 | 0.010 / 0.002 | 0.023 / 0.006 | 0.084 / 0.031 |
| v4 priced, pooled, Kraken / HL | 0.003 / 0.002 | 0.009 / 0.007 | 0.023 / 0.017 | 0.097 / 0.070 |

The daily p99 adverse excursion on priced days is 3.8% / 4.5%, against 3.0% / 3.4% with the zeros. The sensitivity
row "netted tail: v3 fit" (with the mixture) gives +126 against the default's +114.

### 4. Transfer freeze (task 3, M1314)
- **The stress.** Every scenario holds a 28-day withdrawal freeze on one venue. No margin transfer moves in either
  direction. The freeze is applied at the v4 default's 10k weights and leverage (CARRY_KHL 36.7% @2x).
- **The path** (`freeze_loss`):
  - Each scenario takes a circular 28-day window of the priced account days, the same days for both accounts.
  - It adds one extra day from the fitted netted tail (`annual_max_from_freq` at 28 days) on a random day of the
    window.
  - Without transfers, each mixed account's distance drifts with its cumulative return: d_t = d_0 + C_{t-1} / (1 + mm).
    So the account is liquidated when Y = max_t (X_t - C_{t-1} / (1 + mm)) >= d_0 (`freeze_excursion`).
  - d_0 is REBALANCE's band edge, 0.6 x the centre distance: the moment the band rule needs a transfer and cannot make
    one. The centre start is shown for comparison.
  - A liquidated account loses M1103's netted loss, 0.5 L (mm (1 + d_0) + re-entry).

| Start | Distances Kraken / HL | P(liq) Kraken account (HL frozen) | P(liq) HL account (Kraken frozen) | 1-in-100 loss | Extra at 1-in-100 | Cost EUR/yr |
|---|---|---|---|---|---|---|
| none | - | - | - | 14.92% | - | - |
| band edge (stress) | 20.1% / 22.2% | 0.89% | 0.56% | 14.93% | +0.01 pts (+1 EUR) | 5.1 |
| centre | 33.5% / 37.0% | 0.19% | 0.10% | 14.92% | 0 | 1.1 |

- **Why the 1-in-100 does not move.** A freeze liquidation costs about 6.2% of the carry's capital, 2.3% of the stake
  at 37%. The 1-in-100 is set by Hyperliquid's failure, about half the carry's capital. The 99th percentile of Y is
  19.4% (Kraken) and 18.8% (HL), just under the band-edge distances at 2x. At 3x those distances are 11.5% / 12.8%;
  3x was not run.
- **The "other leg".** If Kraken freezes, the Hyperliquid account cannot be refilled from it (0.56%). If Hyperliquid
  freezes, the Kraken account cannot be refilled (0.89%). The money on the frozen venue is not counted as lost here:
  that is the venue-failure shock.

### 5. EU-EU rows (task 4, information, not allocatable)
- **The setup.** EUEU's both-C1b sleeve moves CARRY_KHL's Hyperliquid leg to a C1b venue, with Kraken's input of 0
  events in 51.5 venue-years and severities [0, 0, 0, 1] (`lab.eueu.eu_shocks`, read-only). The carry's level is
  scaled by R924's post-hoc share of the whole book at 2x, 0.586 (`experiments/x_eueu_v1/results/posthoc.json`).
- **Seen income.** The allocator picks 59% @2x: +77 EUR/yr over the ladder, 1-in-20 5.3%, 1-in-100 13.0%, P(beat)
  62%. EUEU's own post-hoc run on the v3 model gave 72% @2x and +194.
- **Half the income** (x 0.293): cash 100%.

### 6. Rerun (task 5) and the guide
- **Runs:** `scripts/allocate.py run`, `run --barbell`, `run --lep --out-dir research/allocator/lep` and
  `run --barbell --lep --out-dir research/allocator/lep`, all S 20,000, seed 20261222.
  - They regenerated `research/allocator/2026-12-23.md` (74 lines), `allocation.json` (schema `allocator/3`, new keys
    `model` "v4" and `v4`), `barbell.json` and the LEP folder.
  - A run takes 46 s.
- **LEP, case a:**
  - 2k: 37% @2x, +13.
  - 10k: 38% @2x, +88.
  - 25k: 37% @2x, +290.
  - 50k: 37% @2x, +535.
- **Barbell** at 10k: 3.6% @1.5x, +2.7 EUR (v3: 3.8%, +9).
- **Case b** (all checks pass, gated), 10k: 31% @3x, +142 (v3: 38% @3x, +322).
- **THINHIST's capacity label at 50k.** CAPACITY's table at costs x2 gives cash 100%, against +539 at costs x1.
- **`docs/guides/MODE_EMPLOI_CARRY.fr.md`** quotes two things from the allocation, both updated:
  - the barbell share, "environ 4 %", is now "3 à 4 %";
  - the decay paragraph now says that the v4 default mixes the two models.

  Every other number in the guide points to "à jour dans la sortie de l'allocateur".

## Checks
- `tests/test_allocv4.py`: 14 known-answer tests, all hand-computed. They cover:
  - window means;
  - the F model equal to the allocator's normal posterior;
  - a closed-form D case with its log marginal likelihood;
  - the BMA weights 1:3 -> 0.25 / 0.75, and the inverse normal update;
  - the mixture draw;
  - the freeze paths and excursions (0.05, 0.116, 0.21);
  - the band edge and the netted loss (6.849%);
  - `freeze_loss` end to end (no liquidation at 2x, all Kraken accounts liquidated at 3x from the band edge, none from
    the centre);
  - the pooled GPD on a stub filter;
  - the priced window (175 days dropped, 122 kept, 297 net shares);
  - the level inputs (121 days, se by hand).
- `tests/test_allocator.py`: the 54 existing tests pass, including the legacy fixture and the v2 end-to-end run.
- The freeze post-step recomputes the allocation's matrix: max |difference| 0.0.
- Fast suite and guards: see the commit message.

## Not checked
- The D model's half-life is post hoc (STEPDECAY, SEGMENT). Its double count with the shrinkage beta is not
  corrected.
- The calendar's outcome probabilities ignore the decay model.
- The freeze is independent of crashes. FTX's freeze came with a crash.
- The freeze window comes from 122 priced days with no crash day.
- Hourly closes understate intraday excursions (SIZING).
- Freeze liquidations at 3x were not run.
- The EU-EU rows reuse a post-hoc share. No EU-EU lane has passed.
- The capacity row at costs x2 uses CAPACITY's table, not THINHIST's impact estimates.
