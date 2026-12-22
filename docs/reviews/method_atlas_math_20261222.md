# Method atlas, mathematical schools: adaptive methods for a market that changes (2026-12-22)

Unit ATLAS-M. A reading, not a test: no round, no PREREG, no market data read. Sources were open copies only (arXiv,
authors' and institutions' pages, free books); scopes are exact and listed per source in
[the intake bundle](../../research/intake/method_atlas_20261222/README.md). Ten equations were re-derived or checked
numerically in [`scripts/atlas_checks.py`](../../scripts/atlas_checks.py) (18 tests in `tests/test_atlas_checks.py`).
Decidability figures come from `python scripts/atlas_checks.py power`, which calls `lab.power.mde`. ATLAS-E covers the
economic, microstructure, behavioural and practitioner schools in parallel.

## Résumé pour le propriétaire
- **Six écoles mathématiques lues, 25 sources (sections précises, dont 3 en résumé seulement ; aucun livre entier) :**
  1. paramètres qui changent : détection bayésienne de ruptures en ligne (Adams et MacKay), filtre à régimes de
     Hamilton, moyenne dynamique de modèles avec oubli (Raftery, Kárný et Ettler ; Catania et Nonejad), volatilité
     réalisée HAR (thèse de Corsi), GARCH ;
  2. apprentissage en ligne : Hedge et Fixed Share (livre de Hazan), sélection de portefeuille en ligne OLMAR (Li et
     Hoi), échantillonnage de Thompson non stationnaire (Russo et al.), bandits non stationnaires
     (Lattimore-Szepesvári, ch. 31), bandits à coût de changement (Dekel et al.) ;
  3. contrôle stochastique avec frais : Gârleanu-Pedersen, zone de non-transaction (Gerhold et al.), arrêt optimal
     d'un écart OU (Leung et Li), Kelly fractionnaire (MacLean, Thorp et Ziemba) ;
  4. apprentissage par renforcement : Sutton-Barto §2.5, Moody-Saffell, tenue de marché et exécution par RL
     (Spooner et al. ; Ning, Lin et Jaimungal), reproductibilité (Henderson et al.) ;
  5. apprentissage sous dérive : conformal adaptatif (Gibbs et Candès), dérive de concept (Lu, Gama et al.),
     changement de covariables (Sugiyama et al.), combinaison de prévisions (Aiolfi, Capistrán et Timmermann) ;
  6. queues et risque : EVT conditionnelle (McNeil et Frey), backtest comparatif de l'ES (Nolde et Ziegel).
- **Les 5 meilleures méthodes non testées (nouvelles lignes M1200-M1204) :**

| Rang | Méthode | Équation | Données | Pourquoi |
|---|---|---|---|---|
| 1 | M1201 : couche d'exécution consciente des frais pour la règle qui réapprend (DYN1) | viser `aim = f/(γσ²(1+φa/γ))`, n'avancer que de `a/λ` ; bande `±(3/(4γ)·π*²(1−π*)²·ε)^{1/3}` | klines 1h et funding des 862 perps, plus des pièces jamais lues par DYN1 | DYN1 gagne +24,7 pb/jour brut à l'heure mais traite 19,3 fois le capital par jour : −71,9 après 5 pb par côté. Le mur est le frais, et ces formules apprennent le frais au modèle |
| 2 | M1202 : moyenne dynamique sur les facteurs d'oubli | `π_{t\|t−1,k} ∝ π_{t−1\|t−1,k}^α`, `R_t = Σ_{t−1}/λ`, fenêtre `1/(1−λ)` | les mêmes | DYN1 a choisi sa mémoire après lecture (7 jours à l'heure, 180 au jour) ; la DMA la choisit en ligne, sans regarder la fin |
| 3 | M1200 : rupture bayésienne en ligne sur le payeur du carry | `P(r_t, x_{1:t}) = Σ P(r_t\|r_{t−1}) P(x_t\|r_{t−1}, x^{(r)}) P(r_{t−1}, x_{1:t−1})`, risque constant `H` | `data/allvenue_funding` 2021-2026 | le régime, pas la sélection, a cassé le carry ; la part Kraken est passée de 12,2 à 2,9 pb/jour en 2026. Sortir à la rupture vaut plus que deviner un prix. Décidable : effet minimal 0,44 pb/jour sur 1 734 jours |
| 4 | M1203 : EVT conditionnelle et backtest comparatif de l'ES sur les jambes du carry | `z_q = u + β/ξ·(((1−q)n/k)^{−ξ} − 1)`, `ES_q = z_q/(1−ξ) + (β−ξu)/(1−ξ)` sur résidus GARCH | funding et klines par plateforme | tranche le désaccord de levier (allocateur 2x, barème 1x) avec une queue conditionnelle au lieu d'une Pareto fixe (α 2,99). Puissance 0,97 pour un taux de dépassement doublé |
| 5 | M1204 : intervalles conformes adaptatifs sur le paiement à 7 jours | `α_{t+1} = α_t + γ(α − err_t)` | les mêmes | couverture garantie sur toute suite ; sert de règle de sortie et de contrôle de calibration de l'allocateur |

