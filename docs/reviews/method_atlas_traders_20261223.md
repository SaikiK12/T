# Method atlas, traders' canon and the crypto anomaly zoo: asymmetric payoffs, what replicates, what quantum offers (2026-12-23)

Unit ATLAS-T (Kiro research campaign, wave 7). Reading and checks only: no market test, no round, no lane, no
forecast. Earlier atlases: [ATLAS-M](method_atlas_math_20261222.md) (mathematical schools) and
[ATLAS-E](method_atlas_econ_20261222.md) (economic schools). Sources: [intake bundle](../../research/intake/method_atlas_traders_20261223/README.md)
(23 cards with exact pages and sha256, plus the cited-only list). Checks: `scripts/atlas_traders_checks.py` (tests
`tests/test_atlas_traders_checks.py`, 15 known-answer tests), output in
[method_atlas_traders_20261223/checks.json](method_atlas_traders_20261223/checks.json). New queue rows: M930-M938.

## Résumé pour le propriétaire

**Votre demande :** trouver dans les livres et les recherches de traders ce qui donne « de gros gains avec de petites
pertes », que ce soit connu, puis le tester. J'ai ouvert 22 sources et lu par extraits un règlement Binance (règles originales des Turtles, Fung-Hsieh sur la
tendance vue comme une option, AQR sur la couverture des krachs, Thorp et MacLean-Thorp-Ziemba sur Kelly, la BIS sur
le carry crypto, Liu-Tsyvinski et Cong et al. sur les anomalies crypto, trois études de réplication de 2026, Galaxy et
Kaiko sur le krach du 10 octobre 2025, HSBC-IBM sur le quantique et sa critique). Les livres (Taleb, Spitznagel,
Carver, Clenow, Natenberg, Sinclair, Vince, Schwager) sont **cités, pas lus** : pas de copie libre.

**Ce que disent les praticiens.** Une asymétrie positive documentée vient de trois mécanismes seulement :
1. **Suivre la tendance** (couper les pertes, laisser courir les gains). Fung et Hsieh montrent que c'est acheter une
   option « lookback » (qui paie le plus haut moins le plus bas de la période), payée non par une prime mais par
   beaucoup de petites pertes. Le labo l'a testé : R800 confirmé sur 2013-2019, **plus d'avantage depuis 2021**.
2. **Acheter des options** : la prime coûte cher. Chez AQR, l'achat de puts perd de l'argent **chaque décennie**
   depuis 1987. Le labo : environ 0 réussite sur 14 essais.
3. **Le dimensionnement convexe** : ajouter aux positions gagnantes (pyramidage des Turtles) ou faire varier le levier
   au-dessus d'un plancher (CPPI). **Jamais testé dans le labo** : ce sont deux nouvelles fiches (M930, M931).

**Chiffres vérifiés ici (par calcul, pas sur le marché) :**
- Une option lookback d'un mois coûte **23 % du prix** à 50 % de volatilité annuelle, **37 %** à 80 %. C'est le gain
  maximal d'un suiveur de tendance parfait ; les vrais n'en capturent qu'une petite partie.
- **Kelly et l'asymétrie** : pour un pari de type carry (+1 % 98 fois sur 100, −30 % 2 fois), le levier optimal exact
  est **1,27x**, alors que la formule moyenne/variance donne 2,0x : elle **sur-dimensionne de 58 %**. Pour un pari de
  type tendance (−1 % 95 fois, +30 % 5 fois), c'est l'inverse : 1,83x au lieu de 1,20x.
- À Kelly plein, la probabilité de voir un jour son capital divisé par deux est de **50 %** ; à demi-Kelly, **12,5 %**.
- **Stop-loss** (Kaminski-Lo) : un stop ne rapporte que si les rendements ont de l'inertie. Sans inertie, il coûte la
  part du temps passée dehors multipliée par la prime de risque. C'est la raison probable de l'échec de la règle de
  sortie BOCPD (R630).
