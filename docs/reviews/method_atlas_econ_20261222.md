# Method atlas, economic schools: why edges exist, who pays, when they compress and reopen (2026-12-22)

Unit ATLAS-E (Kiro edge campaign, wave 5). Reading and checks only: no round, no lane, no forecast. ATLAS-M covers the
mathematical schools. Sources: [intake bundle](../../research/intake/method_atlas_econ_20261222/README.md) (29 cards,
exact pages read). Checks: `scripts/atlas_econ_checks.py` (tests `tests/test_atlas_econ_checks.py`, 19 known-answer
tests), outputs in [method_atlas_econ_20261222/](method_atlas_econ_20261222/).

## Résumé pour le propriétaire

**Les écoles lues** (29 sources ouvertes, 7 écoles) :
1. limites de l'arbitrage et capital lent (Duffie, Mitchell-Pedersen-Pulvino, Brunnermeier-Pedersen, Gromb-Vayanos) ;
2. marchés adaptatifs et écologie des stratégies (Lo, McLean-Pontiff, Lou-Polk, Farmer) ;
3. primes de risque et carry (Koijen et al., Brunnermeier-Nagel-Pedersen, Moskowitz-Ooi-Pedersen, Cederburg et al., AQR) ;
4. microstructure (Budish-Cramton-Shim, Tóth et al., Donier-Bonart, Bouchaud-Farmer-Lillo, Hasbrouck, Foucault) ;
5. structure des marchés crypto (Makarov-Schoar, Milionis et al. sur le LVR, Cong et al. sur le wash trading) ;
6. praticiens (deux billets de Carver, Kakushadze-Serur, Ding sur la loi fondamentale) ;
7. systèmes complexes (Challet-Marsili-Zhang : jeu de minorité ; Cont-Bouchaud : grégarisme).

**Ce qu'elles disent toutes :** une prime existe parce que quelqu'un *doit* trader (couvreur, levier, liquidation)
et que le capital qui arbitrerait est **limité** : marge sur deux plateformes séparées, coûts, risque. Elle se
**comprime** quand le capital arrive, d'abord là où l'arbitrage est bon marché. Elle se **rouvre** après un choc
de capital (pertes, liquidations), et ce rebond dure des semaines à des mois.