- **Déjà couvert par le labo :** régimes (R233 NULL), Kalman et pas constant (DYN1, M600), HAR/GARCH (M018, M185,
  R320), Hedge et suivre-le-meneur (R414 NULL), mélange fixe (R228 NULL), Kelly réduit (R217 NULL ; allocateur),
  seuils issus de la dynamique (R565), Gârleanu-Pedersen sur le carry (M476, non testé), arrêt optimal OU (M411,
  bloqué), Avellaneda-Stoikov (M058 ; R700, R702 : la sélection adverse dépasse le demi-spread), méta-étiquetage
  (R531 FAIL).
- **Une vérification a trouvé un écart.** L'équation (9) de Gârleanu-Pedersen, telle qu'extraite de la copie de
  l'auteur (mars 2012), donne le rythme de transaction quand le frais est actualisé comme le rendement. Avec les
  équations (4)-(5) imprimées, le rythme est 0,371 et non 0,379 aux paramètres de leur figure 2.
- **Pas lus :** Durbin-Koopman, Harvey, Kim-Nelson, Cesa-Bianchi-Lugosi, Cartea-Jaimungal-Penalva (livres non
  libres), Hamilton 1989, Almgren-Chriss (403), Cover 1991 (scan sans texte), López de Prado (SSRN 403), Koop-Korobilis.

## 0. Verdict rules
- **TEST NOW:** the data is held, the effect is decidable on history no lane has reserved, and costs enter the rule.
- **FORWARD ONLY:** the history it would use has been read already, or it needs data that only a recorder gives.
- **NOT APPLICABLE:** an assumption fails for a retail, seconds-latency, public-data trader.
- **Decidability** (80% power, one-sided 5%, `lab.power.mde`). Each sd comes from a published mean and t:

| Design | sd (bp/day) | MDE at 90 days | 365 days | 1,734 days |
|---|---|---|---|---|
| A carry pair, net (R510: 3.97, t 2.96, 30 days) | 7.3 | 1.93 | 0.96 | 0.44 |
| DYN1 daily book (+5.8, t 2.4, 2022-01..2026-09) | 100.6 | 26.4 | 13.1 | 6.0 |
| DYN1 hourly gap (+12.7, t 3.5) | 151.1 | 39.6 | 19.7 | 9.0 |

## 1. Changing parameters (time-series econometrics)
**1.1 Bayesian online change-point detection.** Adams & MacKay, arXiv 0710.3742 (pp. 1-4: §2, Algorithm 1).
- Equation: `P(r_t, x_{1:t}) = Σ_{r_{t−1}} P(r_t | r_{t−1}) P(x_t | r_{t−1}, x^{(r)}) P(r_{t−1}, x_{1:t−1})`, with
  `P(r_t = 0 | r_{t−1}) = H(r_{t−1}+1)` and `H = 1/λ_gap` for geometric gaps. **Checked:** the recursion equals
  enumeration of all 2^T segmentations, posterior and evidence (`test_bocpd_recursion_equals_enumeration`).
