# PREREG (DRAFT, not frozen): R564 idx_residual_v1, does NQ's 5-minute residual on ES and ZN revert, net of both legs?

- **Status: draft.** The data are not held. The freeze waits for the owner's yes on the Databento pull (below), the
  pull itself, the field check of one window, and a Haiku critic of this page.
- **Registry id:** R564, to be registered at the freeze. **Family:** micro (base rate 1 of 9 decided, 11%,
  `scripts/base_rates.py` on 2026-12-18).
- **Owner's request:** a TikTok sent on 2026-12-17 (ThatOneQuant, "How I Trade Statistical Arbitrage", posted
  2026-12-16, 96 s). It was watched on 2026-12-17 with `scripts/watch_reel.py`: speech transcribed, one frame a second
  read. The media are not kept, so the frames are quoted from that viewing.
- **Rung:** the reel's first condition only ("big enough"). Its depth condition needs ES and NQ books (tbbo), and its
  lead-lag path is commentary, not a condition. A null closes this rung only.

## 0. What the lab and the field know
- **The lab.**
  - Cross-venue and cross-asset lead-lag: 0 passes (`docs/EDGE_MAP.md:82`; `:345`: "Big-coin, TradFi and weekend
    lead-lags NULL (R219, R244, R261)").
  - Residual reversion: R287 PCA residual reversion on perps NULL (`docs/reviews/room_20261201/miss_151_a.md:85`).
  - All of these were on crypto. `scripts/seen_rounds.py --pages` finds no page for "ES NQ", and "stat arb" only in
    `docs/COMMENT_DIG.md`. No test of a residual between CME index futures exists.
  - NQ's cost is measured: spread 0.745 points on its trades (run), MNQ fees from IBKR's pages
    (`experiments/nq_absorb_v1/PREREG.md:84-98`).
  - The reels: reel 26 on NQ was WEAK on one week (R558, +3.70 bp at 15 minutes, 75% on one day) and not confirmed
    on nine unseen weeks (R559, −0.69 bp a trade) (`docs/REELS_TRANSCRIPT.md:757-762`).
- **The field (read so far; leads until read in full).**
  - Takahashi (2025, arXiv 2508.06788v2): abstract and introduction read. On S&P 500 E-mini futures at one second,
    "Impulse responses indicate that shocks dissipate almost entirely within a second."
  - Garrison, Jain and Paddrik (OFR WP 19-04, 2019): a search summary only, not read. It finds a positive but
    short-lived link between ETF and futures order flow.
  - The papers on the reel's frame (0:05): Cont-Kukanov-Stoikov's price impact of order book events, Cartea,
    Cucuringu and Jin's lead-lag detection, Guo et al. 2025 (signature lead-lag), and Hafsi, Lillo and Szymanski 2026
    (queue depth). None read.
  - **To read before the freeze:** Takahashi section 5 (the intraday impulse responses) and Garrison-Jain-Paddrik in
    full.

## 1-6. The page
1. **Economic question.** When NQ's last 5-minute return sits far from what ES's and ZN's returns imply, does the gap
   close over the next 5 minutes by more than two legs of taker cost?
2. **Mechanism (assumed).**
   - A 5-minute residual is either slow information (tech-specific news or flow that ES does not carry), which
     persists, or temporary pressure on one leg, which liquidity providers and spread traders undo.
   - The reel's only record is one paper trade:
     - gap −5.00 bp against a 90th percentile of 4.45 bp over 663 observations;
     - hedge 1.89 ES, from 1.306 × 500,613 ÷ 345,344;
     - +265 USD before commissions, NQ −360 and ES +625;
     - "closed 90.7%" (frames 0:40-1:36).
3. **Barrier.** None. The data are public and the rule is one regression. Spread traders and market makers hold the
   ES-NQ relation at millisecond speed, and the field finds flow shocks gone within a second. So a 5-minute reversion
   large enough to pay a retail taker would be priced, unless it is a risk premium for holding against a flow.
4. **Fermi and break-even.**
   - **Cost of one hedged round trip at 1x, micros:**
     - NQ: (0.745 + 0.603) points ÷ about 27,000 = 0.50 bp;
     - ES: 1.3 × (0.25 + 0.241) points ÷ about 6,900 = 0.93 bp;
     - total about 1.4 bp of NQ notional.
     - The ES spread of one tick is assumed; the NQ spread is measured (R558, run).
   - **The edge it needs.** The reel's 90th percentile is 4.45 bp, and the mean |gap| beyond it is about 5.3 bp for a
     Gaussian residual (assumed). The next 5 minutes must close about 26% of the gap before cost.
   - **Supply:** 76 RTH decision times a day (09:35-15:50 ET) × 10% ≈ 7.6 trades a day, about 1,700 in 225 days.
   - **Capacity:** not binding at one to ten micro pairs.
   - **The owner's reach:** MNQ and MES at a retail broker. The intraday margins are assumed, not read.
5. **What we see that others do not:** nothing. This is the reel's rule, tested because the owner sent it.
6. **Cheapest decisive observation.** One-minute bars of ES, NQ and ZN for 2026 (Databento ohlcv-1m, quoted 3.38 USD
   on 2026-12-17). About 1,700 primary trades give a mean's SE near 0.2 bp (assumed residual sd), against a
   break-even near 1.4 bp. The 2022-2026 pull (18.59 USD) would add the by-year view. It waits for the owner, like
   every Databento purchase (R558: "after the owner's yes").

## Data (pins added at the freeze)
- **Pull:** Databento GLBX.MDP3, schema ohlcv-1m, symbols ES.v.0, NQ.v.0, ZN.v.0, stype continuous, 2026-01-01 to
  2026-11-21. It goes through `scripts/fetch_databento.py get --out data/databento/idx_1m`, which writes a manifest
  with each file's sha256.
- **Field check before any outcome** (CLAUDE.md step 4; L088, L103, L121):
  - one RTH hour of NQ 1-minute closes against the held NQ trades (`data/databento/nq_tbbo`, if restored) or against
    the bars' own volume;
  - the bar stamp is the minute's start;
  - the price unit is index points;
  - a halted or empty minute is absent, not flat.

  Only the checks' pass or fail is printed.
- The runner reads the folder by pattern, and the freeze pins the manifest's sha256 lines.

## Rule (code: `run.py`, tests `test_run.py`: 19 hand-computed, mutation 21 of 21 killed)
- **Grid:** 5-minute marks on all Globex minutes in which all three have a price no older than 5 minutes. The return
  is the bp log change over (T − 5 min, T]. A return across a roll (instrument change) is dropped.
- **Fit:** OLS without intercept of NQ on ES and ZN over the 663 previous complete rows, strictly before T. The gap
  at T is NQ's return minus the fit. The threshold q is the 90th percentile (rank 1 + 0.9 × 662) of the window's own
  |residuals|.
- **Trade:** when |gap| ≥ q, at decision times 09:35-15:50 ET on weekdays:
  - d = −sign(gap) NQ and −d × b_es ES (bp of NQ notional; ZN is not traded, as in the reel);
  - entry at the close of the minute after T (T + 1 min), exit 5 minutes later;
  - a roll inside the hold drops the trade.
- **Costs:** NQ spread 0.745 points (measured) and ES one tick (assumed), plus IBKR fees. Micros at 1x are the
  decision; 2x and 3x scale spread and fee. E-mini fees are reported.

## Decision (`decide` on the primary cell; t clustered by day, df = days − 1)
- **PASS:** mean net at 1x > 0 with t ≥ 2, mean net at 2x > 0, at least 60% of months positive, and the best month
  under 40% of the net sum.
- **FRAGILE:** net at 1x > 0 with t ≥ 2, but another PASS condition fails.
- **LEAN:** gross t ≥ 2 and net at 1x > 0 (not significant).
- **COST-DEAD:** gross t ≥ 2 and net at 1x ≤ 0. A maker or depth rung could flip it.
- **CONTINUATION:** gross t ≤ −2. The gap widens, so following it grosses −gross before its own cost.
- **NULL:** otherwise.
- **A PASS is a pilot.** It earns a forward paper lane on data after the window and the depth rung, never money.

## Reported, not decided
- **Cells:** the optimistic entry at T, the same 1-minute close that defines the gap (it carries the
  asynchronous-close and bid-ask bounce effect); E-mini fees; all Globex hours.
- **Months:** the by-month table, the best month's share, and the largest day's share.
- **Closure:** mean gross over mean |gap|, the reel's "closed" figure.
- **Coefficients:** the median b_es and b_zn, and q.

## Power (`power_sim.py` → `power_sim.txt`, through the runner's own `signals`, `trades`, `decide`)
To be filled from the run started on 2026-12-18, 150 draws a row:
- 225 RTH days;
- a weekly volatility multiplier;
- residual sd 2.7 bp, the reel's P90 over 1.645, or 5.5 bp;
- a fraction `rev` of each residual reversing in the next 5 minutes.

## Forecast (into `registry/forecasts.csv` at the freeze)
- **Inputs:** micro base rate 11%; reel rules confirmed here: 0 (R558 WEAK, R559 not confirmed).
- **Prior.** The field's one-second dissipation lowers the prior on a 5-minute reversal large enough to pay
  1.4 bp. π(rev ≥ 0.35) about 0.03; π(0.15-0.35) about 0.10.
- **P(PASS)** = π × power + (1 − π) × α, from the power table, written at the freeze.

## Pre-mortem (it misled because…)
1. **Asynchronous closes.** A 1-minute close of NQ and one of ES can be seconds apart, which makes a spurious gap
   that "reverts". The primary enters one minute after T for this reason; the entry-at-T cell shows the size of the
   effect.
2. **Bid-ask bounce.** Closes are trades at the bid or the ask. The cost charges the full spread, so the bounce lifts
   gross but not net.
3. **One year.** 2026 may differ from the reel's period: the 2022-2026 pull answers this, and waits for the owner.
4. **The hedge in whole contracts.** The reel shorted 2 ES against 1.89 computed. Fractional hedges understate the
   tracking error of a micro book: the 2x line covers part of it.
5. **News minutes.** The release minutes (08:30 and 10:00 ET) fall at or before the first decision time, or on one
   mark, and are not excluded.

## Blind zone
- The test cannot see depth or queue signals (rung 2), or reversion inside the minute.
- A residual that reverts over 15-60 minutes is outside the 5-minute hold; that is a different rung.
- False alarms are taken from the power table's null rows, with weekly dependence.