- **CPPI** : le plancher tient tant qu'aucune période ne baisse de plus de 1/m (25 % à m = 4). Le 10 octobre 2025 a
  connu des chutes de cet ordre sur certains actifs.

**Le zoo académique crypto ne survit pas aux réplications.** Le facteur de tendance transversal CTREND passe de
4,07 %/semaine à **0,05 %** une fois le code corrigé (Pang-Wang 2026). La prime des petites capitalisations
(27,5 %/semaine sur le papier) est **nulle parmi les actifs qui se négocient vraiment**, pour une capacité de 293 000 $
(Ballis-Ioannidis 2026). Cela confirme les résultats nuls du labo sur la taille, le momentum et les tris transversaux.

**Quantique.** Le gain « jusqu'à 34 % » de HSBC-IBM n'apparaît que sur du matériel bruité. Une étude de novembre 2026
rejoue le circuit sur 129 qubits IBM : chaque lot de calcul laisse une empreinte qui fait fuiter la réponse. Quand on
purge cette fuite, le gain disparaît. **Rien d'utilisable** pour 2 000-50 000 EUR.

**Une piste asymétrique concrète (M933).** Le 10 octobre 2025, l'USDe s'est échangé vers 0,65 $ sur Binance alors que
le rachat à 1 $ fonctionnait chez Ethena, et wBETH et BNSOL ont fait des mèches très basses. Des ordres d'achat posés
très bas sur des actifs rachetables donnent une perte bornée et un gain rare mais gros. Mais Binance a corrigé la cause
dès le 11 octobre 2025 : ces actifs sont désormais valorisés au prix de rachat, ce qui supprime les ventes forcées sur
Binance. À rejouer sur les données d'avant octobre 2026, en séparant l'avant et l'après correction.

**Les 5 meilleures fiches non testées** (à tester sur des données déjà vues) : M938 (Kelly exact pour le carry), M933
(ordres bas sur actifs rachetables), M934 (barbell : Livret A + petite poche convexe), M932 (diagnostic
stop-loss sur les paires de carry), M935 (prix de la tendance vu comme une option).

