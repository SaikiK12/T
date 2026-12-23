# PREREG: x_eueu_v1 (a carry with both legs on EU-regulated venues)

Freeze with `lab.prereg.freeze()` before running anything. After that this file is never edited.

- **Registry id:** R924
- **Owner (single writer):** EUEU (Kiro campaign, wave 12), branch `kiro/w12-eueu`
- **Date registered (UTC):** 2026-12-23

Method rows: M1309 (the EU-EU carry book: R275's rule on Kraken against Bitstamp or One Trading), M1310 (its tail:
allocator v3 with both legs in a regulated-CEX hazard class). Forecasts F920-F923, written in the freeze commit.

## Question
CARRY_KHL holds one leg on Kraken (hazard class C1b, about 1%/yr) and one on Hyperliquid (C3 perp DEXs and bridges,
1 failure in 28.1 venue-years, 5.33%/yr; VENUEHAZ2, allocator v3). A Hyperliquid failure is the paper allocation's
whole 1-in-100 loss (15.7% of a 10k stake; `research/allocator/2026-12-23.md`).

**H-EUEU.** A carry with both legs on EU-regulated venues (Kraken against Bitstamp, Kraken against One Trading)
keeps enough of CARRY_KHL's income to beat cash at 2x, while its tail drops from C3 to C1 on both legs.

**The risk in this hypothesis, stated before any statistic.** CARRY_KHL's gap has a design part: Hyperliquid's
funding carries a 10.95%/yr interest floor and Kraken's has none, so the sign of the gap is fixed by design (R878 T3).
Neither pair here has that. Kraken and Bitstamp have no interest term; One Trading's is about 4%/yr (M577). So the
design part of the gap is small, and any income must come from local flow: who is long or short on each book, and
how long that lasts. Local flow can close within a quarter (R566 saw the One Trading and Bitstamp gaps close in
2026-10..12). The likely failure is a gap too small or too short-lived to pay the round trips.

## What was seen before this freeze (disclosure)
- R878's published gate 0 (`experiments/x_euperps_v1/FINDINGS.md`, merged in #167): on the same coin-days, Bitstamp
  minus Hyperliquid G +0.15 bp/day and Kraken minus Hyperliquid -1.08, which implies a pooled Kraken minus Bitstamp of
  about -1.2 bp/day; One Trading minus Hyperliquid -6.13 and Kraken minus Hyperliquid -1.14 on One Trading's coin-days,
  which implies Kraken minus One Trading of about +5 bp/day. R878's books: Bitstamp + HL 2x +1.28 bp/day, One Trading +
  HL 2x +2.92. These informed the forecasts. This unit computed no Kraken-Bitstamp or Kraken-One Trading statistic.
- `power.json`: row and coin-day counts per pair (no Bitstamp or One Trading funding value aggregated), R275's
  Kraken + Hyperliquid book on each pair's coins (a pair the lab has read: R508, R878), and the long-run sd of R878's
  committed book rows (`experiments/x_euperps_v1/results/gate0_books.csv`).
- A dry run of the gate-0 code on Kraken + Hyperliquid only (4 coins, printed, not kept) and allocator v3's published
  10k case reproduced (CARRY_KHL 41.75% at 2x, 1-in-20 2.15%, 1-in-100 15.66%).
- Kraken's per-venue funding files against `panel_funding_hourly.parquet` on BTC, SOL, TAO: the panel's `hour` is
  the start of the funding hour and `settle_ms` = hour + 1 h is the file's `t`; matched on settle_ms the rates are
  equal (max |diff| 0). A filter on `hour` < cut alone admits the hour settled at 2026-10-01 00:00, so the panel
  is read with `hour` < cut AND `settle_ms` < cut.
- Not seen: any row at or after 2026-10-01 of any venue; R566's result files (they hold October-December rows).

