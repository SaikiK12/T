# FINDINGS: x_eueu_v1 (R924), a carry with both legs on EU-regulated venues

**Status: RUNNING / PENDING.** Gate 0 (T1) and the tail (T2) are reported; neither decides. The decisive test T3
(Kraken against One Trading, the pair the frozen rule picked, forward 2026-12-24..2027-06-29) is read once on or after
2027-06-30T01:00Z.

- **Frozen:** PREREG sha256 `73019a0c…`, commit 14e8f0ab2, before any Kraken-Bitstamp or Kraken-One Trading
  statistic, with forecasts F920-F923 in the same commit. Disclosed before the freeze: R878's published gaps (which
  imply Kraken minus One Trading of about +5 bp/day), the counts and the Kraken + Hyperliquid power calibration.
- **Run:** `python scripts/run_x_eueu.py gate0` → `results/gate0.json`, `gate0_books.csv`; `... tail` →
  `results/tail.json`; post hoc `python scripts/x_eueu_posthoc.py` → `results/posthoc.json` (labelled post hoc below).
- **Data:** seen rows only (< 2026-10-01, filtered at read time). Kraken and Hyperliquid from `data/allvenue_funding`,
  Bitstamp and One Trading from R878's `data/euperps_20261223`, through R878's frozen loaders. No request was sent to
  any venue. R566's result files were not opened.
- **Second source for Kraken:** the per-venue funding files equal `panel_funding_hourly.parquet` on BTC, SOL and TAO
  (6,900-6,901 hours each, max |diff| 0) once matched on `settle_ms`. The panel's `hour` is the start of the funding
  hour (settle_ms - 1 h), so a filter on `hour` < cut alone admits the hour settled at 2026-10-01 00:00; this lane
  filters on both. **Disclosure:** before the offset was found, the first panel checks (pre-freeze, Kraken only) used
  the `hour` filter alone and so loaded three Kraken rows settled at 2026-10-01 00:00 (one each for BTC, SOL and TAO,
  the funding hour 2026-09-30 23:00-24:00). None was printed on its own; they entered the three max-|diff| figures
  of that first Kraken-only data check (matched on `hour`, the wrong key) and no carry, gap or book statistic. Every
  gate-0 read uses both filters.

## T1, gate 0 (seen rows < 2026-10-01; decides nothing)
D = Kraken minus the other venue, bp/day of notional, full days only. Book: R275's rule, K 3, bp/day of capital.

| | Kraken - Bitstamp | Kraken - One Trading |
|---|---|---|
| Coins, coin-days, window | 14, 3,482, 2025-12-19..2026-09-30 | 10, 2,535, 2025-12-19..2026-09-30 |
| G = day mean of the cross-coin mean D (NW t; day-cluster t) | **+0.06 (0.12; 0.33)** | **+6.90 (12.42; 24.02)** |
| Mean \|D\|; mean of \|coin means\| | 4.44; 2.23 | 8.09; 7.20 |
| Coins with a positive mean | 8 of 14 (PAXG +4.56, HYPE +4.21 .. SOL -3.90, TAO -7.88) | 10 of 10 (ETH +5.22 .. LTC +10.47) |
| Persistence: median coin AR(1); pooled AR(1); mean sign run | 0.75; 0.87; 5.0 days | 0.26; 0.42; 4.0 days |
| Book: days from | 273 from 2025-12-31 | 233 from 2026-02-09 (USD contracts) |
| Net 1x / 2x / 3x (NW t) | +1.84 (5.67) / **+1.59 (4.46)** / +1.33 (3.32) | +3.13 (9.18) / **+3.03 (8.39)** / +2.93 (7.59) |
| Net at the venues' fees (3.25 / 12.5 bp per leg-side) | +1.98 (6.27) | +3.05 (8.56) |
| 2x net minus cash 1.13: NW t | 1.28 | 5.26 |
| Funding part; trades; mean hold; short Kraken | 2.12; 15; 55 days; 60% | 3.33; 5; 140 days; 100% |
| Halves of the 2x net; top-10-day share | 0.93 / 2.23; 43% | 3.03 / 3.03; 20% |
| CARRY_KHL on the same coins (K 3), same days, 2x; share kept (frozen T1.3) | 0.77; 2.06 (pair minus KHL +0.82, t 1.98) | 0.87; 3.46 (+2.15, t 5.43) |
| *Post hoc:* whole CARRY_KHL book (R877, 106 coins, K 19), same days, 2x; share kept | 5.94; **0.27** (-4.36, t -4.01) | 5.16; **0.59** (-2.14, t -2.30) |

- **T3's pair (frozen rule, higher 2x net): Kraken - One Trading.**
- Against cash (1.13) and the stake bar (1.52): Kraken - One Trading's 2x book is above both on seen days; Kraken -
  Bitstamp's is above both in mean but its excess over cash has t 1.28.
- The frozen share (T1.3) compares with CARRY_KHL on the pair's own coins. Those are large coins (BTC, ETH, SOL, …),
  where Kraken - Hyperliquid earns little (0.77-0.87 bp/day), so the EU pairs keep "more than all" of it. The money
  question is the whole CARRY_KHL book, which earns most on thin alts (R877: the only-Kraken coins earn 59% of it). On
  that post hoc basis Kraken - One Trading keeps 59% and Kraken - Bitstamp 27%.