**Ce que ça change pour vous :** rien à acheter maintenant ; l'argent réel reste à 100 % en cash ou sur le Livret A.
La forme la plus simple de votre demande est un **barbell** : plus de 85 % sur le Livret A (1,70 % net d'impôt) et une
petite poche convexe dont la pire perte annuelle ne dépasse pas les intérêts de l'année. Elle se décide avec
l'allocateur (M934), pas avec une nouvelle stratégie.

## 1. Independent checks (`scripts/atlas_traders_checks.py`, output `checks.json`)

| # | Formula (source) | Independent route | Result |
|---|---|---|---|
| 1 | Stopping premium (Kaminski-Lo; abstract only) | identity Δμ = p_o (r_f − E[r_t ∣ s_t = 1]) by total expectation; 400,000-period simulations of the simple stop rule (J 5, γ 2%, δ 0) | identity exact to 1e-16 in sample; random walk Δμ −0.73 bp vs −p_o π = −0.69 bp per period (p_o 0.139); AR(1) ρ +0.2: **+2.2 bp**; ρ −0.2: **−2.6 bp** |
| 2 | Lookback straddle (Fung-Hsieh; Goldman-Sosin-Gatto in Hull's notation) | Hull's printed example; Monte Carlo 20,000 paths × 2,000 steps with the Broadie-Glasserman-Kou correction; Brownian range | call 8.0371 / put 7.7902 vs printed 8.04 / 7.79; straddle 15.83 vs MC 15.77 ± 0.04; E[max − min] 1.5969 ± 0.0034 vs 2√(2/π) = 1.5958; one month costs 23.0% of spot at σ 50%, 36.9% at 80% (r 4%) |
| 3 | CPPI (Black-Jones; Perold-Sharpe; Paulot-Lacroze on gap risk) | closed form derived here vs 20,000-step discrete rebalancing, 5 paths (μ 8%, σ 50%, m 4, floor 90) | max relative error 0.06%; one period down 30% at m 4 leaves cushion −0.2 (breach); breach threshold 1/m: 50%, 33%, 25%, 20% for m 2-5 |
| 4 | Kelly under skew (Thorp eq. 3.2; MacLean-Thorp-Ziemba; Vince) | bisection on E[X/(1 + fX)] = 0; hand-solved two-point cases; Monte Carlo of the drawdown probability | b-to-1 bet p 0.5 b 2: 0.25; carry-like exact **1.2667** vs μ1/μ2 2.0021 vs cubic 1.43; trend-like exact **1.8333** vs μ1/μ2 1.1970 (cubic has no real root); continuous (μ − r)/σ² 0.6667 found numerically; Vince's nine trades f 0.2367 (published 0.24, as commonly reproduced; book not read); P(ever at half) theory 0.5 / MC 0.493 at full Kelly, 0.125 / MC 0.110 at half Kelly |

Not checked: Kaminski-Lo's own propositions and their AR(1) closed form (paper copy rate-limited); Fung-Hsieh's
empirical R² tables; Hull's values were recalled, then matched by the closed form and by an independent Monte Carlo.
The half-Kelly Monte Carlo sits 2.9 standard errors below theory (0.110 vs 0.125); finite horizon and the
continuity correction under drift are the likely causes, not verified.

## 2. The practitioner canon on asymmetric payoffs

**Trend following is a long option paid by whipsaw.** Fung-Hsieh (pp. 4-7) define the primitive trend-following
strategy as one that earns S_max − S_min each period; its ex ante cost is a lookback straddle, so trend funds look
like option buyers (positive skew). Hurst-Ooi-Pedersen (pp. 2-4, 8) build 1-, 3- and 12-month time-series momentum on
67 markets from 1880, target 10% volatility, subtract costs and 2/20 fees, and report positive returns in every decade
and in recessions, high inflation and wars (exhibit numbers are images, not extracted). The Turtle rules (pp. 17-23)
add the risk unit: N is the 20-day exponential average of true range and one unit risks 1% of equity per N; System 1
enters on a 20-day breakout but skips it when the previous breakout was a winner (a loser being a 2N adverse move),
with a 55-day failsafe; System 2 uses 55 days. Zarattini-Pagani-Barbon (search snippets only) report a nine-lookback
Donchian ensemble on Bitcoin with a Sharpe above 1.5 and a top-20 altcoin rotation at 18% net CAGR with an 11% maximum
drawdown, on a survivorship-free universe the lab cannot trade.
- In the lab: R800 CONFIRMED on 2013-2019 (alpha 7.38 bp/day at 2x, t 3.58) but 0.64 bp/day (t 0.51) on 2021-05..2026-09
  (`experiments/e_tsmom_long/FINDINGS.md:31-32`); R229 (nine-horizon ensemble) NULL; R242 NULL; R573 PENDING.
- What the canon adds: the **sizing** (pyramiding, M931) and the **price of the convexity** (M935). Fung-Hsieh's frame
  predicts R800's fade if realised monthly ranges fell relative to their option price after 2021. That is testable,
  and nobody in the lab has measured it.

**Stops.** Kaminski-Lo (abstract only) show that stops lower the expected return under a random walk and can add
under momentum. The identity checked above makes this exact for any rule decided on past data: the premium is the
share of time out times the gap between cash and the asset's mean while out. For the carry book this bears on R630:
the BOCPD exit (C1) lost 0.61 bp/day at 1x (board, DYNSCREEN). EDGESURVIVAL's hump-shaped hazard (0.065/day at age 1,
peak 0.198 at day 3) says early exits catch episodes that are dying anyway. M932 measures E[r ∣ out] directly before
any stop is run.

**Convex sizing and floors.** CPPI holds m × (V − F) in the risky book. With continuous rebalancing, the cushion grows
like (S_T/S_0)^m, a power payoff (convex for m > 1). With daily rebalancing, a single day falling more than 1/m breaches
the floor (Paulot-Lacroze: gap risk must be priced). For the carry book, the risky asset is the pair P&L, whose
worst day in the Kraken>HL series was −32.6 bp before costs (ATLAS-E check 5). That is far from 1/m. The danger is the venue
leg, a one-leg liquidation (M485), and not the pair P&L (M930).

**Kelly under skew.** Thorp (eq. 3.2, printed p. 394) gives Prob(ever falling to x) = x^(2m/s²) and x itself at the
Kelly fraction. MacLean-Thorp-Ziemba (p. 4, table 3) show that a 0.1-0.3 Kelly fraction raises the probability of
doubling before halving to 0.98-0.999 for a 2% edge, and (p. 8) that practitioners cut risk as drawdowns grow. The
check above shows the practical point for this lab: **mean-variance Kelly over-levers negative-skew books and
under-levers positive-skew books**, and the cubic correction breaks down when skew is large. Any leverage the allocator
proposes for the carry should come from the exact log-growth (M938), with TAILEVT's GPD tail.

**Tail hedging.** AQR (July 2020, pp. 1-5) shows 5% out-of-the-money one-month S&P puts losing in every decade, gross
of costs, while trend stayed positive net of costs; one-year puts and straddles did not earn either. Noguer i
Alonso-Al-Fallouji (abstract) frame the two as sleeves for two loss mechanisms: puts for jumps, trend for slow
drawdowns. Spitznagel's *Safe Haven* (cited only) argues the reverse for very deep puts held in small size. The
lab's options record (about 0 passes in 14, M582 TESTED) and Deribit's variance premium (M477) side with AQR for this
owner's convex sleeve (M934).

**Market Wizards, Natenberg, Sinclair, Carver, Clenow, Taleb, Vince.** Not read (books). Carver's speed limit (spend
at most about a third of the expected pre-cost Sharpe on costs, as recalled) is a useful pre-test filter. It is not
used as a gate here because the book was not read.

