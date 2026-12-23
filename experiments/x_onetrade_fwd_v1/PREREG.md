# PREREG: x_onetrade_fwd_v1 (One Trading-long / Hyperliquid-short carry on unseen rows)

Freeze with `lab.prereg.freeze()` before running anything. After that this file is never edited.

- **Registry id:** R922
- **Owner (single writer):** ONETRADE (Kiro campaign, wave 12), branch `kiro/w12-onetrade`
- **Date registered (UTC):** 2026-12-23

Method row: M1278 (One Trading design-gap carry, registered UNTESTED by EUPERPS; this lane tests it). Forecasts
F908-F911, written at the freeze. Lane family `carry`.

## Question
R878's gate 0 (`experiments/x_euperps_v1/FINDINGS.md`, seen rows < 2026-10-01) found One Trading's five-year dated
futures with funding 6.13 bp/day under Hyperliquid's perps (NW t -6.97, 10 of 10 coins) and R275's book (K 3) at
+2.92 bp/day of capital at 2x over 233 days, always long One Trading. The other session's R566 saw One Trading's
discount inside its 5 bp flat zone on 2026-10-01..12-21 (as cited by R878; its result files were not opened). Does
the long-One Trading / short-Hyperliquid carry keep paying on rows nobody has seen, and how much of its funding is the
design gap (One Trading's interest term against Hyperliquid's floor), which arbitrage cannot close?

## What was seen before this freeze (disclosure)
- R878's FINDINGS, gate0.json and `results/gate0_books.csv` (One Trading book, 233 days 2026-02-09..09-29, rows
  < 2026-10-01): the power calibration below.
- One Trading settlements before 2026-10-01 (`data/euperps_20261223`, seen by R878): the share of settlements within
  1% of r = 1.04^(1/2190) - 1 per 4 h since 2026-04-01 (BTC 51%, ETH 65%, SUI 57%, LINK 55%, XRP 1%) and monthly modal
  values, to fix the design rate. No book, gap or P&L statistic was computed by this unit.
- Static: One Trading's funding methodology page and instruments list as fetched by R878 on 2026-12-23 (sha256 below).
- Not seen: any row at or after 2026-10-01 of One Trading, Bitstamp or Hyperliquid (or any venue), R566's results.