**Les 5 meilleures idées non testées** (toutes avec des données déjà dans le labo) :
1. **M1230, la jauge du plancher HL.** Le plancher de 3 pb/jour d'Hyperliquid n'est payé que quand la prime reste
   dans la bande [−0,04 % ; +0,06 %] par 8 h. Mesuré ici : les heures *sous* le plancher sont passées de 17 % (2024)
   à 41 % (2025) puis 47 % (2026, jusqu'à septembre). C'est le signe que l'arbitrage pousse la jambe HL vers le taux
   sans risque. La question est de savoir si cette part annonce la compression du gap Kraken/HL.
2. **M1233, la décomposition des vaults.** Un pool passif à produit constant perd σ²/8 de sa valeur par unité de
   temps face aux arbitragistes (le LVR, vérifié ici : 3,13 pb/jour à σ 5 %). Un teneur de marché sur carnet perd de
   même face aux flux mieux informés (Glosten-Milgrom), et il gagne lors des liquidations. Test : régresser le
   rendement de HLP/LLP sur la variance réalisée et sur les liquidations, pour savoir *quand* la prime des vaults se
   comprime ou se rouvre.
3. **M1232, la décroissance selon le coût d'arbitrage.** Chez McLean-Pontiff, l'effet disparaît d'abord là où il
   coûte peu à arbitrer. Test : sur les 108 pièces Kraken, trier la compression du gap par coût et par liquidité.
   Cela dit où le gap peut survivre.
4. **M1236, le ratio de Budish.** Le spread d'équilibre vaut λ_invest·s/2 = λ_saut·E[(J − s/2)⁺], quel que soit le
   nombre de concurrents. Un teneur lent ne gagne que là où le flux de particuliers est grand devant les sauts du
   marché directeur. Le test consiste à classer pièces et plateformes par ce ratio et à le confronter aux pertes
   mesurées (R700, R702).
5. **M1231, le « cocarry ».** Sur le modèle du comomentum de Lou-Polk, la corrélation anormale des primes entre
   les pièces tenues sert de jauge d'encombrement. Prédiction : un encombrement élevé annonce un carry plus faible
   et des pertes plus asymétriques. La puissance est faible (41 mois) ; à suivre en forward.

**Ce que ça dit de nos gains :**
- **La décote Kraken.** Elle tient parce que chaque jambe est margée à part, sur deux plateformes (Gromb-Vayanos :
  il faut W ≥ 2|u|ε), et parce que les carnets Kraken sont minces. La loi en racine carrée donne environ 56 pb pour
  2 500 $ sur une pièce médiane (207 k$ de volume par jour, σ 4 %), contre 18 pb mesurés à petite taille.
  - La capacité est donc limitée, ce qui protège aussi le gain.
  - Elle se comprime quand de gros comptes arbitrent : la dispersion entre pièces est tombée de 29,6 à 9,0 pb/jour.
  - Elle se rouvrira après un choc de capital ou un retour de la demande de levier après une hausse.
- **Le risque de krach du carry** (Brunnermeier-Nagel-Pedersen) n'apparaît pas dans notre série Kraken de 2026 :
  asymétrie positive, +0,66 par jour. Mais cette fenêtre ne contient aucun jour de stress. Les paires dYdX, qui
  couvrent le 10-11 octobre 2025, ont toutes leur pire jour les 11-12 octobre 2025.
- **Les vaults** sont payés pour la liquidité et l'absorption des liquidations ; ils paient l'antisélection.
  Leur prime baisse dans les marchés directionnels calmes et monte dans les cascades.
- **Le clamp Orderly (R620)** suit le même mécanisme avec une bande plus étroite. Il dure tant que peu de capital
  traverse les plateformes, ce qui correspond à la segmentation de Makarov-Schoar.

## 1. Independent checks (all reproduced by `scripts/atlas_econ_checks.py`, outputs `checks.json`)

| # | Claim (source) | Independent route | Result |
|---|---|---|---|
| 1 | Kyle: λ = σ_v/(2σ_u), β = σ_u/σ_v | simulate flow, regress v on y; grid best response | λ̂ 0.2004 vs 0.2000 (0.19%); β best response 2.49993 vs 2.5; insider profit 5.03 vs σ_vσ_u/2 = 5 |
| 2 | Glosten-Milgrom quotes (Hasbrouck STPP ch. 13) | Bayes from the trade table; Monte Carlo break-even | asks 102.3404 and 102.5517 = published 102.34 and 102.55; spread μ(v_H − v_L) at an even prior; dealer P&L 0.0027 ± 0.0063 |
| 3 | HMRW Cor. 2: F/S = κ/(κ + γ − r) when r < ι | bisection on the clamped funding rule | identical to 1e-15; at r = 4%/yr premium −0.0463%/8h, funding = cash 1.10 bp/day; floor band [−0.04%, +0.06%]/8h, floor 3.00 bp/day |
| 3b | HMRW: the band binds only while arbitrage is limited | HL main-dex hourly settlements, rows < 2026-10-01 | below / at / above floor: 2023 41/18/41%, 2024 17/58/25%, 2025 41/53/6%, 2026 47/50/3% (`hl_floor.csv`, monthly in `hl_floor_monthly.csv`) |
| 4 | Concave impact, Δ = Yσ√(Q/V), δ 0.4-0.7 (Tóth et al.) | Binance aggTrades, 1-min and 5-min signed flow vs return, 9 symbol-days 2023-08..2024-01 | 1-min δ median 0.54 (0.46-0.65), Y 1.28; 5-min δ 0.75 (0.57-1.22). Aggregate impact, not metaorders |
| 5 | Carry earns a premium with negative skew, more for high carry (BNP) | lab pair series `pair_daily.csv.gz`, dates < 2026-10-01 | Kraken>HL daily skew +0.66, weekly +0.89, worst day −32.6 bp (2026-04-09); 13 of 28 pairs negative; Spearman(mean funding, skew) +0.26, sign opposite to BNP, but confounded: Kraken pairs cover 2026-01..09 only, the others 2024-2026 with the crash; dYdX pairs' worst days 2025-10-11/12 |
| 6 | Fundamental law IR = IC√N; Ding: IC volatility dominates | simulation, 8,000-400,000 periods | IR 0.503 vs 0.5 (IC 0.05, N 100); with sd(IC) 0.05: 0.457 vs IC̄√N/√(1 + N sd²) = 0.447; N 400: 0.423 vs 0.400 and 0.371 vs 0.343 (same draws, +6-8%, about 2 se) |
| 7 | LVR of a constant-product pool = σ²/8 per unit time (Milionis et al. eq. 19) | discrete arbitrage on GBM, 1,440 steps/day, 400 paths | 3.129 ± 0.006 bp/day vs 3.125 at σ 5%/day |
| 8 | BCS eq. 4: spread independent of the number of fast firms N | root with N kept in the equation | s = 0.18255 for N = 2, 5, 50, 500; Duffie's available share 1 − q + q/k = 0.225 at q 0.8, k 32 |

Misprint found: Hasbrouck's answer 13.3 writes 0.265 for P(110 | buy); the value is 0.074/0.290 = 0.255. The final
ask (102.55) is right. Not checked: HMRW's κ ≠ 1 form (the corollary implies the clamp acts on κp; the paper was not
re-read), and Kyle's and Glosten-Milgrom's original papers (journal-only, not read).

