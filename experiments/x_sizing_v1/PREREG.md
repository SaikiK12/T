# PREREG: x_sizing_v1, sizing the real two-direction Kraken/Hyperliquid carry book (CPPI, collateral pre-positioning, exact Kelly, barbell)

Freeze with `lab.prereg.freeze()` before running anything. After that this file is never edited.

- **Registry id:** R871
- **Owner (single writer):** Kiro unit SIZING, branch `kiro/w7-sizing`
- **Date registered (UTC):** 2026-12-23

Rounds: R871 (T1, M930), R872 (T2), R873 (T3, M938), R874 (M934 barbell, an allocation read). Ids reserved for this
unit and not used here: R875-R879. Forecasts F330-F339 (written before the run in `registry/forecasts.csv`).
Gate 0 on seen data only. Every venue-derived row is read only before 2026-10-01, filtered at read time (pyarrow
filters on `t`; the CSV files are streamed and a row past the cut is never parsed). No reserved sample is read.

## The book (Step 0)
- R275's rule on Kraken + Hyperliquid in both directions, as committed by R508:
  `experiments/xfund_eea_v1/results/daily.csv` (rows with `date < 2026-10-01`: 297 days, 2025-12-08..2026-09-30) and
  `trades.csv` (a trade is used only if its exit day maps to a date < 2026-10-01; open trades at the cut are counted
  in the daily series but not in the per-trade decomposition).
- Daily return at leverage l (leg notional / account equity, both accounts at l) and cost c per leg:
  r_t(l, c) = l (gross_t - c legs_t) / 40 (lab.xfund.net, 20 slots). Costs c = 7 / 14 / 21 bp (1x / 2x / 3x); the
  2x row (14 bp) is the primary, the measured legs average 12.8 bp (Kraken 18, HL 7.6).
- Decomposition (description only, no test): per closed trade, price = gross - funding; design part = s_H x 3 bp/day x
  days held (Hyperliquid's interest term 0.01%/8 h; s_H = +1 when Hyperliquid is the short leg, -1 when it is the
  long; the clamp is not modelled); level part = funding - design. Reported by direction in bp/day of book capital.