## 3. Crypto-native structural asymmetries

- **10 October 2025** (Galaxy, 2025-10-15; Kaiko). The tariff post came at 20:50 UTC, and more than $19B was
  liquidated in about 24 hours, with ADL on several venues. Open interest fell $36.71B (−25.03%), $19.20B of it in a
  40-minute cascade (Kaiko). On Binance, USDe traded near $0.65 while Ethena's mint and redeem worked and other venues
  held par; wBETH printed near $430 and BNSOL near $34.90. Binance was switching these assets' collateral pricing to
  redemption-based at the time.
  - **Asymmetric payoff:** a resting bid far below a *redemption value* loses little (it is only the opportunity cost of
    the parked capital) and gains 20-35% when filled, provided redemption works. That is M933.
  - It differs from M073's ladder, which anchors to the last price and is positive only beyond Binance's 5% band.
- **Binance's fix of 2025-10-11** (announcements, search snippets only: the pages answered HTTP 202 with an empty body).
  - Collateral users liquidated in the depeg window (2025-10-10 21:36-22:16 UTC) were compensated.
  - The redemption price now enters the index weights of BNSOL, WBETH and USDE, and the USDE index has a minimum price.
  - Binance Margin moved WBETH/ETH and BNSOL/SOL pricing from Binance spot to the staking conversion ratio from
    2025-10-11 14:00 UTC. A 2025-10-06 post had pre-announced that change for 2025-10-14, so the weakness was known.
  - For M933 this closes Binance's own forced-selling channel after 2025-10-11. The replay must split at that date, and
    a forward case needs venues whose collateral index still uses their own book. It also lowers M933's probability in
    section 8 from 0.3 to 0.2.
