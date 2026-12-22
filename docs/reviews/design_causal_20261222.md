# Funding design changes as natural experiments: event-study DiD (DESIGNCAUSAL, 2026-12-22)

**Résumé (français).** À compléter après l'estimation ; la section Design ci-dessous est écrite et committée avant
toute estimation d'effet.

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
