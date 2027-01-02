# Allocator v4: a decay prior on the carry's level, the netted tail on priced days, a transfer-freeze stress, EU-EU rows (2026-12-23)

**Levier de la mise, depuis SLOT2 et [la fiche A1](../STRATEGY_BOOK.md) : 1x.** Les colonnes `@2x` et le barbell à 1,5x de
cette page sont les sorties de l'allocateur du 2026-12-23. Ils ne sont pas la règle de mise.

## Résumé pour le propriétaire
- **Mise à jour v4.1 (soir du 2026-12-23).** La queue de risque du carry utilise maintenant les 297 jours avec de vrais
  prix de SIZING2 (R928) : à 10 000 €, +139 €/an sur l'échelle au lieu de +114 €. Voir la section « v4.1 » en fin de
  document ; le tableau ci-dessous est celui de v4.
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

## v4.1 (2026-12-23 evening): the netted tail on SIZING2's 297 priced days

**En bref, pour le propriétaire.** L'argent réel reste à 100 % en cash ; ce sont des informations, pas des ordres.
v4 estimait le risque de liquidation des deux comptes du carry sur 122 jours de l'été 2026, les seuls jours avec des
prix dans le fichier de SIZING. SIZING2 (R928) a refait les 297 jours vus avec de vrais prix : aucun compte ne s'est
approché de la liquidation, et le modèle donne à 2x environ 0,06 % (Kraken) et 0,04 % (Hyperliquid) de liquidation par
an, au lieu de 2,3 % et 1,7 %, soit environ 40 fois moins. Le calcul par défaut prend maintenant ces 297 jours. Le calcul
de v4 reste comme scénario de stress « été 2026 ».

| Mise | v4 : poids, gain sur l'échelle, perte 1 an sur 100 | v4.1 : poids | €/an après impôt | Gain sur l'échelle | Perte 1 an sur 20 | Perte 1 an sur 100 | P(battre l'échelle) |
|---|---|---|---|---|---|---|---|
| 2 000 € | 36 % @2x, +18 €, 14,8 % | 39 % @2x | 57 | +23 € | 2,9 % (58 €) | 15,9 % (317 €) | 71 % |
| 10 000 € | 37 % @2x, +114 €, 14,9 % | 39 % @2x | 309 | +139 € | 2,7 % (274 €) | 16,0 % (1 598 €) | 73 % |
| 50 000 € | 36 % @2x, +539 €, 14,9 % | 39 % @2x | 1 494 | +658 € | 2,8 % (1 397 €) | 15,9 % (7 948 €) | 72 % |
| Stress « été 2026 », 10 000 € | - | 37 % @2x | 284 | +114 € | 3,2 % (319 €) | 14,9 % (1 492 €) | 71 % |

- **Ce qui a bougé, et pourquoi.** Avec moins de liquidations dans le modèle, le gain attendu monte un peu et la perte
  d'une année sur 20 baisse (3,2 % -> 2,7 % à 10 000 €). Le calcul met donc un peu plus dans le carry (37 % -> 39 %) et
  gagne 25 € de plus par an à 10 000 €. La perte d'une année sur 100 monte de 14,9 % à 16,0 % : elle vient de la
  faillite d'Hyperliquid, qui emporte une part fixe de l'argent du carry, et il y a plus d'argent dans le carry.
- Le gel des retraits de 28 jours ne coûte presque plus rien : un compte est liquidé dans 0,06 % ou 0,03 % des cas, au
  lieu de 0,9 % ou 0,6 %. Avec le LEP, à 10 000 € : +112 € au lieu de +88 €. Le barbell reste à 3,6 % à 1,5x (+3 €).
  Si tous vos contrôles passent, à 10 000 € : 38 % @3x, +255 € (v4 : +142 €), car c'est à 3x que le risque de
  liquidation baisse le plus.
- **Le scénario « été 2026 »** redonne exactement le résultat de v4. Si l'été 2026 devient la norme, on revient aux
  chiffres de ce matin.
- **Le levier.** Le demi-Kelly de 1,5x (la poche du barbell) tient sur les 297 jours. Sur l'été 2026 seul, le même
  calcul donne environ 1,1x. L'allocateur choisit 2x dans les deux cas, avec une autre règle (le meilleur gain sous une
  limite de perte, faillites des plateformes comprises). La mise, elle, reste à 1x ([fiche A1](../STRATEGY_BOOK.md), SLOT2).
