# FINDINGS: lst_discount_v1 (R553). The LST discount on Binance as a resting-quote overlay

**Verdict: PASS (frozen rule, in-sample, seen data to 2026-11-18).** Three of four rows clear 0.39 bp a day net at
Binance's BNB retail fee. Every row is at or below zero at 2x cost. The post-run fill check leaves the frozen verdict
as it is, but not its reading:
- under partial fills, only **BNSOL/SOL -30/0** stays above the bar, at +0.47 bp a day, with weak count evidence
  (Poisson t 0.83 against the bar);
- WBETH -30/0 falls to 0.28-0.36, under the bar, and is fading.

Per the lab's block rule this buys a forward paper lane on BNSOL, not money.

- **Registry row:** R553 (trials: 4; program trials 9,785,841 → 9,785,845).
- **Reproduce:** prereg sha 812da37b…912a (`PREREG.sha256`); frozen at commit 230f63c; run
  `python scripts/run_lst_discount.py run` (about 6 s). Data manifests: `docs/provenance/lst_1h.json` (combined sha
  417da34c…) and `docs/provenance/lst_1m.json` (730f7790…), checked file by file before and after the run.
- **Post-run fill check:** `fill_check.py` against raw aggTrades (results/fill_check.csv). It does not change the
  frozen verdict. It does change which rows hold up (section "The fills").

## Yield first (1x = 7.5 bp a side, Binance regular tier paying in BNB; stake 2,000 €)

| Row | Net bp/day | € a day | 2025-26 bp/day | Lower bound, partial fills | Positive days (of all / of active) | Worst month |
|---|---|---|---|---|---|---|
| BNSOL/SOL -30/0 (fitted) | **+0.92** | +0.18 | +0.80 | +0.47 | 6.8% / 80% | -7.4 bp (2026-10) |
| BNSOL/SOL -25/-5 (Gemini) | +0.87 | +0.17 | +0.69 | n/c | 8.5% / 86% | -12.4 bp (2026-10) |
| WBETH/ETH -30/0 (fitted) | +0.52 | +0.10 | **+0.21** | +0.32 | 4.9% / 77% | 0.0 (no losing month) |
| WBETH/ETH -15/-3 (Gemini) | -0.53 | -0.11 | -0.33 | n/c | 3.4% / 27% | -84 bp (2023-07) |
| Cash, USD T-bill | 1.13 | 0.23 | | | | |
| Cash, Livret A | 0.47 | 0.09 | | | | |

- **Status of each figure.**
  - The **net** is all days in the window (in sample).
  - **2025-26** is the recent part of the same sample, from `results/by_year.csv`.
  - The **lower bound** keeps only the trips where volume traded strictly through both quotes, inside the fill
    minute, was at least a 2,000 € stake: 24 of 47 trips on BNSOL and 28 of 45 on WBETH. The stake was taken as 0.7
    WBETH and 15 BNSOL (assumed prices). The other trips count as zero.
  - Over a stake range of 0.5-1.0 WBETH and 10-20 BNSOL, the bound is **0.28-0.36 on WBETH (under the bar) and
    0.47-0.55 on BNSOL.**
  - n/c: not computed.
- **Overlay accounting.** The overlay is the net per day over all window days, added to the idle capital's own return.
  The question was framed as cash plus the overlay against the stake's 1.52 break-even (`yields_20261203.md:10`).
  - On BNSOL fitted, that is 2.05 (in sample) or 1.60 (the lower bound).
  - On WBETH fitted it is 1.34 (recent) or 1.45 (the lower bound), so it misses.
- **But the idle capital cannot be cash.** To swap SOL for BNSOL at a discount, the stake must hold SOL, hedged with
  a short perp to stay neutral. Its idle return is that hedge's carry, not the T-bill. This lane does not measure it.

## By year (1x; net bp of the stake; the best year's share of the net sum)

| Row | 2023 | 2024 | 2025 | 2026 (to 11-17) | Trips | Best-year share |
|---|---|---|---|---|---|---|
| WBETH -30/0 | 15 trips, +210 bp (0.93/day, 227 d) | 20, +302 (0.82) | 7, +105 (0.29) | 3, +40 (0.13) | 45 | 0.46 |
| WBETH -15/-3 | 101, -311 (-1.37) | 78, -137 (-0.38) | 55, -153 (-0.43) | 21, -69 (-0.21) | 255 | n/a (sum < 0) |
| BNSOL -30/0 | | 10, +150 (1.97/day, 76 d) | 17, +255 (0.71) | 20, +287 (0.89) | 47 | 0.41 |
| BNSOL -25/-5 | | 32, +188 (2.47, 76 d) | 47, +241 (0.68) | 44, +225 (0.70) | 123 | 0.37 |

Trips are counted in their exit year. The window starts at the first full 168-hour fair (2023-05-19, 2024-10-17).
The tail week 2025-10-09..16 is out.

## The decision as frozen (1x)

| Row | Trips | bp/day | SE (frozen) | t (frozen) | Best year | Pass |
|---|---|---|---|---|---|---|
| WBETH -15/-3 | 255 | -0.527 | 0.031 | -16.8 | n/a | no |
| WBETH -30/0 | 45 | 0.517 | 0.013 | 40.3 | 0.46 | **yes** |
| BNSOL -25/-5 | 123 | 0.867 | 0.033 | 26.0 | 0.37 | **yes** |
| BNSOL -30/0 | 47 | 0.917 | 0.014 | 67.8 | 0.41 | **yes** |