- **Crypto carry** (Schmeling-Schrimpf-Todorov, BIS WP 1087).
  - Carry reached 60% a year.
  - Cash-and-carry on 1-month CME futures has a Sharpe of about 0.59 before costs.
  - A 10-point rise in carry predicts short-futures liquidations rising by 44% of open interest over the next month,
    because the short leg is margined apart from the spot leg.
  - This is the same no-cross-margin mechanism as the lab's Kraken/HL legs (ATLAS-E, Gromb-Vayanos). It adds no new
    rule: it maps to M244 (PARTIAL), M170 (R301), R601 (fades from 2025) and the squeeze lanes.
- **Not read in this unit** beyond Binance's fix: exchange rulebooks (price collars, mark price, ADL, insurance funds), the Amberdata,
  BitMEX Research, Glassnode, Paradigm and Wintermute desks, and the 2021-05-19, LUNA, FTX and 2024-08-05
  post-mortems. Existing lab notes: `research/intake/adl_venues_20261113.md` and `crash_data_access_20261108.md`.

## 4. The academic crypto anomaly zoo, with replication status

| Anomaly | Source (scope) | Sign, horizon | Size, t | Sample | Out of sample / replication | Cost sensitivity | Lab |
|---|---|---|---|---|---|---|---|
| Time-series momentum | Liu-Tsyvinski (pp. 2-3, 8) | + , weekly (horizon tables not read) | tables not read; BTC weekly mean 3.79%, sd 16.64% | BTC/XRP/ETH 2011-2018 | lab R800: t 3.58 on 2013-2019, t 0.51 on 2021-2026 | low (13-15 turns a year) | M1100/R800 |
| Attention | Liu-Tsyvinski | + , weekly (tables not read) | not read | same | none read | low | M092 BLOCKED → **M937** |
| Size (CSMB) | Liu-Tsyvinski-Wu slides; Cong et al. (pp. 1-3) | small > big, weekly | Cong et al.: size long-short −47.1% (gross) | 2014-2021, 4,007 tokens | Ballis-Ioannidis 2026: 27.5% a week on paper, **zero among traded assets**, capacity $293k | extreme (microcaps) | M093/R282 |
| Momentum (CMOM) | LTW slides; Cong et al. | + only in the largest caps, weekly | not read | not read | lab R230 NULL | moderate | M034 |
| Short-term reversal | Cong et al.; Kitron-Wengrowicz 2026 | −, 1-4 weeks: −4.1/−2.4/−2.5/−1.2%; 15-min reversal in 90% of 183 Binance pairs | 1.3 bp gross per trade vs 5 bp round trip | 2014-2021; 2021-2026 | gross only | **below cost** (1.3 bp < 5 bp round trip) | M008, M055 |
| Value (−52-week return) | Cong et al. | + , weekly | 5.7% a week, t 2.7 | 2014-2021 | authors' out-of-sample C-5 claim not read; the size and CTREND replications argue against | likely high | **M936** |
| Network adoption | Cong et al. | + , weekly | 4.0% (t 2.8), 2.8% (t 2.0) | 616 core tokens | none read | unknown | M092 BLOCKED |
| Trend factor CTREND | Pang-Wang 2026 (p. 1) | + claimed, weekly | 4.07% a week, Sharpe 2.08 → **0.05%, Sharpe 0.01, alpha −1.38% n.s.** after the audit | – | failed a code audit (timing, accounting) | – | CONTEXT |
| Futures carry | Schmeling-Schrimpf-Todorov | + , to expiry | Sharpe 0.59 before costs | to 2022-23 | lab R601 NULL/NULL, fades from 2025 | moderate | M244, M170 |

Reading of the zoo: the published cross-sectional anomalies were measured on equal-weighted, gross, microcap-heavy
universes with survivors. Where a 2026 replication exists, the effect vanishes in tradable names or after a code
audit. This matches the lab's nulls (R230, R238, R282, M042). The only crypto effects with a mechanism that survives
costs in the lab are structural: funding design gaps (R510) and liquidity provision to forced flows (vaults).

## 5. Other fields (testable only)