## 2. School by school
Each block: mechanism → what it predicts for our edges → what the lab did → data and decidability → verdict.
MDE figures come from `lab.power.mde` (one-sided 5%, 80% power, in sd units).

### 2.1 Limits to arbitrage and slow-moving capital
- **Mechanism.** Arbitrage needs capital and margin on every leg; capital moves slowly; losses force arbitrageurs to
  sell (Shleifer-Vishny, abstract only). Gromb-Vayanos eq. 17: the law of one price holds only if W ≥ 2|u|ε (wealth
  against demand shock × margin on both legs); otherwise prices move and arbitrageurs amplify shocks (printed pp. 17-18).
  Brunnermeier-Pedersen Prop. 5: margin spirals (margins rise as prices fall) and loss spirals (existing positions
  against the shock). Duffie: the immediate impact is set by the share of capital present at once, 1 − q + q/k; the
  reversal takes as long as the slow capital (months for catastrophe insurance). Mitchell-Pedersen-Pulvino:
  convertible and merger spreads stayed wide "for several months" after 2005, 1998 and 1987 capital shocks.
- **Predictions.** Kraken/HL is margined on two venues with no cross-margin (HMRW sec. 2), so ε counts twice and the
  French retail cap (10% or 50% initial margin, EEAYIELD) makes the retail arbitrageur small. The payers are a few
  large Kraken shorts (KRAKENWHY); the gap is the price at which capital long Kraken / short HL absorbs their
  demand. It compresses as that capital grows; it should
  **reopen after a capital shock** (venue failure, liquidation cascade, Kraken margin change) and decay at the
  speed of new capital. Same for the R620 clamp gap and for vault premia after drains.
- **Lab.** R578/M578 (crash parting overlay), R602 levbook, carry_audit; POSTSTRESS (this wave) runs the
  post-stress test; EDGESURVIVAL runs the survival of gap episodes.
- **Verdict.** TEST NOW by POSTSTRESS and EDGESURVIVAL (not duplicated here). The reopening half-life after a shock is
  the number the allocator needs.

### 2.2 Adaptive markets, crowding, decay
- **Mechanism.** Lo (AMH, 2004, printed pp. 21-23): risk/reward is not stable, "strategies wax and wane" and can return when
  the environment changes. McLean-Pontiff (working-paper version, 82 characteristics): about 10% out-of-sample decay
  and 35% after publication; the published version gives 26% and 58% (SSRN abstract). The decline is larger where
  arbitrage is cheap (large, liquid, low idiosyncratic risk). Lou-Polk: abnormal return correlation among stocks in
  the strategy (comomentum) measures the crowd; high comomentum → returns revert, with more volatility and more
  negative skew. Farmer (eq. 38): a trend strategy's mean return ∝ the sum of return autocorrelations it exploits.
  A strategy cannot profit from copies of itself; the timescale to efficiency is "years to decades".
- **Predictions.** The lab's carry shrinkage β 0.18 (TRUTHMATH) is harsher than McLean-Pontiff's post-publication
  0.42. That fits a small, fast-arbitraged niche. The residual Kraken gap should survive on coins that are
  **costly to arbitrage** (thin books, high volatility, low volume) and vanish first on liquid coins. A cocarry
  measure (gap or HL premium comovement across held coins) should rise before compression.
- **Lab.** M600/DYN1 (relearning slopes), R233 regime NULL, KRAKENWHY (compression across coins, unrelated to OI
  growth), carrypool (pooling dilutes).