**Read the t with care.** A maker fills at its own price, so each trip's gross is almost fixed at X − E. On the fitted
rows the gross ran 15.0-33.6 bp on WBETH and 22.7-31.0 on BNSOL, with a median of 30.0 on both, and no trip lost on
gross. The frozen t measures how little trips differ, not how sure the yield is. The yield's real uncertainty is
the trip count and the fill. A Poisson SE on the count (bp/day / √n) is 0.077 on WBETH -30/0, giving a t of 1.6
against the 0.39 bar. It is 0.134 on BNSOL -30/0 (t 3.9 against the bar) and 0.078 on BNSOL -25/-5 (t 6.1). This
diagnostic was added after the run.

## Cost sensitivity (bp a day)

| Row | 1x (7.5/side) | no BNB (10/side) | 2x (15) | 3x (22.5) |
|---|---|---|---|---|
| WBETH -15/-3 | -0.53 | -1.53 | -3.54 | -6.55 |
| WBETH -30/0 | +0.52 | +0.34 | -0.01 | -0.55 |
| BNSOL -25/-5 | +0.87 | +0.05 | -1.58 | -4.03 |
| BNSOL -30/0 | +0.92 | +0.61 | -0.02 | -0.95 |

The fee is the whole story. The fitted rule's margin, 30 bp, is exactly a 2x round trip, so at 2x it nets zero. Only
BNSOL -30/0 survives a 10 bp no-BNB fee above the bar. Binance's own 2023 zero-maker promotion on WBETH/ETH was not
credited.

## The fills, checked against raw trades (post-run; `fill_check.py`)
- **Every fill checked had a trade strictly through the quote** in its fill minute, in Binance's daily aggTrades:
  all 92 fitted trips, both legs, and the first 40 trips of each Gemini row, 344 fills.
- **Size.** The base volume traded strictly through within the fill minute was at least the 2,000 € stake on these
  shares of fills:

  | Row | Entry | Exit |
  |---|---|---|
  | WBETH -30/0 | 87% | 67% |
  | BNSOL -30/0 | 79% | 64% |
  | WBETH Gemini | 32% | 8% |
  | BNSOL Gemini | 57% | 55% |

  A quote that is not full in its first minute keeps resting, so these shares are floors, not fill rates.
- **The frozen gates on the full-fill subset** (stake 0.7 WBETH and 15 BNSOL; post-run):

  | Row | Trips | bp/day | t (frozen) | Best year | Poisson t vs 0.39 |
  |---|---|---|---|---|---|
  | BNSOL -30/0 | 24 | 0.47 | 49.5 | 0.59 | 0.83 |
  | WBETH -30/0 | 28 | 0.32 | 25.8 | 0.52 | -1.26 |

  At 10 BNSOL the BNSOL row is at 0.55 bp a day, with a best-year share of 0.54. WBETH is under the bar at every
  stake from 0.5 to 1.0 (0.28-0.36).

## Forecasts
- F140 (PASS, p 0.19): happened.
- F141 (Gemini WBETH below zero, p 0.85): happened.
- F133 (a registered GE1 test adds ≥ 0.39, p 0.10): happened, on the frozen rule.

The resolve rows are F142-F144.
- **F133 resolves on an in-sample read** of the frozen rule. A forward period is still needed before money.
- **These forecasts were low on a mechanism whose sign the fee arithmetic fixed.** My doubt that the bounce would leave
  a maker anything was wrong: the maker is paid the bounce that the taker pays (pilot: 48-60% of the close gross).
- **My Fermi of 5-20 trips a year held on average but not recently:** 12.9 a year on WBETH and 22.8 on BNSOL over the
  window, but WBETH fell to 7 in 2025 and 3 in 2026.

## What could invalidate this (weakest link first)
1. **The fill size and the queue.** A trade strictly through a level proves the level emptied, but our order would
   have taken some of that seller's volume. Only half to two-thirds of fitted trips had a full stake's worth through
   in the fill minute. On that subset, WBETH -30/0 fails the bar (0.32) and BNSOL -30/0 holds at 0.47, with a best
   year of 0.59 against the 0.60 limit.
2. **In sample, and seen.** The pilot had read these pairs' closes and taker fills. The fitted level, -30/0, came from
   the fee arithmetic, but after the pilot's counts at -30/-5.
3. **Decay on WBETH.** Its fitted trips went 15, 20, 7, 3 a year. The 2025-26 rate, 0.21 bp a day, is under the bar.
   BNSOL has held (0.71 in 2025, 0.89 in 2026), but it has only two years.
4. **The fee tier.** At 2x the edge is zero. Any fee above 7.5 bp a side cuts it (10 bp: WBETH 0.34, BNSOL Gemini
   0.05).
5. **The idle book.** Holding SOL or ETH hedged has its own carry and venue risk, not measured here. The overlay is
   in the pair's own units; the stake's euro value moves with SOL unless hedged.
6. **The model of the venue.** The model has:
   - quotes re-priced only at hour opens;
   - no latency, which a running bot needs;
   - a 1 bp post-only guard, assumed sufficient;
   - no account for other makers at the same level, beyond the strictly-through rule.
7. **The tail week was left out.** Its trips netted +12.3 (WBETH fitted) and +2.0 bp (BNSOL fitted), so leaving
   them out changes nothing.

## What this does not show
- It does not show a forward edge. Every number is in sample.
- It does not price the true redemption ratio, only the 168-hour envelope.
- It does not report capacity beyond a 2,000 € stake. The median volume of a fitted fill minute was 121 WBETH and
  818 BNSOL, a ceiling, not a fill.

## Next
A forward paper lane (the frozen rule, BNSOL/SOL -30/0 first) on data after the sealed window, with fills read from
aggTrades as in `fill_check.py`. It should count the fill size against the stake in every trip, from the first
minute to the exit. The idle book's carry (SOL or ETH held and hedged) is the second question. Without it, "cash plus
overlay" is not the stake's real return.
