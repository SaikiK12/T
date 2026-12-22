# Funding design changes as natural experiments: event-study DiD (DESIGNCAUSAL, 2026-12-22)

**Résumé (français).** Quatre changements de formule de funding servent d'expériences naturelles (différence de différences
par semaine, Callaway-Sant'Anna, bootstrap sauvage par coin). (1) La formule prédit le mécanisme : la part des règlements
au plancher monte de +0,19 pour +0,18 prévu (Hyperliquid 2023) et de +0,62 pour +0,74 (KuCoin 2026) ; coin par coin,
l'écart réalisé suit l'écart prévu (pente 1,04 ± 0,17 et 0,74 ± 0,08). (2) L'effet est complet dès le premier règlement
et ne s'efface pas en 10 à 13 semaines : aucun arbitrage mesurable ne referme un écart de design dans la fenêtre ; le
prochain changement de formule le fait. (3) Les changements observés ont fermé des écarts (KuCoin : −3,5 → +0,1 pb/jour sur les coins les plus
touchés) sans en créer. Radar : la vitesse d'entrée ne compte pas (Z_max 6 à 13 mois) ; la taille face aux coûts et le
préavis de 5 à 11 jours des annonces comptent. Pas de voie forward proposée. Design committé avant toute estimation.

## Design (written and committed before any effect was estimated)
**Question.** When a venue changes its funding formula, how much do the funding paid by longs, the cross-venue gap
and the share of settlements at the floor move, against the same coins on venues that did not change? Does the move
equal the mechanical prediction of `lab/funding_math.py`, and how fast does it fade afterwards (the arbitrage
response)? Descriptive causal work: no round, no lane, no ids, nothing frozen. Data rows dated before 2026-10-01 only.

**Events** (`docs/reviews/design_causal_20261222/events.csv`, 13 rows with URL and fetch time; batch lists in
`kucoin_batches.csv`, copied from the announcements):

| Id | Venue (type) | Change | Effective (UTC) | Source | Estimated |
|---|---|---|---|---|---|
| E1 | Hyperliquid (DEX) | inner clamp ±0.03% → ±0.05% per 8 h | 2023-12-11 23:00 | venue fundingHistory (premium and rate side by side, fit exact to 6e-11; FUNDMATH, `lab/funding_math.py:113`); docs give only 0.05%, no announcement found | yes |
| E2a/b/c | KuCoin (CEX) | new algorithm: linear MA of mid premium + interest → impact premium with the ±0.05% dead band | 2026-06-01 08:00 (140 contracts), 06-22 08:00 (227), 07-13 08:00 (all remaining) | three KuCoin announcements with contract lists | yes (staggered) |
| E3a/b | KuCoin | per-settlement rate ÷ (8/N) on 1, 2, 4 h contracts; 8 h unchanged | 2026-07-14 08:00 (15 contracts), 07-24 08:00 (rest) | two KuCoin announcements | yes |
| E4 | Kraken PF_ (CEX, EEA MTF) | hourly cap ±0.25% → ±0.50% | 2026-06-02 | Kraken MTF page states ±0.50%/h (undated); date = first exact 0.5% prints | yes |
| E5 | KuCoin | MA window fixed → sliding | 2026-01-09 | announcement | no: no formula-level prediction |
| E6 | KuCoin | base interest of stock-index and some perps | 2026-09-24 | announcement | no: one week before the cut |
| E7 | OKX | formula update (÷ 8/N) | 2026-10-28 | help page | no: after the cut |
| E8 | Bybit | per-interval rescaling | 2026-11-24..12-01 | announcement | no: after the cut, no Bybit data (403) |
| E9 | Binance, OKX, Gate, Bitget | per-contract interval moves 8 ↔ 4 ↔ 1 h | per contract | settlement timestamps | no: assignment follows the contract's own extreme funding |
| E10 | Kraken | 4 h → 1 h, cap 0.1% → 0.25% | 2022-09-29 | Kraken MTF page | no: before the panel |

**Breaks in the data.** For each venue, the weekly venue-level floor share and mean funding get an OLS-CUSUM test
(sup |S_k| / (σ̂ √n), σ̂ the Bartlett long-run sd, against the Brownian-bridge 5% value 1.358), with binary
segmentation (at most 5 breaks, segments of at least 4 weeks). A break within ±2 weeks of a listed event confirms it;
an unmatched break is reported and never used as an event.

