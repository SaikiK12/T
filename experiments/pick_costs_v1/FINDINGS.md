# FINDINGS: pick_costs_v1 (R542). At $250 an order, today's taker cost on the re-choice's gate+hyperliquid coins (NW_GH) is 16.4 bp a leg-side, under its 23.0 bp cash level; R275's best book clears zero only; both fail at $5,000

**Verdicts** (frozen rule, `PREREG.md`, sha 6d92fafa, frozen in `15341e68` before any snapshot):
- **NW_GH: CLEARS_CASH.** The yearly re-choice's picks on gate+hyperliquid (2024 and 2025), read against their
  as-measured thresholds, as frozen.
- **R275_BEST: CLEARS_ZERO.** R275's best book (gate+hyperliquid L14d th5% K20), read against its shrunk thresholds,
  as frozen. There CLEARS_CASH was impossible by construction (`PREREG.md:44-45`).
- **Registry:** R542, 0 trials (a cost measurement). Run once on 2026-12-03, about 21:35 UTC.
- **Snapshots:** three passes at 12:26, 14:01 and 15:35 UTC. Each read 156 Gate and 142 Hyperliquid books, with 57
  legs missing (contracts gone or delisting: 21 Gate, 36 Hyperliquid) and 0 errors.
  - The third pass was committed in `2a1f57c6` before the run.
  - No coin's Gate and Hyperliquid mids differ by more than 5% in Binance units (max 0.9%).
- **Forecasts:** F095 (NW_GH CLEARS_CASH, 0.55) and F097 (R275_BEST CLEARS_ZERO, 0.75) happened. F096 (NW_GH FAILS,
  0.15) did not.
- **Definitions.**
  - **Cash level:** the cost per leg-side at which the book's net equals the lab's 4.13%/yr USD bill hurdle
    (`PREREG.md:30-31`). The owner's euro cash earns less.
  - **Fees:** default-tier taker fees, Gate 7.5 bp and Hyperliquid 4.5 bp (`PREREG.md:71-72`), the less favourable
    case.
  - **$250** is the primary size for every book. At a €2,000 stake, NW_GH's legs are about $230-380 (K 3-5), and
    R275_BEST's about $58 (K 20), whose cost was not measured (`PREREG.md:81-83`).

## Numbers (`results/summary.json`, `results/leg_costs_primary.csv`)
Cost per leg-side, taker fee and book walk included, bp. Legs missing in two or more passes are imputed at the
venue's 90th percentile.

| Book, size | Imputed (90% CI over coins) | Survivors only | Entries with a missing leg | Gate at 5 bp | Cash / break-even, as measured | Shrunk | Verdict |
|---|---|---|---|---|---|---|---|
| **NW_GH, $250** | **16.36 (15.16-17.71)** | 14.56 | 51 of 190 | 15.11 | **23.0 / 30.9** | 9.2 / 17.2 | **CLEARS_CASH** (shrunk: CLEARS_ZERO) |
| NW_GH, $1,000 | 19.96 (18.15-21.96) | 17.12 | 51 | 18.71 | clears cash | fails | reported |
| NW_GH, $5,000 | 43.92 (35.14-54.82) | 33.88 | 51 | 42.67 | fails | fails | reported |
| **R275_BEST, $250** | **16.92 (16.01-17.89)** | 15.93 | 95 of 514 | 15.67 | 26.2 / 47.9 | **1.3 / 23.0** | **CLEARS_ZERO** (as measured: CLEARS_CASH) |
| R275_BEST, $1,000 | 20.83 (19.47-22.29) | 19.29 | 95 | 19.58 | clears cash | clears zero | reported |
| R275_BEST, $5,000 | 48.30 (39.44-59.44) | 39.90 | 95 | 47.05 | fails | fails | reported |
| NW_2026_HL, $250 (Hyperliquid leg only) | 11.73 (10.65-12.83) | 11.29 | 6 of 44 | — | not comparable (two-leg thresholds 48.2 / 58.4) | — | reported |

- **By year, $250, imputed**, against each year's thresholds (as measured from `PREREG.md:26-27`; shrunk = cash
  − (1 − s) × break-even and s × break-even, which reproduces the PREREG's pooled shrunk values):

  | Book | Year | Cost | As measured: cash / break-even, reading | Shrunk: cash / break-even, reading |
  |---|---|---|---|---|
  | NW_GH (frozen set: as measured) | 2024 | 14.53 | 21.1 / 27.0, clears cash | 9.1 / 15.0, clears zero |
  | NW_GH | 2025 | 18.68 | 26.8 / 39.1, clears cash | 9.4 / 21.7, clears zero |
  | R275_BEST (frozen set: shrunk) | 2024 | 14.54 | 46.1 / 73.4, clears cash | 7.9 / 35.2, **clears zero** |
  | R275_BEST | 2025 | 17.52 | 11.5 / 31.6, clears zero | −4.9 / 15.2, **fails** |
  | R275_BEST | 2026 | 18.42 | 26.0 / 44.5, clears cash | 2.9 / 21.4, **clears zero** |

  On its frozen (shrunk) set, R275_BEST clears cash in no year, and 2025 fails.
- **By venue, $250, median over coins:**
  - Gate 17.7 bp (half-spread 7.4, 156 coins; per pass 17.2 / 17.7 / 17.4);
  - Hyperliquid 10.4 bp (half-spread 5.3, 142 coins; per pass 11.0 / 9.9 / 9.9).
