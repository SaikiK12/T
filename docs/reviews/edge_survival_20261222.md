# Edge survival: the life cycle of cross-venue funding-gap episodes (EDGESURVIVAL, 2026-12-22)

## Résumé (français)
- **Vie d'un écart.** 279 592 épisodes (écart de funding entre deux venues au-dessus du coût, 2021-01..2026-09) : vie
  médiane 5 jours (design 7, inverse 5, niveau 5) ; la moitié meurt en 5 jours avec −9 bp de carry pour 20 bp
  d'aller-retour. Les vies raccourcissent en 2025-2026 par des retournements de signe.
- **Forme du risque.** Il monte jusqu'au jour 3 puis baisse avec l'âge (Weibull k 0,83-0,91 < 1, log-logistique
  meilleur) : un écart qui a tenu une semaine vit encore 16 jours en moyenne, à 30 jours encore 30.
- **Sortie dynamique (arrêt optimal avec un hasard).** Elle ne se déclenche jamais : le carry attendu du lendemain
  reste positif à tout âge. Résultat égal à « tenir jusqu'à la fermeture » : 2,69 / 0,68 / −1,33 bp/jour par
  jour-position à 1x/2x/3x, contre 3,49 / 2,60 / 1,71 pour la règle statique de R275.
- **Pourquoi.** On perd à l'entrée (aller-retour payé sur des pics de 3 jours), pas en tenant trop longtemps. R275
  attend déjà que l'écart ait vécu. Entrer à 14 jours (trouvé après lecture) ne bat R275 que de 0,16 bp/jour à 2x
  (puissance 0,08 en 90 jours) : pas de proposition, rien de gelé, aucun id utilisé.

## Definition (committed before any survival statistic)
Descriptive, on seen data only (gate 0). No round id unless a proposal is frozen. Code: `scripts/edge_survival.py`.

**Units and data.** lab/funding_math.py's units: funding per day as a fraction of notional, quoted in bp/day per unit
of notional on each leg; a positive rate means longs pay. Rows of `data/allvenue_funding/panel_funding_hourly.parquet`
with `hour` < 2026-10-01 00:00 UTC (filtered at read time), identity guard `ref` or `pass`, complete UTC days only (24
hourly rows summed, as `scripts/funding_gap_map.py`). Assets: Binance USDT-M perps only (no `X:` keys), so every reserved
long tail of docs/GATES.md and docs/GATES_ADDENDA.md (Gate, MEXC-only, KuCoin, dYdX, Lighter, Kraken contracts without a
Binance perp) is out by construction, and the panel holds no 2020 row. Perp series flagged `reuse`, `redenom`,
`multiplier`, `jump`, `xvenue_break`, `relisted` or `rename_candidate` in `data/identity_guard_20261222/flags.csv` are
dropped. Binance prices are read only before 2026-09-30 (R200 reserves them from that day, radar denylist).

**Pair.** (coin, long venue L, short venue S), ordered: the two directions are two pairs. Perp venues of the panel:
binance, okx, okx_xperp, bitget, gate, mexc, kucoin, dydx, kraken, lighter, hyperliquid, deribit, bitfinex.
- Daily differential g_d = r_S(d) − r_L(d): what the short collects minus what the long pays, per unit leg notional.
- Signal m_d = mean(g_{d−2}, g_{d−1}, g_d), on three consecutive days where both legs have complete days.
- Cost per side c_v = the venue's taker fee in `lab/allvenue.FEES` (perp rows, read 2026-12-21; no `lab/cost_map.py`
  exists). Round trip RT = 2 (c_L + c_S) bp per unit leg notional (`radar.round_trip_bp` without book walks).
- Opening threshold θ = RT/14 + 1 bp/day (Binance/Hyperliquid 2.36, Kraken/Hyperliquid 2.36, Lighter/Bitfinex 1.00).

**Episode.**
- Opens on day o: the first day with m_o > θ after a day with m_{o−1} ≤ θ in the same unbroken run of days. A run that
  starts above θ is left-censored: that episode is dropped and counted.