- **Post hoc, month by month (2x net, bp/day):** Kraken - One Trading Feb 3.82, Mar 2.38, Apr 2.84, May 3.68,
  Jun 3.76, Jul 4.18, **Aug 2.25, Sep 1.51**; its G Jul 10.61, Aug 4.57, Sep 4.03. The gap was already narrowing before
  the cut, as R566 reports for the quarter after it. Kraken - Bitstamp's G is positive from December to May
  (+0.74..+2.68) and negative from June (-0.75..-4.74); the book followed it (the last six trades short Bitstamp).
- Reading, not a decision: Kraken - One Trading's gap had a fixed sign on every coin, like CARRY_KHL's, because
  One Trading's funding sits about 7 bp/day under Kraken's (its interest term is small; its books trade at a discount,
  R878). Kraken - Bitstamp has no design part at all: the gap changes sign by coin and by season, as the PREREG feared.

## T2, the tail (label; allocator v3 read-only; 10,000 EUR, case a, EUR after the 31.4% tax, S 20,000)
The Hyperliquid failure (C3, 1 / 28.1 venue-years) no longer hits the carry; a second regulated leg (C1b, 0 / 51.5
venue-years, severities [0, 0, 0, 1]) does. Everything else is CARRY_KHL's. Reproduction: the published allocation
(41.75% at 2x, 1-in-20 2.15%, 1-in-100 15.66%) is recovered; the reference run with the extra no-hit shock (same
random stream as the variants) gives 41.9% at 2x, 2.11% and 15.58%.

| Sleeve (mean) | 1-in-20 at 41.9% @2x | 1-in-100 at 41.9% @2x | Weight at the same 1-in-100 (15.58%) | Allocator's own pick |
|---|---|---|---|---|
| CARRY_KHL (Hyperliquid C3) | 2.11% | 15.58% | 41.9% | 41.9% @2x, 388 EUR/yr, +218 over the ladder |
| KB or KOT, both legs C1b (CARRY_KHL's mean) | **0.87%** | **4.38%** | 100% (801 EUR/yr) | 89.4% @2x, 735 EUR/yr, +565, 1-in-100 11.28% |
| KOT with One Trading at C2 (strict class) | 0.92% | 5.41% | 100% (789 EUR/yr) | 78.9% @2x, +488 |
| *Post hoc:* KOT both C1b, mean x 0.59 (whole-book share) | 2.17% | 5.53% | 100% (438 EUR/yr) | 72.2% @2x, 364 EUR/yr, **+194**, 1-in-100 10.76%, P(beat ladder) 0.69 |
| *Post hoc:* KB both C1b, mean x 0.27 | 3.83% | 7.36% | 79.9% (67 EUR/yr) | 0% (cash): below the ladder after tax |

- The frozen "mean x share kept" rows equal the hazard-only rows: T1.3's shares (2.06, 3.46) are clipped to 1. The
  post hoc rows use the whole-book share instead.
- Check: the yearly odds of a venue loss at the posterior-mean rate are 0.24% per C1b venue, 0.50% at C2 and 2.63%
  for Hyperliquid at C3. Two C1b legs (about 0.5%) stay under 1%, so the 1-in-100 loss of the EU sleeve is set by
  the market tail (liquidations, crash days), not by a venue failure.
- What it says: the switch removes the venue failure from the 1-in-100 tail (15.6% to 4.4-5.5% of the stake at the
  same size). It does not create income: at CARRY_KHL's size, the post hoc One Trading income is 282 EUR/yr against
  388.

## Owner sentence
On data to September 2026, the carry could run on two European regulated platforms (Kraken against One Trading,
not Bitstamp): it kept about 60% of CARRY_KHL's income (3.0 against 5.2 bp/day at 2x) and cut the 1-in-100 loss on a
10,000 EUR paper stake from 15.6% to about 5.5% at the same size, but One Trading's gap was shrinking (1.5 bp/day in
September) and only the forward read of 30 June 2027 decides.

## Limits
- Seen data, survivor universe (venue lists of 2026-12-23), K 3 on 14 and 10 coins, 233-273 days.
- Prices: Bitstamp daily closes, One Trading 00:00 marks (volume set to 1, freshness assumed). No order book, fill
  or impact measured; Kraken's thin alts cost 18 bp per leg-side in R510, so the 2x and 3x rows matter.
- T2 reuses CARRY_KHL's noise series, its netted Kraken/Hyperliquid account tails and maintenance rates, capacity drag
  and transfer costs for the EU sleeve; Bitstamp's and One Trading's margin rules and liquidation engines were not
  read. The two C1b legs draw independent hazard rates.
- One Trading is C2 by the review's classes (not top-20, launched 2019 as Bitpanda Pro, One Trading since 2023); the
  brief's C1 row is the main one, the C2 row is reported next to it.
- T3 tests a 2x net of about 2 bp/day (MDE80 1.99 for Kraken - One Trading); at September's 1.5 bp/day its power is
  about 0.22.

## Program
- 10 trials (PREREG). Program trials `registry.program_trials()` = 9,787,474: no gate-0 t here is a result.
- Forecasts: F920 (T3 PASS, p 0.12) open. Outcomes for the orchestrator to record (no id left in this unit's block):
  F921 (Kraken - One Trading 2x net > 1.13, p 0.6) → **1** (+3.03); F922 (Kraken - Bitstamp 2x net > 0, p 0.5) →
  **1** (+1.59); F923 (KB both C1b, 1-in-100 at CARRY_KHL's weight at most half of 15.58%, p 0.85) → **1** (4.38%).
- Checks: `python -m unittest tests.test_x_eueu` 17 KATs OK (money formulas, frozen rules, tail helpers, request
  bounds, the forward read end to end on a synthetic root, its refusal before 2027-06-30T01:00Z and on a second run).