**Outcomes** (coin × week; weeks start Monday 08:00 UTC, the KuCoin effective time; bp a day per unit notional;
positive = longs pay):
- F, funding paid by longs on the venue: the week's settled rates summed, divided by the days covered;
- G, the cross-venue gap F_venue − F_Binance for the same coin;
- S, the share of the venue's settlements at its in-band print (I × N/8 on KuCoin, 1.25e-5 per hour on HL), and for
  Kraken the share at the cap (|rate| ≥ 0.25%/h);
- |G|, the absolute weekly gap, which is what a carry book could collect before costs.
OI and volume are secondary outcomes where the pool holds them (Kraken OI in `kraken_analytics_20261222`, volume in
`panel_bars_daily`); if not computed, the review says so.

**Estimators.**
- **Staggered E2** (3 cohorts): Callaway and Sant'Anna (2021, arXiv 1803.09015) group-time effects without covariates,
  ATT(g,t) = (Ȳ_g,t − Ȳ_g,g−1) − (Ȳ_C,t − Ȳ_C,g−1), with the universal base week g−1 for leads and lags. In this
  no-covariate case it coincides with Sun and Abraham's (2021, arXiv 1804.05785) interaction-weighted estimator.
  Main controls C: never-treated units, the same coins on Gate, OKX and Bitget (each against Binance). Robustness:
  not-yet-treated KuCoin contracts (event weeks they cover). Dynamic effect θ(e) = Σ_g w_g ATT(g, g+e), w_g ∝ cohort
  size. KuCoin 8 h contracts only, because E3 changed the 1, 2 and 4 h contracts from 07-14.