- **Information theory.** Cover's universal portfolio was opened but not read: the PDF is a scan without a text layer.
  It maps to M026 (expert weighting, PARTIAL), M1207 (OLMAR, UNTESTED) and M037 (rebalancing premium, R232 NULL). No
  new card.
- **Control.** Boyd et al.'s multi-period convex optimisation was read for its title and contents only. Its MPC
  structure (re-plan over a horizon, execute the first trade, charge costs and holding) is the frame of M1201 (the
  Gârleanu-Pedersen aim and no-trade band, ATLAS-M). No new card.
- **Behavioural.** Attention gets a new data route (M937, Wikipedia pageviews, in place of the blocked Google Trends).
  Prospect-theory lottery demand is spent: M144 MAX NULL, M276 lottery-cluster short, M182 52-week-high anchor NULL.
  The disposition effect was not read.
- **Contagion and networks.** Not read here. CASCADE (Hawkes/ETAS, M1250-M1254) and POSTSTRESS (R861 NULL) hold the
  lab's network-of-shocks questions.

## 6. Quantum: the evidence, plainly

HSBC and IBM (arXiv 2509.17715, abstract read) estimate fill probabilities for algorithmic responses to European
corporate-bond RFQs. The features are transformed on IBM Heron processors, and models with these features score up to
about 34% better (relative) out of sample than models on the original data or on noiseless simulation. The authors
suggest that hardware noise contributes. Faryad (arXiv 2610.41268, 2026-11-02, abstract read) runs the same circuit on
129 qubits of a Heron processor on a public Binance-futures fill analog, with a data-free control circuit:
- under controlled assignment of records to jobs, the hardware features give no gain;
- every job leaves a fingerprint, and a circuit carrying no data predicts fills above chance when records are batched
  by outcome and the same job sits on both sides of the train/test split;
- a job-purged backtest removes the effect.

Aaronson's criticism ("zombie claim") was seen only in a secondary snippet. **Verdict:** the claimed gain is best
explained by leakage through device drift. Nothing here is usable at 2k-50k EUR: there is no hardware access, the
problem is a dealer's RFQ problem, and the gain fails a null control. "Quantum-inspired" methods are classical and add
nothing the lab's ML nulls (M042) have not covered.

## 7. Every card mapped

| Card | Maps to (verdict) | New card |
|---|---|---|
| 01 Turtle rules | R185 Donchian (TESTED), M283 BLOCKED, R800 | M931 |
| 02 Kaminski-Lo | R630 C1 NULL, R800 | M932 |
| 03 Fung-Hsieh | R800, M477 PARTIAL | M935 |
| 04 Hurst-Ooi-Pedersen | R800 CONFIRMED 2013-2019, R229 NULL, R242 NULL, R573 PENDING | – |
| 05 Zarattini et al. | R229 NULL, R573 PENDING | – |
| 06 AQR tail hedging, 07 tail CVaR | M582 TESTED, options about 0/14 | M934 |
| 08 Thorp, 09 MacLean-Thorp-Ziemba | M476 UNTESTED, M902 LEVER_NONE, M1203 | M938 |
| 10 Paulot-Lacroze (CPPI) | none (registry gap) | M930 |
| 11 Crypto carry (BIS) | M244 PARTIAL, M170 (R301), R601 NULL, R252/R255 squeezes | – |
| 12 Liu-Tsyvinski | R800, M092 BLOCKED | M937 |
| 13 Liu-Tsyvinski-Wu | M093 (R282), M034 (R230 NULL) | – |
| 14 Cong-Karolyi-Tang-Zhao | M457 (R380), M008, M092 BLOCKED | M936 |
| 15 Pang-Wang, 16 Ballis-Ioannidis | M042, M093, M276 (context: replication) | – |
| 17 Kitron-Wengrowicz | M055 BLOCKED, R185 | – |
| 18 Galaxy, 19 Kaiko (10/10), 23 Binance fix | M073 BLOCKED, R553/R555, M485, R861 NULL | M933 |
| 20 HSBC-IBM, 21 Faryad | none (context) | – |
| 22 Boyd et al. | M1201 | – |