- **New rows.** **M1232** cost-to-arbitrage decay sort: 108 Kraken coins × 9 months, cross-section MDE 0.24 sd →
  decidable, **TEST NOW** (seen data < 2026-10-01). **M1231** cocarry: 41 monthly observations (HL history
  2023-05..2026-09), MDE 0.39 sd, likely undecided → **TEST NOW, cheap**, then forward monitor.

### 2.3 Risk premia, carry, timing, volatility management
- **Mechanism.** Koijen-Moskowitz-Pedersen-Vrugt (accepted manuscript, intro, PDF pp. 7-8, new to the lab): carry pays
  across asset classes, loads on liquidity and volatility shocks, falls in global recessions; crash risk does not
  explain carry outside currencies. A 12-month averaged signal ("carry1-12") keeps Sharpe 1.1 with about 50% less
  turnover. Brunnermeier-Nagel-Pedersen: carry has negative conditional skewness; crash risk rises with
  speculator positions and after high past returns; losses lower positions and future crash risk while the price
  of crash insurance rises; VIX rises coincide with unwinds. Moskowitz-Ooi-Pedersen: "speculators profit from time
  series momentum at the expense of hedgers" (CFTC positions, VAR sec. 6.2). Cederburg et al.: of 103 equity
  strategies, volatility-managed versions do not beat the originals in real time; spanning-regression alphas are
  real in sample but rely on unstable ex-post weights. AQR (2014): contrarian timing is hard; "early equals wrong".
- **Predictions.** Our carry is a premium paid by the side that needs leverage or hedging. Expect it to be larger
  after rallies (leverage demand) and to crash in deleveraging. On 2026 Kraken data the skew is **positive** (check
  5). The window has no stress day, so BNP's prediction is untested there rather than refuted; the dYdX pairs that
  include 2025-10-10/11 have that crash as their worst day.
- **Lab.** M136 (high carry predicts BTC crashes: R207 NULL, reversed), M295/R297 (funding response to up days:
  NULL as a gate), M220 COT speculators (BLOCKED), R233 regime switch NULL, R600 lookbacks 7/14/30 days only.
- **New rows.** **M1239** slow carry signal (60-90 day mean, KMPV carry1-12): turnover is the binding cost at
  Kraken's 18 bp a side; **TEST NOW** on non-reserved history. **M1238** volatility-managed carry with the real-time
  protocol of Cederburg et al.; expected NULL; **TEST NOW** (cheap). **M1237** a crypto funding-liquidity stress
  index (USDC borrow-rate spikes, funding dispersion, DVOL) as an unwind predictor; too few crashes →
  **FORWARD ONLY**. **M1234** gap level against past BTC returns (Makarov-Schoar, HMRW Table 10): overlapping
  60-day windows give an MDE of 0.61 sd → **FORWARD ONLY** unless the effect is large.

### 2.4 Market microstructure
- **Mechanism.** Kyle and Glosten-Milgrom: the spread and λ pay for informed flow; checked in checks 1-2.
  Bouchaud-Farmer-Lillo (eq. 7.1): a market maker's marked-to-market gain is
  v ε [(m + εS/2) − m_{n+ℓ}], the markout the lab measured in R700/R702. Their data show trades "impact prices,
  but do not seem to predict" (sec. 7.1.2). Tóth et al.: latent liquidity is V-shaped and vanishes at the price,
  hence Δ = Yσ√(Q/V); Donier-Bonart confirm it on a million Bitcoin metaorders (MtGox), over four decades.
  Budish-Cramton-Shim: ES-SPY arbitrage durations fell from 97 to 7 ms (2005-2011) with constant profit per
  opportunity. The count of opportunities tracks volatility, and the sniping spread does not depend on N (eq. 4).
  Foucault (Foresight DR18, sec. 4.2): with a fine tick the maker/taker split is neutral; only the total fee matters.
- **Predictions.** A seconds-latency maker is always the stale quote: our measured adverse markout (1.4-2.6 bp)
  above the half-spread (R700, R702) is the BCS sniping tax, not bad luck. Maker rebates are mostly passed into
  tighter raw spreads on fine-tick coins. The exception is where investor flow is large against jumps on the lead
  venue (BCS ratio λ_invest/λ_jump). Impact: at the owner's sizes the square-root term matters on Kraken's thin
  coins. With Y 1.28 and σ 4%/day, about 25 bp for $500 and 56 bp for $2,500 on the median coin ($207k/day); the
  measured walk at R510's size is 18 bp. Y is calibrated on Binance aggregate flow, so this is a hypothesis.
