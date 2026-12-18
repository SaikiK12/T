# PREREG (DRAFT, not frozen): R564 idx_residual_v1, does NQ's 5-minute residual on ES and ZN revert, net of both legs?

- **Status: draft, critic applied.** The data are not held. The freeze waits for the owner's yes on the Databento
  pull (below), the pull itself and the field check of one window. The pre-freeze critic (Haiku, 2026-12-18,
  `docs/reviews/room_20261215/critic_r564_prereg.md`) found seven blocking items; the section "Critic" says what
  changed for each.
- **Registry id:** R564, to be registered at the freeze. **Family:** micro (base rate 1 of 9 decided, 11%,
  `scripts/base_rates.py` on 2026-12-18).
- **Owner's request:** a TikTok sent on 2026-12-17 (ThatOneQuant, "How I Trade Statistical Arbitrage", posted
  2026-12-16, 96 s). It was watched on 2026-12-17 with `scripts/watch_reel.py`: speech transcribed, one frame a second
  read (`docs/REELS_TRANSCRIPT.md`, reel 27).
- **Rung:** the reel's first condition only ("big enough"). Its depth condition needs ES and NQ books (tbbo), and its
  lead-lag path is commentary, not a condition. A null closes this rung only.

## 0. What the lab and the field know
- **The lab.**
  - Cross-venue and cross-asset lead-lag: 0 passes (`docs/EDGE_MAP.md:82`; `:345`: "Big-coin, TradFi and weekend
    lead-lags NULL (R219, R244, R261)").
  - Residual reversion: R287 PCA residual reversion on perps NULL (`docs/reviews/room_20261201/miss_151_a.md:85`).
  - All of these were on crypto. No test of a residual between CME index futures exists (`seen_rounds.py --pages`
    "lead-lag" and "residual": crypto pages only; register row IDXRES1).
  - NQ's cost is measured: the quoted spread before each NQ trade had mean 0.745 points, median 0.75, on one week of
    NQ tbbo (`experiments/nq_absorb_v1/PREREG.md:84-86`, run before R558's freeze); R559 paid 0.255 bp of spread a
    round trip at a mean price of 27,770, 0.71 points, on nine 2026 weeks
    (`experiments/nq_absorb_conf_v1/results/post_run.txt:28`). MNQ fees from IBKR's pages
    (`experiments/nq_absorb_v1/PREREG.md:87-98`).
  - The reels: reel 26 on NQ was WEAK on one week (R558, +3.70 bp at 15 minutes, 75% on one day) and not confirmed
    on nine unseen weeks (R559, −0.69 bp a trade) (`docs/REELS_TRANSCRIPT.md:757-762`).
- **The field.**
  - Takahashi (2025, arXiv 2508.06788v2), abstract, introduction and section 5.3 read: on S&P 500 E-mini futures at one
    second, "Impulse responses indicate that shocks dissipate almost entirely within a second", and responses beyond
    one lag are "nearly negligible".
  - Garrison, Jain and Paddrik (OFR WP 19-04, 2019), abstract, data section (1.1), the correlation results and the
    conclusion read (the SVAR tables skimmed): SPY and E-mini order flow at 1 s and 10 ms over ten days; "cross-asset
    market spillover effects are generally short lived, lasting no longer than a second."
  - Both say the same: between near-substitutes on CME and its ETF, pressure clears within a second. A reversion still
    open one minute after a 5-minute gap would have to be slow information or a premium for holding against flow.
  - The papers on the reel's frame (0:05): Cont-Kukanov-Stoikov, Cartea-Cucuringu-Jin, Guo et al. 2025, Hafsi-Lillo-
    Szymanski 2026. Not read: they bear on the depth and lead-lag rungs, not on this one.

## 1-6. The page
1. **Economic question.** When NQ's last 5-minute return sits far from what ES's and ZN's returns imply, does the gap
   close over the next 5 minutes, from one minute after the signal, by more than two legs of taker cost?
2. **Mechanism (assumed).**
   - A 5-minute residual is either slow information (tech-specific news or flow that ES does not carry), which
     persists, or temporary pressure on one leg, which liquidity providers and spread traders undo, the field says
     within a second.
   - The reel's only record is one paper trade: gap −5.00 bp against a 90th percentile of 4.45 bp over 663
     observations; hedge 1.89 ES; +265 USD before commissions; "closed 90.7%" (frames 0:40-1:36).
3. **Barrier.** None. The data are public and the rule is one regression. Spread traders hold the ES-NQ relation at
   millisecond speed.
4. **Fermi and break-even.**
   - **Cost of one hedged round trip at 1x, micros:** NQ (0.745 + 0.603) points ÷ about 27,000 = 0.50 bp; ES
     1.3 × (0.25 + 0.241) points ÷ about 6,900 = 0.93 bp; total about 1.43 bp of NQ notional. The ES spread of one
     tick is assumed.
   - **The edge it needs.** At the reel's 90th percentile (4.45 bp; a Gaussian residual sd of 2.7 bp), the mean |gap|
     beyond it is 2.7 × φ(1.645)/0.05 = 5.6 bp. The power table (below) gives what a reversion fraction becomes after
     the one-minute delay and the regression's own noise: at sd 2.7, a reversion of 35% of each residual, spread evenly
     over the next 5 minutes, nets about 0 at 1x.
   - **Supply:** about 1,610 primary trades in 225 days (power table), about 7 a day.
   - **Capacity:** not binding at one to ten micro pairs. **The owner's reach:** one MNQ is about 54,000 USD of
     notional (2 × 27,000), 27 times a 2,000 € stake, and its hedge needs about 2 MES; the intraday margins are
     assumed, not read. A pass would need a margin and sizing check before any paper lane.
5. **What we see that others do not:** nothing. This is the reel's rule, tested because the owner sent it.
6. **Cheapest decisive observation.** One-minute bars of ES, NQ and ZN (Databento ohlcv-1m): 2026 quoted 3.38 USD,
   2022-2026 quoted 18.59 USD (both on 2026-12-17). The week-clustered SE of the mean gross is about 0.1 bp for one
   year (power table), against a break-even near 1.43 bp. So the noise is small: the cost decides a PASS, and a year
   decides the gross verdicts. The 2022-2026 pull adds the by-year view and serves FM1 (`docs/methods/preannouncement.md`).

## Data (pins added at the freeze)
- **Pull:** Databento GLBX.MDP3, schema ohlcv-1m, symbols ES.v.0, NQ.v.0, ZN.v.0, stype continuous, 2026-01-01 to
  2026-11-21, or 2022-01-01 to 2026-11-21 if the owner approves that one. It goes through
  `scripts/fetch_databento.py get --out data/databento/idx_1m`, which writes a manifest with each file's sha256.
- **Field check before any outcome** (CLAUDE.md step 4; L088, L103, L121): the bar stamp is the minute's start (one
  hour's closes against the next bar's open); the price unit is index points (NQ near 25,000-27,000, ES near
  6,500-7,000, ZN near 108-115); a minute without trades is absent, not a flat bar with zero volume. Only the checks'
  pass or fail is printed.
- The runner reads the folder by pattern, and the freeze pins the manifest's sha256 lines.

## Rule (code: `run.py`; tests `test_run.py`, 27 hand-computed; `mutation_check.py`: 39 of 39 mutations killed, with an unmutated control that passes)
- **Grid:** 5-minute marks; the price at T is the close of the last 1-minute bar ending at or before T, at most
  5 minutes old. The return is the bp log change over (T − 5 min, T]; a return across a roll is dropped.
- **Fit (primary):** on regular-hours rows only, the 5-minute returns ending 09:35-16:00 ET on weekdays. OLS without
  intercept of NQ on ES and ZN over the 663 previous complete rows (about 8.5 days), strictly before T. The gap at T
  is NQ's return minus the fit; the threshold q is the 90th percentile (rank 1 + 0.9 × 662) of the window's own
  |residuals|.
- **Trade:** when |gap| ≥ q, at decision times 09:35-15:50 ET on weekdays, except just after scheduled releases:
  08:35-08:45, 10:05-10:15 and 14:05-14:15 every day, and 14:05-15:00 on FOMC statement days (`lab/sessions.py`).
  - d = −sign(gap) NQ and −d × b_es ES (bp of NQ notional; ZN is not traded, as in the reel);
  - entry at the close of the minute after T (T + 1 min), exit 5 minutes later; the fill is that bar's last trade,
    not an executable price (the full spread is charged as cost);
  - all three legs must have prices at entry and exit, and a roll inside the hold drops the trade.
- **Costs:** NQ spread 0.745 points (measured) and ES one tick (assumed), plus IBKR fees. Micros at 1x are the
  decision; 2x and 3x scale spread and fee. E-mini fees are reported. NFA and clearing fees are not in the fee pages
  read; the 2x line covers them.
- **Three-leg check:** the same trades with −d × b_zn ZN added (gross3); ZN costs one tick (1/64) and 3.70 USD a round
  trip (both assumed; no micro ZN exists).

## Decision (`decide` on the primary cell)
- t is clustered by ISO week (about 46 weeks a year). The gross-only verdicts also need an exact month sign-flip p
  ≤ 0.05 (two-sided, on the mean of monthly means), because week clustering alone raised them in 25% of nulls with
  monthly regime shocks (3.3% with the month condition; `power_sim.py --fa`).
- **PASS:** mean net at 1x > 0 with t ≥ 2, mean net at 2x > 0, at least 60% of months positive, the best month under
  40% of the net sum, and the three-leg gross t ≥ 1 (so the gain is the residual's, not an unhedged ZN bet).
- **FRAGILE:** net at 1x > 0 with t ≥ 2, but another PASS condition fails.
- **LEAN:** gross t ≥ 2, month p ≤ 0.05, net at 1x > 0 (not significant).
- **COST-DEAD:** gross t ≥ 2, month p ≤ 0.05, net at 1x ≤ 0. A maker or depth rung could flip it.
- **CONTINUATION:** gross t ≤ −2 and month p ≤ 0.05. The gap widens.
- **NULL:** otherwise.
- **A PASS is a pilot.** It earns a forward paper lane on data after the window and the depth rung, never money.

## Reported, not decided
- **Cells:** entry at T (optimistic: it carries the bid-ask bounce and asynchronous closes); entry at T+2 and T+5
  (the decay profile: a gross that does not fall with the delay is a price artefact, not a reversion); E-mini fees;
  the all-hours fit and decisions (the reel's grid may have been this one).
- **Diagnostics:** the day-clustered t beside the week one; the ES move in the trade's direction (a nonzero mean means
  the hedge ratio left an ES bet); the three-leg gross and net.
- **Months:** the by-month table, the best month's share, the largest day's and week's shares.
- **Closure:** mean gross over mean |gap|, the reel's "closed" figure. **Coefficients:** the median b_es, b_zn and q.

## Power (`power_sim.py` → `power_sim.txt`, through the runner's own `fit_rows`, `signals`, `trades`, `decide`)
150 draws a row, 225 RTH days on a 1-minute path, the runner's micro costs (`power_sim.txt`):

| scenario | mean gross (bp) | week SE of gross | mean net 1x (bp) | trades | P(PASS) | P(FRAGILE) | P(LEAN) | P(COST-DEAD) | P(CONTINUATION) | P(NULL) |
|---|---|---|---|---|---|---|---|---|---|---|
| null, sd 2.7 | +0.00 | 0.09 | -1.46 | 1592 | 0.000 | 0.000 | 0.000 | 0.007 | 0.007 | 0.987 |
| null with monthly rev shocks sd 0.15, sd 2.7 | +0.00 | 0.17 | -1.46 | 1592 | 0.000 | 0.000 | 0.000 | 0.007 | 0.027 | 0.967 |
| rev 0.15 uniform, sd 2.7 | +0.76 | 0.10 | -0.70 | 1593 | 0.000 | 0.000 | 0.000 | 1.000 | 0.000 | 0.000 |
| rev 0.25 uniform, sd 2.7 | +1.25 | 0.11 | -0.21 | 1592 | 0.000 | 0.000 | 0.147 | 0.853 | 0.000 | 0.000 |
| rev 0.35 uniform, sd 2.7 | +1.71 | 0.12 | +0.25 | 1593 | 0.000 | 0.507 | 0.373 | 0.120 | 0.000 | 0.000 |
| rev 0.50 uniform, sd 2.7 | +2.31 | 0.14 | +0.85 | 1595 | 0.027 | 0.973 | 0.000 | 0.000 | 0.000 | 0.000 |
| rev 0.35 front-loaded, sd 2.7 | +0.85 | 0.09 | -0.61 | 1593 | 0.000 | 0.000 | 0.000 | 1.000 | 0.000 | 0.000 |
| null, sd 5.5 | +0.00 | 0.19 | -1.46 | 1595 | 0.000 | 0.000 | 0.000 | 0.020 | 0.020 | 0.960 |
| rev 0.25 uniform, sd 5.5 | +2.55 | 0.21 | +1.08 | 1594 | 0.173 | 0.820 | 0.007 | 0.000 | 0.000 | 0.000 |

- **False alarms.** PASS and FRAGILE: 0 of 150 under each of the three nulls (one-sided 95% bound 2%). The gross
  verdicts: 1.4% (sd 2.7), 3.4% (monthly regime shocks), 4.0% (sd 5.5). Without the month condition the gross
  verdicts fired in 25.3% of the monthly-shock nulls, 3.3% with it (`power_sim.py --fa`, last line of the file).
- **Power.** At sd 2.7 (the reel's 90th percentile), PASS needs a reversion above about 50% of each residual: 2.7% at
  0.50, where FRAGILE takes 97% (the 2x line fails). FRAGILE starts near 0.35 (51%). The gross verdicts see 0.15
  (100%). A reversion done in the first minute is mostly lost: 0.35 front-loaded nets −0.61 bp (COST-DEAD 100%). At
  sd 5.5 the cost weighs half as much: 0.25 gives PASS 17% and FRAGILE 82%.
- **The SE.** The week-clustered SE of the mean gross is 0.09-0.21 bp for one year, so a year is enough for the gross
  verdicts; the 2x cost line, not the noise, is what a PASS must clear.

## Forecast (`registry/forecasts.csv` F228, F229)
- **Inputs:** micro base rate 11% (1 of 9 decided); reel rules confirmed here: 0 (R558 WEAK, R559 not confirmed).
- **Prior.** The field finds cross-asset pressure gone within a second (Takahashi; Garrison-Jain-Paddrik). A
  reversion of half of each residual still open a minute later would be slow information priced by nobody:
  π(rev ≥ 0.5 at the reel's size, or a residual twice as wide with rev ≥ 0.25) about 0.02. A slow reversion of at
  least 0.15 that the gross verdicts would see: π about 0.10.
- **P(PASS)** = 0.02 × about 0.2 + 0.98 × α, with α from 0 PASS in 450 null draws (95% bound 0.7%): about
  0.01 (written as 0.01).
- **P(a gross verdict or better: LEAN, COST-DEAD, FRAGILE or PASS)** = 0.10 × about 1.0 + 0.90 × 0.03 ≈ 0.13.
- **Why run it at 1%.** The owner sent the reel; the gross verdicts answer the mechanism (does any slow residual
  reversion exist on CME index futures?) with full power for about 3 USD and an hour; and the 2022-2026 pull also
  serves FM1. Both probabilities go into `registry/forecasts.csv` today (F228, F229), conditional on the run.

## Pre-mortem (it misled because…)
1. **A price artefact.** Last-trade closes carry the bounce and asynchrony; the primary enters one minute after T, and
   the T+2 and T+5 cells show whether the gross decays as a reversion must.
2. **An ES bet in disguise.** A hedge ratio fit on the wrong regime leaves an ES position whose own 5-minute reversal
   looks like a residual reversal; the fit now uses regular-hours rows only, and the ES-direction diagnostic is printed.
3. **A ZN bet.** The gap uses ZN but the trade does not hedge it; the three-leg gross must keep t ≥ 1 for a PASS.
4. **Regimes.** A few weeks or months carry the result; the decision clusters by week, the gross verdicts need the
   month sign-flip, and PASS needs most months positive with no month above 40%.
5. **One year.** 2026 may differ from the reel's period: the 2022-2026 pull answers this, and waits for the owner.

## Blind zone
- **What it can never return.** At the reel's residual size (sd 2.7 bp), PASS needs a reversion above about 50% of
  each residual from one minute after the signal (the 2x cost line): the test cannot pass a small slow reversion even
  if it exists. The gross verdicts see a reversion of 15% (power table).
- **What it cannot see.** Depth or queue signals (rung 2), a reversion inside the first minute, a residual that reverts
  over 15-60 minutes.
- **False alarms.** PASS and FRAGILE: 0 of 150 under every null in the table, including monthly shocks. The gross
  verdicts: 3.4% under monthly shocks. A dependence above the month (a regime lasting a quarter) is not simulated.

## Critic (2026-12-18), item by item; my check of each
1. **Overnight and RTH rows in one fit**: true (the grid was every Globex mark). Fixed: the primary fits on RTH rows;
   the all-hours fit is a reported cell.
2. **ZN fit but not hedged**: true. Fixed: the three-leg gross is computed for every trade and gates PASS (t ≥ 1).
3. **Bias, not noise**: half true. The SE is about 0.1 bp (week-clustered, power table), not 0.2 as written. But a
   PASS needs net > 0 at 2x, a gross above about 2.9 bp, so a bias of 0.13 bp cannot make one; it could make a gross
   verdict. Added the T+2 and T+5 decay cells and the ES-direction diagnostic. A tbbo-mid placebo needs tbbo data not
   held.
4. **Fill rule**: stated (the bar's last trade; the full spread is charged).
5. **Cost provenance**: partly wrong. The 0.745 is measured and has a path (`nq_absorb_v1/PREREG.md:84-86`), and R559
   found 0.71 points on nine 2026 weeks (`nq_absorb_conf_v1/results/post_run.txt:28`); both are all-session quotes,
   not RTH only. The ES tick stays assumed; it is 0.93 of the 1.43 bp, so the 2x and 3x lines matter.
6. **Day clustering too fine**: true. Fixed: week clustering, and the null now has monthly regime shocks. That shock
   raised the gross verdicts to 25%, so they now need the month sign-flip (3.3%).
7. **Release minutes**: true. Fixed: decisions just after 08:30, 10:00, 14:00 and on FOMC afternoons are skipped.
8. **Holidays and half days**: no calendar is needed; a closed or halted market has no bar, and a price older than
   5 minutes is missing.
9-17. ZN thinness (ZN trades in RTH; assumed), fractional hedges (stated in the owner's-reach line), clearing fees
   (the 2x line), the in-sample quantile (negligible), 5.3 → 5.6 bp (fixed), the t(4) residual (now in the power
   simulation), months with one trade (accepted), the 2x line without an SE (accepted: it is a cost bar, not a test),
   overlap with R558/R559 (NQ 1-minute bars are in no sealed window).
14. **The power simulation was not the runner**: true; it filled the T+1 entry at T's price. Rebuilt on a 1-minute
   path with t(4) innovations, a U-shaped intraday volatility, bid-ask bounce and a weekly volatility multiplier. The
   rebuild's first table was wrong: it took the 5-minute marks as every fifth row of the joined days (391 minutes a
   day), so from day 2 the marks drifted off the interval edges. A front-loaded row that kept 83% of the uniform one
   (the arithmetic says 50%) exposed it. Marks are now chosen by clock time, and with a full reversion the capture
   matches the arithmetic: 0.78 at T+1 and 0.60 at T+2 for the uniform profile, 0.39 at T+1 for the front-loaded one.
- **"Mutation 21 of 21" had no file**: now `mutation_check.py` (39 of 39). Its first version ran the copies outside the
  repo, where `run.py` could not import `lab.sessions`, so every copy failed at import and counted as killed; it now
  sets the import path and first requires the unmutated copy to pass.