## Window and read
- Rows: One Trading settlements stamped in [2026-12-24 00:00:01, 2027-06-30 00:00:00] UTC; Hyperliquid funding stamps
  in [2026-12-24 00:00:01, 2027-06-30 00:00:00.999]; Hyperliquid 1-day candles opened 2026-12-24 .. 2027-06-29.
  Day 0 = 2026-12-24 00:00, the day after this freeze; 188 intervals 2026-12-24 .. 2027-06-29. No row before day 0 is
  read (neither R566's months nor the seen archive), so the book warms up inside the window.
- `python scripts/onetrade_fwd_fetch.py` then `python scripts/run_x_onetrade_fwd.py read`, once, on or after
  2027-06-30T01:00Z. Both refuse to run earlier and refuse once `results/.read_started` exists; the reader also
  verifies this PREREG and refuses any row outside the window.
- Requests (all bounded inside the window): One Trading `GET /fast/v1/funding-rate/history` per `<COIN>_USD_P`
  (public; `from` inclusive, `to` exclusive, one 188-day range, cursor pages of 100); Hyperliquid `fundingHistory`
  (startTime/endTime, paged) and `candleSnapshot` 1d; the methodology page and instruments list (sha256 compared
  with the freeze's copies, reported). Output `data/onetrade_fwd_20270630/` with a fetch log (URL, parameters, UTC,
  status, sha256).

## Universe (frozen)
R878's 10 One Trading USD dated futures with a Hyperliquid perp: BTC ETH XRP SOL LTC SUI TAO DOGE LINK ADA
(`<COIN>_USD_P` against Hyperliquid `<COIN>`). The EUR contracts are out.

## Units
Funding in bp/day of notional = 1e4 x the day's sum of settlements in (day d - 1, day d] (`lab.xfund.daily_funding`).
D = One Trading minus Hyperliquid on full days (6 and 24 settlements); G = mean over days of the cross-coin mean of D,
NW t lag 10. One Trading prices: the mark at each settlement as a 4-hour bar ending there (R878's convention);
Hyperliquid: 1-day candle closes.

## Book
R275's rule, `lab.xfund_v3.Book` (the `lab.xfund` rule with the reused-ticker fix, as R878): lookback 14 days, enter
at a 5%/yr spread, exit below half, widest first, 30-day return-correlation guard >= 0.9 on >= 20 days, **K = 3**
slots, from the window's first eligible day (day 21 = 2027-01-14 if every leg prints daily); positions still open on
2027-06-30 are closed and their closing legs charged. Net per unit of capital (2K leg notionals at 1x)
= (gross - cost x legs) / (2K), cost per leg-side. Cost base (1x) = One Trading futures tier-0 taker 20 bp and
Hyperliquid taker 4.5 bp, averaged per leg-side: **12.25 bp**; 2x 24.5, 3x 36.75 (fees only: spread and impact are
not measured, the 2x and 3x cells stand in for them). R878's grid 7/14/21 bp is also reported, for comparison only.

## Tests
**T1 (decisive).** Excess = the 2x net (24.5 bp per leg-side) minus cash 1.13 bp/day, per calendar day of the scored
book. **PASS** if the mean excess > 0 with **both** the Newey-West t (lag 10) >= 2 and the week-clustered t (CR1,
ISO weeks) >= 2 (`decide_t1`). FAIL otherwise. **INCONCLUSIVE** if the book has under 120 scored days or under 5
coins have at least 120 full gap days (the venue stopped serving, a delisting): registry verdict NULL with
INCONCLUSIVE in the notes, which is not evidence against M1278. Registry: PASS -> CONFIRMED, FAIL -> NULL.
Reported with it: 1x/2x/3x and the 7/14/21 grid (net, both t), the stake bar 1.52, G and its NW t, per-coin means,
trades, mean hold, share of trades short One Trading.

**T2 (label, the design part; no decision).** With its premium at zero, One Trading's formula
fr = (pd/480)[P̄ + clamp(r' - P̄, -β, β)] (methodology page) pays fr = r inside the dead zone, r = (1 + R)^(1/n) - 1,
n = 365 x 1440 / 240 = 2190, R = 4%/yr: **r = 1.79092e-5 per 4 h = 1.0745 bp/day**; Hyperliquid with zero premium
pays its interest floor 0.01% per 8 h = **3.0 bp/day**. Design gap = **-1.9255 bp/day**. `design_funding` recomputes
the book's funding on its own positions and days with every settlement at these design rates (same weights as
`lab.xfund_v3`); the label is the **design share** = design funding / the book's settled funding (NaN if the book's
funding is not positive), with the flow part (the rest) per capital-day, G minus the design gap, and the share of
settlements within 1% of each design rate per coin and venue.

## Power (`power.json`, from R878's seen One Trading book; before any row of the window exists)
- The 2x-net-minus-cash series of the gate-0 book (233 days) has a long-run sd of 5.51 bp/day (NW lag 10; the week
  sd is 5.36, the larger is used). Over 167 scored days at t 2 one-sided: **MDE80 of the excess = 1.21 bp/day**,
  i.e. a 2x net of 2.34 bp/day. Power 0.97 at the gate-0 excess (1.64; net 2.77 at 24.5 bp) and 0.47 at half of it.
- Design-only arithmetic: three pairs at the design gap give 0.96 bp/day of capital, less one round trip per slot at
  2x (0.29) = **0.67 bp/day, under cash**. T1 can pass only if a flow part beyond the design gap persists.

## Trials
2: T1 (1) and the T2 label (1). Read against `registry.program_trials()`.

## Forecasts (written at the freeze)
F908 T1 PASS (p 0.20); F909 the 2x net > 0 (p 0.70); F910 T2 design share >= 0.5 (p 0.55); F911 G <= the design gap
- 1, i.e. G <= -2.93 bp/day (p 0.35).

## Frozen inputs (sha256)
| File | sha256 |
|---|---|
| `scripts/run_x_onetrade_fwd.py` | `8d4a644fa6a0b30beb3d28a53ea50d3e8e7c88d25c97cb5f41870e06b5d71001` |
| `scripts/onetrade_fwd_fetch.py` | `17ad2e87583871aaf534f43f7ecd38ac19841bc153f95f23c1e3f3598637186d` |
| `tests/test_x_onetrade_fwd.py` | `59f7b79518574c7082328c5e5c5c9e71f7513c61390ceefc4d6170556f78aaa9` |
| `experiments/x_onetrade_fwd_v1/power.json` | `efc1372ecad19db2845ca8815fb99452c1b30d7f47d830d15331ce84acf1540c` |
| `experiments/x_euperps_v1/results/gate0_books.csv` | `4ec10e0c439fecd1e9d9078e11155914cc6356d7df82b8cf96cec8360e1efd6c` |
| `data/euperps_20261223/raw/ot_funding_methodology.md` | `368781e711425feeb80ff1a1775527892498f397a41e3af1c14a8cfea3915cf1` |
| `lab/xfund.py` | `d34e99a05241899543feacc4f443a0115dfd779c61f134b9880e241101dafe1d` |
| `lab/xfund_v2.py` | `fa85ef56885a1d6736dd92e73f8bce44e97ce9ee001739526caef86ae1ba62cd` |
| `lab/xfund_v3.py` | `8394f03d49bcb439c7f723029622c1021a8088819347dd00f90f2e8085ae1624` |
| `lab/stats.py` | `bc323ae56d57077dcace41ea9e0af02dfc03c0d954cf7eb736979350a537ca34` |
| `lab/power.py` | `e5f82105cb3d5de6f6f46cd2356091715cdbdff94199a937accd3998006ab1a3` |
| `lab/prereg.py` | `3574d23d3218e86f32305e670c492091bc2d6aa65d2e8a72675be3971b66c508` |

The instruments list's sha256 at the freeze (R878's copy, `data/euperps_20261223/raw/ot_instruments_live.json`) is
`e0e2887ec8e7a04087f2f1e18b8bfaab70a7189493c0cfa32ccac0537f72a33a`.

## Not checked
- One Trading's per-market R, β and τ are not published as numbers: R = 4%/yr is read from BTC's and ETH's modal
  settlements (the page's example β is 0.05%). Coins whose modal settlement sits under r (XRP, SOL, DOGE) may carry a
  lower R or a persistent discount; T2 uses 4% for all and reports the per-coin share at r. M1278's "about 2.4%/yr at
  the modal settlement" is R878's pooled mode 1.083e-5 per 4 h, which sits on the closed EUR perps only (BTC_EUR_P 923
  of 1,689 seen settlements, ETH_EUR_P 883 of 1,694, XRP_EUR_P 560 of 908; none on a USD contract): the EUR rate,
  not the USD contracts' 4%.
- R566 reports a settled rule halved on 2026-09-24 12:00 UTC. On the 39 seen settlements per coin after that instant
  the modal values stay near r (BTC, ETH 1.79e-5), so the interest term looks unchanged; what was halved was not
  checked.
- Execution: no book, fill or depth of One Trading was read; costs are fees only. Two-venue margin, transfers and
  liquidation risk are not modelled. France access is read from One Trading's Countries API (R878 T0), not a register.
- Whether One Trading still serves this window on 2027-06-30 (the docs say from 2024-01-01; INCONCLUSIVE covers a
  gap) and whether Hyperliquid's 0.01%/8h floor stays in force.
