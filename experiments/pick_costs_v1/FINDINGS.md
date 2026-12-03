# FINDINGS: pick_costs_v1 (R542). At $250 an order, today's taker cost on R541's picks is about 16 bp a leg-side, under the cash level; at $5,000 it fails

**Verdicts** (frozen rule, `PREREG.md`, sha 6d92fafa, frozen in `15341e68` before any snapshot):
- **NW_GH: CLEARS_CASH.** The yearly re-choice on gate+hyperliquid, read against its as-measured thresholds.
- **R275_BEST: CLEARS_ZERO.** R275's best book, read against its shrunk thresholds, where CLEARS_CASH was impossible
  by construction.
- **Registry:** R542, 0 trials (a cost measurement). Run once on 2026-12-03, about 21:35 UTC.
- **Snapshots:** three passes at 12:26, 14:01 and 15:35 UTC. Each read 156 Gate and 142 Hyperliquid books, with 57
  legs missing (contracts gone or delisting) and 0 errors.
  - The third pass was committed in `2a1f57c6` before the run.
  - No coin's Gate and Hyperliquid mids differ by more than 5% in Binance units.
- **Forecasts:** F095 (NW_GH CLEARS_CASH, 0.55) and F097 (R275_BEST CLEARS_ZERO, 0.75) happened. F096 (NW_GH FAILS,
  0.15) did not.

## Numbers (`results/summary.json`, `results/leg_costs_primary.csv`)
Cost per leg-side, taker fee and book walk included, bp; legs missing in two or more passes are imputed at the
venue's 90th percentile.

| Book, size | Imputed (90% CI over coins) | Survivors only | Entries with a missing leg | Gate at 5 bp | Cash / break-even, as measured | Shrunk | Verdict |
|---|---|---|---|---|---|---|---|
| **NW_GH, $250** | **16.36 (15.16-17.71)** | 14.56 | 51 of 190 | 15.11 | **23.0 / 30.9** | 9.2 / 17.2 | **CLEARS_CASH** (shrunk: CLEARS_ZERO) |
| NW_GH, $1,000 | 19.96 (18.15-21.96) | 17.12 | 51 | 18.71 | clears cash | fails | reported |
| NW_GH, $5,000 | 43.92 (35.14-54.82) | 33.88 | 51 | 42.67 | fails | fails | reported |
| **R275_BEST, $250** | **16.92 (16.01-17.89)** | 15.93 | 95 of 514 | 15.67 | 26.2 / 47.9 | **1.3 / 23.0** | **CLEARS_ZERO** (as measured: CLEARS_CASH) |
| R275_BEST, $1,000 | 20.83 (19.47-22.29) | 19.29 | 95 | 19.58 | clears cash | clears zero | reported |
| R275_BEST, $5,000 | 48.30 (39.44-59.44) | 39.90 | 95 | 47.05 | fails | fails | reported |
| NW_2026_HL, $250 (Hyperliquid leg only) | 11.73 (10.65-12.83) | 11.29 | 6 of 44 | — | 48.2 / 58.4 (two legs) | — | reported |

- **By year, $250, imputed**, against each year's as-measured cash and break-even (`PREREG.md:26-27`):

  | Book | Year | Cost | Cash / break-even | Reading |
  |---|---|---|---|---|
  | NW_GH | 2024 | 14.53 | 21.1 / 27.0 | clears cash |
  | NW_GH | 2025 | 18.68 | 26.8 / 39.1 | clears cash |
  | R275_BEST | 2024 | 14.54 | 46.1 / 73.4 | clears cash |
  | R275_BEST | 2025 | 17.52 | 11.5 / 31.6 | clears zero only |
  | R275_BEST | 2026 | 18.42 | 26.0 / 44.5 | clears cash |
- **By venue, $250, median over coins:**
  - Gate 17.7 bp (half-spread 7.4, 156 coins; per pass 17.2 / 17.7 / 17.4);
  - Hyperliquid 10.4 bp (half-spread 5.3, 142 coins; per pass 11.0 / 9.9 / 9.9).
- **Imputation, $250:** Gate 28.1 bp and Hyperliquid 14.5 bp (each venue's 90th percentile).

## What it means
- **At the stake's leg size, these coins can be traded by taker for less than the cost that zeroes the books.**
  - At about $250 an order, a leg-side costs 15-18 bp today, against 23-31 bp that the re-choice's out-of-sample
    gross could pay.
  - At $5,000 an order, the cost reaches 44-48 bp and both books fail. The capacity is a small stake.
- **The margin is thin against the shrunk gross.** NW_GH at $250 costs 16.4 bp against a shrunk break-even of
  17.2 bp. If the re-choice's gross decays forward as R541 measured, the books earn about nothing at this cost.
- **Allowed by the frozen rule:** registering a forward paper lane of the yearly re-choice rule on gate+hyperliquid
  at taker cost. Nothing with money.
  - This is not a forecast that the rule pays forward. The menu was chosen with hindsight, the data are seen, and
    2026 carries 43% of the gain.
- **Gate is the expensive leg.** At 5 bp, its cost falls by about 1.2 bp a leg-side. A maker route on Gate (R498's
  measured fills) remains the only cost lever. R545 just showed that Kraken's paper maker saving was an artifact,
  so a Gate maker saving needs measured fills, which R498 has.

## What could invalidate it
1. **Today's books are not 2024-25's.** The cost is for trading these coins now; past costs stay unmeasured.
2. **Survivors:** 27% of NW_GH's entries and 18% of R275_BEST's have a leg whose contract is gone, imputed at the
   venue's 90th percentile. The survivors-only figures are 1-2 bp lower.
3. **Three passes in one afternoon (12:26-15:35 UTC).** Night and weekend books are thinner.
4. **A taker walk at one size, from a snapshot.** Costs in a stress, at forced exits, are not measured.
5. **Binance legs are not measured** (HTTP 451 here). NW_2026_HL's figure is one leg only.
6. **The thresholds come from R541's seen-data gross at 1x** (`PREREG.md:18-40`). The verdict is only as good as
   that gross.