- **E3**: treated = KuCoin 4 h contracts migrated in E2a/E2b, controls = KuCoin 8 h contracts migrated in E2a/E2b
  (the same venue's untreated contracts); cohorts 07-14 and 07-24.
- **Single-date E1 and E4**: the same estimator with one cohort. Controls: the same coins on venues without a change
  in the window (E1: OKX, Gate, Bitget, KuCoin, MEXC; E4: HL, OKX, Gate, Bitget, MEXC; KuCoin excluded for E2a).
- **Synthetic control** (Abadie, Diamond and Hainmueller 2010, JASA 105:493) for E1 and E4: treated series = the
  venue's coin-average G by week, donors = the control venues' coin-average G, weights w ≥ 0 summing to 1 fitted on
  pre weeks; inference by placebo in space (rank of the post/pre RMSPE ratio).
- **Naive static TWFE** (Y = α_i + λ_t + βD_it) beside CS for E2, as the Goodman-Bacon (2021) comparison.

**Inference.** Wild cluster bootstrap by coin: each coin's summed influence function on ATT(g,t) is multiplied by
Webb six-point weights (B = 1,999; all units of one coin share the weight). Pointwise 95% CIs and a sup-t band.
Pre-trend test: bootstrap Wald of θ(e) = 0 for e ≤ −2. With one treatment date, common weekly shocks are absorbed by
the control venues; any remaining cross-coin calendar correlation is not modelled.

**Mechanical prediction** (each treated contract's pre-period settlements, premium unchanged, `lab/funding_math.py`):
- E1: invert the hourly premium from the settled rate under ±0.03% (exact outside the band), recompute under ±0.05%:
  Δ = 24 × [hyperliquid_rate(P, damper 0.05%) − hyperliquid_rate(P, damper 0.03%)].
- E2: P = old rate − 0.01% (mid premium as proxy for the impact premium): Δ = 3 × [floor_band(P) − (P + 0.01%)].
- E3: invert P from the 4 h rate under the E2 form (in-band print 0.005%): Δ = 6 × [floor_band(P)/2 − f_old].
- E4: Δ = 24 × E_post[r − clip(r, ±0.25%)], the part of post-period hours the old cap would have cut.

**Windows.** Weeks −8..+16 around each event; E2 and E3 post windows stop at the week starting 2026-09-21.

**Arbitrage response.** θ(e), e ≥ 0, is fitted as θ_∞ + (θ_0 − θ_∞)·2^(−e/h) by least squares over a grid of h
(0.25 to 52 weeks); h is the half-life, with a CI from the bootstrap draws. A realized effect equal to the mechanical
one that does not fade within the window means arbitrage did not close the gap.

**Radar rule (formula fixed now).** A new design gap of size θ_0 (bp a day per unit notional) that fades with
half-life h days is worth V(Z) = θ_0 · (h/ln 2) · 2^(−Z/h) after an entry delay of Z days. It covers a round-trip
cost c when Z ≤ Z_max = h · log2(θ_0 · h / (c · ln 2)). With no measurable fade, the value is θ_0 per day held.

**Venue types.** One estimable event per type: DEX (E1), CEX outside the EEA (E2, E3), EEA-regulated CEX (E4).

## Results (estimated after the Design commit 334f78bc7; B = 1,999, seed 20261222)
Code `scripts/design_causal.py`, tests `tests/test_design_causal.py` (15 pass), outputs `docs/reviews/design_causal_20261222/`
(`summary.json`, `att_event_time.csv`, `breaks.csv`, `mech_*.csv`, `synth_*.csv`), panels `data/design_causal_20261222/`. Deviations:
- E4 keeps the Design's 2026-06-02 (last exact 0.25% print 06-02 06:00 UTC; 10 contracts beyond 0.25% that day); the
  first exact 0.5% print, 2026-04-15, is PF_MELANIAUSD with its own wider cap (dropped). Bitget/MEXC lack 2023 rows.
- Added after seeing E1's base week (a premium spike): a pre-mean base (weeks −8..−1), a coin-level mechanism test
  (each coin's DiD on its own prediction, same-coin controls, HC1 se), and same-venue matching of breaks.

**Average post effect against the formula** (bp a day per unit notional; S as a share; treated / control units):

| Event, outcome | Formula | ATT, base g−1 [95% CI] | ATT, pre-mean base | Pre-trend p | Coin slope (se), n |
|---|---|---|---|---|---|
| E1 HL, S (110 / 282) | +0.184 | +0.239 [0.206, 0.273] | +0.188 [0.164, 0.211] | 0.0005 | — |
| E1 HL, G | −2.85 (post premiums: −3.22, bounds −5.30..−1.13) | −4.25 [−6.14, −2.36] | +0.19 [−1.31, 1.68] | 0.0005 | 1.04 (0.17), 77 |
| E2 KuCoin, S (131 / 357) | +0.739 | +0.633 [0.590, 0.677] | +0.621 [0.582, 0.659] | 0.0005 | — |
| E2 KuCoin, G | +1.20 | +1.69 [0.82, 2.56] | +0.96 [0.29, 1.63] | 0.0025 | 0.74 (0.08), 130 |
| E2 KuCoin, F | +1.20 | +2.75 [1.45, 4.05] | +0.90 [0.19, 1.61] | 0.001 | 0.86 (0.09), 131 |
| E2 KuCoin, abs. gap (pre level 4.33) | — | −2.12 [−2.71, −1.53] | −2.06 [−2.45, −1.67] | 0.07 | — |
| E2 KuCoin, G, not-yet-treated controls (e ≤ 5) | +1.20 | +1.05 [−1.43, 3.54] | — | 0.88 | — |
| E3 KuCoin 8/N, G (210 / 103, daily) | +1.46 | +1.51 [0.51, 2.50] | +1.20 [0.33, 2.07] | 0.43 | 0.09 (0.05), 207 |
| E4 Kraken cap, G (158 / 672) | +0.78 | +1.62 [−1.18, 4.41] | +2.31 [−0.90, 5.52] | 0.69 | 0.16 (1.00), 146 |
| E4 Kraken cap, share beyond 0.25%/h | 0 | +0.0004 [−0.005, 0.006] | −0.008 [−0.015, −0.001] | 0.0025 | — |

- E1 abs. gap −2.05 [−3.09, −1.00] (pre-mean); E3 F +1.48 [−1.88, 4.84]; static TWFE on E2: G 1.39, F 1.25, S 0.63.
- Synthetic control: E1 post gap +3.18 (KuCoin weight 1.0, placebo p 0.50, 4 units); E4 −1.82 (MEXC 1.0, p 0.60, 5
  units): nothing detected. Kraken: 1.67% of coin-hours sat at ±0.25%/h before E4, 0.84% printed beyond it after.

**Dynamic effects θ(e) by week relative to the change** (base week −1; 95% CI in brackets):

| e | −8 | −4 | −2 | 0 | 2 | 4 | 8 | 12 | 16 |
|---|---|---|---|---|---|---|---|---|---|
| E2 S | +0.04 | −0.03 | +0.01 | **+0.66** | +0.67 | +0.64 | +0.64 | +0.65 | +0.51 |
| E2 G | +0.25 [−1.0, 1.5] | +1.10 [−0.2, 2.4] | +0.72 [−0.2, 1.6] | **+2.09** [1.1, 3.1] | +2.31 [1.2, 3.5] | +2.01 [1.0, 3.0] | +2.36 [1.4, 3.3] | +2.29 [1.2, 3.4] | +0.32 [−1.1, 1.7] |
| E2 abs. gap | −1.02 | +0.10 | +0.13 | **−1.70** [−2.4, −1.0] | −1.72 | −2.16 | −1.97 | −2.11 | −1.92 |
| E1 S | +0.13 | +0.02 | +0.07 | +0.06 | +0.09 | **+0.33** | +0.18 | +0.22 | +0.38 |

E3's G by week from 07-14: +0.45, +1.07, +0.90, +1.37, +1.90, ... +2.64 (week 10). **Breaks** (`breaks.csv`): confirmed
KuCoin's S on 2026-06-22 (E2b) and Kraken's beyond-cap share on 06-16 (E4); unconfirmed, never used: HL's S on 2024-01-01
(3 weeks after E1), April 2026 mean funding on KuCoin, Gate, OKX and Binance at once (no announcement), OKX's S on 06-08.

## Interpretation
1. **The formula predicts the mechanism.** The in-band share moves as predicted (E1 +0.19 for +0.18, E2 +0.62 for
   +0.74); coin by coin the gap change follows the prediction (slope 1.04 ± 0.17 E1, 0.74 ± 0.08 E2: below 1 fits
   proxy errors or a partial premium response). E2's average G is +0.96 to +1.69 for +1.20; E4 is null as predicted.
   By E2 cohort (06-01 / 06-22 / 07-13), same-coin DiD 0.15 / 1.28 / 2.28 against 0.84 / 1.00 / 2.12 predicted; the
   pooled-control CS cohort means (0.25 / 3.52 / 2.00) carry control composition. E3's average (+1.51 for +1.46) is not
   backed coin by coin (slope 0.09 ± 0.05). E1's averages are not credible: pre-trends reject (p 0.0005), since HL's
   gap reacts to the premium path differently from the controls by design.
2. **Speed: immediate, then no fade.** E2's full effect is there in week 0 (S +0.66, abs. gap −1.70) and stays; the dip
   in weeks 14-16 is composition (only cohort 06-01, whose own effect is 0.0 to 0.4 throughout). 99% of bootstrap draws
   put G's half-life at the grid top (52 weeks), E3 64%; the lower bound is the window, 13 weeks (E2) and 10 (E3).
   Not-yet-treated controls give +0.10 (±4.1) by week 4, so the two control groups disagree after week 3. Non-EEA CEX:
   more than 13 weeks; DEX (E1) and EEA CEX (E4): not identified.
3. **The changes closed existing gaps; none opened one.** On E2's 70 coins with a predicted change of at least 3 bp/day,
   the signed gap was −3.54 bp/day in the 8 weeks before (KuCoin's linear form passed its premium through) and +0.07 in
   the 12 after (daily sd 0.86, AR(1) 0.32). Gaps set by a formula persist (inside a band the rate is pinned whatever the
   premium does); the venue's next change closes them at once.
4. **Radar.** V(Z) = θ_0 (h/ln 2) 2^(−Z/h) with h at its 91-day lower bound: a gap is worth θ_0 per day held, and
   Z_max = h log2(θ_0 h / (c ln 2)) = 218 days at θ_0 = 1.2 bp/day, c = 30 bp (180 to 271 for c = 40 to 20; 338 at
   θ_0 = 3). Speed does not bind; size does: 1.2 bp/day per unit notional is 0.6 of a 1x two-leg stake, under the T-bill
   (1.13) and the bar (1.52); 90-day net 0.76 / 0.87 / 0.98 at c = 40 / 30 / 20. Notice binds too: KuCoin published its
   five changes 5.1 to 11.2 days ahead (search-index times). The radar should rerun `lab/funding_math.py` on each
   formula announcement and exit, inside that window, the gaps the change will close. E1 is the historical analog of
   the Orderly clamp gap (R620): funding followed the clamp formula coin by coin.
5. **No forward-lane proposal**: the changes closed gaps; the half-life exceeds every window (one-event MDE 0.32 bp/day).

## Limits and what was not checked
- Not computed or read: OI and volume, Bybit (no data), OKX's 2026-10-28 change, rows from 2026-10-01, OKX's 2023
  formula (S 0 throughout E1). Predictions use settled rates (mid premium for KuCoin's impact premium; E3 assumes in-band
  prints unchanged; E4 uses post-period hours). Clusters are coins with 1 to 3 treatment dates per event, so shared
  calendar shocks are absorbed only by the controls; cohort weights are treated as fixed; KuCoin chose its batches.
  No second source for KuCoin's rates (in-band prints start on the announced dates: a consistency check only).