- Mixed accounts: each day the Kraken account holds +1/20 (Kraken long) or -1/20 (Kraken short) of its gross notional
  in each open coin, the Hyperliquid account the opposite. The intraday path of each account is built from hourly
  closes (`data/tail_evt_20261222/kraken_trade_1h`, `hl_1h`; the Kraken series stands in for HL where HL has no file),
  from the previous 24:00 UTC close; adverse excursion X = max(0, -min over the day's hours of the account return).
  Counterfactual for contrast: the same coins and days, all Kraken-long / HL-short.
- Leg tails per side (TAILEVT's code, `lab.tail_evt`): AR(1)-GARCH(1,1) QML on each account's daily return, GPD above
  the 90th percentile of the standardized adverse moves (`TailModel(frac=0.10)`); per-day exceedance probability of
  a move x = mean over days of sf((x + mu_t) / sigma_t). If the GARCH fit fails, the unconditional `TailModel` on X.
- Band rule on the mixed book (REBALANCE's operating rule): daily check, re-centre (`lab.rebalance.centre_split`)
  when either account's distance is below 0.6 of the centre distance, 1 USD a transfer; replayed at 1, 1.5, 2, 3x
  with maintenance 5% (Kraken) and 16.67% (Hyperliquid), population.csv mm_long / mm_short.

## T1 (R871, M930): CPPI on the carry book
- Rule: exposure E_t = min(m (NAV_t - F_t), L_max NAV_t), floor F_t = 0.9 x running peak of NAV (ratchet), daily, m in
  {3, 4}, L_max 3. Leverage l_t = E_t / NAV_t applied to day t + 1's r(1, c).
- Every exposure change pays 25.6 bp per unit of leg notional traded on both legs (CASCADE / TAILEVT `COST`), i.e.
  0.00128 x |l_t - l_{t-1}| of NAV; REBALANCE's transfer cost (`research/allocator/transfer_costs.json`, 10k EUR row,
  linear in l between rows, 0 at l 0) is charged daily.
- Comparators: (a) constant leverage at the CPPI's own mean exposure (the matched test); (b) constant l in
  {1, 1.25, 1.5, 2}; (c) secondary: CPPI with m set so that its mean exposure equals each l in (b) (bisection on m).
- Report per book: E log growth (bp/day), daily skew, max drawdown, worst calendar month, the 99% one-year loss
  (stationary block bootstrap, block 13 days, 20,000 years, plus the per-side account liquidation jumps of Step 0 at
  the day's leverage), and gap risk: days with NAV below the floor.
- **PASS0** if, for m = 3 or m = 4 (Holm over the two), the CPPI's daily log growth minus the matched constant book's
  has one-sided NW t (lag 10, days as clusters) >= 1.645 after Holm, and its 99% one-year loss is not larger. Else
  NULL0. MDE (one-sided 5%, 80%, cited sd 16.67 bp/day at 1x from R508's NW t 7.39 on 343 days, 297 days): 1.2 bp/day
  if the difference has half the 1x sd, 2.4 at the full 1x sd.

## T2 (R872): collateral pre-positioning on G3
- G3: CASCADE's Kraken liquidation-share z (`experiments/x_cascade_v1/results/gauges_coin.csv.gz`, t < 2026-10-01),
  the median across the coins the book holds on day t, known at 24:00 UTC of t - 1. Trigger: G3 above its trailing
  365-day 90th percentile (at least 60 prior values), computed on the cross-coin median of all coins.
- Policy: REBALANCE's band rule, plus on trigger days one re-centre transfer (1 USD) when the split is off-centre by
  more than 1% of the total; positions unchanged. Compared with the band rule alone at 1.5, 2 and 3x on (i) the real
  mixed book and (ii) REBALANCE's one-direction 20-coin basket (`data/tail_evt_20261222/kraken_mark_1d`, the coins
  REBALANCE used) on 2024-01-01..2026-09-30.
- Outcomes: near-liquidation days (closest adverse move >= 0.8 of either distance), liquidations, transfers per year.
- **PASS0** if pre-positioning cuts near-liquidation days by at least 25% at 2x on both (i) and (ii) with no more
  liquidations, at fewer than 12 extra transfers a year. Fewer than 5 near-liquidation days under the band rule on
  (i) makes (i) a monitor (described, not decided) and the verdict rests on (ii).

## T3 (R873, M938): exact Kelly
- X_t = r_t(1, 14 bp) on the 297 days. Primary: the level set to the allocator's posterior (X - mean X + 1.69 bp/day,
  `research/allocator/population.csv` posterior as printed in `research/allocator/2026-12-23.md`); secondary: the
  in-sample level.
- Spliced left tail: draws of X below its 10th percentile replaced by GPD draws (`TailModel` on -X, frac 0.10), and
  per-side account liquidation jumps at leverage f: probability p_side(f) per day from Step 0, loss
  0.5 f (mm_side (1 + d_side(f)) + 0.175%) (lab.allocator.book_returns).
- f* = argmax over f in [0, 3] (grid 0.01; 3x is Hyperliquid's cap at 16.67% maintenance) of the mean of
  log(1 + f X - jumps) over 200,000 draws (seed 20261223). Report f*, f*/2, mu/sigma^2 of X, and the allocator's 2x.
- **Verdict** (description of a sizing rule, no PASS/NULL on money): CAP if f*/2 < 2 (the exact log growth argues for
  less than the allocator), SUPPORT if f*/2 >= 2.

## R874 (M934): the owner's barbell
- Core: the ladder (Livret A 1.70%, LDDS 1.70%, ESTR money-market fund after the 31.4% PFU; `scripts/allocate.py`
  ladder_spec). Sleeve: CARRY_KHL in the allocator v2 scenarios (EUR after tax, S 20,000, seed 20261222) at leverage
  l = min(2, f*/2 of T3 rounded down to the grid {1, 1.5, 2}).
- Sleeve share w = the largest w with w x stake x q99 <= interest of the core (1 - w) x stake over one year, where q99
  is the sleeve's 99% one-year loss per unit of its capital (`lab.allocator.barbell_weight`, bisection).
- Report at 2k / 10k / 25k / 50k: EUR/yr after tax, P(loss over 1 year), the 1-in-20 and 1-in-100 losses, P(beat the
  ladder). R800's trend book is a paper option only if a committed daily series < 2026-10-01 is found; otherwise it is
  recorded as not run.

## Trials
T1: 2 (m 3, 4) + 4 secondary; T2: 3 leverages x 2 books = 6; T3: 2 (posterior, in-sample level); R874: 1. Read
against `registry.program_trials()`.

## Not in scope
No order, key or transfer. No forward lane opened. No reserved row (any venue >= 2026-10-01) is read.