## Universe (counts from `power.json`)
- **Kraken - Bitstamp (KB):** Bitstamp's 17 crypto perps (R878's list); 16 have a Kraken PF_ contract (LIT has none);
  14 have seen rows on both (NEAR and ZEC have no Bitstamp row before the cut): BTC ETH SOL XRP DOGE ADA LINK HYPE SUI
  AVAX ENA TAO ASTER PAXG, 3,482 coin-days with both legs' full funding days, 2025-12-17..2026-09-30.
- **Kraken - One Trading (KOT):** One Trading's 10 five-year USD dated futures with funding (BTC ETH XRP SOL LTC SUI
  TAO DOGE LINK ADA), all on Kraken. Gap panel: the USD contracts and, before 2026-01-20, the closed BTC/ETH/XRP EUR
  perps (R878's rule; 2,535 coin-days). Book: the USD contracts only (2,445 coin-days, from 2026-01-20).
- **K = 3 slots for both pairs, fixed here** (R275's K20 scaled: max(3, round(20 n / 111)) = 3 for n = 14 and 10).
- Survivor note: venue lists of 2026-12-23 (R878).

## Data (rows < 2026-10-01, filtered at read time)
- Kraken and Hyperliquid: `data/allvenue_funding/<venue>/funding|bars/<symbol>.parquet`, pyarrow filter
  `t < 1790812800000` (the panel's rows; per-venue files because the book needs daily bars), through R878's frozen
  loaders (`scripts/run_x_euperps.py`, imported read-only). Bitstamp and One Trading: `data/euperps_20261223`
  (every request bounded before the cut, R878's provenance), the same loaders. Each loader raises if a row at or after
  the cut reaches it.
- Units: funding bp/day of notional = 1e4 x the sum of the settlements in (day d - 1, day d] (lab.xfund.daily_funding);
  full days only (Kraken and Hyperliquid 24 settlements, Bitstamp 3, One Trading 6). **D = Kraken minus the other
  venue.** Book net = (gross - cost x legs) / (2 K), bp/day of capital at 1x (lab.eueu.net_bp).
- Fees (taker, fees only, no impact; per leg-side = the mean of the two venues): Kraken 5 bp (`scripts/eur_base.py:58`),
  Bitstamp 1.5, One Trading tier 0 20 (R878 T0), Hyperliquid 4.5: KB 3.25, KOT 12.5, Kraken + HL 4.75.

## Tests
**T1, gate 0 (seen rows; reported; decides nothing alone).** For each pair P in (KB, KOT):
1. Gap and persistence: G = mean over days of the cross-coin mean of D, Newey-West t (lag 10) and day-cluster t;
   mean |D|; absolute mean of the coin means; per coin mean, AR(1) of daily D, mean run of sign(D) (a NaN or an exact
   zero ends a run); pooled AR(1) of the day mean.
2. R275's rule on [Kraken, venue]: lab.xfund_v3.Book lookback 14 days, threshold 5%/yr, exit below half, K 3,
   return-correlation guard 30 days >= 0.9 (20 returns); net per capital-day at the venues' fees and at 7 / 14 / 21 bp
   per leg-side (1x / 2x / 3x), NW t (lag 10); NW t of the net minus cash (1.13 bp/day); halves; top-10-day share.
3. Share of CARRY_KHL kept: R275's rule on [Kraken, Hyperliquid] over the same coins with K 3 (fees 4.75), its daily
   rows on the pair book's days; share = pair mean / CARRY_KHL mean at each cost (NaN when CARRY_KHL's mean <= 0),
   and the daily difference with NW t.
4. **T3's pair (frozen rule, lab.eueu.pick_pair):** the pair with the higher gate-0 2x net (14 bp per leg-side); a
   tie or a NaN goes to KB (lower fees). T3 runs on that pair whatever its gate-0 level.

**T2, the tail (label, deterministic, no decision).** Allocator v3 (`scripts/allocate.py run_alloc_v2`, called
read-only: neither file is edited) at 10,000 EUR, case a (today's owner checks, ungated paper), S 20,000, seed
20261222, every v3 hook on (netted tail, capacity drag, transfer costs, EUR after the 31.4% tax against the French
ladder, radar caps, venue inputs 'review'). A wrapper changes `build_v2`'s output in memory: the Hyperliquid failure
no longer hits the carry (it still hits VAULT_HLP), and a shock `eu_leg_failure` hits the carry's half on the second
venue (capital share 0.5, as Hyperliquid's did). Its input is class C1b (0 events / 51.49 venue-years, severities
[0, 0, 0, 1], `docs/reviews/venue_hazard_20261223/summary.json`; Kraken's own input; Bitstamp is a member). The shock
is appended last, so every earlier draw is unchanged, and the reference CARRY_KHL run gets the same shock with no hit
(the same random stream). Everything else is CARRY_KHL's: posterior mean, noise series, the netted Kraken/HL account
tails and their maintenance rates, crash days, capacity drag, transfer costs. The label isolates the venue hazard.
- Outputs per sleeve: 1-in-20 and 1-in-100 losses at CARRY_KHL's allocated weight and leverage; the weight (at that
  leverage) whose 1-in-100 loss equals CARRY_KHL's (lab.eueu.weight_at_limit, capped at 100%), the same for 1-in-20,
  and the income at that weight; the allocator's own pick. Mean labels: CARRY_KHL's posterior (hazard only) and the
  posterior times T1's 2x share kept (clipped to [0, 1]).
- Strict-class label: One Trading is not a C1b member (outside the top 20; launched in 2019 as Bitpanda Pro, One
  Trading since 2023), so by the review's classes it is C2 (4 events / 223.45 venue-years, final severities
  [0, 0, 1, 0]). KOT is also run with One Trading at C2. The brief's "both legs C1" is the main row.
- The two C1b legs draw independent hazard rates (separate shocks), which understates a shared class rate; reported.

**T3, decisive (forward).** The pair chosen in T1.4. Day axis from 2026-11-20 (signals only: the 30-day correlation
guard and 14-day lookback are ready on 2026-12-24); scored intervals (d, d + 1] for d = 2026-12-24 .. 2027-06-29
(188 days; the last ends at 2027-06-30 00:00 UTC). Read once, on or after 2027-06-30T01:00Z:
`python scripts/eueu_fetch.py forward` (bounded requests; Bitstamp and One Trading keep full history per R878 T0;
Kraken's funding API serves the last year and its rows outside the window are dropped before writing), then
`python scripts/run_x_eueu.py read` (or `--kraken-root <R509 forward root> --kraken-layout carrylane` for Kraken,
`campaign/handoffs/SHORTSEL.md` question 1). Both refuse to run before 2027-06-30T01:00Z; the read refuses twice.
- **Decision (lab.eueu.decide_t3):** PASS if the pair's 2x net (14 bp per leg-side) beats the 3-month bill,
  mean > 1.13 bp/day with NW t (lag 10) of (net - 1.13) >= 2; INCONCLUSIVE if fewer than 150 of the window's days have a
  coin with both legs' full funding day; FAIL otherwise. 1x, 3x and fees-only reported.
- **Power (`power.json`, before any pair statistic):** calibrated on R275's Kraken + HL book over each pair's coins
  (273 days), the 2x net has a long-run sd of 4.86 bp/day (KB coins) and 4.14 (KOT coins). MDE80 of the excess over
  cash at t 2, one-sided, 188 days: 1.01 bp/day (KB) and 0.86 (KOT), i.e. a 2x net of 2.14 and 1.99 bp/day. With R878's
  EU-leg books' noise (5.97 Bitstamp + HL, 4.89 One Trading + HL) the MDE is 1.24 and 1.01. Power at a true 2x net of
  1.5 / 2.0 / 2.5 bp/day: KB 0.17 / 0.68 / 0.97, KOT 0.22 / 0.81 / 0.99. T3 tests a carry of about 2 bp/day or more at
  2x; below that it is a monitor and a FAIL does not show the income is zero.
- **Not blind for the lab:** R566 read One Trading and Bitstamp rows to 2026-12-21. The scored window starts
  2026-12-24 and is unseen by anyone; only the warm-up (2026-11-20..12-23, signals, no P&L) overlaps R566's rows.

## What it changes for the owner (stated before the read)
- T3 PASS: the EU-EU sleeve is a candidate to replace CARRY_KHL's Hyperliquid leg, at the stake share T2 reports,
  still behind the owner checks and `lab.gate.go_real`.
- T3 FAIL or INCONCLUSIVE: CARRY_KHL keeps its Hyperliquid leg in the paper allocation; T2 still says what the switch
  would save in risk.

## Trials
10: T1 gap, book and share kept for two pairs (6); T2 KB, KOT and KOT with One Trading at C2 (3, labels); T3 (1).

## Frozen inputs (sha256)
| File | sha256 |
|---|---|
| `scripts/run_x_eueu.py` | `27e60acef2a12aecbe1086fd8359327d23b51f5b53015bd13170f0782cc75313` |
| `scripts/eueu_fetch.py` | `ce4c0f84d480a0a49edee741bec379833a0c5a1d6d882384430dc3d120770901` |
| `lab/eueu.py` | `11c1499844fcde583bde11894b97321205830f211633c44733c9558b63cde9cb` |
| `tests/test_x_eueu.py` | `ec2cd9474c2d46e47f6a2d453abae196b2b06babdc21eab012f71d24ca604a27` |
| `experiments/x_eueu_v1/power.json` | `efb6a1d3f7d814d3261d762952da8edc92543aaf1d158af4c6ef89d63f7436d6` |
| `scripts/run_x_euperps.py` | `d195e831c07d97cb37af5c3f016c4ea42cd73958bf22e6b3ebdb57ef355c6e1b` |
| `docs/provenance/euperps_20261223.json` | `e08cea117469bda2ce2045992827d129a31980827bc4b9f40cc6abe6d285d995` |
| `docs/provenance/allvenue_funding.json` | `8d9c23fc1c9485f7627dce7f62511581fb597b6c337a673c3910599a1fb773eb` |
| `lab/xfund.py` | `d34e99a05241899543feacc4f443a0115dfd779c61f134b9880e241101dafe1d` |
| `lab/xfund_v2.py` | `fa85ef56885a1d6736dd92e73f8bce44e97ce9ee001739526caef86ae1ba62cd` |
| `lab/xfund_v3.py` | `8394f03d49bcb439c7f723029622c1021a8088819347dd00f90f2e8085ae1624` |
| `lab/stats.py` | `bc323ae56d57077dcace41ea9e0af02dfc03c0d954cf7eb736979350a537ca34` |
| `lab/power.py` | `e5f82105cb3d5de6f6f46cd2356091715cdbdff94199a937accd3998006ab1a3` |
| `lab/prereg.py` | `3574d23d3218e86f32305e670c492091bc2d6aa65d2e8a72675be3971b66c508` |

The allocator (`scripts/allocate.py`, `lab/allocator.py`), its data (`research/allocator/*.json|csv`, the radar's
`alarms.json`, SIZING's accounts) and the venue-hazard summaries (`docs/reviews/venue_hazard_20261223/summary.json`,
`docs/reviews/venue_hazard_c3_20261223/summary.json`, regenerated by their script) are other writers' files and are
not frozen here; `results/tail.json` records the sha256 of each one used.

## Not checked
- Execution: no Bitstamp, One Trading or Kraken order book was read; costs at 1x/2x/3x are assumptions; the fees-only
  run ignores impact (Kraken's measured walk is 18 bp per leg-side, R510).
- Margin on two venues, transfers between them, and the EU sleeve's own liquidation tails (T2 reuses CARRY_KHL's).
- Whether the owner can open a Bitstamp perp account from France: R878 read EU retail from Bitstamp's launch blog; One
  Trading's Countries API allows France for DATED_FUTURE. No register was checked.