- **Lab.** M006/R262 (square-root cost: < 1.5% of net at $10k on liquid books), R700/R701/R702 NULL or below cost,
  M1000/M1002 queued maker designs, M546 hedged maker TESTED.
- **New rows.** **M1236** BCS ratio screen for passive quoting, data held (binance_um_tick, c_live, R702 fills) →
  **TEST NOW** (descriptive; it would also say which maker rows to close). **M1240** Kraken capacity curve (walk
  cost at 3 sizes, fit a + Yσ√(Q/V)) → **TEST NOW** if R510's books are stored, else FORWARD ONLY. Its result sets
  how much of the 50k stake the carry can take.

### 2.5 Crypto market structure
- **Mechanism.** Makarov-Schoar: cross-exchange price gaps are large, last hours to weeks, are larger across than
  within countries, open up in bitcoin rallies, and co-move; capital controls segment the markets; the common
  component of signed volume explains 80% of bitcoin returns. HMRW (read in full 2026-11-24, not re-read): funding
  = cash under unlimited arbitrage; the gap is the price of leverage bounded by W/m; it fell about 80% after 2022.
  Milionis et al.: LP return = market beta + (fees − LVR), with LVR = σ²/8 of pool value per unit time for a
  constant-product pool (check 7). Cong et al.: wash trading averages over 70% of reported volume on unregulated
  exchanges (Benford, round sizes, trade-size tails).
- **Predictions.** HL floor: the floor is paid only while the premium stays in band; the rising below-floor share
  (check 3b) means the HL leg is being arbitraged toward cash. It reopens when leveraged long demand returns:
  above-floor hours rose to 8% in 2026-09. R620 clamp gap: same band, narrower (±0.01%); it lasts while capital
  does not cross to Orderly, which is Makarov-Schoar's segmentation. Vaults: HLP/LLP are order-book market makers.
  LVR (for passive pools) and Glosten-Milgrom (for quotes) say a passive liquidity provider loses to faster or
  better-informed flow, more when volatility is high, and gains on forced flow (liquidations). Volume-based inputs on new venues (cost models, points-per-volume) are suspect until screened.
- **Lab.** HMRW intake and Binance premium episodes (2026-11-24), funding_math, R620/M920, VAULTHAZARD (drain hazard
  12.0%/yr), R446/R447 vault series, M168 (rank MEXC by depth, not volume).
- **New rows.** **M1230** HL below-floor share as the compression gauge → **TEST NOW** on < 2026-10-01, then a
  forward alarm. **M1233** vault return on realized variance and liquidations, data held (vaults_20261222,
  klines), about 1,200 HLP days (2023-05..2026-09), MDE 0.10 sd at an assumed design effect of 2 → **TEST NOW** on rows before 2026-10-01 (vault windows are reserved from
  2026-11-11). **M1235** wash-trading screen for radar venues → **TEST NOW** (data quality, not an edge).
  Liu-Tsyvinski (NBER 403) not read.

### 2.6 Practitioner systematic trading
- **Mechanism.** Carver (2023-02 post): every layer between forecast and trade (vol scaling, buffering, a cost
  penalty in dynamic optimisation) changes turnover. Buffering cut a fast rule's turnover 17%; dynamic optimisation
  with a cost penalty cut costs about a third. The "speed limit": spend at most a third of the expected pre-cost
  Sharpe on costs, max turnover = 0.13 / cost per trade − rolls. Carver (2016-03): small accounts face "arbitrary
  binary" positions; a forecast threshold redistributes risk to strong forecasts. Ding (abstract): IC volatility
  over time matters more than breadth, IR ≈ IC̄√N/√(1 + N sd²) (check 6). Kakushadze-Serur ch. 18: crypto
  strategies listed are pattern-mining (ANN, sentiment), "no evident fundamentals"; nothing on funding design.
- **Predictions.** Our carry's IC is common across coins (HMRW 0.50-0.88 correlation), so breadth adds little.
  carrypool measured this: 1 effective pair beats 28. Gains come from the cost side: a cost-aware threshold or
  slower signal (M1239).
- **Lab.** carrypool (pooling dilutes), adaptive_policy rung "teach the model the fee" (ATLAS-M covers the control
  side), R275 entry/exit hysteresis (5% / 2.5%).
