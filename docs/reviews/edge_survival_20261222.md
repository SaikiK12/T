# Edge survival: the life cycle of cross-venue funding-gap episodes (EDGESURVIVAL, 2026-12-22)

## Résumé (français)
À remplir après le calcul. Rien au-dessous de « Definition » n'a été calculé quand cette section a été validée.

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

## Results
Not computed when the Definition was committed.