- Breaks in perps: segments are assumed iid given their parameters, but funding is autocorrelated within a regime,
  and settlement rules change by venue decision (a design change is a known date, not a random hazard).
- Lab: nothing. Rung b of the adaptive dossier (a Kalman band on R549's gap) and R565's dynamic thresholds are
  trackers, not change detectors.
- Data, cost, power: daily funding gaps of R525's pairs in `data/allvenue_funding`; cost only at exit and re-entry.
  Pooled over pairs, a carry-sized effect of 0.44 bp/day is decidable on 1,734 days.
- **Verdict: TEST NOW (M1200),** as an exit and re-entry rule on the payer, against R275's 14-day mean, before
  2026-10-01.

**1.2 Markov regime switching.** Hamilton, Palgrave entry (2005, author site; pp. 1-5, eqs. 1-10).
- Equation: `ξ_{jt} = Σ_i p_ij ξ_{i,t−1} η_{jt} / f(y_t | Ω_{t−1})`, `η_{jt}` the Gaussian density in regime j.
  **Checked** against the sum over all 2^T state paths (`test_hamilton_filter_equals_path_enumeration`).
- Breaks: fixed transition probabilities, Gaussian regimes. Crypto has one-way breaks (a venue's design change), so
  p22 = 1 is plausible, which turns the model into a change-point model (1.1).
- Lab: R233 NULL: no regime was worth switching off; the mix added 0.12 of Sharpe and lost at twice the cost.
  **Verdict: already covered** (alias to M032 and M026); re-running it on books would repeat R233.

**1.3 Kalman filter with forgetting, and dynamic model averaging.** Raftery, Kárný & Ettler, Technometrics 2010
(author copy pp. 7-11: eqs. 1-10, 16-21); Catania & Nonejad, arXiv 1606.05656 (§3, p. 9).
- Equations: `R_t = λ^{-1} Σ_{t−1}`, equivalent to age-weighted least squares with weights λ^i and an effective window
  `h = 1/(1−λ)`; model probabilities `π_{t|t−1,k} = (π^α_{t−1|t−1,k} + c) / Σ_l (π^α_{t−1|t−1,l} + c)`.
  eDMA averages over a grid of λ as well, and recommends α = 0.99 for monthly data. **Checked:** the forgetting
  filter equals a weighted ridge in closed form (`test_forgetting_is_age_weighted_least_squares`).
- Breaks: Gaussian errors; the paper predicts a rolling mill with measured delay, not returns with fat tails and
  costs. DMA's weights follow predictive likelihood, which is dominated by volatility, not by the sign of the edge.
- Lab: DYN1 (M600) is the one-model case. It picked its best memory after the read: 7 days by the hour, 180 by
  the day. M026 lists DMA across sleeves, not run.
- **Verdict: TEST NOW (M1202),** DMA across forgetting factors on DYN1's signals, judged on cash after fees, in the
  same family as M1201.

**1.4 Volatility: HAR-RV and GARCH.** Corsi's PhD thesis (2005, author site; §3.5 eqs. 3.7-3.9, Tables 3.4-3.5);
GARCH(1,1) as written in McNeil & Frey §2.1 and in Gibbs & Candès §2.2.
- Equations: `RV^{(d)}_{t+1} = c + β^{(d)} RV^{(d)}_t + β^{(w)} RV^{(w)}_t + β^{(m)} RV^{(m)}_t + ω_{t+1}`, a cascade
  of daily, weekly and monthly components; `σ²_t = a_0 + a_1 ε²_{t−1} + b σ²_{t−1}`.
- Published, in sample, 12 years of USD/CHF: RMSE×100 3.00 for HAR(3) against 3.66 for GARCH, Mincer-Zarnowitz R²
  0.46 against 0.31 (out-of-sample tables not read). Breaks: microstructure noise in 1-minute RV, 24/7 trading,
  scheduled funding jumps.
- Lab: M018 and M185 PARTIAL; R320 found EWMA against a 7-day mean QLIKE −0.0087, interval containing 0. **Verdict:
  already queued** (alias to M018 and M185); it sizes positions and earns nothing alone.

## 2. Online learning and prediction with expert advice
**2.1 Hedge and Fixed Share.** Hazan, arXiv 1909.05207 v3 (§1.3.3 Thm 1.5, p. 34; §10.3 Alg. 30 and Thm 10.3,
pp. 195-196).
- Equations: `Σ_t x_t'ℓ_t ≤ Σ_t ℓ_t(i*) + ε Σ_t x_t'ℓ_t² + log N / ε` for any sequence and any expert. Fixed Share
  mixes `(1−δ)p̂ + δ/N` after each multiplicative step; with δ = 1/(2T) its regret on every interval is
  O(log(NT)/α) for exp-concave losses. **Checked:** the bound holds on random, one-hot and piecewise-constant
  sequences, the tuned regret stays below `2√(T log N)`, and Fixed Share with δ = 0 is Hedge.
- What the bound is worth here: with losses scaled to the daily range R of the books, the tuned guarantee allows up
  to `2√(log N / T)·R` a day: 0.095 R for R414's 12 streams over about 1,100 days. With R of 100 bp, that is
  9.5 bp/day, above every edge the lab has. A worst-case guarantee cannot separate books that differ by 2 bp/day.
- Lab: R414 NULL (Hedge and follow-the-leader across 12 streams, t 0.69 and 1.28); R228 NULL (static mix).
- **Verdict: FORWARD ONLY** for Fixed Share across the lab's paper books (alias to M026 and M482). The history is
  read, and the allocator already does the Bayesian version.

**2.2 Online portfolio selection (OLMAR).** Li & Hoi, arXiv 1212.2129 v2 (§3.3.4-3.4, pp. 17-18).
- Equations: `x̂_{t+1} = MA_t(w)/p_t` (eq. 8); `b_{t+1} = argmin_{b∈Δ} ½‖b − b_t‖²` subject to `b·x̂_{t+1} ≥ ε`.
  The survey omits the solution; re-derived here as `b_t + λ(x̂ − x̄1)`, `λ = max(0, (ε − b_t·x̂)/‖x̂ − x̄1‖²)`, then a
  simplex projection. **Checked** against a numerical QP and the price-relative form of eq. 8.
- Breaks: long-only, frictionless, reversion one period ahead. Perps add funding, and the survey itself names
  turnover and costs as the practical failure.
- Lab: no OLMAR run; reversal books were null, e.g. M298 (reality check p 1.00). **Verdict: TEST NOW only as a cheap
  benchmark with the fee charged (M1207), low prior** (pattern rounds pass 3.8%, `process_v2_20261222.md` §2.7).

**2.3 Bandits that forget.** Russo et al., arXiv 1707.02038 (§6.3, pp. 46-47); Lattimore & Szepesvári, *Bandit
Algorithms* (§31.3-31.4, pp. 384-385); Dekel et al., arXiv 1310.2997 (abstract).
- Equations: nonstationary Thompson sampling shrinks Beta parameters toward the prior,
  `(α_k, β_k) ← (1−γ)(α_k, β_k) + γ(ᾱ, β̄)`, plus the observed outcome when arm k is played; discounted UCB uses
  `Σ γ^{t−s}` counts. No tuning of γ or of the window reaches `√(n log n)` minimax regret. With total variation V,
  regret is at most `C (V k log k)^{1/3} n^{2/3}` (eq. 31.6). With a switching cost and bandit feedback, regret is
  `Θ̃(T^{2/3})` (Dekel et al.).
- What it means here: at weekly decisions, `T^{−1/3}` is 0.27 of the payoff range per round in year one and 0.19
  after three years. Lab: R600 (Mondays, trailing mean) NULL on its sealed quarter; the allocator is over fixed books.
- **Verdict: FORWARD ONLY (M1208).** R600 has read the pair history; a bandit would be judged on new weeks only.

## 3. Stochastic control and dynamic programming
**3.1 Gârleanu-Pedersen: aim in front of the target, trade partially.** Author copy, March 2012 (pp. 7-13,
eqs. 1-16). NBER w15205 answered 403.
- Equations: `x_t = (1 − a/λ) x_{t−1} + (a/λ) aim_t`; `aim_t = (γΣ)^{-1} B (I + aΦ/γ)^{-1} f_t` (eq. 14), each
  factor scaled by `1/(1 + φ_k a/γ)` (eq. 15).
- **Checked** by value iteration on the Bellman equation (5) for one asset: aim (eq. 15) to 1e-9. The trading rate
  solves `(1−ρ)a² + (γ(1−ρ) + λρ)a − γλ(1−ρ) = 0`. The extracted eq. (9) has γ + λρ instead of γ(1−ρ) + λρ: that is
  the exact rate when the cost is discounted like the return. At γ 0.5, ρ 0.05, Λ = 2Σ (their figure 2) the rates
  are 0.371 and 0.379. Either the extraction or that version is off; the JF print was not read.
- Breaks: the cost is quadratic (Kyle's lambda), which fits a large trader. A retail taker pays a linear fee, so the
  band of 3.2 binds first. The signals are assumed linear and Gaussian, with known decay.
- Lab: M476 (GP and a band on the carry book, UNTESTED); R565 PASS, but its computed thresholds add nothing over a
  plain one (CEQ5). The dossier's rung 2, "teach the model the fee", is open. **Verdict: TEST NOW (M1201)** on DYN1.

**3.2 No-trade region under proportional costs.** Gerhold, Guasoni, Muhle-Karbe & Schachermayer, arXiv 1108.1167
(Thm 2.2 v-vi and 2.3, pp. 5-6). Davis-Norman and Muthuraman-Kumar were not read (not free).
- Equations: `π_± = π* ± (3/(4γ) π*²(1−π*)²)^{1/3} ε^{1/3} + O(ε)`, with π* = μ/(γσ²) and ε the bid-ask spread;
  the liquidity premium is of order `ε^{2/3}` and share turnover of order `ε^{−1/3}`. The formula was evaluated
  here, not re-derived.
- Size here: with μ 30%/yr, σ 70%, γ 2 (π* 0.31) and ε 10 bp (5 bp a side), the half-width is 2.6 points of
  wealth; at ε 5 bp it is 2.0. Breaks: constant μ and σ, infinite horizon, one asset, no funding flow moving π*.
- Lab: inside M476 for carry, R565 for carry entry and exit. **Verdict: TEST NOW inside M1201;** alias to M476.

**3.3 Optimal stopping of a mean-reverting spread.** Leung & Li, arXiv 1411.5062 v3 (§1, pp. 1-3; Prop. 4.3 and
eq. 4.9, p. 11).
- Results: the exit level b* rises with the cost c (Prop. 4.3). The entry region is a bounded interval above the
  stop-loss, so the waiting region is disconnected. Not re-derived (the F, G functions were not read).
- Breaks: OU with known parameters, perpetual horizon; funding gaps are OU-like but their mean shifts (1.1). Lab:
  M411 BLOCKED (needs a fixed forced-exit treatment). **Verdict: already queued** (alias to M411).

**3.4 Avellaneda-Stoikov and Almgren-Chriss.** A-S was read in full on 2026-11-19 (`research/intake/library_20261119/micro.md`);
Almgren-Chriss answered 403 there and was not read here.
- Lab: R700 and R702 measured adverse selection of 1.4 to 2.6 bp against 0.2 to 1.3 bp of half-spread. **Verdict:
  NOT APPLICABLE** at seconds latency (alias to M058); execution schedules matter only for thin DEX baskets such as
  R620's Extended leg (15.9 bp at entry): FORWARD ONLY there.

**3.5 Kelly, fractional Kelly, drawdown.** MacLean, Thorp & Ziemba (2010, pp. 4-5); Busseti-Ryu-Boyd read on 2026-11-19.
- Published: in blackjack with p = 0.51, full Kelly doubles before halving with probability 0.67 at relative growth
  1.00; half Kelly 0.89 at 0.75; twice Kelly 0.50 at growth 0. Fractional Kelly α equals power utility δ with
  α = 1/(1−δ) for lognormal assets (half Kelly is δ = −1).
- Lab: R217 NULL (confidence-scaled sizing); the allocator uses CVaR-constrained Kelly at ½ and ¼, with Busseti's
  λ as a cross-check. **Verdict: already covered** (alias to M132, M476, M902).

## 4. Reinforcement learning
**4.1 Constant step size.** Sutton & Barto, 2nd ed. (§2.5, pp. 32-33).
- Equation: `Q_{n+1} = Q_n + α(R_n − Q_n) = (1−α)^n Q_1 + Σ_i α(1−α)^{n−i} R_i`. It never satisfies
  `Σ α_n² < ∞`, so it never converges, which is the point under drift. It is DYN1's tracker (alias to M600).

**4.2 Direct reinforcement.** Moody & Saffell, NeurIPS 1998 (pp. 1-3). The 2001 IEEE paper answered 403.
- Equations: `W_T = W_0 Π (1 + R_t)` with the cost `δ|F_t − F_{t−1}|` inside `R_t`. The differential Sharpe ratio
  is the first-order term in η of the moving Sharpe `A_t/√(B_t − A_t²)`.
- Re-derived: `D_t = (B_{t−1} ΔA_t − ½ A_{t−1} ΔB_t)/(B_{t−1} − A²_{t−1})^{3/2}`. **Checked** against a finite
  difference (`test_differential_sharpe_is_first_order_term`). Data: monthly S&P 500, 1970-1994 (results not read).
- Breaks: one reward per period, so learning is slow, and a recurrent policy has more free parameters than DYN1's
  slopes. **Verdict: TEST NOW only after M1201, in its family (M1206), low prior:** a learned version of the band.

**4.3 Deep RL for market making and execution.** Spooner et al., arXiv 1804.04216 (p. 1, Table 6 p. 8); Ning, Lin &
Jaimungal, arXiv 1812.06600 (p. 1, §7.4 p. 14); Henderson et al., arXiv 1709.06560 (abstract).
- Published: a TD-learning market maker on a simulated book of ten European stocks makes normalised daily PnL from
  −5.3 to +15.4 (×10⁻⁴) with wide spreads; a double-DQN execution agent beats TWAP on most of nine stocks, not on
  Google or Amazon; Henderson et al. find deep RL results hard to reproduce without significance tests.
- Breaks: both need L2 books, queue position and order sizes the lab lacks; fees and latency were not stated there.
- Lab: M107 BLOCKED (MacroHFT DDQN); R700/R702 for the maker side. **Verdict: NOT APPLICABLE** (aliases to M058, M107).

## 5. Statistical learning under non-stationarity
**5.1 Adaptive conformal inference.** Gibbs & Candès, arXiv 2106.00170 (§1.1-2.2 pp. 2-4, §4.1 p. 6).
- Equations: `α_{t+1} = α_t + γ(α − err_t)` (eq. 2); Prop. 4.1 gives
  `|T^{-1} Σ err_t − α| ≤ (max(α_1, 1−α_1) + γ)/(γT)` on any sequence. **Checked:** the bound holds on a series
  whose scale triples halfway, and ACI covers better than a fixed α after the shift.
- What the bound is worth: at their γ = 0.005, the bound is 0.50 after 365 days and 0.10 after 1,734 days. At
  γ = 0.05 it is 0.05 after a year, at the price of a noisier α_t. On daily data the guarantee needs a large γ.
- Lab: nothing; the allocator's predictive intervals have no coverage check. **Verdict: TEST NOW (M1204),** as a
  coverage check of the allocator and as an exit rule in M1200's family.

**5.2 Concept drift detection.** Lu, Liu, Dong, Gu, Gama & Zhang, arXiv 2004.05785 (abstract, §3.3-4.1, pp. 7-8).
Gama et al.'s 2014 survey was not read.
- Content: detectors by family (error rate: DDM's three-sigma rule, ADWIN with Hoeffding bounds; distribution
  tests; multiple tests), each alarm with a false-alarm rate fixed in advance. The lab's e-processes
  (`lab/anytime_v2.py`) are valid at any stopping time, which three-sigma rules are not. **Verdict: already covered**
  for lane monitoring (alias to M479).

**5.3 Covariate shift.** Sugiyama, Krauledat & Müller, JMLR 8 (2007), abstract only: IWCV is unbiased when P(x)
moves and P(y|x) stays. **Verdict: NOT APPLICABLE:** DYN1's slopes move, so P(y|x) moves (concept drift).

**5.4 Forecast combination.** Aiolfi, Capistrán & Timmermann (Handbook chapter, 2010 author copy; abstract, §1).
Published: equal weights are hard to beat (the "puzzle"), but the result depends on the universe being combined.
R228's static convex mix was NULL; nobody compared DYN1's learned slopes with equal weights. **Verdict: TEST NOW as
a control (M1205)** inside M1201/M1202; it adds no family.

**5.5 López de Prado's methods.** Not read here (SSRN 403 on 2026-11-19; the book is not free). The lab ran
meta-labelling with purging and embargo as R531: FAIL. Purged CV and CPCV belong to the tools of M167.
**Verdict: already covered** (aliases to M564, M044, M167).

## 6. Extreme values and risk
**6.1 Conditional EVT.** McNeil & Frey, J. Empirical Finance 7 (2000) (pp. 1, 7, 19); Nolde & Ziegel, arXiv
1608.05498 (§2.3 p. 14, §3.1 p. 18).
- Method: fit AR(1)-GARCH(1,1) by pseudo-ML, then a GPD to the k largest residuals (k = 60 of n = 500).
- Equations: `z_q = u + (β/ξ)(((1−q)n/k)^{−ξ} − 1)`, `ES_q = z_q/(1−ξ) + (β − ξu)/(1−ξ)`. **Checked:** z_q inverts
  the tail estimator, and ES_q equals the integral of the tail quantiles and the GPD mean-excess form.
- Backtests: violations are binomial under the model (McNeil & Frey); Nolde & Ziegel's comparative test scores
  (VaR, ES) with a strictly consistent function, in three zones. Breaks: residuals are assumed iid after GARCH, but
  settlements and venue outages cluster jumps, and each pair has few tail events.
- Lab: the allocator's tail is an unconditional Pareto (α 2.99, fitted on R602's liquidation frequencies) and one
  crash scenario. Data, power: daily legs and basis per venue, held; at 1,734 days a 99% VaR expects 17.3
  violations, and a doubled rate is detected with power 0.97 (a 1.5x rate with 0.61).
- **Verdict: TEST NOW (M1203).** It informs the leverage cap, not the edge.

## 7. Ranking and what each test needs
| Rank | Id | Test | Decides by | Trials |
|---|---|---|---|---|
| 1 | M1201 | GP aim and band on DYN1, cash at three fills, coins and days DYN1 never read; controls M1205 | MDE 6.0 bp/day (daily book, 1,734 days) | one family with M1202, M1205, M1206 |
| 2 | M1202 | DMA over forgetting factors, same book | same | same family |
| 3 | M1200 | BOCPD exit and re-entry on carry pairs vs R275's rule, before 2026-10-01 | MDE 0.44 bp/day pooled | one family with M1204 |
| 4 | M1203 | GARCH-EVT VaR/ES of carry legs vs unconditional Pareto and historical simulation | violation counts, three-zone test | risk family |
| 5 | M1204 | ACI coverage of the allocator, and ACI exit rule | coverage error, then as M1200 | with M1200 |

Every rule here is judged on what is cashed (price and funding) at 1x, 2x and 3x costs, and against
`registry.program_trials()`. A null is recorded like a hit.

## 8. Limits
- Excerpts only: no book was read in full; per-source scopes are in the cards. Gerhold et al. and Leung-Li were
  evaluated or quoted, not re-derived; the Gârleanu-Pedersen discrepancy rests on a text extraction of the 2012 copy.
- The sd figures behind the MDEs come from published t values, not from the series.
- Nothing here shows that any method earns money. Each one earns, at most, one finite test.