- Les 297 jours ne contiennent aucun krach. Ce risque reste porté par le scénario de krach (mèche de -43,8 %) et par
  la faillite des plateformes, qui fixent la perte d'une année sur 100.

### What changed
- `scripts/allocate.py`: `--tail-fit priced` (still the default) now fits M1315 on SIZING2's
  `experiments/x_sizing_v2/results/accounts_daily.csv` (R928: 297 priced days 2025-12-08..2026-09-30, 0 dropped). The
  new `--tail-fit summer` is v4's fit: SIZING's `experiments/x_sizing_v1/results/accounts_daily.csv`, its 122 priced
  days 2026-06-01..09-30, with 175 zero-filled days dropped. `--tail-fit v3` is unchanged. The help text gives the
  switch and the reason.
- `netted_priced()` defaults to SIZING2's file, so the transfer-freeze stress takes its 28-day windows from the
  297 priced days too.
- The sensitivity table gains the row "stress, summer 2026 regime". `allocation.json` gains `hooks.netted_accounts_summer`
  (the stress fit's window, GPD and P(liq)). The report gains one French bullet and one sentence in its tail line. That
  line now prints P(liq) with 2 significant figures, because the new rates are below 0.001.
- `lab/allocator.py` and `lab/allocv4.py` are unchanged. Before any edit, `scripts/frozen_inputs_check.py --list` showed
  no PREREG hashing an edited file.

| Fit | Input | Days | Pooled GPD xi (k of n) | p99 X Kraken / HL | P(liq)/yr Kraken 1 / 1.5 / 2 / 3x | HL 1 / 1.5 / 2 / 3x |
|---|---|---|---|---|---|---|
| **v4.1 default** | x_sizing_v2, all rows | 297 | 0.216 (59 of 592) | 3.49% / 4.14% | 0.00002 / 0.00013 / 0.00064 / 0.0072 | 0.00001 / 0.00009 / 0.00042 / 0.0049 |
| stress "summer 2026 regime" (v4) | x_sizing_v1, priced rows | 122 | 0.404 (24 of 242) | 3.78% / 4.48% | 0.0029 / 0.0095 / 0.023 / 0.097 | 0.0021 / 0.0068 / 0.017 / 0.070 |
| v3 (option) | x_sizing_v1, all rows | 297, 175 zero | per account | 2.97% / 3.45% | 0.0031 / 0.0097 / 0.023 / 0.084 | 0.0006 / 0.0023 / 0.0064 / 0.031 |

The first two rows reproduce R928's T3 table (`experiments/x_sizing_v2/FINDINGS.md`) to its printed digits.

**Why the default moves.**
- The 297-day fit uses every seen day with real prices, 2.4 times the points of the 122-day fit.
- The 122 days were not a chosen regime. They were the only priced rows of a zero-filled file.
- Both fits are in sample. The summer was the more agitated part: Hyperliquid's p99 excursion was 4.48% against 3.19%
  on December-May (R928 T2).
- The tail shape is unstable across windows: Hyperliquid's per-account xi is 0.26 / 0.10 / 0.70 on 297 / 175 / 122
  days (R928 T2). So the summer fit stays as a named stress row, as SIZING2's handoff proposed.

### Allocation, v4 against v4.1 (10k, case a unless stated; S 20,000, seed 20261222)
| Row | v4 | v4.1 |
|---|---|---|
| default | 37% @2x, +114, 1-in-20 3.2%, 1-in-100 14.9%, P(beat) 71% | 39% @2x, +139, 2.7%, 16.0%, 73% |
| stress, summer 2026 regime | - | 37% @2x, +114, 3.2%, 14.9%, 71% |
| v3 default | 42% @2x, +218, 15.7% | the same |
| netted tail: v3 fit | 38% @2x, +126, 15.5% | the same |
| no decay | 40% @2x, +201, 15.0% | 43% @2x, +235, 16.2% |
| case b (all checks pass) | 31% @3x, +142, 12.7% | 38% @3x, +255, 14.8% |
| LEP | 38% @2x, +88 | 41% @2x, +112 |
| barbell at 1.5x | 3.6%, +2.7 | 3.6%, +3.3 |
| EU-EU info, seen income | 59% @2x, +77, 13.0% | 71% @2x, +127, 9.9% |
| 50k at CAPACITY costs x2 | cash (default +539) | cash (default +658) |
| R509 look 1: FAIL / NOT YET / PASS | 24% +8 / 37% +112 / 41% +239 | 36% +28 / 39% +138 / 44% +276 |
| freeze 28 d, band edge | P(liq) Kraken / HL account 0.89% / 0.56%, +1 EUR at 1-in-100, 5.1 EUR/yr | 0.06% / 0.03%, +2 EUR, 0.3 EUR/yr |

- Only the default's tail input moved. The stress row reproduces v4's published default exactly, and the rows "v3
  default" and "netted tail: v3 fit" are unchanged to the euro.
- The 1-in-100 loss is the Hyperliquid failure, not a liquidation, so it scales with the carry's weight:
  14.92% x 39.36 / 36.69 = 16.0%.
- Case b moves most, because the 3x rates fall the most in absolute terms (Kraken 0.097 -> 0.0072 a year).
- The freeze's 99th percentile of Y falls from 19.4% / 18.8% to 15.1% / 15.1%, below the band-edge distances
  (20.1% / 22.2%).

### Leverage caveat
R928's T1 runs the exact Kelly step on 297 priced days. It stops at the 3x cap, so the half-Kelly is 1.50x (HOLD). With
tails fitted on the 122 summer days alone, f* is 2.27 and f*/2 is 1.14, about 1.1x. The barbell's 1.5x
(`--barbell-leverage`) therefore holds on the full window, and it is too high in a summer-2026 regime. The allocator
picks 2x under both tails, by a different rule (growth under a loss limit, with venue failures).
`docs/guides/MODE_EMPLOI_CARRY.fr.md` now carries this caveat next to both of its 1.5x lines.

### Registry, guide, tests
- `registry/methods.csv`. The M938 and M1103 notes now point to R928's corrected numbers. Their old text stays, and
  says it was computed on x_sizing_v1's file, which has 175 zero-filled days. M1314 and M1315, both rerun here, get a
  v4.1 sentence and the new input in data_held.
- The guide gets the two 1.5x caveats. In §3.3, R928's figure of about 1 transfer a year at 2x replaces R871's 0.
- `tests/test_allocv4.py`. The priced-window test now targets `fit="summer"`, with the same assertions. A new
  known-answer test checks three things:
  - the default reads SIZING2's file: 297 days, 0 dropped, xi 0.216 on 59 of 592, 2x 0.00064 / 0.00042;
  - the summer fit is v4's: 24 of 242, xi 0.404, 0.023 / 0.017;
  - `build_v2` gives CARRY_KHL SIZING2's tail by default and the summer fit under the stress row's change.

### Not checked (v4.1)
- The 297 days hold no crash day. The crash floor and the venue failures carry that risk, as before.
- Before June, Hyperliquid is priced from 4h anchors times Kraken's hourly mark (M1322), not from its own 1h prices.
- R508's book holds MEW and CHILLGUY after Hyperliquid stopped trading them (SIZING2's note). That was not audited.
- Both fits are in sample, and neither is validated out of time. The calendar's outcome probabilities are still v3's.
- README's index line for this review still quotes v4's +114.

## Note added by the orchestrator (2026-12-24): the summer stress row is not a precise number
- On GitHub's runner, the 122-day "summer 2026 regime" fit gives a pooled GPD shape xi of 0.518. The lab host gives
  0.404. Both use the same 242 points and 24 exceedances, and the same numpy 2.3.5 and scipy 1.17.0. The AR(1)-GARCH
  step converges to a different point.
- On 122 days the tail is that poorly identified. Read the stress row as an illustration of a heavier summer tail,
  not as a precise probability.
- The default fit (297 priced days, R928) agrees across the two machines to 0.1%: 0.000635 against 0.0006345 a year
  at 2x on the Kraken account.
- `tests/test_allocv4.py` now checks the summer row against ranges (#189).