- Closes on day c > o, the first day with m_c < 0. Cause: **reversal** if m_c < −θ, else **convergence**.
- Censored at the last day of the run when it does not close: the data end (2026-09-30), a missing day on either leg,
  or a delisting. Life T = c − o (or last − o) in days; T = 0 (opened on a run's last day) is dropped and counted.
- A closed pair can open a new episode later; episodes of one pair are clustered in the inference.

**Covariates** (at opening, except tv = time-varying, each day's value known the day before):
- gap at opening m_o (bp/day);
- design class, `scripts/radar.py` `mechanism()` on `interest_of()` defaults (Kraken, Deribit, Bitfinex, dYdX: no
  interest term; the rest 0.01%/8h): **design** (long without interest, short with), **inverse**, **level** (same design);
- younger venue's age (years since the venue's start: Kraken's earliest `listed_ms`, else its first complete day;
  binance, okx, gate, kucoin, mexc, bitget and bitfinex are taken as started on or before 2021-01-01, a lower bound);
- coin listing age, log(1 + days since the coin's first complete day in the panel; on or before 2021-01-01 is a bound);
- market funding level (tv): median over Binance perps of the daily funding, bp/day;
- BTC 30-day realised volatility (tv): annualised sd of BTCUSDT daily log close returns, Binance bars;
- open interest: not held in the panel (bars hold volume only), so not used;
- other venues listing the coin (tv): venues with a complete day for the coin, minus 2;
- calendar year of opening.

**Estimators** (numpy/scipy; lifelines and statsmodels are not installed, so every estimator has a known-answer test
in `tests/test_edge_survival.py`, Freireich/Gehan leukaemia data). Time scale: episode age in days.
- Kaplan-Meier with Greenwood intervals: median life by class and by opening year.
- Cox proportional hazards in counting-process form with the tv covariates, Efron ties; sandwich standard errors
  clustered by pair and by opening week, the larger reported; proportional-hazards check by the Grambsch-Therneau test
  on Schoenfeld residuals (rank of time).
- Weibull and log-logistic by maximum likelihood with interval censoring (a death on day T lies in (T−1, T]).
  Weibull shape k < 1: the hazard falls with age.
- Competing risks: Aalen-Johansen cumulative incidence of convergence and reversal; cause-specific Cox.
- Remaining life at age a: e(a) = ∫_a^∞ S(u) du / S(a), Weibull and Kaplan-Meier restricted to 365 days.

**Gate 0 (seen data).** Enter at day o's close, earn g on days o+1 to the exit day, exit at that day's close. Net per
episode = Σ g − k·RT, k = 1, 2, 3. Three rules on the same pairs and cost function:
- (a) hold to close: exit on day c (or at censoring);
- (b) hazard exit: also exit at the first age a where the class's expected carry of the next day given survival,
  E[g_{o+a+1} | T > a], is below zero; the in-sample best cap age per class is reported beside it;
- (c) R275's static rule (`experiments/xfund_v1/PREREG.md:75-92`), per pair, no slots: enter when the trailing 14-day
  mean ≥ 5%/yr (1.37 bp/day), exit when it is below half that, or undefined.
Inference by calendar day: the daily sum over open positions, Newey-West t. A pair at 1x posts 2 units of capital per
unit leg notional; cash 1.13 bp/day and the stake bar 1.52 bp/day are per unit of capital.

**Sensitivity grid** (written before the run): opening threshold θ/2, θ, 2θ × reversal threshold θ/2, θ, 2θ, 9 cells;
per cell: episodes, Kaplan-Meier median, Weibull k, reversal share, gate-0 net of rule (a) at 2x cost.

## Results (computed after commit 8d80006d3; outputs in `docs/reviews/edge_survival_20261222/`)
**Population.** 279,592 episodes on 28,998 ordered pairs (4,924 series): 176,319 closed by convergence, 84,591 by
reversal, 18,682 censored (12,668 at a break, 6,014 at the data end); 21,272 left-censored and 2,415 zero-life openings
dropped. Mean round trip 20.1 bp, opening gap 6.2 bp/day. 141,540 open in 2026 (Kraken, MEXC, Lighter and Bitfinex
histories start in 2025-2026 here). Median by opening year 8, 6, 7, 8, 6, 5 days; reversal share 26, 19, 24, 16, 30, 40%.

**Kaplan-Meier and parametric fits** (`km_param.csv`; days; e(a) = mean remaining life at age a, KM to 365 days):
| Group | Episodes | Median [95%] | S(30) | Weibull k (se) | Log-logistic β | Reversal share | e(0) | e(7) | e(30) | e(90) |
|---|---|---|---|---|---|---|---|---|---|---|
| design | 31,692 | 7 [7, 7] | 0.11 | 0.826 (0.004) | 1.41 | 0.36 | 14.7 | 20.5 | 37.4 | 65.9 |
| inverse | 28,768 | 5 [5, 5] | 0.04 | 0.907 (0.004) | 1.68 | 0.37 | 9.1 | 13.4 | 33.0 | 86.9 |
| level | 219,132 | 5 [5, 5] | 0.07 | 0.851 (0.001) | 1.52 | 0.31 | 11.1 | 16.1 | 29.1 | 49.1 |
| both legs EEA | 17,624 | 6 [6, 6] | 0.08 | 0.885 | 1.54 | 0.35 | 12.7 | 18.4 | 40.8 | |
| Kraken > Hyperliquid | 1,297 | 6 [5, 6] | 0.07 | 0.869 | 1.47 | 0.49 | 10.3 | 14.1 | 20.9 | |
| Binance > Hyperliquid | 4,240 | 9 [8, 9] | 0.17 | 0.845 | 1.40 | 0.18 | 18.2 | 23.1 | 32.4 | |

- **The hazard is hump-shaped, then falls with age.** All classes: 0.065 a day at age 1, 0.104 at 2, 0.198 at 3 (partly
  mechanical: the 3-day mean forgets the opening day then), 0.131 at 5, 0.091 at 10, 0.050 at 30, 0.030 at 90. Weibull
  k < 1 in every class (≥ 1 only for inverse 2022, 1.02, n 429); the log-logistic fits better everywhere (AIC lower by
  3,818, 5,358 and 33,330) and its β > 1 is the hump. After the first week, a gap that has lasted lasts longer.
- **Reversal is an early death** (hazard 0.079 at age 3, 0.009 at 30); Aalen-Johansen at 365 days: 0.68 / 0.32.

**Cox model** (`cox.csv`; 2,800,881 episode-day rows, 260,826 events, age censored at 365 days). Hazard ratio per 1 sd
(classes against level, years against 2021), 95% interval from the larger of the pair- and week-clustered sandwich:
| Covariate (sd) | All causes | Convergence | Reversal |
|---|---|---|---|
| log gap at opening (0.59) | 1.03 [1.02, 1.05] | 0.82 [0.81, 0.83] | 1.32 [1.29, 1.34] |
| design class | 0.90 [0.86, 0.93] | 0.75 [0.72, 0.78] | 1.28 [1.19, 1.39] |
| inverse class | 1.25 [1.20, 1.31] | 1.15 [1.11, 1.19] | 1.53 [1.41, 1.66] |
| younger venue's age (1.6 y) | 1.09 [1.07, 1.11] | 1.10 [1.08, 1.12] | 1.09 [1.06, 1.12] |
| log coin listing age (1.07) | 0.95 [0.94, 0.96] | 0.99 [0.98, 1.00] | 0.88 [0.87, 0.89] |
| market funding, tv (3.2 bp/day) | 0.98 [0.96, 1.00] | 0.95 [0.92, 0.97] | 1.06 [1.04, 1.08] |
| BTC 30-day vol, tv (0.15) | 1.01 [0.99, 1.03] | 1.00 [0.98, 1.02] | 1.04 [1.01, 1.07] |
| other venues listing, tv (2.1) | 0.99 [0.97, 1.01] | 1.08 [1.06, 1.10] | 0.83 [0.80, 0.85] |
| year 2025 / 2026 | 1.23 / 1.36 | 0.86 / 0.82 | 2.74 / 3.87 |

- **Drivers.** A large opening gap is a spike: it converges slower and reverses more. Gaps on a young venue and on old
  coins live longer; more venues listing the coin speed convergence and prevent reversals. The shorter lives of
  2025-2026 come from reversal (2.7 and 3.9 times 2021's hazard). Old venues' ages are lower bounds.
- **Proportional hazards are rejected** (Grambsch-Therneau global χ² 2,455, 13 df), as any drift is at 260,826 events;
  the largest time-rank correlations are small (other venues 0.065, opening gap 0.048, 0.10 for reversal).

## The hazard exit as optimal stopping
Alive at age a with covariates x, the next day pays g_{a+1} (death day included) and the episode dies that day with
hazard h(a+1 | x). Let m(a+1) = E[g_{a+1} | T > a, x], κ the opportunity cost of capital per day, c the exit cost and
V(a) the value of holding: V(a) = max{ −c , m(a+1) − κ − h(a+1) c + (1 − h(a+1)) V(a+1) }. With W = V + c,
  **W(a) = max{ 0 , m(a+1) − κ + (1 − h(a+1)) W(a+1) }**: exit at the first age where the second term is negative.
The exit cost leaves the hold decision (both branches pay it); it enters at entry (iff W(0) > RT) and in a switch to a
new episode B (iff W_B(0) − RT_B > W_A(a)). When m − κ falls with age, exiting at the first a with m(a+1) < κ is optimal.

## Gate 0 (seen data, in sample; `gate0.csv`, `carry_by_age.csv`, `power.json`)
Net bp/day per position-day per unit leg notional, after lab/allvenue taker fees x 1/2/3 (NW t of the daily sum):
| Rule | Trades | Days held | 1x | 2x | 3x |
|---|---|---|---|---|---|
| (a) hold to close | 279,592 | 10.0 | 2.69 (9.5) | 0.68 (3.1) | −1.33 (−4.5) |
| (b) hazard exit, κ = 0 or cash at 1x (2.26) | 279,592 | 10.0 | 2.69 (9.5) | 0.68 (3.1) | −1.33 (−4.5) |
| (c) R275 static, no slots | 121,745 | 22.6 | 3.49 (10.4) | 2.60 (9.1) | 1.71 (6.9) |
| (d) enter at age 14, post hoc | 50,225 | 18.3 | 3.96 (11.9) | 2.83 (10.0) | 1.69 (6.7) |

EEA legs: (a) 4.42 / 2.76 / 1.10, (c) 4.98 / 4.25 / 3.53. Kraken > HL: (a) 5.02 / 2.96 / 0.90, (c) 5.45 / 4.77 / 4.09.
- **The hazard exit never fires:** the next-day carry given survival stays positive at every age (lowest, past 240 days:
  2.8 / 1.7 / 1.7 bp/day), so W > 0; κ at cash exits past 240 days only (0.68 unchanged); best cap in sample: none.
- **Money is lost at entry.** 49.5% of episodes die within 5 days with a mean carry of −9.0 bp against a 20.2 bp round
  trip. R275's 14-day trailing entry already waits for age and trades less. Rule (d), found after reading (a) to (c),
  beats R275 by 0.16 bp/day at 2x over the last two seen years (sd 1.89, AR(1) 0.46): power 0.08 at half that over 90
  days (MDE 0.81). Rule (d) alone has power 0.65 at half its effect, below the 0.7 bar.
- Per unit of capital at 1x leverage, halve: R275 at 2x is 1.30 against cash 1.13 and the bar 1.52, before the 0.18
  shrinkage (docs/reviews/truth_math_20261222.md). R510 measured Kraken at 18 bp per leg-side (3.6 x its fee): read 3x.
- **Sensitivity** (`sensitivity.csv`): opening at θ/2, θ, 2θ: 365,166 / 279,592 / 180,787 episodes, median 5 / 5 / 6,
  k 0.83 / 0.85 / 0.87, hold at 2x −0.37 / +0.68 / +2.44 (t −1.8 / 3.1 / 7.3); reversal at θ/2, θ, 2θ relabels 52 / 32 / 17%.

**Decision.** No proposal. The dynamic exit adds nothing on seen data, and the only better rule is R275's mechanism
under another name, too close to it to test. Nothing frozen, no id used, no reserved batch claimed.

## For the allocator, and what was not checked
`halflife_by_class.csv` gives each class's episode half-life (KM and Weibull medians, k): lives of single opportunities
in days, not the decay of a book's mean edge (CARRY_KHL `half_life_months` 3.9); `lab/allocator.py` reads neither.
Not checked: open interest (not held); Fine-Gray (cause-specific hazards and Aalen-Johansen only); the switch rule under
a slot limit; spreads beyond taker fees; per-venue frailty; the panel's daily sums (CARRYAUDIT matched them to a clean
room, docs/reviews/carry_audit_20261222.md).