- **Imputation, $250:** Gate 28.1 bp and Hyperliquid 14.5 bp (each venue's 90th percentile).
  - **NW_GH:** 33 of 190 entries (17%) have both legs missing, so their whole cost is the imputed value; 18 have only
    the Hyperliquid leg missing.
  - The 51 imputed entries average 21.3 bp. NW_GH's shrunk reading turns to FAILS if they cost 24.4 bp or more.
  - **R275_BEST:** 48 entries have both legs missing, 42 the Hyperliquid leg and 5 the Gate leg.

## What it means
- **At $250 an order, NW_GH's coins can be traded by taker below its cash level as measured:** 16.4 bp a leg-side
  against 23.0 (break-even 30.9).
  - Against the shrunk break-even (17.2 bp), the coin interval (15.2-17.7) crosses it.
  - At the shrunk gross, NW_GH nets about 0.4%/yr at this cost (8.94%/yr gross less 16.36 bp × 52.1 leg-sides), below
    the 4.13%/yr bill.
  - So if the re-choice's gross decays forward as R541 measured, NW_GH earns about nothing over cash.
  - R275_BEST's shrunk margin is about 6 bp (16.9 against 23.0), but it never clears cash on that set.
- **Size.** Both books clear cash at $1,000 as measured (19.96 < 23.0; 20.83 < 26.2) and fail at $5,000 (44-48 bp).
  Capacity between those sizes was not measured.
- **Allowed by the frozen rule:** registering a forward paper lane of the re-choice rule. Nothing with money.
  - **The 43% is R541's.** In R541's pick series, 2026 carries 43% of the gain (`experiments/carry_reselect_v1/FINDINGS.md:34-35`).
    NW_GH has no 2026 hold year.
  - **R541's current pick is not on these venues.** Its 2026 pick is binance+hyperliquid L7d th5% K3
    (`experiments/carry_reselect_v1/FINDINGS.md:57`), whose Binance leg is not measured here.
  - So a forward lane of R541's rule holds a pair this measurement did not cost. A gate+hyperliquid lane would be a
    different, restricted menu, to be written as such.
- **Gate is the expensive leg.**
  - At a 5 bp Gate fee, Gate's leg falls 2.5 bp and the book's cost per leg-side about 1.25 bp.
  - Other levers: order size, fee tier, and resting the Gate leg.
  - R498's resting Gate leg cost 34.9 bp a pair against 141.8 by taker, but those are paper fills on R390's thin
    contracts at $5,000 (`experiments/gatefill_fwd/FINDINGS.md:18-19,27-28`). They are not measured on these coins at
    $250.

## What it changes (L089: every lane that assumed the old number)
- **R278 book A is R275_BEST** (gate+hyperliquid L14 th5% K20, forward since 2026-10-22, first read 2027-01-20).
  - It decides at 7 bp a leg-side and requires its 2x series (14 bp) to be positive (`experiments/xfund_fwd/PREREG.md:86,124`).
  - The measured cost is 16.9 bp at $250 and 20.8 at $1,000. At 19.0 leg-sides a year, that is 1.9-2.6%/yr more
    cost than its decided series charges.
  - Written before its read, with its journal unopened (`registry/refresh_queue.csv` Q12): its reported 3x series
    (21 bp) is the one that counts for money.
  - Its 90-day read has an SE of about 3.6%/yr (sd 9.3 bp a day, `experiments/xfund_fwd/PREREG.md:21`). It cannot
    tell a level above cash from one below.
- **Other forward lanes with a Gate leg at a flat 7 bp:** R278 C, R279 A, R390 and R440 (their PREREGs' cost lines).
  Gate's taker fee alone is 7.5 bp, so 7 bp all-in is below the fee for a Gate leg taken by taker. Their coin sets
  were not measured here.
- **R509, R510, R512 and R520 charge measured book costs** and are not affected.

## What could invalidate it
1. **Today's books are not 2024-26's.** The cost is for trading these coins now; past costs stay unmeasured.
2. **Survivors and imputation.**
   - 27% of NW_GH's entries and 18% of R275_BEST's have a leg whose contract is gone, imputed at the venue's 90th
     percentile.
   - The survivors-only figures are 1-2 bp lower at $250 and 8-10 bp lower at $5,000.
   - The imputation decides NW_GH's shrunk reading (flip at 24.4 bp, above).
3. **Three passes in one afternoon (12:26-15:35 UTC).** Night and weekend books may be thinner (assumed, not
   measured). The passes differ by 0.5 bp (Gate) and 1.1 bp (Hyperliquid).
4. **A taker walk at one size, from a snapshot.**
   - Hyperliquid's book shows 20 levels a side, Gate's 50. Past the shown depth, the remainder is priced at the worst
     shown price plus 50 bp.
   - That penalty never binds at $250. At $5,000 it binds for 0.34% of legs.
   - Costs in a stress, at forced exits, are not measured.
5. **Binance legs are not measured** (HTTP 451 here). NW_2026_HL's figure is its Hyperliquid leg used for both legs:
   neither a lower nor an upper bound of the pair.
6. **The thresholds come from R541's seen-data gross at 1x** (`PREREG.md:18-40`).
   - The shrink 0.556 comes from four decisions, with no interval (`experiments/carry_reselect_v1/FINDINGS.md:59-60`).
   - NW_GH rests on two hold years.
   - The verdicts are only as good as that gross.