## 8. New cards and the ranked top 5

New UNTESTED rows: M930 (CPPI on the carry book), M931 (Turtle pyramiding), M932 (Kaminski-Lo stop on carry pairs),
M933 (redeemable-wrapper dislocation bids), M934 (owner barbell), M935 (Fung-Hsieh price of trend), M936 (crypto value),
M937 (Wikipedia attention), M938 (exact log-growth Kelly cap). M939 and M1101-M1105 are unused. Each row in
`registry/methods.csv` gives the data held, the power from `lab.power.mde` (one-sided 5%, 80%; inputs in
`POWER_INPUTS` of the script, measured sigmas cited, assumed ones labelled) and a falsifier.

Score = expected net bp/day if real × probability ÷ test hours. **All three inputs are assumptions** (as in the convex
scout); costs at 1x, 2x and 3x enter each test, not the score.

| Rank | Card | Net bp/day if real | P | Hours | Score | Cheapest decisive test on seen data (rows < 2026-10-01) |
|---|---|---|---|---|---|---|
| 1 | M938 exact Kelly cap | 0.3 (growth kept by not over-levering) | 0.3 | 2 | 0.045 | on `pair_daily.csv.gz` and the R510 ledger, compute argmax E log(1 + fX) with the GPD tail from `data/tail_evt_20261222`; compare f*/2 with μ/σ² and with the allocator's leverage; no new data |
| 2 | M933 wrapper dislocation bids | 0.6 per unit of bid capital (one event per 2 years, half the size filled 25% below redemption, idle capital at 1.13 bp/day) | 0.2 (Binance's 2025-10-11 fix, section 3) | 3 | 0.040 | download Binance spot 1m USDEUSDT, WBETHETH, BNSOLSOL for 2023-01..2026-09 from data.binance.vision; replay bids at −10/−20/−35% of redemption value with fills only on trades through the price; mark to redemption at T+1 and T+7; list every fill and whether redemption was open; split at 2025-10-11 |
| 3 | M934 owner barbell | 0.16 of total capital (10% sleeve × about 1.6 bp/day excess) | 0.4 | 2 | 0.032 | allocator run: Livret A core plus an R800-type sleeve sized to its 99% one-year loss ≤ the core's interest; after-tax median and 5th percentile against a constant blend (EURBASE inputs) |
| 4 | M932 stop diagnostic on carry pairs | 0.3 | 0.15 | 2 | 0.023 | first-order autocorrelation and E[r ∣ trailing J-day loss < −γ] of daily pair P&L for R630's G10 pairs; the identity gives the stop premium before any rule is run |
| 5 | M935 price of trend | 0.5 (better choice between trend and options for the convex sleeve) | 0.15 | 6 | 0.013 | monthly GSG straddle at DVOL vs realised range on BTC/ETH 2021-03..2026-09, then regress the R800 W2 monthly return on realised-minus-implied range |

Outside the top 5: M930 CPPI (0.2 × 0.2 ÷ 4 = 0.010); M937 attention (0.008); M936 value (0.006); M931 pyramiding
(0.025 before power, but its MDE of 5.8 bp/day on 2021-2026 means a 1-2 bp/day gain cannot be detected; 2013-2019 was
already read by R800).

## 9. What was not read or checked

- Kaminski-Lo: abstract only (MIT DSpace answered HTTP 429 five times). Binance announcements: search snippets only. Zarattini et al.: search snippets only.
  Liu-Tsyvinski-Wu: slides, not the paper (NBER 403). Cover: a scan.
- Every book in the cited-only list of the intake README.
- Spitznagel's rebuttals of AQR were not read, nor any research desk beyond Galaxy and Kaiko.
- No market data was read by this unit; all numbers about markets are cited from sources or from lab files.
- The ranking inputs are assumptions. The power inputs labelled "assumed" are not measured.