- **Verdict.** No new row beyond M1239; Carver's speed limit is a checklist item for every lane's FINDINGS.

### 2.7 Complex systems and econophysics
- **Mechanism.** Minority game (Challet-Marsili-Zhang, sec. V): producers (hedgers) inject predictable flow and
  speculators remove it. Past a critical ratio of speculators to information (α_c), the market enters a symmetric
  phase where the available information H is zero and speculators' gains vanish. Cont-Bouchaud: herding (random
  clusters of imitators) gives fat-tailed returns and links excess kurtosis to order flow. Farmer: value/trend
  ecologies produce boom-bust cycles and clustered volatility without news.
- **Predictions.** The design gap dies when speculator capacity outgrows the producers' flow (the few large Kraken
  shorts). It reopens when producers grow (new hedging demand, new listings) or speculators leave after losses.
  Crowded carry has fat tails (the 2025-10-11 worst days).
- **Verdict.** NOT APPLICABLE as a direct test (no account-level data on speculators vs producers beyond Kraken's
  analytics, which KRAKENWHY used); it frames M1231 and M1230.

## 3. New method rows (M1230-M1240, UNTESTED) and aliases

| Id | Idea | Data held | Verdict |
|---|---|---|---|
| M1230 | HL below-floor share (premium < ι − γ) as compression gauge of the Kraken/HL gap | allvenue_funding, kraken_analytics | TEST NOW (< 2026-10-01), forward alarm |
| M1231 | Cocarry: abnormal comovement of HL premia / gaps across held coins as crowding | allvenue_funding | TEST NOW, low power |
| M1232 | Decay of the Kraken gap sorted by cost to arbitrage (walk, volume, volatility) | kraken_analytics, allvenue_funding, klines | TEST NOW |
| M1233 | Vault day return on realized variance and liquidation volume (LVR / GM decomposition) | vaults_20261222, klines | TEST NOW (< 2026-10-01) |
| M1234 | Design-gap level against past BTC returns (leverage demand after rallies) | allvenue_funding, klines | FORWARD ONLY |
| M1235 | Wash-trading screen (Benford, round sizes, tail exponent) for radar venues | c_live, venue trade APIs | TEST NOW (data quality) |
| M1236 | BCS ratio λ_invest/λ_jump as a screen for passive quotes by a slow maker | binance_um_tick, c_live, R702 fills | TEST NOW |
| M1237 | Crypto funding-liquidity stress index predicting carry unwinds | defi_yields, deribit_windows, funding | FORWARD ONLY |
| M1238 | Volatility-managed carry exposure under Cederburg's real-time protocol | pair_daily, allvenue_funding | TEST NOW, expected NULL |
| M1239 | Slow carry selection signal (60-90 day mean) to cut turnover (KMPV carry1-12) | allvenue_funding | TEST NOW |
| M1240 | Kraken capacity curve: walk cost at three sizes, fit a + Yσ√(Q/V) | R510 books if stored, allvenue_books | TEST NOW or FORWARD ONLY |

Aliases (registry/methods_aliases.csv, prefix AE-): square-root cost → M006; BTC carry-crash → M136; up-day funding →
M295 (also M1234); wash universe → M168 (also M1235); hedger pressure → M220; slow maker sniped → M1002 (also M1000);
clamp band → M920; adaptive decay → M600; crash parting / post-stress → M578.

## 4. What was not read, and limits
- Not read: Kyle (1985) and Glosten-Milgrom (1985) originals (journal-only); Harris, Trading and Exchanges;
  Bouchaud-Bonart-Donier-Gould book; Malinova-Park; Foucault-Kadan-Kandel (only Foucault's Foresight review);
  Chincarini; Ilmanen's book; Isichenko, Paleologo, Narang, Tulchinsky (no open excerpt located); Chan's blog; Man
  Group notes; Ackerer-Hugonnier-Jermann, Christin et al. and Moreira-Muir beyond the 2026-11-19 scopes; Liu-Tsyvinski
  and every NBER PDF (HTTP 403 from this host); the English Springer edition of 151 Trading Strategies (JS challenge).
- No source model is evidence of an edge here. Checks 1-3, 6-8 verify algebra; checks 3b, 4, 5 are descriptive on
  seen data and register no trial. The impact exponent uses aggregate flow, not metaorders. The skew check has no
  stress day in the Kraken window. Every new row needs its own frozen PREREG, power and costs at 1x/2x/3x before a
  number is read.
